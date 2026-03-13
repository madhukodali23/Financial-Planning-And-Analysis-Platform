from statistics import mean, pstdev
from typing import Any, Dict, List, Optional

from fastapi import APIRouter
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.agents.orchestrator_agent import run_orchestrator
from app.database.db import SessionLocal
from app.models.financial_record import FinancialRecord
from app.models.kpi_record import KPIRecord
from app.services.driver_data import get_driver_growth_rate, get_latest_driver_value
from app.services.financial_validation import run_financial_validations

router = APIRouter()

PORTFOLIO_COMPANIES = [
    "cloudcrm_inc",
    "ecommerce_logistics",
    "fintech_payments",
    "healthcaretech",
    "manufacturetech_co",
    "industrial_services",
]

HEALTH_WEIGHTS = {
    "ebitda_margin": 0.40,
    "revenue_growth": 0.25,
    "kpi_variance": 0.20,
    "downside_risk": 0.15,
}


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(value, upper))


def _safe_mean(values: List[float]) -> float:
    if not values:
        return 0.0
    return float(mean(values))


def _get_metric_history(db: Session, company: str, metric: str, limit: int = 24) -> List[float]:
    records = (
        db.query(FinancialRecord)
        .filter(
            FinancialRecord.company == company,
            FinancialRecord.metric == metric,
        )
        .order_by(FinancialRecord.period.desc())
        .limit(limit)
        .all()
    )
    return [r.value for r in reversed(records)]


def _get_latest_metric(db: Session, company: str, metric: str) -> float:
    record = (
        db.query(FinancialRecord)
        .filter(
            FinancialRecord.company == company,
            FinancialRecord.metric == metric,
        )
        .order_by(FinancialRecord.period.desc())
        .first()
    )
    return float(record.value) if record else 0.0


def _calculate_actual_ebitda(db: Session, company: str, revenue_value: float) -> float:
    sales_marketing = _get_latest_metric(db, company, "sales_marketing")
    rd = _get_latest_metric(db, company, "rd")
    ga = _get_latest_metric(db, company, "ga")

    operating_expense = sales_marketing + rd + ga
    if revenue_value > 0 and operating_expense > 0:
        return revenue_value - operating_expense

    return _get_latest_metric(db, company, "ebitda")


def _compute_revenue_growth(revenue_history: List[float]) -> float:
    if len(revenue_history) >= 24:
        current_12m = sum(revenue_history[-12:])
        previous_12m = sum(revenue_history[-24:-12])
        if previous_12m > 0:
            return (current_12m - previous_12m) / previous_12m
    if len(revenue_history) >= 2 and revenue_history[-2] > 0:
        return (revenue_history[-1] - revenue_history[-2]) / revenue_history[-2]
    return 0.0


def _get_latest_kpi_variances(db: Session, company: str) -> List[float]:
    records = (
        db.query(KPIRecord)
        .filter(KPIRecord.company == company)
        .order_by(KPIRecord.period.desc())
        .all()
    )

    latest_by_kpi: Dict[str, KPIRecord] = {}
    for record in records:
        if record.kpi_name not in latest_by_kpi:
            latest_by_kpi[record.kpi_name] = record

    variances: List[float] = []
    for record in latest_by_kpi.values():
        if record.target and record.target != 0:
            variances.append(((record.value - record.target) / record.target) * 100)

    return variances


def _calculate_downside_risk(revenue_history: List[float]) -> float:
    if len(revenue_history) < 6:
        return 0.35

    recent = revenue_history[-12:] if len(revenue_history) >= 12 else revenue_history
    avg_revenue = _safe_mean(recent)
    if avg_revenue <= 0:
        return 0.5

    volatility = pstdev(recent) / avg_revenue
    return _clamp(volatility / 0.35, 0.0, 1.0)


