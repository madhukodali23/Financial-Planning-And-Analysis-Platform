import pandas as pd
from app.database.db import SessionLocal
from app.models.kpi_record import KPIRecord


def load_kpi_data(file_path):

    db = SessionLocal()

    df = pd.read_csv(file_path)

    for _, row in df.iterrows():

        record = KPIRecord(
            company=row["company"],
            period=row["period"],
            kpi_name=row["kpi_name"],
            value=row["value"],
            target=row["target"]
        )

        db.add(record)

    db.commit()
    db.close()

    print("KPI data loaded")