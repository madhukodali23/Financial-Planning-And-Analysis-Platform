"""
Scenario Modeling Agent

Generates sophisticated base/upside/downside scenarios with detailed
assumptions for revenue, expense, and P&L impact.

Outputs: ScenarioAnalysis with projections and assumption tracking
"""

import json
import logging
from typing import Optional, List, Dict, Any
import math
import random
from datetime import datetime

from app.agents.base_agent import FPAAgent
from app.models.schemas import ScenarioAnalysis, ScenarioProjection, ScenarioAssumption, ScenarioType
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord
from app.models.kpi_record import KPIRecord
from app.services.driver_data import get_driver_growth_rate

logger = logging.getLogger(__name__)


class ScenarioAgent(FPAAgent):
    """
    Scenario Modeling Agent for FP&A platform

    Responsibilities:
    - Generate base/upside/downside financial scenarios
    - Model assumption impacts on P&L
    - Create scenario comparisons
    - Track scenario metadata (date created, assumptions)
    - Generate scenario narratives
    """

    def __init__(self):
        super().__init__(
            agent_name="ScenarioAgent",
            agent_role="Scenario Modeler",
            description="""You are an expert FP&A scenario planning specialist. Your role is to:
1. Generate multiple financial scenarios (base, upside, downside)
2. Model assumption impacts on revenue, expense, and cash flow
3. Create scenario narratives explaining key drivers
4. Compare scenarios and identify key sensitivities
5. Assess scenario feasibility and probability
6. Generate strategic implications of each scenario

For base case: Continue current trends
For upside: Model market expansion, operational improvements (assumptions for +15-20% metrics)
For downside: Model market pressure, execution risks (assumptions for -10-15% metrics)""",
            output_model=ScenarioAnalysis,
        )

    def get_financial_data(self, company: str, months: int = 36) -> Dict[str, List[Dict[str, Any]]]:
        """Retrieve historical financial data for scenario modeling"""
        db = SessionLocal()
        try:
            metrics = ["revenue", "operating_expense", "ebitda"]
            financial_data = {}

            for metric in metrics:
                records = (
                    db.query(FinancialRecord)
                    .filter(
                        FinancialRecord.company == company,
                        FinancialRecord.metric == metric
                    )
                    .order_by(FinancialRecord.period)
                    .all()
                )

                data = [
                    {
                        "period": r.period,
                        "value": r.value,
                    }
                    for r in records[-months:]
                ]

                if data:
                    financial_data[metric] = data

            self._log_execution(f"Retrieved financial data for {len(financial_data)} metrics")
            return financial_data
        finally:
            db.close()

    def get_kpi_drivers(self, company: str) -> Dict[str, float]:
        """Extract current KPI drivers (ARR, customers, etc.)"""
        db = SessionLocal()
        try:
            kpis = (
                db.query(KPIRecord)
                .filter(KPIRecord.company == company)
                .order_by(KPIRecord.period.desc())
                .limit(20)
                .all()
            )

            drivers = {}
            for kpi in kpis:
                if kpi.kpi_name in ["arr", "customers", "cac", "churn_rate", "nrr"]:
                    drivers[kpi.kpi_name] = kpi.value

            return drivers
        finally:
            db.close()

    def calculate_scenario_metrics(
        self,
        company: str,
        base_revenue: float,
        base_expense: float,
        kpi_drivers: Dict[str, float],
        scenario_type: ScenarioType,
    ) -> Dict[str, float]:
        """
        Calculate financial metrics for a given scenario

        Args:
            base_revenue: Base revenue from last period
            base_expense: Base operating expense
            scenario_type: Type of scenario (base, upside, downside)
            multiplier: Growth multiplier for the scenario

        Returns:
            Dictionary with revenue, expense, EBITDA for forecast periods
        """
        metrics: Dict[str, Dict[str, float]] = {}

        if scenario_type == ScenarioType.BASE:
            growth_rate = 0.08  # 8% growth
            margin_improvement_pp = 0.15
        elif scenario_type == ScenarioType.UPSIDE:
            growth_rate = 0.15  # 15% growth
            margin_improvement_pp = 0.25
        else:  # DOWNSIDE
            growth_rate = -0.05  # -5% decline
            margin_improvement_pp = -0.12

        churn_rate = float(kpi_drivers.get("churn_rate", 0.0) or 0.0)
        cac = float(kpi_drivers.get("cac", 0.0) or 0.0)
        customers = float(kpi_drivers.get("customers", 0.0) or 0.0)
        headcount_growth = get_driver_growth_rate(company, "employees_total", lookback_periods=12)

        churn_drag = min(max(churn_rate - 0.03, -0.02), 0.04)
        cac_drag = min(max((cac / 15000.0) - 1.0, -0.2), 0.35) * 0.03
        scale_boost = min(max((customers / 1000.0) - 1.0, -0.25), 0.30) * 0.04
        headcount_boost = min(max(headcount_growth, -0.2), 0.2) * 0.25

        driver_adjustment = scale_boost + headcount_boost - churn_drag - cac_drag
        driver_adjustment = max(min(driver_adjustment, 0.08), -0.08)

        revenue_forecast = base_revenue
        base_expense_ratio = (base_expense / base_revenue) if base_revenue > 0 else 0.7

        rng = random.Random(f"{company}-{scenario_type.value}")

        seasonal_revenue = [0.97, 0.98, 1.02, 1.03, 1.05, 1.06, 1.08, 1.04, 1.00, 0.98, 0.96, 1.03]
        seasonal_cost = [1.01, 1.00, 0.99, 1.00, 1.02, 1.03, 1.01, 1.00, 1.00, 1.01, 1.02, 1.03]

        for month in range(1, 13):
            seasonality_multiplier = seasonal_revenue[(month - 1) % 12]
            monthly_growth = (growth_rate + (driver_adjustment * 100)) / 12 / 100
            seasonality_lift = (seasonality_multiplier - 1.0) * 0.35
            revenue_forecast = revenue_forecast * (1 + monthly_growth + seasonality_lift)

            nonlinear_noise = 0.015 * math.sin((month / 12) * math.pi * 2)
            progressive_margin_effect = (margin_improvement_pp / 100.0) * (month / 12.0)

            spike_probability = 0.18 if scenario_type == ScenarioType.DOWNSIDE else 0.12
            cost_spike = rng.uniform(0.01, 0.04) if rng.random() < spike_probability else 0.0

            expense_ratio = (
                base_expense_ratio
                + (seasonal_cost[(month - 1) % 12] - 1.0) * 0.25
                + nonlinear_noise
                - progressive_margin_effect
                + cost_spike
            )
            expense_ratio = max(0.45, min(0.92, expense_ratio))
            expense_forecast = revenue_forecast * expense_ratio

            metrics[f"month_{month}"] = {
                "revenue": revenue_forecast,
                "operating_expense": expense_forecast,
                "ebitda": revenue_forecast - expense_forecast,
            }

        return metrics

    def generate_scenarios(self, company: str) -> Optional[ScenarioAnalysis]:
        """
        Generate comprehensive scenario analysis

        Returns: ScenarioAnalysis with base/upside/downside scenarios
        """
        self.start_execution()

        try:
            # Get historical financial data
            financial_data = self.get_financial_data(company)
            if "revenue" not in financial_data:
                self._log_execution(f"No revenue data found for {company}", "warning")
                self.end_execution()
                return None

            # Get latest values
            last_revenue = financial_data["revenue"][-1]["value"]
            last_expense = financial_data["operating_expense"][-1]["value"] if "operating_expense" in financial_data else last_revenue * 0.6

            # Get KPI drivers
            kpi_drivers = self.get_kpi_drivers(company)

            # Generate base/upside/downside metrics
            base_metrics = self.calculate_scenario_metrics(company, last_revenue, last_expense, kpi_drivers, ScenarioType.BASE)
            upside_metrics = self.calculate_scenario_metrics(company, last_revenue, last_expense, kpi_drivers, ScenarioType.UPSIDE)
            downside_metrics = self.calculate_scenario_metrics(company, last_revenue, last_expense, kpi_drivers, ScenarioType.DOWNSIDE)

            # Build prompt for LLM to generate narrative and detailed assumptions
            data_summary = f"""
            Latest Financial Data:
            - Revenue: ${last_revenue:,.0f}
            - Operating Expense: ${last_expense:,.0f}
            - EBITDA: ${last_revenue - last_expense:,.0f}

            Current KPI Drivers:
            {json.dumps(kpi_drivers, indent=2)}

            Base Case Forecast (12 months):
            - Month 1-3 Avg Revenue: ${sum(base_metrics[f"month_{i}"]["revenue"] for i in range(1, 4)) / 3:,.0f}
            - Month 10-12 Avg Revenue: ${sum(base_metrics[f"month_{i}"]["revenue"] for i in range(10, 13)) / 3:,.0f}

            Upside Case Forecast (12 months):
            - Month 1-3 Avg Revenue: ${sum(upside_metrics[f"month_{i}"]["revenue"] for i in range(1, 4)) / 3:,.0f}
            - Month 10-12 Avg Revenue: ${sum(upside_metrics[f"month_{i}"]["revenue"] for i in range(10, 13)) / 3:,.0f}

            Downside Case Forecast (12 months):
            - Month 1-3 Avg Revenue: ${sum(downside_metrics[f"month_{i}"]["revenue"] for i in range(1, 4)) / 3:,.0f}
            - Month 10-12 Avg Revenue: ${sum(downside_metrics[f"month_{i}"]["revenue"] for i in range(10, 13)) / 3:,.0f}

            Generate detailed scenario assumptions and narratives."""

            # Get LLM analysis
            try:
                llm_response = self.run_synchronous(
                f"""Analyze the scenario data and provide detailed assumptions for each case:

{data_summary}

For each scenario (base, upside, downside), specify:
1. Revenue growth assumptions (rate and drivers)
2. Expense management approach (fixed vs variable)
3. Operating margin impact
4. Key business drivers and their changes
5. Probability of occurrence (0-100%)
6. Key risks or opportunities

Format as JSON:
{{
    "base_assumptions": "...",
    "base_probability": 0,
    "upside_assumptions": "...",
    "upside_probability": 0,
    "upside_drivers": ["..."],
    "downside_assumptions": "...",
    "downside_probability": 0,
    "downside_risks": ["..."],
    "scenario_narrative": "..."
}}"""
                )
            except Exception as llm_error:
                self._log_execution(f"LLM unavailable; generating scenario set from statistical model: {llm_error}", "warning")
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

            def _to_probability(value: Any, default: float) -> float:
                try:
                    parsed = float(value)
                except (TypeError, ValueError):
                    parsed = default
                if parsed > 1.0:
                    parsed = parsed / 100.0
                return min(max(parsed, 0.0), 1.0)

            def _build_projection(
                scenario_type: ScenarioType,
                metrics: Dict[str, Dict[str, float]],
                growth_assumption: float,
                probability: float,
                key_drivers: List[str],
            ) -> ScenarioProjection:
                revenue_projection = float(sum(month["revenue"] for month in metrics.values()))
                expense_projection = float(sum(month["operating_expense"] for month in metrics.values()))
                ebitda_projection = float(sum(month["ebitda"] for month in metrics.values()))

                assumptions = [
                    ScenarioAssumption(
                        category="revenue_growth",
                        base_case=0.08,
                        assumption_value=growth_assumption,
                        impact="Revenue growth interacts with seasonality, churn/CAC pressure, and cost spikes",
                    )
                ]

                return ScenarioProjection(
                    scenario_type=scenario_type,
                    revenue_projection=revenue_projection,
                    expense_projection=expense_projection,
                    ebitda_projection=ebitda_projection,
                    probability_weight=probability,
                    assumptions=assumptions,
                    key_drivers=key_drivers,
                )

            base_projection = _build_projection(
                ScenarioType.BASE,
                base_metrics,
                0.08,
                _to_probability(response_data.get("base_probability"), 0.5),
                ["trend_continuity", "stable_execution"],
            )
            upside_projection = _build_projection(
                ScenarioType.UPSIDE,
                upside_metrics,
                0.15,
                _to_probability(response_data.get("upside_probability"), 0.25),
                response_data.get("upside_drivers", []) if isinstance(response_data.get("upside_drivers", []), list) else ["market_expansion"],
            )
            downside_projection = _build_projection(
                ScenarioType.DOWNSIDE,
                downside_metrics,
                -0.05,
                _to_probability(response_data.get("downside_probability"), 0.25),
                response_data.get("downside_risks", []) if isinstance(response_data.get("downside_risks", []), list) else ["market_headwinds"],
            )

            analysis = ScenarioAnalysis(
                company=company,
                scenarios=[base_projection, upside_projection, downside_projection],
                sensitivity_analysis={
                    "arr": float(kpi_drivers.get("arr", 0.0)),
                    "customers": float(kpi_drivers.get("customers", 0.0)),
                    "churn_rate": float(kpi_drivers.get("churn_rate", 0.0)),
                },
                recommendation=response_data.get("scenario_narrative", "Base case remains most probable; monitor churn and customer growth sensitivity."),
            )

            # Validate and return
            if self.validate_output(analysis.model_dump()):
                self._log_execution("Generated scenario analysis successfully")
                self.end_execution()
                return analysis
            else:
                self._log_execution("Output validation failed", "error")
                self.end_execution()
                return None

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Scenario generation failed: {e}", "error")
            self.end_execution()
            return None


# Singleton instance
_scenario_agent: Optional[ScenarioAgent] = None


def get_scenario_agent() -> ScenarioAgent:
    """Get or create scenario agent instance"""
    global _scenario_agent
    if _scenario_agent is None:
        _scenario_agent = ScenarioAgent()
    return _scenario_agent


def generate_scenarios(company: str) -> Optional[ScenarioAnalysis]:
    """
    Public function to generate scenarios for a company

    Args:
        company: Portfolio company ID

    Returns:
        ScenarioAnalysis object with base/upside/downside scenarios
    """
    agent = get_scenario_agent()
    return agent.generate_scenarios(company)