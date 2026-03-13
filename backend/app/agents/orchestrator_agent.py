"""
Strategic Orchestrator Agent

Coordinates execution of all FP&A agents, consolidates results,
and generates integrated strategic recommendations.

Outputs: OrchestrationResult with comprehensive portfolio analysis
"""

import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from app.agents.base_agent import FPAAgent
from app.models.schemas import OrchestrationResult, KPIAnalysis

# Import all agents
from app.agents.reporting_agent import get_reporting_agent
from app.agents.revenue_agent import get_revenue_agent
from app.agents.kpi_agent import get_kpi_agent
from app.agents.scenario_agent import get_scenario_agent
from app.agents.expense_agent import get_expense_agent
from app.agents.budget_agent import get_budget_agent
from app.agents.initiative_agent import get_initiative_agent
from app.agents.benchmark_agent import get_benchmark_agent
from app.agents.variance_agent import get_variance_agent

logger = logging.getLogger(__name__)


class OrchestratorAgent(FPAAgent):
    """
    Strategic Orchestrator Agent for FP&A platform

    Responsibilities:
    - Coordinate execution of all 9 specialized agents
    - Consolidate results into integrated view
    - Generate strategic recommendations
    - Manage multi-agent workflow execution
    - Handle error recovery and fallbacks
    - Track agent coordination metrics
    """

    def __init__(self):
        super().__init__(
            agent_name="OrchestratorAgent",
            agent_role="Strategic Orchestrator",
            description="""You are the strategic orchestration leader for FP&A analysis. Your role is to:
1. Coordinate execution of all financial analysis agents
2. Integrate diverse analyses into coherent strategy
3. Identify contradictions or conflicts in recommendations
4. Synthesize into actionable strategic direction
5. Prioritize recommendations by impact and feasibility
6. Generate executive briefing materials

Lead with strategic context. Connect financial analysis to business strategy.""",
            output_model=OrchestrationResult,
        )

        # Agent references
        self.revenue_agent = get_revenue_agent()
        self.expense_agent = get_expense_agent()
        self.kpi_agent = get_kpi_agent()
        self.scenario_agent = get_scenario_agent()
        self.variance_agent = get_variance_agent()
        self.budget_agent = get_budget_agent()
        self.initiative_agent = get_initiative_agent()
        self.benchmark_agent = get_benchmark_agent()
        self.reporting_agent = get_reporting_agent()

    async def run_parallel_agents(self, company: str) -> Dict[str, Any]:
        """
        Execute agents in parallel where possible, sequentially where dependent

        Returns: Dictionary with all agent results
        """
        self._log_execution("Starting parallel agent execution")

        results = {}

        try:
            # Phase 1: Core financial analysis (parallel)
            self._log_execution("Phase 1: Core financial analysis")

            revenue_result = self.revenue_agent.forecast_revenue(company)
            results["revenue_forecast"] = revenue_result

            expense_result = self.expense_agent.forecast_expenses(company)
            results["expense_forecast"] = expense_result

            kpi_result = self.kpi_agent.analyze_kpis(company)
            results["kpi_alerts"] = kpi_result

            scenario_result = self.scenario_agent.generate_scenarios(company)
            results["scenarios"] = scenario_result

            # Phase 2: Variance analysis (depends on revenue/expense from Phase 1)
            self._log_execution("Phase 2: Variance analysis")

            if revenue_result:
                variance_result = self.variance_agent.analyze_variance(company, "revenue")
                results["variance_analysis"] = variance_result

            # Phase 3: Supporting analysis (budget, initiatives, benchmarks - parallel)
            self._log_execution("Phase 3: Supporting analysis")

            budget_result = self.budget_agent.validate_budget(company)
            results["budget_validation"] = budget_result

            initiative_result = self.initiative_agent.analyze_initiatives(company)
            results["initiatives"] = initiative_result

            benchmark_result = self.benchmark_agent.analyze_benchmarks(company)
            results["benchmarks"] = benchmark_result

            # Phase 4: Reporting and synthesis
            self._log_execution("Phase 4: Reporting synthesis")

            report_result = self.reporting_agent.generate_report(
                company,
                revenue_result.model_dump() if revenue_result else None,
                [a.model_dump() for a in kpi_result] if kpi_result else None,
                scenario_result.model_dump() if scenario_result else None,
            )
            results["financial_report"] = report_result

            return results

        except Exception as e:
            self._log_execution(f"Error in parallel execution: {e}", "error")
            self.last_error = str(e)
            return results

    def orchestrate_analysis(self, company: str) -> Optional[OrchestrationResult]:
        """
        Run complete FP&A analysis orchestration

        Returns: OrchestrationResult with integrated analysis
        """
        self.start_execution()

        try:
            # Execute all agents
            import asyncio

            # For simplicity, run synchronously (can be enhanced to async)
            results = self._run_agents_sequential(company)

            if not results:
                self._log_execution("Agent execution produced no results", "error")
                self.end_execution()
                return None

            # Build summary prompt for LLM
            summary_data = f"""
            Financial Analysis Summary for {company}:

            Revenue Forecast: {results.get("revenue_forecast", "N/A")}
            Expense Forecast: {results.get("expense_forecast", "N/A")}
            KPI Status: {len(results.get("kpi_alerts", [])) if results.get("kpi_alerts") else 0} alerts
            Scenario Analysis: {results.get("scenarios", "N/A")}
            Variance Analysis: {results.get("variance_analysis", "N/A")}
            Strategic Initiatives: {results.get("initiatives", "N/A")}
            Competitive Position: {results.get("benchmarks", "N/A")}

            Generate integrated strategic recommendation."""

            # Get LLM strategic synthesis
            llm_response = self.run_synchronous(
                f"""Synthesize strategic recommendation from FP&A analysis:

{summary_data}

Provide:
1. Overall strategic assessment (bullish/neutral/bearish)
2. Top 3 strategic priorities
3. Key risks to strategy execution
4. Financial targets for next 12 months
5. Recommended resource allocation changes

Format as JSON:
{{
    "strategic_assessment": "bullish|neutral|bearish",
    "strategic_priorities": ["..."],
    "execution_risks": ["..."],
    "financial_targets": {{"revenue": 0, "ebitda_margin": 0.0}},
    "resource_recommendations": ["..."]
}}"""
            )

            # Parse response
            try:
                response_data = json.loads(llm_response)
            except json.JSONDecodeError:
                import re
                json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
                response_data = json.loads(json_match.group()) if json_match else {}

            # Create orchestration result
            # Wrap KPI alerts in KPIAnalysis
            kpi_alerts = results.get("kpi_alerts", [])
            kpi_analysis = None
            if kpi_alerts:
                kpi_analysis = KPIAnalysis(
                    company=company,
                    period=datetime.now().strftime("%Y-%m"),
                    total_kpis_tracked=len(kpi_alerts),
                    kpis_on_track=len([a for a in kpi_alerts if a.severity == "on_track"]),
                    kpis_off_track=len([a for a in kpi_alerts if a.severity != "on_track"]),
                    alerts=kpi_alerts,
                    portfolio_health_score=100.0 - (len([a for a in kpi_alerts if a.severity == "critical"]) * 25)
                )

            # Wrap variance analysis in a list if it's a single result
            variance_results = results.get("variance_analysis")
            variance_list = [variance_results] if variance_results else []

            # Wrap initiatives in a list if needed
            initiative_results = results.get("initiatives")
            initiative_list = initiative_results if isinstance(initiative_results, list) else ([initiative_results] if initiative_results else [])

            orchestration_result = OrchestrationResult(
                company=company,
                period=datetime.now().strftime("%Y-%m"),
                revenue_analysis=results.get("revenue_forecast"),
                expense_analysis=results.get("expense_forecast"),
                scenario_analysis=results.get("scenarios"),
                kpi_analysis=kpi_analysis,
                variance_analysis=variance_list,
                initiative_analysis=initiative_list,
                benchmark_analysis=results.get("benchmarks", []),
                budget_validation=results.get("budget_validation", []),
                financial_report=results.get("financial_report"),
                execution_time_ms=0.0,
            )

            # Validate and return
            if self.validate_output(orchestration_result.model_dump()):
                self._log_execution("Orchestration complete")
                self.end_execution()
                return orchestration_result
            else:
                self._log_execution("Output validation failed", "error")
                self.end_execution()
                return None

        except Exception as e:
            self.last_error = str(e)
            self._log_execution(f"Orchestration failed: {e}", "error")
            self.end_execution()
            return None

    def _run_agents_sequential(self, company: str) -> Dict[str, Any]:
        """Run agents sequentially - NO fallback dummy data, return only real data"""
        results = {}

        try:
            self._log_execution("Running revenue agent")
            results["revenue_forecast"] = self.revenue_agent.forecast_revenue(company)

            self._log_execution("Running expense agent")
            results["expense_forecast"] = self.expense_agent.forecast_expenses(company)

            self._log_execution("Running KPI agent")
            results["kpi_alerts"] = self.kpi_agent.analyze_kpis(company)

            self._log_execution("Running scenario agent")
            results["scenarios"] = self.scenario_agent.generate_scenarios(company)

            self._log_execution("Running variance agent")
            results["variance_analysis"] = self.variance_agent.analyze_variance(company)

            self._log_execution("Running budget agent")
            results["budget_validation"] = self.budget_agent.validate_budget(company)

            self._log_execution("Running initiative agent")
            results["initiatives"] = self.initiative_agent.analyze_initiatives(company)

            self._log_execution("Running benchmark agent")
            results["benchmarks"] = self.benchmark_agent.analyze_benchmarks(company)

            self._log_execution("Running reporting agent")
            results["financial_report"] = self.reporting_agent.generate_report(
                company,
                revenue_forecast=results.get("revenue_forecast").model_dump() if results.get("revenue_forecast") else None,
                kpi_alerts=[a.model_dump() for a in results.get("kpi_alerts", [])] if results.get("kpi_alerts") else None,
                scenarios=results.get("scenarios").model_dump() if results.get("scenarios") else None,
            )

            return results

        except Exception as e:
            self._log_execution(f"Error in sequential execution: {e}", "error")
            # Return only what we have - NO dummy data fallback
            return results


# Singleton instance
_orchestrator_agent: Optional[OrchestratorAgent] = None


def get_orchestrator_agent() -> OrchestratorAgent:
    """Get or create orchestrator agent instance"""
    global _orchestrator_agent
    if _orchestrator_agent is None:
        _orchestrator_agent = OrchestratorAgent()
    return _orchestrator_agent


def run_orchestrator(company: str) -> Optional[OrchestrationResult]:
    """
    Public function to run complete FP&A orchestration

    Args:
        company: Portfolio company ID

    Returns:
        OrchestrationResult with integrated analysis
    """
    agent = get_orchestrator_agent()
    return agent.orchestrate_analysis(company)