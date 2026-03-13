"""
Email sending module with SendGrid integration
"""
import os
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content
from jinja2 import Template
import logging
from datetime import datetime
from app.database.db import SessionLocal
from app.models.email_log import EmailLog

logger = logging.getLogger(__name__)

# SendGrid configuration
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
SENDGRID_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", "noreply@fpna-platform.com")
SEND_EMAILS_TO = os.getenv("EMAILS_TO", "team@example.com").split(",")


def send_email(to_email: str, subject: str, html_content: str, template_name: str = "custom") -> bool:
    """
    Send email via SendGrid

    Args:
        to_email: Recipient email address
        subject: Email subject
        html_content: HTML email body
        template_name: Name of template used (for logging)

    Returns:
        True if sent successfully, False otherwise
    """
    if not SENDGRID_API_KEY:
        logger.warning("⚠ SendGrid API key not configured. Email not sent.")
        return False

    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)

        message = Mail(
            from_email=SENDGRID_FROM_EMAIL,
            to_emails=to_email,
            subject=subject,
            html_content=html_content,
        )

        response = sg.send(message)

        # Log email sent
        db = SessionLocal()
        try:
            email_log = EmailLog(
                recipient=to_email,
                subject=subject,
                template_name=template_name,
                sent_at=datetime.now(),
                status="success",
            )
            db.add(email_log)
            db.commit()
        finally:
            db.close()

        logger.info(f"✓ Email sent to {to_email} | Subject: {subject}")
        return True

    except Exception as e:
        logger.error(f"✗ Failed to send email: {e}")

        # Log failure
        db = SessionLocal()
        try:
            email_log = EmailLog(
                recipient=to_email,
                subject=subject,
                template_name=template_name,
                sent_at=datetime.now(),
                status="failed",
                error_message=str(e),
            )
            db.add(email_log)
            db.commit()
        finally:
            db.close()

        return False


def send_kpi_alert_email(company: str, alerts: list) -> bool:
    """Send KPI alert email when thresholds are breached"""
    subject = f"🚨 KPI Alert: {company} - {len(alerts)} metrics off-track"

    # Build alert HTML
    alert_rows = "".join([
        f"""
        <tr>
            <td style="padding: 8px; border-bottom: 1px solid #eee;">{alert.get('kpi', 'N/A')}</td>
            <td style="padding: 8px; border-bottom: 1px solid #eee;">${alert.get('value', 0):,.0f}</td>
            <td style="padding: 8px; border-bottom: 1px solid #eee;">${alert.get('target', 0):,.0f}</td>
            <td style="padding: 8px; border-bottom: 1px solid #eee; color: #d32f2f;">{alert.get('status', 'OFF TRACK')}</td>
        </tr>
        """
        for alert in alerts
    ])

    html_content = f"""
    <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color: #333; line-height: 1.6;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #d32f2f;">🚨 KPI Alert Notification</h2>
                <p><strong>Company:</strong> {company}</p>
                <p><strong>Alert Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>

                <table style="width: 100%; border-collapse: collapse; margin-top: 20px;">
                    <thead>
                        <tr style="background-color: #f5f5f5;">
                            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #ddd;">KPI</th>
                            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #ddd;">Actual</th>
                            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #ddd;">Target</th>
                            <th style="padding: 10px; text-align: left; border-bottom: 2px solid #ddd;">Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {alert_rows}
                    </tbody>
                </table>

                <p style="margin-top: 20px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666;">
                    Sent by FP&A Intelligence Platform | <a href="http://localhost:5173" style="color: #3b82f6;">View Dashboard</a>
                </p>
            </div>
        </body>
    </html>
    """

    # Send to all configured recipients
    for recipient in SEND_EMAILS_TO:
        send_email(recipient.strip(), subject, html_content, "kpi_alert")

    return True


def send_forecast_summary_email(company: str) -> bool:
    """Send monthly forecast summary email"""
    subject = f"📊 Forecast Summary: {company} - Monthly Update"

    html_content = f"""
    <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color: #333; line-height: 1.6;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #1976d2;">📊 Monthly Forecast Summary</h2>
                <p><strong>Company:</strong> {company}</p>
                <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>

                <div style="background-color: #f5f5f5; padding: 15px; border-radius: 6px; margin-top: 20px;">
                    <h3 style="color: #1976d2; margin-top: 0;">Key Forecast Metrics</h3>
                    <ul style="margin: 0;">
                        <li><strong>Base Case Revenue:</strong> AI-generated forecast based on historical trends</li>
                        <li><strong>Upside Scenario:</strong> +15% growth on achievable optimistic assumptions</li>
                        <li><strong>Downside Scenario:</strong> -15% risk adjustment for conservative planning</li>
                    </ul>
                </div>

                <p style="color: #666; font-size: 12px; margin-top: 20px;">
                    This forecast was generated autonomously by the FP&A Intelligence Platform agents.
                </p>

                <p style="margin-top: 20px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666;">
                    Sent by FP&A Intelligence Platform | <a href="http://localhost:5173" style="color: #3b82f6;">View Dashboard</a>
                </p>
            </div>
        </body>
    </html>
    """

    for recipient in SEND_EMAILS_TO:
        send_email(recipient.strip(), subject, html_content, "forecast_summary")

    return True


def send_weekly_summary_email() -> bool:
    """Send weekly portfolio summary email to executives"""
    subject = "📈 Weekly Portfolio Summary - FP&A Report"

    html_content = f"""
    <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; color: #333; line-height: 1.6;">
            <div style="max-width: 700px; margin: 0 auto; padding: 20px;">
                <h1 style="color: #1976d2; border-bottom: 3px solid #1976d2; padding-bottom: 10px;">
                    📈 Weekly Portfolio Summary
                </h1>

                <div style="background-color: #e3f2fd; padding: 15px; border-radius: 6px; margin: 20px 0;">
                    <p><strong>Report Date:</strong> {datetime.now().strftime('%A, %B %d, %Y')}</p>
                    <p><strong>Portfolio Companies:</strong> 6</p>
                </div>

                <div style="margin: 20px 0;">
                    <h3 style="color: #1976d2;">This Week's Key Updates</h3>
                    <ul style="margin: 10px 0; padding-left: 20px;">
                        <li>Monthly forecasts updated automatically</li>
                        <li>KPI monitoring active across all portfolio companies</li>
                        <li>Scenario analysis refreshed with latest data</li>
                        <li>Strategic initiatives tracking in progress</li>
                    </ul>
                </div>

                <div style="background-color: #f5f5f5; padding: 15px; border-radius: 6px; margin: 20px 0;">
                    <h3 style="color: #f57c00;">Action Items</h3>
                    <p>Review the dashboard for detailed analysis and drill-down capabilities.</p>
                </div>

                <p style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666;">
                    <strong>Questions or feedback?</strong><br/>
                    Contact the FP&A team or view real-time analytics at <a href="http://localhost:5173" style="color: #3b82f6;">the FP&A Platform</a>
                </p>

                <p style="font-size: 11px; color: #999; margin-top: 10px;">
                    This email was generated automatically by the FP&A Intelligence Platform.
                </p>
            </div>
        </body>
    </html>
    """

    for recipient in SEND_EMAILS_TO:
        send_email(recipient.strip(), subject, html_content, "weekly_summary")

    return True
