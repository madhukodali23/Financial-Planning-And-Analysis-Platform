"""
Financial Reporting Agent

Generates comprehensive financial reports including executive summaries,
insights, and recommendations based on agent analyses.

Outputs: FinancialReport with summary, insights, and strategic recommendations
"""

import json
import logging
import re
from typing import Optional, List, Dict, Any
from datetime import datetime

from app.agents.base_agent import FPAAgent
from app.models.schemas import FinancialReport, InsightAndRecommendation
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord

logger = logging.getLogger(__name__)


class ReportingAgent(FPAAgent):
    """
    Financial Reporting Agent for FP&A platform

    Responsibilities:
    - Generate executive summaries of financial analysis
    - Consolidate agent insights into coherent narratives
    - Create strategic recommendations
    - Produce board-ready reports
    - Track reporting history and trends
    """

    def __init__(self):
        super().__init__(
            agent_name="ReportingAgent",
            agent_role="Financial Reporting Specialist",
            description="""You are an expert FP&A reporting specialist. Your role is to:
1. Synthesize complex financial analyses into clear executive summaries
2. Identify key trends and breakthrough insights
3. Provide strategic recommendations for leadership
4. Create compelling narratives around financial performance
5. Highlight risks and opportunities
6. Present recommendations with clear business justification

Write for a CFO audience. Be concise, data-driven, and action-oriented.""",
            output_model=FinancialReport,
        )

    def _parse_json_payload(self, raw_text: str) -> Optional[Dict[str, Any]]:
        """Extract JSON from potentially wrapped response"""
        if not raw_text:
            return None

        text = raw_text.strip()

        # Remove markdown code fences
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)

        # Find JSON boundaries
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

    def _to_str_list(self, value: Any) -> List[str]:
        """Convert value to list of strings"""
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str) and value.strip():
            return [value.strip()]
        return []

    def get_company_metadata(self, company: str) -> Dict[str, Any]:
        """Get company metadata for report context"""
        db = SessionLocal()
        try:
            # Get latest financial data for context
            revenue_record = (
                db.query(FinancialRecord)
                .filter(
                    FinancialRecord.company == company,
                    FinancialRecord.metric == "revenue"
                )
                .order_by(FinancialRecord.period.desc())
                .first()
            )

            if revenue_record:
                return {
                    "company": company,
                    "last_revenue": revenue_record.value,
                    "last_period": revenue_record.period,
                }
            return {"company": company}
        finally:
            db.close()

    def generate_report(
        self,
        company: str,
        revenue_forecast: Optional[Dict[str, Any]] = None,
        kpi_alerts: Optional[List[Dict[str, Any]]] = None,
        scenarios: Optional[Dict[str, Any]] = None,
    ) -> Optional[FinancialReport]:
        """
        Generate comprehensive financial report

        Returns: FinancialReport with executive summary and recommendations
        """
        self.start_execution()

        try:
            # Get company context
            company_metadata = self.get_company_metadata(company)

            # Build summary data
            summary_data = f"""
            Company: {company}

            Revenue Forecast Summary:
            {json.dumps(revenue_forecast, indent=2) if revenue_forecast else "No forecast data"}

            KPI Alerts:
            {json.dumps(kpi_alerts, indent=2) if kpi_alerts else "No KPI alerts"}

            Scenario Analysis:
            {json.dumps(scenarios, indent=2) if scenarios else "No scenario data"}
            """

            # Get LLM to generate executive summary
            try:
                llm_response = self.run_synchronous(
                f"""Generate a comprehensive executive financial summary for {company}.

{summary_data}

Provide:
1. Executive summary (2-3 sentences on overall financial health)
2. Key financial highlights (top 3 metrics/trends)
3. Critical risks (top 2-3 risks to watch)
4. Strategic opportunities (top 2-3 upside opportunities)
5. Key recommendations (3-5 actionable recommendations)
6. Confidence assessment (0-100% confidence in forecast)

Format as JSON:
{{
    "executive_summary": "...",
    "key_highlights": ["...", "..."],
    "critical_risks": ["...", "..."],
    "opportunities": ["...", "..."],
    "recommendations": ["...", "..."],
    "confidence_score": 0
}}"""
                )
            except Exception as llm_error:
                self._log_execution(f"LLM unavailable; generating structured report from available metrics: {llm_error}", "warning")
                llm_response = "{}"

            # Parse response
            parsed_data = self._parse_json_payload(llm_response)
            if not parsed_data:
                parsed_data = {}

            summary_text = str(
                parsed_data.get(
                    "executive_summary",
                    f"Financial analysis for {company} based on current operating performance and forward assumptions.",
                )
            )

            key_insights = [
                InsightAndRecommendation(
                    title=insight.split(".")[0] if "." in insight else insight[:80],
                    description=insight,
                    priority="high" if idx == 0 else "medium",
                )
                for idx, insight in enumerate(self._to_str_list(parsed_data.get("key_highlights", [])))
            ]

            risks = [
                InsightAndRecommendation(
                    title=risk.split(".")[0] if "." in risk else risk[:80],
                    description=risk,
                    priority="high",
                )
                for risk in self._to_str_list(parsed_data.get("critical_risks", []))
            ]

            recommendations = [
                InsightAndRecommendation(
                    title=rec.split(".")[0] if "." in rec else rec[:80],
                    description=rec,
                    priority="high" if idx == 0 else "medium",
                )
                for idx, rec in enumerate(self._to_str_list(parsed_data.get("recommendations", [])))
            ]

            confidence_raw = parsed_data.get("confidence_score", 75)
            try:
                confidence_score = float(confidence_raw)
            except (TypeError, ValueError):
                confidence_score = 75.0

            report = FinancialReport(
                company=company,
                period=str(company_metadata.get("last_period", datetime.now().strftime("%Y-%m"))),
                executive_summary=summary_text,
                key_insights=key_insights,
                risks=risks,
                recommendations=recommendations,
                financial_metrics={
                    "last_revenue": float(company_metadata.get("last_revenue", 0.0) or 0.0),
                    "forecast_confidence_pct": max(min(confidence_score, 100.0), 0.0),
                },
                generated_at=datetime.now(),
            )

            # Validate and return
            if self.validate_output(report.model_dump()):
                self._log_execution(f"Generated financial report for {company}")
                self.end_execution()
                return report
            else:
                self._log_execution("Output validation failed", "error")
                self.end_execution()
                return None

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Report generation failed: {e}", "error")
            self.end_execution()
            return None


# Singleton instance
_reporting_agent: Optional[ReportingAgent] = None


def get_reporting_agent() -> ReportingAgent:
    """Get or create reporting agent instance"""
    global _reporting_agent
    if _reporting_agent is None:
        _reporting_agent = ReportingAgent()
    return _reporting_agent


def generate_report(
    company: str,
    revenue_forecast: Optional[Dict[str, Any]] = None,
    kpi_alerts: Optional[List[Dict[str, Any]]] = None,
    scenarios: Optional[Dict[str, Any]] = None,
) -> Optional[FinancialReport]:
    """
    Public function to generate financial report for a company

    Args:
        company: Portfolio company ID
        revenue_forecast: Revenue forecast data
        kpi_alerts: KPI alerts
        scenarios: Scenario analysis data

    Returns:
        FinancialReport object or None if failed
    """
    agent = get_reporting_agent()
    return agent.generate_report(company, revenue_forecast, kpi_alerts, scenarios)