def _calculate_health_score(
    revenue_history: List[float],
    latest_revenue: float,
    latest_ebitda: float,
    kpi_variances: List[float],
    downside_risk: float,
) -> Dict[str, float]:
    ebitda_margin = (latest_ebitda / latest_revenue) if latest_revenue > 0 else 0.0
    revenue_growth = _compute_revenue_growth(revenue_history)
    avg_abs_kpi_variance = _safe_mean([abs(v) for v in kpi_variances]) if kpi_variances else 0.0

    ebitda_margin_score = _clamp(((ebitda_margin + 0.20) / 0.50) * 100, 0.0, 100.0)
    revenue_growth_score = _clamp(((revenue_growth + 0.20) / 0.60) * 100, 0.0, 100.0)
    kpi_variance_score = _clamp(100.0 - (avg_abs_kpi_variance / 15.0) * 100.0, 0.0, 100.0)
    downside_risk_score = _clamp((1.0 - downside_risk) * 100.0, 0.0, 100.0)

    weighted_score = (
        ebitda_margin_score * HEALTH_WEIGHTS["ebitda_margin"]
        + revenue_growth_score * HEALTH_WEIGHTS["revenue_growth"]
        + kpi_variance_score * HEALTH_WEIGHTS["kpi_variance"]
        + downside_risk_score * HEALTH_WEIGHTS["downside_risk"]
    )

    return {
        "score": round(_clamp(weighted_score, 0.0, 100.0), 1),
        "ebitda_margin": round(ebitda_margin, 4),
        "revenue_growth": round(revenue_growth, 4),
        "avg_abs_kpi_variance": round(avg_abs_kpi_variance, 2),
        "downside_risk": round(downside_risk, 4),
        "component_scores": {
            "ebitda_margin": round(ebitda_margin_score, 1),
            "revenue_growth": round(revenue_growth_score, 1),
            "kpi_variance": round(kpi_variance_score, 1),
            "downside_risk": round(downside_risk_score, 1),
        },
    }


def _build_agent_explainability(result: Any) -> Dict[str, Dict[str, Any]]:
    revenue_drivers = [d.name for d in result.revenue_analysis.key_drivers] if result.revenue_analysis else []
    scenario_base_prob = None
    if result.scenario_analysis and result.scenario_analysis.scenarios:
        for scenario in result.scenario_analysis.scenarios:
            if str(getattr(scenario.scenario_type, "value", scenario.scenario_type)) == "base":
                scenario_base_prob = scenario.probability_weight
                break

    return {
        "Revenue Forecasting": {
            "reasoning_summary": result.revenue_analysis.trend_description if result.revenue_analysis else "Unavailable",
            "confidence_score": float(result.revenue_analysis.confidence) if result.revenue_analysis else 0.0,
            "key_drivers": revenue_drivers,
        },
        "Expense Agent": {
            "reasoning_summary": "Expense model combines historical components with fixed-variable structure." if result.expense_analysis else "Unavailable",
            "confidence_score": 0.72 if result.expense_analysis else 0.0,
            "key_drivers": [c.category for c in (result.expense_analysis.components if result.expense_analysis else [])[:4]],
        },
        "KPI Tracking": {
            "reasoning_summary": "KPI status uses absolute variance thresholds: On track <3%, Watch 3-7%, Warning >7%.",
            "confidence_score": 0.80 if result.kpi_analysis else 0.0,
            "key_drivers": [a.kpi_name for a in (result.kpi_analysis.alerts if result.kpi_analysis else [])[:5]],
        },
        "Scenario Modeling": {
            "reasoning_summary": result.scenario_analysis.recommendation if result.scenario_analysis else "Unavailable",
            "confidence_score": float(scenario_base_prob) if scenario_base_prob is not None else 0.0,
            "key_drivers": (
                result.scenario_analysis.scenarios[0].key_drivers
                if result.scenario_analysis and result.scenario_analysis.scenarios
                else []
            ),
        },
        "Variance Explanation": {
            "reasoning_summary": result.variance_analysis[0].explanation if result.variance_analysis else "Unavailable",
            "confidence_score": 0.70 if result.variance_analysis else 0.0,
            "key_drivers": [
                str(getattr(d.category, "value", d.category))
                for d in (result.variance_analysis[0].drivers if result.variance_analysis else [])
            ],
        },
        "Budget Builder": {
            "reasoning_summary": "Budget validation highlights material variance threshold breaches.",
            "confidence_score": 0.78 if result.budget_validation is not None else 0.0,
            "key_drivers": [a.get("category", "") for a in (result.budget_validation or [])[:4]],
        },
        "Initiative Tracker": {
            "reasoning_summary": "Initiative ROI and risk factors drive recommendations.",
            "confidence_score": 0.74 if result.initiative_analysis else 0.0,
            "key_drivers": [i.name for i in (result.initiative_analysis or [])[:3]],
        },
        "Benchmark": {
            "reasoning_summary": "Benchmark positioning compares company metrics against industry ranges.",
            "confidence_score": 0.77 if result.benchmark_analysis is not None else 0.0,
            "key_drivers": [b.get("metric", "") for b in (result.benchmark_analysis or [])[:4]],
        },
        "Reporting": {
            "reasoning_summary": result.financial_report.executive_summary if result.financial_report else "Unavailable",
            "confidence_score": 0.82 if result.financial_report else 0.0,
            "key_drivers": [i.title for i in (result.financial_report.key_insights if result.financial_report else [])[:3]],
        },
    }


