"""
KPI Tracking & Alert Agent

Monitors key performance indicators against targets, categorizes by severity,
tracks trends, and generates alert recommendations.

Outputs: KPI analysis with severity levels, trends, and peer comparisons
"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum

from app.agents.base_agent import FPAAgent
from app.models.schemas import KPIAlert, SeverityLevel, TrendDirection
from app.database.db import SessionLocal
from app.models.kpi_record import KPIRecord

logger = logging.getLogger(__name__)


class KPIAgent(FPAAgent):
    """
    KPI Tracking & Alert Agent for FP&A platform

    Responsibilities:
    - Monitor KPIs against targets
    - Categorize severity (critical, warning, watch, on-track)
    - Determine trend direction (improving, stable, deteriorating)
    - Generate alert recommendations
    - Compare to peer benchmarks
    """

    def __init__(self):
        super().__init__(
            agent_name="KPIAgent",
            agent_role="KPI Analyst",
            description="""You are an expert FP&A KPI analyst. Your role is to:
1. Monitor key performance indicators against targets
2. Assess variance severity and materiality
3. Identify trend direction (improving vs deteriorating)
4. Compare performance to peers and industry benchmarks
5. Generate actionable alert recommendations
6. Surface early warning signals

Categorize severity as: On-Track (<3% variance), Watch (3-7%), Warning (>7%)
Assess trends by comparing current vs previous period.""",
            output_model=KPIAlert,
        )

    def get_kpi_data(self, company: str) -> List[Dict[str, Any]]:
        """Retrieve latest KPI data from database"""
        db = SessionLocal()
        try:
            kpis = (
                db.query(KPIRecord)
                .filter(KPIRecord.company == company)
                .order_by(KPIRecord.period.desc())
                .limit(100)
                .all()
            )

            kpi_data = [
                {
                    "kpi_name": k.kpi_name,
                    "value": k.value,
                    "target": k.target,
                    "period": k.period,
                    "currency": getattr(k, "currency", "USD"),
                }
                for k in kpis
            ]

            self._log_execution(f"Retrieved {len(kpi_data)} KPI records")
            return kpi_data
        finally:
            db.close()

    def get_kpi_history(self, company: str, kpi_name: str, periods: int = 12) -> List[float]:
        """Get historical values for a specific KPI"""
        db = SessionLocal()
        try:
            records = (
                db.query(KPIRecord)
                .filter(
                    KPIRecord.company == company,
                    KPIRecord.kpi_name == kpi_name
                )
                .order_by(KPIRecord.period)
                .all()
            )

            values = [r.value for r in records[-periods:]]
            return values
        finally:
            db.close()

    def calculate_variance_percent(self, actual: float, target: float) -> float:
        """Calculate variance as percentage of target"""
        if target == 0:
            return 0.0
        return ((actual - target) / target) * 100

    def categorize_severity(self, variance_pct: float) -> SeverityLevel:
        """
        Categorize KPI status severity based on variance from target

        On-Track: <3% variance from target
        Watch: 3-7% variance from target
        Warning: >7% variance from target
        """
        abs_variance = abs(variance_pct)
        if abs_variance < 3:
            return SeverityLevel.ON_TRACK
        elif abs_variance <= 7:
            return SeverityLevel.WATCH
        else:
            return SeverityLevel.WARNING

    def determine_trend(self, history: List[float]) -> TrendDirection:
        """
        Determine trend direction by comparing recent vs historical values

        Improving: Recent average > historical average
        Deteriorating: Recent average < historical average
        Stable: Similar values
        """
        if len(history) < 3:
            return TrendDirection.STABLE

        mid_point = len(history) // 2
        recent = sum(history[mid_point:]) / len(history[mid_point:])
        historical = sum(history[:mid_point]) / len(history[:mid_point])

        if recent > historical * 1.02:
            return TrendDirection.IMPROVING
        elif recent < historical * 0.98:
            return TrendDirection.DETERIORATING
        else:
            return TrendDirection.STABLE

    def analyze_kpis(self, company: str) -> Optional[List[KPIAlert]]:
        """
        Analyze all KPIs for the company and generate alerts

        Returns: List of KPIAlert objects sorted by severity
        """
        self.start_execution()

        try:
            # Get current KPI data
            kpi_data = self.get_kpi_data(company)
            if not kpi_data:
                self._log_execution(f"No KPI data found for {company}", "warning")
                self.end_execution()
                return []

            # Group by KPI name and get latest
            latest_kpis = {}
            for kpi in kpi_data:
                if kpi["kpi_name"] not in latest_kpis:
                    latest_kpis[kpi["kpi_name"]] = kpi

            alerts = []

            for kpi_name, kpi_info in latest_kpis.items():
                try:
                    # Calculate variance
                    variance_pct = self.calculate_variance_percent(
                        kpi_info["value"], kpi_info["target"]
                    )

                    # Determine severity
                    severity = self.categorize_severity(variance_pct)

                    # Get trend
                    history = self.get_kpi_history(company, kpi_name, periods=12)
                    trend = self.determine_trend(history)

                    # Create alert
                    alert = KPIAlert(
                        kpi_name=kpi_name,
                        actual_value=kpi_info["value"],
                        target_value=kpi_info["target"],
                        variance_pct=variance_pct,
                        severity=severity,
                        trend=trend,
                    )

                    alerts.append(alert)

                except Exception as e:
                    self._log_execution(f"Error analyzing KPI {kpi_name}: {e}", "warning")
                    continue

            # Sort by severity (critical first)
            severity_order = {
                SeverityLevel.CRITICAL: 0,
                SeverityLevel.WARNING: 1,
                SeverityLevel.WATCH: 2,
                SeverityLevel.ON_TRACK: 3,
            }
            alerts.sort(key=lambda a: severity_order.get(a.severity, 4))

            self._log_execution(
                f"Analyzed {len(alerts)} KPIs: {sum(1 for a in alerts if a.severity == SeverityLevel.WARNING)} warning, "
                f"{sum(1 for a in alerts if a.severity == SeverityLevel.WATCH)} watch"
            )
            self.end_execution()
            return alerts

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"KPI analysis failed: {e}", "error")
            self.end_execution()
            return None


# Singleton instance
_kpi_agent: Optional[KPIAgent] = None


def get_kpi_agent() -> KPIAgent:
    """Get or create KPI agent instance"""
    global _kpi_agent
    if _kpi_agent is None:
        _kpi_agent = KPIAgent()
    return _kpi_agent


def check_kpis(company: str) -> Optional[List[KPIAlert]]:
    """
    Public function to analyze KPIs for a company

    Args:
        company: Portfolio company ID

    Returns:
        List of KPIAlert objects sorted by severity
    """
    agent = get_kpi_agent()
    return agent.analyze_kpis(company)