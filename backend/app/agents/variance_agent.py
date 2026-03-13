"""
Variance Explanation Agent

Analyzes actual vs forecast variance, categorizes drivers (volume/price/mix/timing),
and generates business explanations for variance.

Outputs: VarianceAnalysis with driver categorization and narratives
"""

import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from app.agents.base_agent import FPAAgent
from app.models.schemas import VarianceAnalysis, VarianceDriver, VarianceCategory
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord
from app.models.kpi_record import KPIRecord

logger = logging.getLogger(__name__)

MATERIALITY_THRESHOLD = 0.05  # 5% variance is material


class VarianceAgent(FPAAgent):
    """
    Variance Explanation Agent for FP&A platform

    Responsibilities:
    - Calculate actual vs forecast variance
    - Categorize variance drivers (volume, price, mix, timing)
    - Generate business narratives explaining variance
    - Assess materiality of variances
    - Recommend corrective actions if needed
    """

    def __init__(self):
        super().__init__(
            agent_name="VarianceAgent",
            agent_role="Variance Analyst",
            description="""You are an expert FP&A variance analysis specialist. Your role is to:
1. Analyze actual vs forecast/budget variance
2. Categorize variance drivers:
   - Volume: Difference in units/customer count
   - Price: Difference in average selling price or cost
   - Mix: Difference in product/customer mix
   - Timing: Timing of revenue recognition or cost realization
3. Generate clear business explanations
4. Assess materiality (>5% = material)
5. Recommend corrective actions

Always prioritize the largest variances first. Provide specific, actionable explanations.""",
            output_model=VarianceAnalysis,
        )

    def get_actual_data(self, company: str, metric: str = "revenue") -> Dict[str, Any]:
        """Get actual financial data"""
        db = SessionLocal()
        try:
            records = (
                db.query(FinancialRecord)
                .filter(
                    FinancialRecord.company == company,
                    FinancialRecord.metric == metric
                )
                .order_by(FinancialRecord.period.desc())
                .limit(13)
                .all()
            )

            if not records:
                return {"current_month": 0.0, "previous_month": 0.0, "average_3m": 0.0}

            values = sorted([(r.period, r.value) for r in records], key=lambda x: x[0])

            return {
                "current_month": values[-1][1] if values else 0.0,
                "previous_month": values[-2][1] if len(values) > 1 else 0.0,
                "average_3m": sum(v[1] for v in values[-3:]) / min(3, len(values)) if values else 0.0,
            }
        finally:
            db.close()

    def get_kpi_drivers(self, company: str) -> Dict[str, Any]:
        """Get KPI driver data for variance analysis"""
        db = SessionLocal()
        try:
            kpis = (
                db.query(KPIRecord)
                .filter(KPIRecord.company == company)
                .order_by(KPIRecord.period.desc())
                .limit(24)
                .all()
            )

            drivers = {}
            for kpi in kpis:
                if kpi.kpi_name not in drivers:
                    drivers[kpi.kpi_name] = {
                        "current": kpi.value,
                        "target": kpi.target,
                    }

            return drivers
        finally:
            db.close()

    def categorize_variance_drivers(
        self,
        actual: float,
        forecast: float,
        actual_kpis: Dict[str, float],
        forecast_kpis: Dict[str, float],
    ) -> Dict[str, Any]:
        """
        Categorize variance into volume, price, mix, and timing components

        Returns: Dictionary with driver contributions
        """
        variance = actual - forecast
        variance_pct = (variance / forecast * 100) if forecast != 0 else 0

        # Initialize drivers
        drivers = {
            VarianceCategory.VOLUME: 0.0,
            VarianceCategory.PRICE: 0.0,
            VarianceCategory.MIX: 0.0,
            VarianceCategory.TIMING: 0.0,
        }

        # Volume driver: Customer count variance
        actual_customers = actual_kpis.get("customers", 0)
        forecast_customers = forecast_kpis.get("customers", forecast_kpis.get("arr", 0))

        if forecast_customers > 0:
            customer_variance_pct = (actual_customers - forecast_customers) / forecast_customers
            drivers[VarianceCategory.VOLUME] = variance * customer_variance_pct

        # Price driver: ASP variance
        actual_asp = actual_kpis.get("asp", 0)
        forecast_asp = forecast_kpis.get("asp", 0)

        if forecast_asp > 0 and actual_customers > 0:
            asp_variance_pct = (actual_asp - forecast_asp) / forecast_asp
            drivers[VarianceCategory.PRICE] = variance * asp_variance_pct

        # Mix and timing: Residual
        allocated = sum(d for k, d in drivers.items() if k != VarianceCategory.MIX)
        drivers[VarianceCategory.TIMING] = variance - allocated
        drivers[VarianceCategory.MIX] = 0  # Simplified for now

        return {
            "variance": variance,
            "variance_pct": variance_pct,
            "drivers": drivers,
            "is_material": abs(variance_pct) > MATERIALITY_THRESHOLD * 100,
        }

    def _categorize_materiality(self, variance_pct: float) -> str:
        """
        Categorize variance materiality level

        Returns: "high" (>5%), "medium" (2-5%), "low" (<2%)
        """
        abs_variance = abs(variance_pct)
        if abs_variance > 5.0:
            return "high"
        elif abs_variance > 2.0:
            return "medium"
        else:
            return "low"

    def analyze_variance(self, company: str, metric: str = "revenue") -> Optional[VarianceAnalysis]:
        """
        Analyze variance between actual and forecast

        Returns: VarianceAnalysis with categorized drivers
        """
        self.start_execution()

        try:
            # Get actual data
            actual_data = self.get_actual_data(company, metric)
            actual_value = actual_data["current_month"]

            # For now, use previous month as a proxy for forecast (in real system, would fetch forecast DB)
            forecast_value = actual_data["previous_month"] * 1.05

            if actual_value == 0 and forecast_value == 0:
                self._log_execution(f"No {metric} data found for {company}", "warning")
                self.end_execution()
                return None

            # Get KPI drivers
            raw_kpis = self.get_kpi_drivers(company)
            actual_kpis = {
                key: float(value.get("current", 0.0)) if isinstance(value, dict) else float(value or 0.0)
                for key, value in raw_kpis.items()
            }
            forecast_kpis = {
                key: float(value.get("target", value.get("current", 0.0))) if isinstance(value, dict) else float(value or 0.0)
                for key, value in raw_kpis.items()
            }

            # Categorize variance
            variance_analysis = self.categorize_variance_drivers(
                actual_value, forecast_value, actual_kpis, forecast_kpis
            )

            # Build prompt for LLM explanation
            data_summary = f"""
            Variance Analysis:
            - Actual {metric.title()}: ${actual_value:,.0f}
            - Forecast {metric.title()}: ${forecast_value:,.0f}
            - Variance: ${variance_analysis["variance"]:,.0f} ({variance_analysis["variance_pct"]:.1f}%)
            - Materiality: {"Material" if variance_analysis["is_material"] else "Immaterial"}

            Variance Drivers:
            - Volume: ${variance_analysis["drivers"][VarianceCategory.VOLUME]:,.0f}
            - Price: ${variance_analysis["drivers"][VarianceCategory.PRICE]:,.0f}
            - Timing: ${variance_analysis["drivers"][VarianceCategory.TIMING]:,.0f}

            KPI Context:
            {json.dumps(actual_kpis, indent=2)}
            """

            # Get LLM explanation
            try:
                llm_response = self.run_synchronous(
                f"""Provide a business explanation for this variance:

{data_summary}

Explain:
1. Primary driver of the variance (volume, price, mix, or timing)
2. Root cause business explanation
3. Whether this is favorable or unfavorable
4. Recommended corrective actions
5. Impact on forecast confidence

Format as JSON:
{{
    "primary_driver": "volume|price|mix|timing",
    "business_explanation": "...",
    "is_favorable": true/false,
    "corrective_actions": ["..."],
    "forecast_adjustment_recommendation": "..."
}}"""
                )
            except Exception as llm_error:
                self._log_execution(f"LLM unavailable; using deterministic variance narrative: {llm_error}", "warning")
                llm_response = "{}"

            # Parse LLM response
            try:
                response_data = json.loads(llm_response)
            except json.JSONDecodeError:
                import re
                json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
                if json_match:
                    response_data = json.loads(json_match.group())
                else:
                    response_data = {}

            # Create variance drivers
            variance_drivers = []

            for category, amount in variance_analysis["drivers"].items():
                if abs(amount) > 0:
                    variance_drivers.append(
                        VarianceDriver(
                            category=category,
                            amount=amount,
                            percentage=(amount / forecast_value * 100) if forecast_value != 0 else 0,
                            explanation=f"{category.value.title()} impact of ${amount:,.0f} on {metric} variance",
                        )
                    )

            # Sort by impact
            variance_drivers.sort(key=lambda x: abs(x.amount), reverse=True)

            # Create analysis object
            analysis = VarianceAnalysis(
                metric=metric,
                actual=actual_value,
                forecast=forecast_value,
                variance_amount=variance_analysis["variance"],
                variance_pct=variance_analysis["variance_pct"],
                materiality=self._categorize_materiality(variance_analysis["variance_pct"]),
                drivers=variance_drivers[:3],  # Top 3 drivers
                explanation=response_data.get(
                    "business_explanation",
                    f"{metric.title()} variance of {variance_analysis['variance_pct']:.1f}%",
                ),
                recommended_action=response_data.get("corrective_actions", [None])[0] if response_data.get("corrective_actions") else None,
            )

            # Validate and return
            if self.validate_output(analysis.model_dump()):
                self._log_execution(f"Variance analysis complete: {variance_analysis['variance_pct']:.1f}%")
                self.end_execution()
                return analysis
            else:
                self._log_execution("Output validation failed", "error")
                self.end_execution()
                return None

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Variance analysis failed: {e}", "error")
            self.end_execution()
            return None


# Singleton instance
_variance_agent: Optional[VarianceAgent] = None


def get_variance_agent() -> VarianceAgent:
    """Get or create variance agent instance"""
    global _variance_agent
    if _variance_agent is None:
        _variance_agent = VarianceAgent()
    return _variance_agent


def calculate_variance(actual: float, forecast: float) -> Optional[VarianceAnalysis]:
    """
    Public function for simple variance calculation (legacy support)

    Args:
        actual: Actual value
        forecast: Forecast value

    Returns:
        Dictionary with variance metrics
    """
    if forecast == 0:
        return {
            "actual": actual,
            "forecast": forecast,
            "variance": 0,
            "variance_percent": 0,
        }

    variance = actual - forecast
    variance_percent = (variance / forecast) * 100

    return {
        "actual": actual,
        "forecast": forecast,
        "variance": variance,
        "variance_percent": variance_percent,
    }