@router.get("/analysis/{company}")
def run_analysis(company: str):
    result = run_orchestrator(company)
    if not result:
        return {"error": "Analysis failed - API quota exceeded or service error. Please try again later."}

    db = SessionLocal()
    revenue_history = _get_metric_history(db, company, "revenue", limit=36)
    latest_revenue = revenue_history[-1] if revenue_history else 0.0
    actual_ebitda = _calculate_actual_ebitda(db, company, latest_revenue)

    employees_from_driver = get_latest_driver_value(company, "employees_total")
    employee_growth_pct = get_driver_growth_rate(company, "employees_total", lookback_periods=12) * 100
    employees_total = int(round(employees_from_driver)) if employees_from_driver is not None else int(_get_latest_metric(db, company, "employees_total"))
    db.close()

    errors = []
    agents_executed = []

    if result.revenue_analysis:
        agents_executed.append("Revenue Forecasting")
    else:
        errors.append("Revenue forecast unavailable - API limit exceeded")

    if result.expense_analysis:
        agents_executed.append("Expense Agent")
    else:
        errors.append("Expense forecast unavailable - API limit exceeded")

    if result.kpi_analysis:
        agents_executed.append("KPI Tracking")

    if result.scenario_analysis:
        agents_executed.append("Scenario Modeling")
    else:
        errors.append("Scenario analysis unavailable - API limit exceeded")

    if result.variance_analysis:
        agents_executed.append("Variance Explanation")

    if result.initiative_analysis:
        agents_executed.append("Initiative Tracker")
    else:
        errors.append("Initiative analysis unavailable - API limit exceeded")

    if result.financial_report:
        agents_executed.append("Reporting")
    else:
        errors.append("Financial report unavailable - API limit exceeded")

    if result.benchmark_analysis is not None:
        agents_executed.append("Benchmark")
    else:
        errors.append("Benchmark analysis unavailable")

    if result.budget_validation is not None:
        agents_executed.append("Budget Builder")
    else:
        errors.append("Budget validation unavailable")

    scenario_data = None
    if result.scenario_analysis:
        scenario_data = {
            "company": result.scenario_analysis.company,
            "recommendation": result.scenario_analysis.recommendation,
            "label": "Projected Financials",
            "sensitivity_analysis": result.scenario_analysis.sensitivity_analysis,
            "scenarios": [
                {
                    "scenario_type": s.scenario_type.value if hasattr(s.scenario_type, "value") else s.scenario_type,
                    "revenue_projection": s.revenue_projection,
                    "expense_projection": s.expense_projection,
                    "ebitda_projection": s.ebitda_projection,
                    "probability_weight": s.probability_weight,
                    "assumptions": [
                        {
                            "category": a.category,
                            "base_case": a.base_case,
                            "assumption_value": a.assumption_value,
                            "impact": a.impact,
                        }
                        for a in s.assumptions
                    ],
                    "key_drivers": s.key_drivers,
                }
                for s in result.scenario_analysis.scenarios
            ],
        }

    initiatives_data = []
    if result.initiative_analysis:
        for init in result.initiative_analysis:
            initiatives_data.append(
                {
                    "initiative_id": init.initiative_id,
                    "name": init.name,
                    "category": init.category,
                    "status": init.status.value if hasattr(init.status, "value") else init.status,
                    "business_case_return": {
                        "investment_required": init.business_case_return.investment_required,
                        "annual_revenue_impact": init.business_case_return.annual_revenue_impact,
                        "annual_cost_savings": init.business_case_return.annual_cost_savings,
                        "roi_percentage": init.business_case_return.roi_percentage,
                        "payback_months": init.business_case_return.payback_months,
                    },
                    "current_return": {
                        "investment_required": init.current_return.investment_required,
                        "annual_revenue_impact": init.current_return.annual_revenue_impact,
                        "annual_cost_savings": init.current_return.annual_cost_savings,
                        "roi_percentage": init.current_return.roi_percentage,
                        "payback_months": init.current_return.payback_months,
                    },
                    "variance_to_plan": init.variance_to_plan,
                    "risk_factors": init.risk_factors,
                    "recommendation": init.recommendation,
                }
            )

    variance_data = []
    if result.variance_analysis:
        for variance in result.variance_analysis:
            variance_data.append(
                {
                    "metric": variance.metric,
                    "actual": variance.actual,
                    "forecast": variance.forecast,
                    "variance_amount": variance.variance_amount,
                    "variance_pct": variance.variance_pct,
                    "materiality": variance.materiality,
                    "explanation": variance.explanation,
                    "recommended_action": variance.recommended_action,
                    "drivers": [
                        {
                            "category": driver.category.value if hasattr(driver.category, "value") else driver.category,
                            "amount": driver.amount,
                            "percentage": driver.percentage,
                            "explanation": driver.explanation,
                        }
                        for driver in variance.drivers
                    ],
                }
            )

    report_data = None
    if result.financial_report:
        report_data = {
            "summary": result.financial_report.executive_summary,
            "key_insights": [
                {"title": insight.title, "description": insight.description, "priority": insight.priority}
                for insight in result.financial_report.key_insights
            ],
            "risks": [
                {"title": risk.title, "description": risk.description, "priority": risk.priority}
                for risk in result.financial_report.risks
            ],
            "recommendations": [
                {
                    "title": recommendation.title,
                    "description": recommendation.description,
                    "priority": recommendation.priority,
                }
                for recommendation in result.financial_report.recommendations
            ],
            "financial_metrics": result.financial_report.financial_metrics,
        }

    forecast_ebitda = None
    if result.revenue_analysis and result.expense_analysis:
        forecast_ebitda = result.revenue_analysis.forecast_base - result.expense_analysis.forecast_next_month

    validation_alerts = run_financial_validations(
        company=company,
        revenue_history=revenue_history,
        revenue_latest=latest_revenue,
        ebitda_latest=actual_ebitda,
        budget_alerts=result.budget_validation or [],
    )

    response = {
        "company": result.company,
        "financials": {
            "revenue_forecast": str(result.revenue_analysis.forecast_base) if result.revenue_analysis else None,
            "revenue_analysis": {
                "forecast_base": result.revenue_analysis.forecast_base,
                "forecast_upside": result.revenue_analysis.forecast_upside,
                "forecast_downside": result.revenue_analysis.forecast_downside,
                "trend_description": result.revenue_analysis.trend_description,
                "confidence": result.revenue_analysis.confidence,
                "year_over_year_growth": result.revenue_analysis.year_over_year_growth,
            }
            if result.revenue_analysis
            else None,
            "expense_forecast": {
                "average_expense": result.expense_analysis.average_expense_last_12m if result.expense_analysis else None,
                "forecast_next_month": result.expense_analysis.forecast_next_month if result.expense_analysis else None,
                "total_operating_expense": result.expense_analysis.total_operating_expense if result.expense_analysis else None,
            }
            if result.expense_analysis
            else None,
            "actual_ebitda": actual_ebitda,
            "forecast_ebitda": forecast_ebitda,
            "employees_total": employees_total,
            "employee_growth_pct": employee_growth_pct,
            "units": "USD",
        },
        "alerts": {
            "kpi_alerts": [
                {
                    "kpi_name": alert.kpi_name,
                    "actual_value": alert.actual_value,
                    "target_value": alert.target_value,
                    "variance_pct": alert.variance_pct,
                    "severity": alert.severity,
                    "trend": alert.trend,
                    "peer_percentile": alert.peer_percentile,
                    "recommendation": alert.recommendation,
                }
                for alert in (result.kpi_analysis.alerts if result.kpi_analysis else [])
            ],
            "budget_alerts": [
                {
                    "department": alert.get("category", ""),
                    "company": alert.get("company", result.company),
                    "issue": f"Overspend {alert.get('variance_percent', 0):.1f}% (${alert.get('variance', 0):,.0f})",
                }
                for alert in (result.budget_validation or [])
            ],
            "validation_alerts": validation_alerts,
        },
        "analysis": {
            "scenarios": scenario_data,
            "variance": variance_data,
        },
        "strategic": {
            "initiatives": initiatives_data,
            "benchmarks": result.benchmark_analysis or [],
        },
        "insights": {
            "insight": "Analysis complete" if not errors else f"Partial analysis - {len(errors)} components unavailable",
            "report": report_data
            or {
                "summary": None,
                "key_insights": [],
                "risks": [],
                "recommendations": [],
            },
        },
        "agent_explainability": _build_agent_explainability(result),
        "agents_executed": agents_executed,
        "errors": errors if errors else None,
    }

    return response


