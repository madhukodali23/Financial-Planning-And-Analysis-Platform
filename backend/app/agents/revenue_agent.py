"""
Revenue Forecasting Agent

Analyzes historical revenue trends and generates forward-looking revenue forecasts
using both statistical methods and AI-assisted analysis.

Outputs: Base/Upside/Downside scenarios with confidence intervals and key drivers
"""

import json
import logging
from typing import Optional, List, Dict, Any
import numpy as np
from datetime import datetime

from app.agents.base_agent import FPAAgent
from app.models.schemas import RevenueAnalysis, RevenueDriver
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord
from app.models.kpi_record import KPIRecord
from app.services.driver_data import get_latest_driver_value, get_driver_growth_rate

logger = logging.getLogger(__name__)


class RevenueAgent(FPAAgent):
    """
    Revenue Forecasting Agent for FP&A platform

    Responsibilities:
    - Analyze historical revenue trends (36 months)
    - Identify revenue drivers (customers, ASP, ARR, etc.)
    - Generate statistical forecasts (trend, seasonality)
    - Create base/upside/downside scenarios
    - Assess forecast confidence based on forecast accuracy
    """

    def __init__(self):
        super().__init__(
            agent_name="RevenueAgent",
            agent_role="Revenue Forecaster",
            description="""You are an expert FP&A revenue forecasting specialist. Your role is to:
1. Analyze historical revenue patterns and trends
2. Identify key revenue drivers (customer growth, pricing, churn, seasonality)
3. Generate data-driven revenue forecasts
4. Create base, upside, and downside scenarios
5. Assess forecast confidence and key risks
6. Provide clear, actionable insights for management

Always base your forecasts on historical data and clearly state your assumptions.
Consider both internal drivers (headcount, product launches) and external factors (seasonality, market conditions).""",
            output_model=RevenueAnalysis,
        )

    def get_historical_revenue(self, company: str, months: int = 36) -> List[Dict[str, Any]]:
        """Retrieve historical revenue data from database"""
        db = SessionLocal()
        try:
            records = (
                db.query(FinancialRecord)
                .filter(
                    FinancialRecord.company == company,
                    FinancialRecord.metric == "revenue"
                )
                .order_by(FinancialRecord.period)
                .all()
            )

            historical_data = [
                {
                    "period": r.period,
                    "revenue": r.value,
                }
                for r in records[-months:]
            ]

            self._log_execution(f"Retrieved {len(historical_data)} months of revenue history")
            return historical_data
        finally:
            db.close()

    def get_revenue_drivers(self, company: str) -> Dict[str, Any]:
        """Extract revenue drivers from KPI and driver data"""
        db = SessionLocal()
        try:
            # Get latest ARR, customers, CAC, churn with prior values
            kpi_data = (
                db.query(KPIRecord)
                .filter(KPIRecord.company == company)
                .order_by(KPIRecord.period.desc())
                .limit(200)
                .all()
            )

            drivers = {}
            latest_by_kpi: Dict[str, List[KPIRecord]] = {}
            for kpi in kpi_data:
                latest_by_kpi.setdefault(kpi.kpi_name, []).append(kpi)

            for kpi in kpi_data:
                if kpi.kpi_name in ["arr", "customers", "cac", "churn_rate"]:
                    if kpi.kpi_name in drivers:
                        continue
                    history = latest_by_kpi.get(kpi.kpi_name, [])
                    previous = history[1].value if len(history) > 1 else kpi.value
                    drivers[kpi.kpi_name] = {
                        "latest": kpi.value,
                        "target": kpi.target,
                        "previous": previous,
                    }

            headcount_latest = get_latest_driver_value(company, "employees_total")
            if headcount_latest is not None:
                drivers["employees_total"] = {
                    "latest": headcount_latest,
                    "target": headcount_latest,
                    "previous": headcount_latest / (1 + get_driver_growth_rate(company, "employees_total", lookback_periods=6))
                    if get_driver_growth_rate(company, "employees_total", lookback_periods=6) > -0.95
                    else headcount_latest,
                }

            return drivers
        finally:
            db.close()

    def _calculate_driver_adjustment(self, drivers_data: Dict[str, Any]) -> float:
        """
        Build monthly growth adjustment from operational drivers.

        Positive adjustment => stronger growth
        Negative adjustment => weaker growth
        """
        adjustment = 0.0

        churn = drivers_data.get("churn_rate", {})
        churn_latest = float(churn.get("latest", 0.0) or 0.0)
        churn_target = float(churn.get("target", churn_latest) or churn_latest)
        if churn_latest > churn_target > 0:
            adjustment -= min((churn_latest - churn_target) * 3.0, 0.06)

        cac = drivers_data.get("cac", {})
        cac_latest = float(cac.get("latest", 0.0) or 0.0)
        cac_target = float(cac.get("target", cac_latest) or cac_latest)
        if cac_latest > cac_target > 0:
            adjustment -= min(((cac_latest - cac_target) / cac_target) * 0.6, 0.05)

        customers = drivers_data.get("customers", {})
        customers_latest = float(customers.get("latest", 0.0) or 0.0)
        customers_prev = float(customers.get("previous", customers_latest) or customers_latest)
        if customers_prev > 0:
            customer_momentum = (customers_latest - customers_prev) / customers_prev
            adjustment += max(min(customer_momentum * 0.5, 0.04), -0.04)

        headcount = drivers_data.get("employees_total", {})
        headcount_latest = float(headcount.get("latest", 0.0) or 0.0)
        headcount_prev = float(headcount.get("previous", headcount_latest) or headcount_latest)
        if headcount_prev > 0:
            headcount_growth = (headcount_latest - headcount_prev) / headcount_prev
            adjustment += max(min(headcount_growth * 0.25, 0.03), -0.03)

        return max(min(adjustment, 0.08), -0.08)

    def calculate_trend(self, revenue_data: List[float]) -> tuple[float, float]:
        """
        Calculate revenue trend using linear regression

        Returns: (slope, r_squared) for trend strength assessment
        """
        if len(revenue_data) < 3:
            return 0.0, 0.0

        x = np.arange(len(revenue_data))
        y = np.array(revenue_data)

        coeffs = np.polyfit(x, y, 1)
        slope = coeffs[0]

        # Calculate R-squared
        y_pred = np.polyval(coeffs, x)
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        return slope, r_squared

    def calculate_seasonality(self, revenue_data: Dict[str, List[float]]) -> Dict[str, float]:
        """
        Calculate monthly seasonality factors

        Returns: Dict of month -> seasonality factor (1.0 = average)
        """
        seasonality = {}
        for month_num in range(1, 13):
            month_str = f"{month_num:02d}"
            revenues = revenue_data.get(month_str, [])
            if revenues:
                avg_month = np.mean(revenues)
                overall_avg = np.mean(sum(revenue_data.values(), []))
                seasonality[month_str] = avg_month / overall_avg if overall_avg > 0 else 1.0
            else:
                seasonality[month_str] = 1.0

        return seasonality

    def forecast_revenue(self, company: str) -> Optional[RevenueAnalysis]:
        """
        Generate comprehensive revenue forecast

        Returns: RevenueAnalysis with base/upside/downside scenarios and drivers
        """
        self.start_execution()

        try:
            # Get historical data
            historical = self.get_historical_revenue(company, months=36)
            if not historical:
                self._log_execution(f"No revenue history found for {company}", "warning")
                self.end_execution()
                return None

            revenue_values = [h["revenue"] for h in historical]
            recent_12m = revenue_values[-12:]  # Last 12 months for growth calc
            recent_3m = revenue_values[-3:]
            recent_6m = revenue_values[-6:]

            # Calculate statistical metrics
            slope, r_squared = self.calculate_trend(revenue_values)
            yoy_growth = (recent_12m[-1] - recent_12m[0]) / recent_12m[0] if recent_12m[0] > 0 else 0

            last_revenue = revenue_values[-1]
            trend_projection = max(last_revenue + slope, 0.0)
            moving_average_projection = float(np.mean(recent_3m)) if recent_3m else last_revenue

            # Seasonality by calendar month from history
            seasonality_buckets: Dict[str, List[float]] = {}
            for item in historical:
                period = item["period"]
                month = period[-2:] if len(period) >= 2 else "01"
                seasonality_buckets.setdefault(month, []).append(item["revenue"])
            seasonality = self.calculate_seasonality(seasonality_buckets)

            next_month = (datetime.now().month % 12) + 1
            seasonality_factor = seasonality.get(f"{next_month:02d}", 1.0)

            baseline_projection = (
                0.45 * moving_average_projection
                + 0.45 * trend_projection
                + 0.10 * (moving_average_projection * seasonality_factor)
            )

            # Get drivers from KPIs/operational data
            drivers_data = self.get_revenue_drivers(company)
            driver_adjustment = self._calculate_driver_adjustment(drivers_data)

            base_forecast_model = baseline_projection * (1 + driver_adjustment)

            # Guardrail: cap revenue at +200% YoY for realism
            if len(revenue_values) >= 13 and revenue_values[-13] > 0:
                max_allowed = revenue_values[-13] * 3.0
                base_forecast_model = min(base_forecast_model, max_allowed)

            # Build prompt with historical data for LLM analysis
            data_summary = f"""
            Historical Revenue (Last 12 months): {[round(v, 0) for v in recent_12m]}

            Revenue Trend:
            - YoY Growth: {yoy_growth*100:.1f}%
            - Monthly Trend Slope: {slope:,.0f}
            - Trend Strength (R²): {r_squared:.2f}
            - 3-Month Moving Average: {moving_average_projection:,.0f}
            - Next-Month Seasonality Factor: {seasonality_factor:.3f}
            - Driver Adjustment: {driver_adjustment * 100:.2f}%

            Revenue Drivers:
            {json.dumps(drivers_data, indent=2)}

            Based on this data, provide your revenue forecast assessment.
            Consider:
            1. Historical trend continuation vs. acceleration/deceleration
            2. Seasonal patterns
            3. Known inflection points or changes
            4. Competitive and market dynamics
            5. Growth driver sustainability
            """

            # Get LLM analysis
            try:
                llm_response = self.run_synchronous(
                f"""Analyze this revenue data and provide:
1. Base case revenue forecast for next 12 months
2. Key growth drivers and their impact
3. Upside scenario (what would cause 15% outperformance)
4. Downside scenario (what would cause 15% underperformance)
5. Forecast confidence (0-100%)
6. Key risks and opportunities

{data_summary}

Format your response as JSON with these exact fields:
{{
    "base_forecast_monthly": 0,
    "trend_analysis": "...",
    "confidence": 0.0,
    "key_drivers": ["..."],
    "upside_assumptions": "...",
    "downside_assumptions": "...",
    "risks": ["..."]
}}"""
                )
            except Exception as llm_error:
                self._log_execution(f"LLM unavailable; continuing with trend-based revenue forecast: {llm_error}", "warning")
                llm_response = "{}"

            # Parse LLM response
            try:
                response_data = json.loads(llm_response)
            except json.JSONDecodeError:
                # Extract JSON from response if wrapped
                import re
                json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
                if json_match:
                    response_data = json.loads(json_match.group())
                else:
                    response_data = {}

            # Build structured output
            llm_forecast = response_data.get("base_forecast_monthly")
            base_forecast = float(llm_forecast) if isinstance(llm_forecast, (int, float)) and llm_forecast > 0 else float(base_forecast_model)
            confidence = response_data.get("confidence")
            if not isinstance(confidence, (int, float)):
                volatility = float(np.std(recent_6m) / np.mean(recent_6m)) if recent_6m and np.mean(recent_6m) > 0 else 0.0
                confidence = max(0.35, min(0.92, (0.55 + (r_squared * 0.35) - (volatility * 0.4))))

            upside_multiplier = 1.12
            downside_multiplier = 0.90

            # Create revenue drivers
            revenue_drivers = [
                RevenueDriver(
                    name=name.replace("_", " ").title(),
                    historical_value=drivers_data.get(name, {}).get("latest", 0),
                    assumed_growth=0.10,  # 10% default growth
                    projected_value=drivers_data.get(name, {}).get("latest", 0) * 1.10,
                )
                for name in drivers_data.keys()
            ]

            # Create analysis object
            analysis = RevenueAnalysis(
                forecast_base=base_forecast,
                forecast_upside=base_forecast * upside_multiplier,
                forecast_downside=base_forecast * downside_multiplier,
                trend_description=response_data.get(
                    "trend_analysis",
                    "Forecast blends moving average, linear trend, seasonality, and driver adjustments for churn/CAC/headcount.",
                ),
                confidence=min(max(confidence, 0.0), 1.0),
                key_drivers=revenue_drivers,
                seasonality_factors=seasonality,
                year_over_year_growth=yoy_growth,
            )

            # Validate and return
            if self.validate_output(analysis.model_dump()):
                self._log_execution(f"Generated revenue forecast: ${base_forecast:,.0f}")
                self.end_execution()
                return analysis
            else:
                self._log_execution("Output validation failed", "error")
                self.end_execution()
                return None

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Forecast generation failed: {e}", "error")
            self.end_execution()
            return None


# Singleton instance
_revenue_agent: Optional[RevenueAgent] = None


def get_revenue_agent() -> RevenueAgent:
    """Get or create revenue agent instance"""
    global _revenue_agent
    if _revenue_agent is None:
        _revenue_agent = RevenueAgent()
    return _revenue_agent


def forecast_revenue(company: str) -> Optional[RevenueAnalysis]:
    """
    Public function to forecast revenue for a company

    Args:
        company: Portfolio company ID

    Returns:
        RevenueAnalysis object or None if failed
    """
    agent = get_revenue_agent()
    return agent.forecast_revenue(company)
