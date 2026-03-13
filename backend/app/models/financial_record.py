from sqlalchemy import Column, Integer, String, Float
from app.database.base import Base

class FinancialRecord(Base):

    __tablename__ = "financial_records"

    id = Column(Integer, primary_key=True)
    company = Column(String)
    period = Column(String)
    metric = Column(String)
    value = Column(Float)