@router.get("/portfolio/summary")
def get_portfolio_summary():
    db = SessionLocal()

    try:
        summary = {
            "total_revenue": 0.0,
            "total_ebitda": 0.0,
            "total_employees": 0,
            "companies_on_track": 0,
            "total_companies": len(PORTFOLIO_COMPANIES),
            "company_metrics": [],
        }

        for company in PORTFOLIO_COMPANIES:
            revenue_history = _get_metric_history(db, company, "revenue", limit=36)
            latest_revenue = revenue_history[-1] if revenue_history else 0.0
            latest_ebitda = _calculate_actual_ebitda(db, company, latest_revenue)

            employees_from_driver = get_latest_driver_value(company, "employees_total")
            company_employees = int(round(employees_from_driver)) if employees_from_driver is not None else int(_get_latest_metric(db, company, "employees_total"))
            employee_growth_pct = get_driver_growth_rate(company, "employees_total", lookback_periods=12) * 100

            kpi_variances = _get_latest_kpi_variances(db, company)
            downside_risk = _calculate_downside_risk(revenue_history)
            health = _calculate_health_score(
                revenue_history=revenue_history,
                latest_revenue=latest_revenue,
                latest_ebitda=latest_ebitda,
                kpi_variances=kpi_variances,
                downside_risk=downside_risk,
            )

            summary["total_revenue"] += latest_revenue
            summary["total_ebitda"] += latest_ebitda
            summary["total_employees"] += company_employees
            if health["score"] > 60:
                summary["companies_on_track"] += 1

            summary["company_metrics"].append(
                {
                    "company": company,
                    "revenue": latest_revenue,
                    "actual_ebitda": latest_ebitda,
                    "employees": company_employees,
                    "employee_growth_pct": round(employee_growth_pct, 2),
                    "health_score": health["score"],
                    "on_track": health["score"] > 60,
                    "kpi_alerts": len([v for v in kpi_variances if abs(v) >= 3]),
                    "score_components": health["component_scores"],
                    "revenue_growth": health["revenue_growth"],
                    "ebitda_margin": health["ebitda_margin"],
                    "downside_risk": health["downside_risk"],
                }
            )

        monthly_revenue = (
            db.query(
                FinancialRecord.period,
                func.sum(FinancialRecord.value).label("total"),
            )
            .filter(FinancialRecord.metric == "revenue")
            .group_by(FinancialRecord.period)
            .order_by(FinancialRecord.period)
            .all()
        )

        seasonality_buckets: Dict[str, List[float]] = {}
        for row in monthly_revenue:
            month_key = row.period[-2:]
            seasonality_buckets.setdefault(month_key, []).append(float(row.total))

        seasonality_factor = {
            month: (_safe_mean(values) / _safe_mean([float(r.total) for r in monthly_revenue]))
            if _safe_mean([float(r.total) for r in monthly_revenue]) > 0
            else 1.0
            for month, values in seasonality_buckets.items()
        }

        revenue_chart_data = []
        values = [float(row.total) for row in monthly_revenue]
        for i, row in enumerate(monthly_revenue):
            actual = float(row.total)
            window = values[max(0, i - 2): i + 1]
            budget = _safe_mean(window)

            trend_base_idx = max(0, i - 5)
            trend_denominator = max(1, i - trend_base_idx)
            trend = (values[i] - values[trend_base_idx]) / trend_denominator
            month_factor = seasonality_factor.get(row.period[-2:], 1.0)
            forecast = max(budget + trend + (budget * (month_factor - 1.0) * 0.2), 0.0)

            revenue_chart_data.append(
                {
                    "month": row.period,
                    "actual": round(actual, 0),
                    "budget": round(budget, 0),
                    "forecast": round(forecast, 0),
                }
            )

        summary["revenue_chart_data"] = revenue_chart_data
        summary["portfolio_health"] = summary["companies_on_track"]

        db.close()
        return summary

    except Exception as error:
        db.close()
        return {"error": str(error)}


