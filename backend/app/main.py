from fastapi import FastAPI
from app.database.init_db import init_db
from app.models.financial_record import FinancialRecord
from app.database.db import SessionLocal
from app.api.analysis import router as analysis_router
from app.api.email import router as email_router
from fastapi.middleware.cors import CORSMiddleware
from app.scheduler.config import init_scheduler
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="FP&A Intelligence Platform", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analysis_router)
app.include_router(email_router)


@app.on_event("startup")
def startup():
    logger.info("🚀 Starting FP&A Platform...")
    init_db()
    logger.info("✓ Database initialized")

    # Initialize scheduler for autonomous operations
    try:
        init_scheduler()
        logger.info("✓ Scheduler initialized - autonomous jobs started")
    except Exception as e:
        logger.warning(f"⚠ Could not initialize scheduler: {e}")


@app.get("/")
def home():
    return {
        "message": "FP&A Intelligence Platform running",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/financials")
def get_financials():
    db = SessionLocal()
    data = db.query(FinancialRecord).limit(20).all()
    db.close()
    return data
