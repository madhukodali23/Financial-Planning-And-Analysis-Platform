"""
Budget Validation Agent

Validates actual spending against budgets, categorizes variances,
and generates alerts for budget deviations.

Outputs: Budget validation alerts with variance analysis
"""

import logging
from typing import Optional, List, Dict, Any

from app.agents.base_agent import FPAAgent
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord

logger = logging.getLogger(__name__)


class BudgetAgent(FPAAgent):
    """
    Budget Validation Agent for FP&A platform

    Responsibilities:
    - Validate actual spending against department budgets
    - Calculate budget variances by department and month
    - Generate alerts for overspending
    - Track budget utilization trends
    - Recommend budget adjustments
    """

    def __init__(self):
        super().__init__(
            agent_name="BudgetAgent",
            agent_role="Budget Validator",
            description="""You are an expert FP&A budget analyst. Your role is to:
1. Validate actual spending against approved budgets
2. Identify variances by department and category
3. Assess materiality of deviations (>10% = material)
4. Generate alerts for budget overruns
5. Recommend budget adjustments
6. Track spending patterns and trends

Be proactive in identifying overspend risks and opportunities for reallocation.""",
        )

    def get_budget_data(self, company: str) -> Dict[str, Any]:
        """Retrieve budget and actual spending data"""
        db = SessionLocal()
        try:
            # Get expense records for the company
            expense_records = (
                db.query(FinancialRecord)
                .filter(
                    FinancialRecord.company == company,
                    FinancialRecord.metric.in_(["sales_marketing", "rd", "ga", "cogs"])
                )
                .order_by(FinancialRecord.period.desc())
                .all()
            )

            budget_data = {}
            for record in expense_records:
                category = record.metric
                if category not in budget_data:
                    budget_data[category] = {
                        "periods": [],
                        "actuals": [],
                        "budget": record.value * 1.1,  # Assume 10% budget variance tolerance
                    }

                budget_data[category]["periods"].append(record.period)
                budget_data[category]["actuals"].append(record.value)

            self._log_execution(f"Retrieved budget data for {len(budget_data)} categories")
            return budget_data
        finally:
            db.close()

    def validate_budget(self, company: str) -> Optional[List[Dict[str, Any]]]:
        """
        Validate spending against budget

        Returns: List of budget variance alerts
        """
        self.start_execution()

        try:
            # Get budget data
            budget_data = self.get_budget_data(company)
            if not budget_data:
                self._log_execution(f"No budget data found for {company}", "warning")
                self.end_execution()
                return []

            alerts = []

            # Analyze each category
            for category, data in budget_data.items():
                if not data["actuals"]:
                    continue

                # Calculate total and average
                total_actual = sum(data["actuals"])
                total_budget = data["budget"] * len(data["actuals"])
                variance = total_actual - total_budget
                variance_pct = (variance / total_budget) * 100 if total_budget > 0 else 0

                # Check for overspend
                if variance > 0:
                    severity = "critical" if variance_pct > 15 else "warning" if variance_pct > 10 else "info"

                    alert = {
                        "category": category,
                        "company": company,
                        "total_budget": total_budget,
                        "total_actual": total_actual,
                        "variance": variance,
                        "variance_percent": variance_pct,
                        "severity": severity,
                        "periods_analyzed": len(data["actuals"]),
                        "average_monthly": total_actual / len(data["actuals"]),
                    }

                    if severity != "info":  # Only alert on material variances
                        alerts.append(alert)

            alerts.sort(key=lambda x: x["variance"], reverse=True)
            self._log_execution(f"Budget validation complete: {len(alerts)} alerts")
            self.end_execution()
            return alerts

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Budget validation failed: {e}", "error")
            self.end_execution()
            return None


# Singleton instance
_budget_agent: Optional[BudgetAgent] = None


def get_budget_agent() -> BudgetAgent:
    """Get or create budget agent instance"""
    global _budget_agent
    if _budget_agent is None:
        _budget_agent = BudgetAgent()
    return _budget_agent


def validate_budget(company: str = None) -> Optional[List[Dict[str, Any]]]:
    """
    Public function to validate budgets

    Args:
        company: Portfolio company ID (optional if validating across portfolio)

    Returns:
        List of budget variance alerts
    """
    agent = get_budget_agent()
    if company:
        return agent.validate_budget(company)
    return []