@router.get("/portfolio/health")
def get_portfolio_health():
    summary = get_portfolio_summary()
    if "error" in summary:
        return summary

    company_metrics = summary.get("company_metrics", [])
    return {
        "companies_on_track": len([c for c in company_metrics if c.get("health_score", 0) > 60]),
        "companies_at_risk": len([c for c in company_metrics if 40 < c.get("health_score", 0) <= 60]),
        "companies_critical": len([c for c in company_metrics if c.get("health_score", 0) <= 40]),
        "portfolio_health": summary.get("companies_on_track", 0),
    }


@router.get("/portfolio/trends")
def get_portfolio_trends():
    db = SessionLocal()

    try:
        company_labels = {
            "cloudcrm_inc": "CloudCRM",
            "ecommerce_logistics": "E-Commerce",
            "fintech_payments": "Fintech",
            "healthcaretech": "Healthcare",
            "manufacturetech_co": "Manufacture",
            "industrial_services": "Industrial",
        }

        records = (
            db.query(FinancialRecord)
            .filter(
                FinancialRecord.metric.in_(["revenue", "ebitda"]),
                FinancialRecord.company.in_(PORTFOLIO_COMPANIES),
            )
            .order_by(FinancialRecord.period)
            .all()
        )

        months: Dict[str, Dict[str, Any]] = {}
        for record in records:
            if record.period not in months:
                months[record.period] = {"month": record.period}
            label = company_labels.get(record.company, record.company)
            key = f"{label}_{record.metric}"
            months[record.period][key] = round(record.value, 0)

        trend_data = list(months.values())

        db.close()
        return {
            "companies": [company_labels[c] for c in PORTFOLIO_COMPANIES],
            "metrics": ["revenue", "ebitda"],
            "data": trend_data,
        }

    except Exception as error:
        db.close()
        return {"error": str(error)}


@router.get("/health")
def health_check():
    return {"status": "ok", "message": "FP&A AI Platform running"}
