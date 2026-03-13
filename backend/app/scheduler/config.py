"""
Scheduler configuration and job definitions for FP&A platform
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = BackgroundScheduler()


def init_scheduler():
    """Initialize the scheduler with all jobs"""
    if scheduler.running:
        return scheduler

    # Job 1: Monthly reforecast (runs on day 1 of month at 6 AM)
    scheduler.add_job(
        monthly_reforecast_job,
        CronTrigger(day=1, hour=6, minute=0),
        id="monthly_reforecast",
        name="Monthly Revenue & Expense Reforecast",
        replace_existing=True,
    )

    # Job 2: Daily KPI monitoring (runs every 4 hours)
    scheduler.add_job(
        daily_kpi_check_job,
        CronTrigger(hour="*/4", minute=0),
        id="daily_kpi_check",
        name="Daily KPI Monitoring & Alerts",
        replace_existing=True,
    )

    # Job 3: Weekly forecast summary (runs every Monday at 8 AM)
    scheduler.add_job(
        weekly_summary_job,
        CronTrigger(day_of_week="0", hour=8, minute=0),
        id="weekly_summary",
        name="Weekly Forecast Summary Email",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("🤖 Scheduler initialized with 3 autonomous jobs")
    return scheduler


def monthly_reforecast_job():
    """
    Monthly job: Run revenue + expense forecasts for all companies
    Triggered: 1st of month, 6 AM
    """
    logger.info(f"[SCHEDULER] Running monthly reforecast job at {datetime.now()}")

    # This would import and call the agents
    # FOR NOW: Placeholder implementation
    try:
        from app.agents.revenue_agent import forecast_revenue
        from app.agents.expense_agent import forecast_expenses
        from app.agents.scenario_agent import generate_scenarios

        companies = [
            "cloudcrm_inc",
            "ecommerce_logistics",
            "fintech_payments",
            "healthcaretech",
            "manufacturetech_co",
            "industrial_services",
        ]

        for company in companies:
            logger.info(f"  → Reforecasting {company}...")
            forecast_revenue(company)
            forecast_expenses(company)
            generate_scenarios(company)

        logger.info("✓ Monthly reforecast completed successfully")

        # Trigger email notification
        from app.email.sender import send_forecast_summary_email

        for company in companies:
            send_forecast_summary_email(company)

    except Exception as e:
        logger.error(f"✗ Monthly reforecast failed: {e}")


def daily_kpi_check_job():
    """
    Daily job: Check KPI thresholds and send alerts
    Triggered: Every 4 hours
    """
    logger.info(f"[SCHEDULER] Running daily KPI check at {datetime.now()}")

    try:
        from app.agents.kpi_agent import check_kpis
        from app.email.sender import send_kpi_alert_email

        companies = [
            "cloudcrm_inc",
            "ecommerce_logistics",
            "fintech_payments",
            "healthcaretech",
            "manufacturetech_co",
            "industrial_services",
        ]

        for company in companies:
            alerts = check_kpis(company)
            if alerts and len(alerts) > 0:
                logger.warning(f"  ⚠ {company} has {len(alerts)} KPI alerts")
                send_kpi_alert_email(company, alerts)

        logger.info("✓ Daily KPI check completed")

    except Exception as e:
        logger.error(f"✗ Daily KPI check failed: {e}")


def weekly_summary_job():
    """
    Weekly job: Send consolidated summary email to executives
    Triggered: Every Monday at 8 AM
    """
    logger.info(f"[SCHEDULER] Running weekly summary at {datetime.now()}")

    try:
        from app.email.sender import send_weekly_summary_email

        send_weekly_summary_email()
        logger.info("✓ Weekly summary email sent")

    except Exception as e:
        logger.error(f"✗ Weekly summary job failed: {e}")


def get_scheduler():
    """Get the global scheduler instance"""
    if not scheduler.running:
        return init_scheduler()
    return scheduler
