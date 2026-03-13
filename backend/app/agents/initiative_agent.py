"""
Strategic Initiative Tracker Agent

Analyzes strategic initiatives, calculates ROI metrics (IRR, NPV, payback),
and tracks progress against business case.

Outputs: InitiativeAnalysis with ROI calculations and status tracking
"""

import json
import logging
from typing import Optional, List, Dict, Any
import numpy as np
from datetime import datetime

from app.agents.base_agent import FPAAgent
from app.models.schemas import InitiativeAnalysis, InitiativeROI, InitiativeStatus
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord

logger = logging.getLogger(__name__)


class InitiativeAgent(FPAAgent):
    """
    Strategic Initiative Tracker Agent for FP&A platform

    Responsibilities:
    - Track strategic initiative progress
    - Calculate initiative ROI metrics (IRR, NPV, payback)
    - Compare actual vs business case
    - Generate initiative status updates
    - Recommend go/no-go decisions
    """

    def __init__(self):
        super().__init__(
            agent_name="InitiativeAgent",
            agent_role="Initiative Analyst",
            description="""You are an expert strategic initiative analyst. Your role is to:
1. Track progress of strategic initiatives against business cases
2. Calculate key ROI metrics: IRR, NPV, payback period
3. Identify risks to initiative success
4. Recommend course corrections
5. Generate executive updates on initiative value creation
6. Compare actual benefits vs forecasted benefits

Use rigorous financial analysis. Flag initiatives at risk of not meeting targets.""",
            output_model=InitiativeAnalysis,
        )

    def calculate_npv(
        self,
        investment: float,
        cash_flows: List[float],
        discount_rate: float = 0.10
    ) -> float:
        """
        Calculate Net Present Value

        Args:
            investment: Initial investment (negative)
            cash_flows: List of annual cash flows
            discount_rate: Discount rate (default 10%)

        Returns:
            NPV value
        """
        npv = -investment  # Initial investment
        for year, cf in enumerate(cash_flows, 1):
            npv += cf / ((1 + discount_rate) ** year)
        return npv

    def calculate_irr(
        self,
        investment: float,
        cash_flows: List[float],
        initial_guess: float = 0.1
    ) -> Optional[float]:
        """
        Calculate Internal Rate of Return using Newton-Raphson method

        Args:
            investment: Initial investment (negative)
            cash_flows: List of annual cash flows
            initial_guess: Initial guess for IRR

        Returns:
            IRR value or None if not found
        """
        try:
            # Create cash flow array with initial investment
            cf_array = np.array([-investment] + cash_flows)

            # Use numpy's IRR calculation (via polyfit approach)
            # Simplified: use numerical approximation
            def npv_func(rate):
                return sum(cf / ((1 + rate) ** i) for i, cf in enumerate(cf_array))

            # Binary search for IRR
            low, high = -0.99, 10.0
            for _ in range(100):  # 100 iterations for convergence
                mid = (low + high) / 2
                if npv_func(mid) > 0:
                    high = mid
                else:
                    low = mid

            irr = (low + high) / 2
            if abs(npv_func(irr)) < 0.01:  # Within tolerance
                return irr
            return None
        except Exception as e:
            logger.warning(f"IRR calculation failed: {e}")
            return None

    def calculate_payback_period(
        self,
        investment: float,
        annual_cash_flow: float
    ) -> float:
        """
        Calculate payback period in years

        Args:
            investment: Initial investment
            annual_cash_flow: Average annual cash flow

        Returns:
            Years to payback
        """
        if annual_cash_flow <= 0:
            return float('inf')
        return investment / annual_cash_flow

    def get_initiative_data(self, company: str) -> List[Dict[str, Any]]:
        """Get strategic initiative data from database"""
        db = SessionLocal()
        try:
            # For now, return structured data based on financial records
            # In real implementation, would query initiative_tracking table
            return [
                {
                    "initiative_id": "INIT001",
                    "name": "Cloud Migration",
                    "investment": 500000,
                    "start_date": "2024-01-01",
                    "year_1_benefits": 200000,
                    "year_2_benefits": 300000,
                    "year_3_benefits": 350000,
                    "status": "in_progress",
                    "completion_pct": 45,
                }
            ]
        finally:
            db.close()

    def analyze_initiatives(self, company: str) -> Optional[InitiativeAnalysis]:
        """
        Analyze strategic initiatives and calculate ROI

        Returns: InitiativeAnalysis with ROI calculations
        """
        self.start_execution()

        try:
            # Get initiative data
            initiatives = self.get_initiative_data(company)
            if not initiatives:
                self._log_execution(f"No initiatives found for {company}", "warning")
                self.end_execution()
                return None

            # Calculate ROI for each initiative and map to schema-compliant analyses
            initiative_analyses: List[InitiativeAnalysis] = []

            for init in initiatives:
                try:
                    investment = init.get("investment", 0)
                    cash_flows = [
                        init.get("year_1_benefits", 0),
                        init.get("year_2_benefits", 0),
                        init.get("year_3_benefits", 0),
                    ]

                    # Calculate metrics
                    npv = self.calculate_npv(investment, cash_flows)
                    irr = self.calculate_irr(investment, cash_flows)
                    payback = self.calculate_payback_period(
                        investment,
                        sum(cash_flows) / len(cash_flows)
                    )

                    if investment <= 0:
                        continue

                    total_benefit = float(sum(cash_flows))
                    completion_pct = float(init.get("completion_pct", 0) or 0)
                    completion_factor = min(max(completion_pct / 100.0, 0.0), 1.0)

                    business_roi_pct = ((total_benefit - investment) / investment) * 100
                    current_benefit = total_benefit * completion_factor
                    current_roi_pct = ((current_benefit - investment) / investment) * 100

                    payback_months = payback * 12 if payback != float('inf') else None
                    current_payback_months = (payback_months / completion_factor) if (payback_months and completion_factor > 0) else None

                    business_case_return = InitiativeROI(
                        investment_required=investment,
                        annual_revenue_impact=total_benefit / 3,
                        annual_cost_savings=0.0,
                        npv=npv,
                        irr=irr if irr is not None else 0.0,
                        payback_months=payback_months,
                        roi_percentage=business_roi_pct,
                    )

                    current_return = InitiativeROI(
                        investment_required=investment,
                        annual_revenue_impact=current_benefit / 3,
                        annual_cost_savings=0.0,
                        npv=npv * completion_factor,
                        irr=(irr * completion_factor) if irr is not None else 0.0,
                        payback_months=current_payback_months,
                        roi_percentage=current_roi_pct,
                    )

                    status_raw = str(init.get("status", "in_progress"))
                    try:
                        status = InitiativeStatus(status_raw)
                    except ValueError:
                        status = InitiativeStatus.IN_PROGRESS

                    initiative_analyses.append(
                        InitiativeAnalysis(
                            initiative_id=str(init.get("initiative_id", "unknown")),
                            name=str(init.get("name", "Unknown Initiative")),
                            category=str(init.get("category", "transformation")),
                            status=status,
                            business_case_return=business_case_return,
                            current_return=current_return,
                            variance_to_plan=current_roi_pct - business_roi_pct,
                            risk_factors=[],
                            recommendation=None,
                        )
                    )

                except Exception as e:
                    self._log_execution(f"Error analyzing initiative {init.get('name')}: {e}", "warning")
                    continue

            # Build prompt for LLM to generate narrative
            data_summary = f"""
            Strategic Initiatives Summary:
            {json.dumps([{
                "name": analysis.name,
                "npv": analysis.current_return.npv,
                "irr": analysis.current_return.irr,
                "roi_pct": analysis.current_return.roi_percentage,
                "variance_to_plan": analysis.variance_to_plan
            } for analysis in initiative_analyses], indent=2)}

            Generate executive summary of initiative portfolio value creation."""

            # Get LLM summary
            try:
                llm_response = self.run_synchronous(
                f"""Provide a strategic assessment of these initiatives:

{data_summary}

Assess:
1. Overall portfolio health (% expected to meet targets)
2. Top 2 initiatives driving value
3. Any at-risk initiatives
4. Key success factors
5. Recommended next steps

Format as JSON:
{{
    "portfolio_health_score": 0,
    "top_initiatives": ["..."],
    "at_risk_initiatives": ["..."],
    "key_success_factors": ["..."],
    "recommendations": ["..."]
}}"""
                )
            except Exception as llm_error:
                self._log_execution(f"LLM unavailable; proceeding with ROI-derived initiative insights: {llm_error}", "warning")
                llm_response = "{}"

            # Parse response (simplified)
            try:
                response_data = json.loads(llm_response)
            except json.JSONDecodeError:
                response_data = {}

            if not initiative_analyses:
                self._log_execution("No valid initiatives after ROI processing", "warning")
                self.end_execution()
                return None

            at_risk = response_data.get("at_risk_initiatives", [])
            if not isinstance(at_risk, list):
                at_risk = []

            recommendations = response_data.get("recommendations", [])
            if not isinstance(recommendations, list):
                recommendations = []

            primary_analysis = max(
                initiative_analyses,
                key=lambda item: abs(item.current_return.roi_percentage),
            )

            analysis = primary_analysis.model_copy(
                update={
                    "risk_factors": [str(item) for item in at_risk if str(item).strip()],
                    "recommendation": str(recommendations[0]) if recommendations else None,
                }
            )

            # Validate and return
            if self.validate_output(analysis.model_dump()):
                self._log_execution(f"Analyzed {len(initiative_analyses)} initiatives")
                self.end_execution()
                return analysis
            else:
                self._log_execution("Output validation failed", "error")
                self.end_execution()
                return None

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Initiative analysis failed: {e}", "error")
            self.end_execution()
            return None

# Singleton instance
_initiative_agent: Optional[InitiativeAgent] = None


def get_initiative_agent() -> InitiativeAgent:
    """Get or create initiative agent instance"""
    global _initiative_agent
    if _initiative_agent is None:
        _initiative_agent = InitiativeAgent()
    return _initiative_agent


def analyze_initiatives(company: str = None) -> Optional[InitiativeAnalysis]:
    """
    Public function to analyze strategic initiatives

    Args:
        company: Portfolio company ID

    Returns:
        InitiativeAnalysis with ROI calculations
    """
    agent = get_initiative_agent()
    if company:
        return agent.analyze_initiatives(company)
    return None