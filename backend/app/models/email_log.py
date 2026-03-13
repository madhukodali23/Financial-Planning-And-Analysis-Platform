from sqlalchemy import Column, Integer, String, DateTime
from app.database.base import Base
from datetime import datetime


class EmailLog(Base):
    """Email delivery tracking model"""

    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True)
    recipient = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    template_name = Column(String)  # e.g., 'kpi_alert', 'forecast_summary', 'weekly_summary'
    company = Column(String, nullable=True)  # Company context if applicable
    sent_at = Column(DateTime, default=datetime.now)
    status = Column(String)  # 'success' or 'failed'
    error_message = Column(String, nullable=True)

    def __repr__(self):
        return f"<EmailLog {self.id}: {self.template_name} to {self.recipient} ({self.status})>"
