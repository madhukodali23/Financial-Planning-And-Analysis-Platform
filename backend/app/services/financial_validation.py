from typing import Any, Dict, List


def validate_revenue_growth_bounds(
    company: str,
    revenue_history: List[float],
    max_yoy_growth: float = 2.0,
) -> List[Dict[str, Any]]:
    alerts: List[Dict[str, Any]] = []

    if len(revenue_history) < 24:
        return alerts

    current_12m = sum(revenue_history[-12:])
    previous_12m = sum(revenue_history[-24:-12])

    if previous_12m <= 0:
        return alerts

    yoy_growth = (current_12m - previous_12m) / previous_12m
    if yoy_growth > max_yoy_growth:
        alerts.append(
            {
                "type": "revenue_growth_bound",
                "company": company,
                "severity": "warning",
                "message": f"Revenue growth {yoy_growth * 100:.1f}% exceeds {max_yoy_growth * 100:.0f}% YoY bound",
                "actual": yoy_growth,
                "threshold": max_yoy_growth,
            }
        )

    return alerts


def validate_ebitda_margin_range(
    company: str,
    revenue: float,
    ebitda: float,
    min_margin: float = -0.60,
    max_margin: float = 0.60,
) -> List[Dict[str, Any]]:
    alerts: List[Dict[str, Any]] = []

    if revenue <= 0:
        return alerts

    margin = ebitda / revenue
    if margin < min_margin or margin > max_margin:
        alerts.append(
            {
                "type": "ebitda_margin_range",
                "company": company,
                "severity": "warning",
                "message": (
                    f"EBITDA margin {margin * 100:.1f}% outside expected range "
                    f"[{min_margin * 100:.0f}%, {max_margin * 100:.0f}%]"
                ),
                "actual": margin,
                "min_threshold": min_margin,
                "max_threshold": max_margin,
            }
        )

    return alerts


def validate_budget_variance_threshold(
    company: str,
    budget_alerts: List[Dict[str, Any]],
    threshold_pct: float = 10.0,
) -> List[Dict[str, Any]]:
    alerts: List[Dict[str, Any]] = []

    for alert in budget_alerts or []:
        variance_pct = float(alert.get("variance_percent", 0.0) or 0.0)
        if abs(variance_pct) >= threshold_pct:
            alerts.append(
                {
                    "type": "budget_variance_threshold",
                    "company": company,
                    "severity": "warning" if abs(variance_pct) < threshold_pct * 1.5 else "critical",
                    "category": alert.get("category"),
                    "message": f"Budget variance {variance_pct:.1f}% exceeds {threshold_pct:.1f}% threshold",
                    "actual": variance_pct,
                    "threshold": threshold_pct,
                }
            )

    return alerts


def run_financial_validations(
    company: str,
    revenue_history: List[float],
    revenue_latest: float,
    ebitda_latest: float,
    budget_alerts: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    alerts: List[Dict[str, Any]] = []
    alerts.extend(validate_revenue_growth_bounds(company, revenue_history))
    alerts.extend(validate_ebitda_margin_range(company, revenue_latest, ebitda_latest))
    alerts.extend(validate_budget_variance_threshold(company, budget_alerts))
    return alerts