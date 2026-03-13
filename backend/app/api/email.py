"""
Email API endpoints for manual and automated email sending
"""
from fastapi import APIRouter, HTTPException
from app.email.sender import send_email, send_kpi_alert_email, send_forecast_summary_email, send_weekly_summary_email
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/email", tags=["Email"])


@router.post("/send-test")
def send_test_email(to_email: str = "test@example.com"):
    """
    Send a test email to verify SendGrid configuration
    Useful for development and troubleshooting
    """
    try:
        subject = "🧪 Test Email from FP&A Platform"
        html_content = """
        <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <h2>✓ Test Email Successful!</h2>
                <p>This email confirms that your SendGrid configuration is working correctly.</p>
                <p><strong>Timestamp:</strong> Check email headers for details</p>
            </body>
        </html>
        """

        if send_email(to_email, subject, html_content, "test_email"):
            return {"status": "success", "message": f"Test email sent to {to_email}"}
        else:
            raise HTTPException(status_code=500, detail="Failed to send test email")

    except Exception as e:
        logger.error(f"Error sending test email: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send-kpi-alert/{company}")
def trigger_kpi_alert(company: str):
    """
    Manually trigger a KPI alert email for a specific company
    """
    try:
        from app.agents.kpi_agent import check_kpis

        alerts = check_kpis(company)

        if not alerts:
            return {"status": "info", "message": f"No KPI alerts for {company}"}

        send_kpi_alert_email(company, alerts)

        return {
            "status": "success",
            "message": f"KPI alert email sent for {company}",
            "alert_count": len(alerts),
        }

    except Exception as e:
        logger.error(f"Error sending KPI alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send-forecast-summary/{company}")
def trigger_forecast_summary(company: str):
    """
    Manually trigger a forecast summary email for a specific company
    """
    try:
        send_forecast_summary_email(company)

        return {
            "status": "success",
            "message": f"Forecast summary email sent for {company}",
        }

    except Exception as e:
        logger.error(f"Error sending forecast summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send-weekly-summary")
def trigger_weekly_summary():
    """
    Manually trigger the weekly portfolio summary email
    """
    try:
        send_weekly_summary_email()

        return {
            "status": "success",
            "message": "Weekly summary email sent to all recipients",
        }

    except Exception as e:
        logger.error(f"Error sending weekly summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))
