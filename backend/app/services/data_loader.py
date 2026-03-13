import pandas as pd
from sqlalchemy.orm import Session
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord


def load_historical_financials(file_path: str):

    db: Session = SessionLocal()

    df = pd.read_csv(file_path)

    for _, row in df.iterrows():

        record = FinancialRecord(
            company=row["company"],
            period=row["period"],
            metric=row["metric"],
            value=row["value"]
        )

        db.add(record)

    db.commit()
    db.close()

    print("Financial data loaded successfully")