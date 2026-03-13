"""
Market Benchmarking Agent

Compares company metrics against industry benchmarks and peer groups,
identifies performance gaps, and recommends improvements.

Outputs: Benchmark analysis with comparative metrics
"""

import json
import logging
from typing import Optional, List, Dict, Any

from app.agents.base_agent import FPAAgent
from app.database.db import SessionLocal
from app.models.kpi_record import KPIRecord

logger = logging.getLogger(__name__)

# Industry benchmark data (simplified - in production would come from external source)
INDUSTRY_BENCHMARKS = {
    "gross_margin": {"p25": 0.40, "median": 0.55, "p75": 0.70},
    "operating_margin": {"p25": 0.05, "median": 0.15, "p75": 0.25},
    "net_retention": {"p25": 0.95, "median": 1.10, "p75": 1.25},
    "nrr": {"p25": 0.95, "median": 1.10, "p75": 1.25},
    "cac_payback_months": {"p25": 12, "median": 18, "p75": 24},
    "churn_rate": {"p25": 0.05, "median": 0.03, "p75": 0.015},
    "arr": {"p25": 50000000, "median": 100000000, "p75": 200000000},
    "ltv": {"p25": 100000, "median": 180000, "p75": 300000},
    "cac": {"p25": 15000, "median": 12000, "p75": 8000},
}


class BenchmarkAgent(FPAAgent):
    """
    Market Benchmarking Agent for FP&A platform

    Responsibilities:
    - Compare company metrics against industry benchmarks
    - Identify performance gaps (above/below median)
    - Categorize as best-in-class, competitive, or lagging
    - Generate peer comparison insights
    - Recommend improvement actions
    """

    def __init__(self):
        super().__init__(
            agent_name="BenchmarkAgent",
            agent_role="Benchmarking Analyst",
            description="""You are an expert competitive benchmarking analyst. Your role is to:
1. Compare company metrics against industry benchmarks
2. Identify performance gaps (lagging vs industry)
3. Recognize best-in-class practices
4. Recommend improvement actions
5. Assess competitive positioning
6. Provide context on benchmark variations

Compare fairly - account for company stage, geography, and business model.""",
        )

    def get_company_metrics(self, company: str) -> Dict[str, float]:
        """Get current company metrics for benchmarking"""
        db = SessionLocal()
        try:
            kpis = (
                db.query(KPIRecord)
                .filter(KPIRecord.company == company)
                .order_by(KPIRecord.period.desc())
                .limit(20)
                .all()
            )

            metrics = {}
            for kpi in kpis:
                if kpi.kpi_name in INDUSTRY_BENCHMARKS.keys():
                    metrics[kpi.kpi_name] = kpi.value

            self._log_execution(f"Retrieved {len(metrics)} benchmarkable metrics")
            return metrics
        finally:
            db.close()

    def assess_competitive_position(
        self,
        metric_value: float,
        benchmark_data: Dict[str, float]
    ) -> str:
        """
        Assess company's competitive position vs benchmark

        Returns: "leader" (p75+), "competitive" (median to p75), or "lagging" (<median)
        """
        if metric_value >= benchmark_data.get("p75", float('inf')):
            return "leader"
        elif metric_value >= benchmark_data.get("median", 0):
            return "competitive"
        else:
            return "lagging"

    def analyze_benchmarks(self, company: str) -> Optional[List[Dict[str, Any]]]:
        """
        Analyze company metrics against benchmarks

        Returns: List of benchmark comparisons
        """
        self.start_execution()

        try:
            # Get company metrics
            company_metrics = self.get_company_metrics(company)
            if not company_metrics:
                self._log_execution(f"No benchmarkable metrics found for {company}", "warning")
                self.end_execution()
                return []

            benchmarks = []

            # Compare each metric
            for metric_name, company_value in company_metrics.items():
                if metric_name not in INDUSTRY_BENCHMARKS:
                    continue

                benchmark_data = INDUSTRY_BENCHMARKS[metric_name]
                position = self.assess_competitive_position(company_value, benchmark_data)

                gap_to_median = company_value - benchmark_data["median"]
                gap_pct = (gap_to_median / benchmark_data["median"] * 100) if benchmark_data["median"] != 0 else 0

                benchmark = {
                    "metric": metric_name,
                    "company_value": company_value,
                    "industry_median": benchmark_data["median"],
                    "industry_p75": benchmark_data["p75"],
                    "industry_p25": benchmark_data["p25"],
                    "position": position,
                    "gap_to_median": gap_to_median,
                    "gap_percentage": gap_pct,
                    "percentile": "75+" if position == "leader" else "50-75" if position == "competitive" else "<50",
                }

                benchmarks.append(benchmark)

            # Sort by gap (lagging first)
            benchmarks.sort(key=lambda x: x["gap_percentage"])

            # Build prompt for LLM analysis
            data_summary = f"""
            Benchmark Comparison for {company}:
            {json.dumps(benchmarks, indent=2)}

            Generate competitive assessment."""

            # Get LLM analysis
            try:
                llm_response = self.run_synchronous(
                    f"""Provide a competitive benchmarking assessment:

{data_summary}

Analyze:
1. Areas of competitive strength (leader in)
2. Areas needing improvement (lagging)
3. Industry context/explanation for gaps
4. Specific improvement recommendations
5. Estimated timeline to industry median

Format as JSON:
{{
    "strengths": ["..."],
    "gaps": ["..."],
    "context": "...",
    "recommendations": ["..."],
    "improvement_timeline_months": 0
}}"""
                )
            except Exception as llm_error:
                self._log_execution(f"LLM unavailable; returning benchmark data without narrative: {llm_error}", "warning")
                llm_response = "{}"

            # Parse response (simplified)
            try:
                response_data = json.loads(llm_response)
            except json.JSONDecodeError:
                response_data = {}

            self._log_execution(f"Benchmark analysis complete: {len(benchmarks)} metrics analyzed")
            self.end_execution()
            return benchmarks

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Benchmark analysis failed: {e}", "error")
            self.end_execution()
            return None


# Singleton instance
_benchmark_agent: Optional[BenchmarkAgent] = None


def get_benchmark_agent() -> BenchmarkAgent:
    """Get or create benchmark agent instance"""
    global _benchmark_agent
    if _benchmark_agent is None:
        _benchmark_agent = BenchmarkAgent()
    return _benchmark_agent


def analyze_market_benchmarks(company: str = None) -> Optional[List[Dict[str, Any]]]:
    """
    Public function to analyze market benchmarks

    Args:
        company: Portfolio company ID

    Returns:
        List of benchmark comparisons
    """
    agent = get_benchmark_agent()
    if company:
        return agent.analyze_benchmarks(company)
    return []