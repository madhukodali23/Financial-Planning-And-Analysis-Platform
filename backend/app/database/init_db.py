from app.database.db import engine
from app.database.base import Base
from app.models.financial_record import FinancialRecord
from app.models.kpi_record import KPIRecord
from app.models.email_log import EmailLog

def init_db():
    Base.metadata.create_all(bind=engine)