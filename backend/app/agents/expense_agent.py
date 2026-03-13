"""
Expense Forecasting Agent

Analyzes operating expenses, categorizes as fixed vs variable, and generates
forward-looking expense forecasts with headcount impact analysis.

Outputs: Expense base/upside/downside scenarios with component breakdowns
"""

import json
import logging
from typing import Optional, List, Dict, Any
import numpy as np
from datetime import datetime

from app.agents.base_agent import FPAAgent
from app.models.schemas import ExpenseAnalysis, ExpenseComponent
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord

logger = logging.getLogger(__name__)


class ExpenseAgent(FPAAgent):
    """
    Expense Forecasting Agent for FP&A platform

    Responsibilities:
    - Analyze historical operating expense trends (36 months)
    - Categorize expenses (sales/marketing, R&D, G&A, COGS)
    - Identify fixed vs variable cost structures
    - Model headcount impact on expenses
    - Generate statistical expense forecasts
    - Create base/upside/downside scenarios
    """

    def __init__(self):
        super().__init__(
            agent_name="ExpenseAgent",
            agent_role="Expense Forecaster",
            description="""You are an expert FP&A expense forecasting specialist. Your role is to:
1. Analyze historical expense patterns and trends by category
2. Identify cost structure (fixed vs variable components)
3. Model headcount impact on operating expenses
4. Generate data-driven expense forecasts
5. Create base, upside, and downside scenarios
6. Assess headcount and compensation drivers

Always base your forecasts on historical data and clearly state your assumptions.
Consider both cost growth drivers (headcount, inflation) and efficiency opportunities.""",
            output_model=ExpenseAnalysis,
        )

    def get_historical_expenses(self, company: str, months: int = 36) -> Dict[str, List[Dict[str, Any]]]:
        """Retrieve historical expense data by category from database"""
        db = SessionLocal()
        try:
            expense_categories = ["sales_marketing", "rd", "ga", "cogs"]
            expenses_by_category = {}

            for category in expense_categories:
                records = (
                    db.query(FinancialRecord)
                    .filter(
                        FinancialRecord.company == company,
                        FinancialRecord.metric == category
                    )
                    .order_by(FinancialRecord.period)
                    .all()
                )

                historical_data = [
                    {
                        "period": r.period,
                        "amount": r.value,
                    }
                    for r in records[-months:]
                ]

                if historical_data:
                    expenses_by_category[category] = historical_data

            self._log_execution(f"Retrieved expense history for {len(expenses_by_category)} categories")
            return expenses_by_category
        finally:
            db.close()

    def categorize_expenses(self, expenses_by_category: Dict[str, List[Dict[str, Any]]]) -> Dict[str, float]:
        """Calculate total expense by category"""
        category_totals = {}
        for category, records in expenses_by_category.items():
            if records:
                total = sum(r["amount"] for r in records)
                category_totals[category] = total
        return category_totals

    def calculate_trend(self, expense_data: List[float]) -> tuple[float, float]:
        """
        Calculate expense trend using linear regression

        Returns: (slope, r_squared) for trend strength assessment
        """
        if len(expense_data) < 3:
            return 0.0, 0.0

        x = np.arange(len(expense_data))
        y = np.array(expense_data)

        coeffs = np.polyfit(x, y, 1)
        slope = coeffs[0]

        # Calculate R-squared
        y_pred = np.polyval(coeffs, x)
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        return slope, r_squared

    def estimate_fixed_vs_variable(self, company: str, category: str, recent_12m: List[float]) -> Dict[str, float]:
        """
        Estimate fixed vs variable component of expenses

        Fixed expenses: consistent regardless of revenue (e.g., base R&D headcount)
        Variable expenses: scale with revenue (e.g., sales commissions, COGS)
        """
        if len(recent_12m) < 3:
            return {"fixed": sum(recent_12m) * 0.6, "variable": sum(recent_12m) * 0.4}

        min_expense = min(recent_12m)
        avg_expense = np.mean(recent_12m)

        # Estimate fixed component as minimum observed level + buffer
        # Variable as remainder
        estimated_fixed = min_expense * 1.1
        estimated_variable = avg_expense - estimated_fixed

        if estimated_variable < 0:
            estimated_variable = avg_expense * 0.3
            estimated_fixed = avg_expense * 0.7

        return {
            "fixed": estimated_fixed,
            "variable": estimated_variable,
        }

    def forecast_expenses(self, company: str) -> Optional[ExpenseAnalysis]:
        """
        Generate comprehensive expense forecast

        Returns: ExpenseAnalysis with base/upside/downside scenarios
        """
        self.start_execution()

        try:
            # Get historical data by category
            expenses_by_category = self.get_historical_expenses(company, months=36)
            if not expenses_by_category:
                self._log_execution(f"No expense history found for {company}", "warning")
                self.end_execution()
                return None

            # Get recent 12 months for trend calculation
            total_expenses_12m = []
            category_totals = {}

            for category, records in expenses_by_category.items():
                amounts = [r["amount"] for r in records[-12:]]
                if amounts:
                    category_totals[category] = sum(amounts) / len(amounts)
                    if not total_expenses_12m:
                        total_expenses_12m = amounts
                    else:
                        total_expenses_12m = [t + a for t, a in zip(total_expenses_12m, amounts)]

            if not total_expenses_12m:
                self._log_execution("Insufficient expense data for forecast", "warning")
                self.end_execution()
                return None

            # Calculate statistical metrics
            slope, r_squared = self.calculate_trend(total_expenses_12m)
            last_expense = total_expenses_12m[-1]
            monthly_growth = slope / last_expense if last_expense > 0 else 0

            # Estimate fixed vs variable
            fixed_variable = {}
            for category, records in expenses_by_category.items():
                recent_12m = [r["amount"] for r in records[-12:]]
                if recent_12m:
                    fixed_variable[category] = self.estimate_fixed_vs_variable(company, category, recent_12m)

            # Build prompt with data for LLM analysis
            data_summary = f"""
            Historical Operating Expenses (Last 12 months): {[round(v, 0) for v in total_expenses_12m]}

            Expense Trend:
            - Monthly Trend Slope: {slope:,.0f}
            - Trend Strength (R²): {r_squared:.2f}
            - Monthly Growth Rate: {monthly_growth*100:.1f}%

            Expense Breakdown by Category:
            {json.dumps(category_totals, indent=2)}

            Fixed vs Variable Estimate:
            {json.dumps({k: {"fixed": v["fixed"], "variable": v["variable"]} for k, v in fixed_variable.items()}, indent=2)}

            Based on this data, provide your expense forecast assessment.
            Consider:
            1. Fixed cost commitment levels
            2. Variable cost scaling with revenue
            3. Headcount growth/optimization drivers
            4. Inflation and wage pressure
            5. Operational efficiency opportunities
            """

            # Get LLM analysis
            try:
                llm_response = self.run_synchronous(
                f"""Analyze this expense data and provide:
1. Base case operating expense forecast for next 12 months
2. Key expense drivers and their impact
3. Upside scenario (what would cause 10% outperformance/savings)
4. Downside scenario (what would cause 10% underperformance/inflation)
5. Headcount impact assessment
6. Forecast confidence (0-100%)
7. Key cost optimization opportunities

{data_summary}

Format your response as JSON with these exact fields:
{{
    "base_forecast_monthly": 0,
    "trend_analysis": "...",
    "confidence": 0.0,
    "key_drivers": ["..."],
    "headcount_impact": 0,
    "upside_assumptions": "...",
    "downside_assumptions": "...",
    "cost_optimization_opportunities": ["..."]
}}"""
                )
            except Exception as llm_error:
                self._log_execution(f"LLM unavailable; continuing with deterministic expense model: {llm_error}", "warning")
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

            # Build structured output aligned to current schema
            base_forecast = float(response_data.get("base_forecast_monthly", last_expense * 1.03) or (last_expense * 1.03))
            headcount_impact = float(response_data.get("headcount_impact", 0.0) or 0.0)

            fixed_expenses = sum(fv["fixed"] for fv in fixed_variable.values())
            variable_expenses = sum(fv["variable"] for fv in fixed_variable.values())
            average_expense_last_12m = float(sum(total_expenses_12m) / len(total_expenses_12m))

            components: List[ExpenseComponent] = []
            for category, avg_amount in category_totals.items():
                fv = fixed_variable.get(category, {"fixed": avg_amount * 0.7, "variable": avg_amount * 0.3})
                total_component = fv["fixed"] + fv["variable"]
                fixed_ratio = (fv["fixed"] / total_component) if total_component > 0 else 0.5

                components.append(
                    ExpenseComponent(
                        category=category,
                        amount=float(avg_amount),
                        is_fixed=fixed_ratio >= 0.5,
                        growth_rate=float(monthly_growth),
                    )
                )

            analysis = ExpenseAnalysis(
                total_operating_expense=max(base_forecast, 0.0) * 12,
                average_expense_last_12m=max(average_expense_last_12m, 0.0),
                forecast_next_month=max(base_forecast, 0.0),
                components=components,
                fixed_expenses=max(float(fixed_expenses), 0.0),
                variable_expenses=max(float(variable_expenses), 0.0),
                headcount_impact=headcount_impact,
            )

            # Validate and return
            if self.validate_output(analysis.model_dump()):
                self._log_execution(f"Generated expense forecast: ${base_forecast:,.0f}")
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
_expense_agent: Optional[ExpenseAgent] = None


def get_expense_agent() -> ExpenseAgent:
    """Get or create expense agent instance"""
    global _expense_agent
    if _expense_agent is None:
        _expense_agent = ExpenseAgent()
    return _expense_agent


def forecast_expenses(company: str) -> Optional[ExpenseAnalysis]:
    """
    Public function to forecast expenses for a company

    Args:
        company: Portfolio company ID

    Returns:
        ExpenseAnalysis object or None if failed
    """
    agent = get_expense_agent()
    return agent.forecast_expenses(company)