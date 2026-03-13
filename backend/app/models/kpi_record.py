from sqlalchemy import Column, Integer, String, Float
from app.database.base import Base

class KPIRecord(Base):

    __tablename__ = "kpi_records"

    id = Column(Integer, primary_key=True)
    company = Column(String)
    period = Column(String)
    kpi_name = Column(String)
    value = Column(Float)
    target = Column(Float)