"""
Pydantic v2 models for FP&A platform
All agent inputs/outputs are validated with these schemas
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime


# ==================== ENUMS ====================

class SeverityLevel(str, Enum):
    """KPI alert severity levels"""
    CRITICAL = "critical"      # >10% off target
    WARNING = "warning"        # 5-10% off target
    WATCH = "watch"            # <5% off target
    ON_TRACK = "on_track"


class TrendDirection(str, Enum):
    """KPI trend direction"""
    IMPROVING = "improving"
    STABLE = "stable"
    DETERIORATING = "deteriorating"


class VarianceCategory(str, Enum):
    """Variance driver categories"""
    VOLUME = "volume"          # Customer/unit count difference
    PRICE = "price"            # Per-unit price difference
    MIX = "mix"                # Product mix shift
    TIMING = "timing"          # Realization timing difference
    OTHER = "other"


class ScenarioType(str, Enum):
    """Scenario types"""
    BASE = "base"
    UPSIDE = "upside"
    DOWNSIDE = "downside"


class InitiativeStatus(str, Enum):
    """Strategic initiative status"""
    PLANNING = "planning"
    EVALUATION = "evaluation"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PAUSED = "paused"


# ==================== BASE RESPONSE MODEL ====================

class AgentResponse(BaseModel):
    """Base response from any FP&A agent"""
    agent_name: str = Field(..., description="Name of the agent that generated this response")
    status: str = Field(..., description="'success' or 'error'")
    result: Optional[Dict[str, Any]] = Field(None, description="The actual result from the agent")
    error_message: Optional[str] = Field(None, description="Error message if status='error'")
    execution_time_ms: float = Field(0.0, description="Time to execute agent in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.now)

    class Config:
        json_schema_extra = {
            "example": {
                "agent_name": "Revenue Forecasting Agent",
                "status": "success",
                "result": {"forecast_base": 45000000.0, "confidence": 0.85},
                "execution_time_ms": 2340.5
            }
        }


# ==================== REVENUE AGENT ====================

class RevenueDriver(BaseModel):
    """A revenue driver (e.g., customer count, ASP)"""
    name: str = Field(..., description="Driver name (e.g., 'customer_count', 'asp')")
    historical_value: float = Field(..., description="Historical average value")
    assumed_growth: float = Field(..., description="Assumed growth rate (0.0-1.0)")
    projected_value: float = Field(..., description="Projected value based on growth")


class RevenueAnalysis(BaseModel):
    """Revenue forecast output"""
    forecast_base: float = Field(..., description="Base case revenue forecast", gt=0)
    forecast_upside: float = Field(..., description="Upside case (base * 1.15)", gt=0)
    forecast_downside: float = Field(..., description="Downside case (base * 0.85)", gt=0)
    trend_description: str = Field(..., description="Natural language trend description")
    confidence: float = Field(default=0.75, ge=0.0, le=1.0, description="Forecast confidence 0-100%")
    key_drivers: List[RevenueDriver] = Field(default_factory=list, description="Key revenue drivers")
    seasonality_factors: Dict[str, float] = Field(default_factory=dict, description="Monthly seasonality")
    year_over_year_growth: float = Field(default=0.0, description="YoY growth rate")


# ==================== EXPENSE AGENT ====================

class ExpenseComponent(BaseModel):
    """Expense breakdown component"""
    category: str = Field(..., description="Expense category (salaries, rent, software, etc.)")
    amount: float = Field(..., description="Expected amount")
    is_fixed: bool = Field(..., description="Is this a fixed vs variable expense?")
    growth_rate: float = Field(default=0.0, description="Growth rate if applicable")


class ExpenseAnalysis(BaseModel):
    """Expense forecast output"""
    total_operating_expense: float = Field(..., description="Total projected OpEx")
    average_expense_last_12m: float = Field(..., description="Historical 12-month average")
    forecast_next_month: float = Field(..., description="Next month forecast")
    components: List[ExpenseComponent] = Field(default_factory=list)
    fixed_expenses: float = Field(default=0.0)
    variable_expenses: float = Field(default=0.0)
    headcount_impact: Optional[float] = Field(None, description="Direct expense impact from headcount changes")


# ==================== KPI AGENT ====================

class KPIAlert(BaseModel):
    """KPI alert with severity and trend"""
    kpi_name: str = Field(..., description="KPI name (ARR, churn_rate, etc.)")
    actual_value: float = Field(..., description="Actual KPI value")
    target_value: float = Field(..., description="Target KPI value")
    variance_pct: float = Field(..., description="Variance percentage from target")
    severity: SeverityLevel = Field(..., description="Alert severity level")
    trend: TrendDirection = Field(..., description="Is KPI trending up/stable/down?")
    peer_percentile: Optional[float] = Field(None, description="How this KPI ranks vs peer companies (0-100)")
    recommendation: Optional[str] = Field(None, description="Recommended action if off-track")


class KPIAnalysis(BaseModel):
    """KPI monitoring output"""
    company: str = Field(..., description="Portfolio company ID")
    period: str = Field(..., description="Period analyzed (YYYY-MM)")
    total_kpis_tracked: int = Field(..., description="Total number of KPIs tracked")
    kpis_on_track: int = Field(..., description="Number of KPIs on target")
    kpis_off_track: int = Field(..., description="Number of KPIs below target")
    alerts: List[KPIAlert] = Field(default_factory=list, description="Generated KPI alerts")
    portfolio_health_score: float = Field(default=0.0, ge=0.0, le=100.0)


# ==================== SCENARIO AGENT ====================

class ScenarioAssumption(BaseModel):
    """Assumption in a scenario"""
    category: str = Field(..., description="Category (revenue_growth, churn_rate, headcount, etc.)")
    base_case: float = Field(..., description="Base case assumption")
    assumption_value: float = Field(..., description="This scenario's assumption")
    impact: str = Field(..., description="How this impacts the P&L")


class ScenarioProjection(BaseModel):
    """Complete scenario projection"""
    scenario_type: ScenarioType = Field(..., description="base/upside/downside")
    revenue_projection: float = Field(..., description="Total projected revenue")
    expense_projection: float = Field(..., description="Total projected expenses")
    ebitda_projection: float = Field(..., description="Projected EBITDA")
    probability_weight: float = Field(default=0.33, description="Probability of this scenario occurring (0-1)")
    assumptions: List[ScenarioAssumption] = Field(default_factory=list)
    key_drivers: List[str] = Field(default_factory=list)


class ScenarioAnalysis(BaseModel):
    """Scenario modeling output"""
    company: str = Field(..., description="Portfolio company ID")
    scenarios: List[ScenarioProjection] = Field(..., description="Base/upside/downside scenarios")
    sensitivity_analysis: Dict[str, float] = Field(default_factory=dict, description="Driver sensitivity to P&L")
    recommendation: Optional[str] = Field(None, description="Strategic recommendation based on scenarios")


# ==================== VARIANCE AGENT ====================

class VarianceDriver(BaseModel):
    """Individual variance driver"""
    category: VarianceCategory = Field(..., description="volume/price/mix/timing")
    amount: float = Field(..., description="Dollar amount of this variance")
    percentage: float = Field(..., description="Percentage of total variance")
    explanation: str = Field(..., description="Natural language explanation")


class VarianceAnalysis(BaseModel):
    """Variance explanation output"""
    metric: str = Field(..., description="What metric (revenue, expenses, margin)")
    actual: float = Field(..., description="Actual value")
    forecast: float = Field(..., description="Forecasted value")
    variance_amount: float = Field(..., description="Absolute variance")
    variance_pct: float = Field(..., description="Variance percentage")
    materiality: str = Field(..., description="high/medium/low (>5%/2-5%/<2%)")
    drivers: List[VarianceDriver] = Field(default_factory=list)
    explanation: str = Field(..., description="Full natural language variance explanation")
    recommended_action: Optional[str] = Field(None)


# ==================== INITIATIVE AGENT ====================

class InitiativeROI(BaseModel):
    """Strategic initiative ROI metrics"""
    investment_required: float = Field(..., description="Up-front investment amount", gt=0)
    annual_revenue_impact: Optional[float] = Field(None, description="Annual revenue impact")
    annual_cost_savings: Optional[float] = Field(None, description="Annual cost savings")
    npv: Optional[float] = Field(None, description="Net present value at 10% discount rate")
    irr: Optional[float] = Field(None, description="Internal rate of return (0-1)")
    payback_months: Optional[float] = Field(None, description="Months to recover investment")
    roi_percentage: float = Field(..., description="Simple ROI (benefit/investment)")


class InitiativeAnalysis(BaseModel):
    """Strategic initiative modeling output"""
    initiative_id: str = Field(..., description="Unique initiative ID")
    name: str = Field(..., description="Initiative name")
    category: str = Field(..., description="Category (M&A, product_launch, cost_reduction, etc.)")
    status: InitiativeStatus = Field(..., description="Current status")
    business_case_return: InitiativeROI = Field(..., description="Original business case ROI")
    current_return: InitiativeROI = Field(..., description="Current estimated return")
    variance_to_plan: float = Field(..., description="% variance from original business case")
    risk_factors: List[str] = Field(default_factory=list, description="Key risks")
    recommendation: Optional[str] = Field(None, description="Status update recommendation")


# ==================== REPORTING AGENT ====================

class ExecutiveSummary(BaseModel):
    """Executive summary section"""
    title: str
    content: str
    key_metrics: Dict[str, Any]


class InsightAndRecommendation(BaseModel):
    """A single insight or recommendation"""
    title: str = Field(..., description="Short title")
    description: str = Field(..., description="Detailed explanation")
    priority: str = Field(..., description="high/medium/low")
    action_owner: Optional[str] = Field(None, description="Who should own this action")


class FinancialReport(BaseModel):
    """Comprehensive financial report output"""
    company: str = Field(..., description="Portfolio company ID")
    period: str = Field(..., description="Period (YYYY-MM)")
    executive_summary: str = Field(..., description="High-level overview")
    key_insights: List[InsightAndRecommendation] = Field(default_factory=list)
    risks: List[InsightAndRecommendation] = Field(default_factory=list)
    recommendations: List[InsightAndRecommendation] = Field(default_factory=list)
    financial_metrics: Dict[str, float] = Field(default_factory=dict, description="Key financial metrics")
    generated_at: datetime = Field(default_factory=datetime.now)


# ==================== ORCHESTRATOR RESPONSE ====================

class OrchestrationResult(BaseModel):
    """Complete orchestration result from all agents"""
    company: str
    period: str
    revenue_analysis: Optional[RevenueAnalysis] = None
    expense_analysis: Optional[ExpenseAnalysis] = None
    kpi_analysis: Optional[KPIAnalysis] = None
    scenario_analysis: Optional[ScenarioAnalysis] = None
    variance_analysis: Optional[List[VarianceAnalysis]] = None
    initiative_analysis: Optional[List[InitiativeAnalysis]] = None
    benchmark_analysis: Optional[List[Dict[str, Any]]] = None
    budget_validation: Optional[List[Dict[str, Any]]] = None
    financial_report: Optional[FinancialReport] = None
    execution_time_ms: float = 0.0
    agents_executed: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
