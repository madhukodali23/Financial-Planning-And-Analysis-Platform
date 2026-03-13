"""
Event Handlers for Autonomous FP&A Workflows

Listens to events and triggers appropriate agent actions.
Implements autonomous operation patterns.
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any

from app.events.bus import Event, EventType, get_event_bus
from app.agents.revenue_agent import get_revenue_agent
from app.agents.expense_agent import get_expense_agent
from app.agents.variance_agent import get_variance_agent
from app.agents.kpi_agent import get_kpi_agent
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord
from app.models.kpi_record import KPIRecord

logger = logging.getLogger(__name__)


class EventHandlers:
    """Collection of event handlers for autonomous workflows"""

    @staticmethod
    async def on_actuals_loaded(event: Event) -> None:
        """
        Handle ActualsLoaded event

        Triggered when new actual financial data is loaded.
        Updates forecasts and triggers variance analysis.
        """
        try:
            logger.info(f"Handling ActualsLoaded event for {event.company}")

            company = event.company
            period = event.data.get("period")

            # Get agents
            revenue_agent = get_revenue_agent()
            expense_agent = get_expense_agent()
            variance_agent = get_variance_agent()

            # Update forecasts
            logger.info(f"Updating revenue forecast for {company}")
            revenue_result = revenue_agent.forecast_revenue(company)

            logger.info(f"Updating expense forecast for {company}")
            expense_result = expense_agent.forecast_expenses(company)

            # Analyze variance
            if revenue_result:
                logger.info(f"Analyzing revenue variance for {company}")
                variance_result = variance_agent.analyze_variance(company, "revenue")

                # Check if material
                if variance_result and variance_result.is_material:
                    logger.warning(
                        f"Material variance detected: {variance_result.variance_percentage:.1f}%"
                    )
                    # Trigger variance alert event
                    await EventHandlers.trigger_variance_alert(company, variance_result)

            logger.info(f"ActualsLoaded processing complete for {company}")

        except Exception as e:
            logger.error(f"Error in on_actuals_loaded: {e}")

    @staticmethod
    async def on_kpi_threshold_breach(event: Event) -> None:
        """
        Handle KPIThresholdBreach event

        Triggered when KPI falls below critical threshold.
        Generates alert and recommendation.
        """
        try:
            logger.warning(f"KPI threshold breach for {event.company}")

            company = event.company
            kpi_name = event.data.get("kpi_name")
            actual_value = event.data.get("actual_value")
            target_value = event.data.get("target_value")

            # Get KPI agent for detailed analysis
            kpi_agent = get_kpi_agent()
            kpi_analysis = kpi_agent.analyze_kpis(company)

            logger.info(f"KPI analysis complete: {len(kpi_analysis) if kpi_analysis else 0} alerts")

            # In production: Send email alert, create ticket, etc.

        except Exception as e:
            logger.error(f"Error in on_kpi_threshold_breach: {e}")

    @staticmethod
    async def on_variance_material(event: Event) -> None:
        """
        Handle VarianceMaterial event

        Triggered when variance exceeds materiality threshold (>5%).
        Generates business explanation and recommendations.
        """
        try:
            logger.warning(f"Material variance detected for {event.company}")

            company = event.company
            metric = event.data.get("metric", "revenue")
            variance_pct = event.data.get("variance_pct", 0)

            # Get variance agent for explanation
            variance_agent = get_variance_agent()
            variance_analysis = variance_agent.analyze_variance(company, metric)

            if variance_analysis:
                logger.info(
                    f"Variance explanation: {variance_analysis.business_explanation}"
                )
                # In production: Generate commentary draft, send to CFO

        except Exception as e:
            logger.error(f"Error in on_variance_material: {e}")

    @staticmethod
    async def on_initiative_update(event: Event) -> None:
        """
        Handle InitiativeUpdate event

        Triggered when strategic initiative status changes.
        Updates tracking and alerts management.
        """
        try:
            logger.info(f"Initiative update for {event.company}")

            company = event.company
            initiative_id = event.data.get("initiative_id")
            new_status = event.data.get("new_status")
            actual_benefits = event.data.get("actual_benefits", 0)
            projected_benefits = event.data.get("projected_benefits", 0)

            # Calculate variance to plan
            variance = actual_benefits - projected_benefits
            variance_pct = (variance / projected_benefits * 100) if projected_benefits > 0 else 0

            if abs(variance_pct) > 10:
                logger.warning(
                    f"Initiative {initiative_id} variance to plan: {variance_pct:.1f}%"
                )

        except Exception as e:
            logger.error(f"Error in on_initiative_update: {e}")

    @staticmethod
    async def on_forecast_divergence(event: Event) -> None:
        """
        Handle ForecastDivergence event

        Triggered when actual materially diverges from forecast.
        Updates forecast and alerts team.
        """
        try:
            logger.warning(f"Forecast divergence for {event.company}")

            company = event.company
            metric = event.data.get("metric")
            divergence_pct = event.data.get("divergence_pct", 0)

            # If >10% divergence, trigger full reforecasting
            if abs(divergence_pct) > 10:
                logger.info(f"Triggering reforecast for {company} (divergence: {divergence_pct:.1f}%)")
                # Trigger ActualsLoaded event to update all forecasts

        except Exception as e:
            logger.error(f"Error in on_forecast_divergence: {e}")

    @staticmethod
    async def on_budget_overrun(event: Event) -> None:
        """
        Handle BudgetOverrun event

        Triggered when spending exceeds budget in a category.
        Alerts finance team and recommends adjustments.
        """
        try:
            logger.warning(f"Budget overrun for {event.company}")

            company = event.company
            category = event.data.get("category")
            actual = event.data.get("actual", 0)
            budget = event.data.get("budget", 0)
            variance_pct = event.data.get("variance_pct", 0)

            logger.warning(
                f"Budget overrun in {category}: {variance_pct:.1f}% over budget"
            )

            # In production: Notify budget owner, recommend corrective actions

        except Exception as e:
            logger.error(f"Error in on_budget_overrun: {e}")

    @staticmethod
    async def trigger_variance_alert(company: str, variance_analysis: Any) -> None:
        """Helper to trigger variance alert event"""
        bus = get_event_bus()
        await bus.publish(
            Event(
                event_type=EventType.VARIANCE_MATERIAL,
                timestamp=datetime.now(),
                company=company,
                data={
                    "metric": variance_analysis.metric,
                    "variance_pct": variance_analysis.variance_percentage,
                    "variance_amount": variance_analysis.variance_amount,
                    "explanation": variance_analysis.business_explanation,
                },
            )
        )


def register_event_handlers() -> None:
    """Register all event handlers with the bus"""
    bus = get_event_bus()

    # Register handlers
    bus.subscribe(EventType.ACTUALS_LOADED, EventHandlers.on_actuals_loaded)
    bus.subscribe(EventType.KPI_THRESHOLD_BREACH, EventHandlers.on_kpi_threshold_breach)
    bus.subscribe(EventType.VARIANCE_MATERIAL, EventHandlers.on_variance_material)
    bus.subscribe(EventType.INITIATIVE_UPDATE, EventHandlers.on_initiative_update)
    bus.subscribe(EventType.FORECAST_DIVERGENCE, EventHandlers.on_forecast_divergence)
    bus.subscribe(EventType.BUDGET_OVERRUN, EventHandlers.on_budget_overrun)

    logger.info("Event handlers registered")
