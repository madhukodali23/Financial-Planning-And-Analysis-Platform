"""
Advanced Financial Models & Calculations

Provides sophisticated financial modeling including:
- Sensitivity analysis (tornado charts)
- Variance driver categorization (volume/price/mix/timing)
- Initiative ROI calculations (IRR, NPV, payback)
- Driver-based revenue/expense forecasting
- Scenario comparison and what-if analysis
"""

import logging
from typing import Dict, List, Tuple, Any, Optional
import numpy as np
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class SensitivityDriver(Enum):
    """Drivers for sensitivity analysis"""
    REVENUE_GROWTH = "revenue_growth"
    EXPENSE_GROWTH = "expense_growth"
    CUSTOMER_CHURN = "customer_churn"
    ASP_CHANGE = "asp_change"
    HEADCOUNT_GROWTH = "headcount_growth"


@dataclass
class SensitivityResult:
    """Result of sensitivity analysis"""
    driver: str
    base_case: float
    downside_case: float
    upside_case: float
    impact_range: float
    impact_percentage: float


@dataclass
class VarianceDrivers:
    """Categorized variance drivers"""
    volume_variance: float
    price_variance: float
    mix_variance: float
    timing_variance: float
    total_variance: float


class FinancialModels:
    """Advanced financial modeling methods"""

    @staticmethod
    def calculate_sensitivity_analysis(
        base_forecast: float,
        drivers: Dict[str, float],
        sensitivity_range: float = 0.10,
    ) -> List[SensitivityResult]:
        """
        Perform tornado/sensitivity analysis on forecast

        Args:
            base_forecast: Base case forecast value
            drivers: Dict of {driver_name: sensitivity_multiplier}
                     Higher multiplier = more sensitive to that driver
            sensitivity_range: Percentage range to test (default ±10%)

        Returns:
            List of SensitivityResult sorted by impact (largest first)
        """
        results = []

        for driver_name, sensitivity_mult in drivers.items():
            # Calculate impact of ±sensitivity_range change
            upside_case = base_forecast * (1 + sensitivity_range * sensitivity_mult)
            downside_case = base_forecast * (1 - sensitivity_range * sensitivity_mult)

            impact_range = upside_case - downside_case
            impact_pct = (impact_range / base_forecast * 100) if base_forecast != 0 else 0

            results.append(
                SensitivityResult(
                    driver=driver_name,
                    base_case=base_forecast,
                    upside_case=upside_case,
                    downside_case=downside_case,
                    impact_range=impact_range,
                    impact_percentage=impact_pct,
                )
            )

        # Sort by impact (largest first)
        results.sort(key=lambda x: abs(x.impact_range), reverse=True)
        return results

    @staticmethod
    def generate_tornado_chart_data(
        sensitivity_results: List[SensitivityResult],
    ) -> Dict[str, Any]:
        """
        Format sensitivity results for tornado chart visualization

        Returns:
            Dictionary with chart data ready for frontend rendering
        """
        chart_data = {
            "drivers": [],
            "base_case": sensitivity_results[0].base_case if sensitivity_results else 0,
            "ranges": [],
        }

        for result in sensitivity_results:
            chart_data["drivers"].append(result.driver)
            chart_data["ranges"].append(
                {
                    "low": result.downside_case,
                    "high": result.upside_case,
                    "range": result.impact_range,
                }
            )

        return chart_data

    @staticmethod
    def categorize_variance(
        actual: float,
        forecast: float,
        actual_volume: float,
        forecast_volume: float,
        actual_price: float,
        forecast_price: float,
    ) -> VarianceDrivers:
        """
        Decompose variance into volume, price, mix, and timing components

        Args:
            actual: Actual value
            forecast: Forecast value
            actual_volume: Actual unit volume
            forecast_volume: Forecast unit volume
            actual_price: Actual average price/unit
            forecast_price: Forecast average price/unit

        Returns:
            VarianceDrivers with categorized variance
        """
        total_variance = actual - forecast

        # Volume variance: (actual_volume - forecast_volume) × forecast_price
        volume_variance = (actual_volume - forecast_volume) * forecast_price if forecast_volume != 0 else 0

        # Price variance: (actual_price - forecast_price) × actual_volume
        price_variance = (actual_price - forecast_price) * actual_volume if actual_volume != 0 else 0

        # Mix variance: assume 0 for simplicity (would require product-level data)
        mix_variance = 0.0

        # Timing variance: residual
        timing_variance = total_variance - volume_variance - price_variance - mix_variance

        return VarianceDrivers(
            volume_variance=volume_variance,
            price_variance=price_variance,
            mix_variance=mix_variance,
            timing_variance=timing_variance,
            total_variance=total_variance,
        )

    @staticmethod
    def calculate_waterfall_data(
        starting_value: float,
        volume_impact: float,
        price_impact: float,
        mix_impact: float,
        timing_impact: float,
    ) -> List[Dict[str, Any]]:
        """
        Generate waterfall chart data for variance analysis

        Returns:
            List of waterfall segments for visualization
        """
        waterfall = []
        running_total = starting_value

        # Starting bar
        waterfall.append({
            "name": "Forecast",
            "value": starting_value,
            "type": "total",
        })

        # Add each driver
        for driver_name, driver_value in [
            ("Volume", volume_impact),
            ("Price", price_impact),
            ("Mix", mix_impact),
            ("Timing", timing_impact),
        ]:
            if driver_value != 0:
                waterfall.append({
                    "name": driver_name,
                    "value": driver_value,
                    "type": "relative",
                    "start": running_total,
                })
                running_total += driver_value

        # Ending bar
        waterfall.append({
            "name": "Actual",
            "value": running_total,
            "type": "total",
        })

        return waterfall

    @staticmethod
    def calculate_revenue_drivers(
        historical_volumes: List[float],
        historical_prices: List[float],
        forecast_period: int = 12,
    ) -> Dict[str, Any]:
        """
        Calculate revenue driver trends and forecast

        Args:
            historical_volumes: Historical unit volumes
            historical_prices: Historical unit prices
            forecast_period: Number of periods to forecast ahead

        Returns:
            Dictionary with driver projections
        """
        if len(historical_volumes) < 3:
            return {"volume_cagr": 0, "price_cagr": 0, "revenue_cagr": 0}

        # Calculate CAGR for volumes
        volume_cagr = (
            (historical_volumes[-1] / historical_volumes[0]) ** (1 / (len(historical_volumes) - 1)) - 1
        ) if historical_volumes[0] > 0 else 0

        # Calculate CAGR for prices
        price_cagr = (
            (historical_prices[-1] / historical_prices[0]) ** (1 / (len(historical_prices) - 1)) - 1
        ) if historical_prices[0] > 0 else 0

        # Combined revenue CAGR
        revenue_cagr = (1 + volume_cagr) * (1 + price_cagr) - 1

        # Project forward
        projected_volumes = [
            historical_volumes[-1] * ((1 + volume_cagr) ** month)
            for month in range(1, forecast_period + 1)
        ]
        projected_prices = [
            historical_prices[-1] * ((1 + price_cagr) ** month)
            for month in range(1, forecast_period + 1)
        ]
        projected_revenue = [v * p for v, p in zip(projected_volumes, projected_prices)]

        return {
            "volume_cagr": volume_cagr,
            "price_cagr": price_cagr,
            "revenue_cagr": revenue_cagr,
            "projected_volumes": projected_volumes,
            "projected_prices": projected_prices,
            "projected_revenue": projected_revenue,
        }

    @staticmethod
    def calculate_margin_bridge(
        base_revenue: float,
        base_cogs: float,
        base_opex: float,
        revenue_change: float,
        cogs_pct_change: float,
        opex_change: float,
    ) -> Dict[str, Any]:
        """
        Calculate P&L bridge showing margin impact

        Returns:
            Dictionary with P&L bridge components
        """
        # Starting state
        gross_margin_pct = (1 - (base_cogs / base_revenue)) if base_revenue > 0 else 0
        ebitda_margin_pct = ((base_revenue - base_cogs - base_opex) / base_revenue) if base_revenue > 0 else 0

        # Projected state
        new_revenue = base_revenue * (1 + revenue_change)
        new_cogs = base_cogs * (1 + cogs_pct_change) * (new_revenue / base_revenue) if base_revenue > 0 else 0
        new_opex = base_opex * (1 + opex_change)

        new_gross_margin_pct = (1 - (new_cogs / new_revenue)) if new_revenue > 0 else 0
        new_ebitda = new_revenue - new_cogs - new_opex
        new_ebitda_margin_pct = (new_ebitda / new_revenue) if new_revenue > 0 else 0

        return {
            "base": {
                "revenue": base_revenue,
                "cogs": base_cogs,
                "opex": base_opex,
                "ebitda": base_revenue - base_cogs - base_opex,
                "gross_margin_pct": gross_margin_pct,
                "ebitda_margin_pct": ebitda_margin_pct,
            },
            "projected": {
                "revenue": new_revenue,
                "cogs": new_cogs,
                "opex": new_opex,
                "ebitda": new_ebitda,
                "gross_margin_pct": new_gross_margin_pct,
                "ebitda_margin_pct": new_ebitda_margin_pct,
            },
            "improvements": {
                "revenue_growth": revenue_change * 100,
                "cogs_reduction": (1 - cogs_pct_change) * 100,
                "opex_growth": opex_change * 100,
                "ebitda_margin_improvement": (new_ebitda_margin_pct - ebitda_margin_pct) * 100,
            },
        }

    @staticmethod
    def calculate_cohort_analysis(
        cohort_data: List[Dict[str, Any]],
        time_periods: int = 12,
    ) -> Dict[str, Any]:
        """
        Analyze customer/revenue cohorts over time

        Args:
            cohort_data: List of {cohort_name, initial_customers, retention_rate, ...}
            time_periods: Number of periods to project

        Returns:
            Cohort analysis with retention curves
        """
        analysis = {"cohorts": {}}

        for cohort in cohort_data:
            cohort_name = cohort.get("name", "Unknown")
            initial = cohort.get("initial_customers", 0)
            retention = cohort.get("retention_rate", 0.9)

            retention_curve = [
                initial * (retention ** period)
                for period in range(time_periods + 1)
            ]

            analysis["cohorts"][cohort_name] = {
                "initial_customers": initial,
                "retention_rate": retention,
                "retention_curve": retention_curve,
                "final_customers": retention_curve[-1],
                "churn_pct": (1 - retention) * 100,
            }

        return analysis

    @staticmethod
    def scenario_comparison(
        base_case: Dict[str, float],
        upside_case: Dict[str, float],
        downside_case: Dict[str, float],
    ) -> Dict[str, Any]:
        """
        Compare multiple scenarios with variance analysis

        Returns:
            Comparison matrix with key metrics
        """
        return {
            "base": base_case,
            "upside": upside_case,
            "downside": downside_case,
            "upside_variance": {
                k: (upside_case.get(k, 0) - base_case.get(k, 0))
                for k in base_case.keys()
            },
            "downside_variance": {
                k: (downside_case.get(k, 0) - base_case.get(k, 0))
                for k in base_case.keys()
            },
            "range": {
                k: (upside_case.get(k, 0) - downside_case.get(k, 0))
                for k in base_case.keys()
            },
        }


# Convenience functions for direct import
def sensitivity_analysis(
    base_forecast: float,
    drivers: Dict[str, float],
    sensitivity_range: float = 0.10,
) -> List[SensitivityResult]:
    """Calculate sensitivity analysis"""
    return FinancialModels.calculate_sensitivity_analysis(base_forecast, drivers, sensitivity_range)


def tornado_chart_data(sensitivity_results: List[SensitivityResult]) -> Dict[str, Any]:
    """Generate tornado chart data"""
    return FinancialModels.generate_tornado_chart_data(sensitivity_results)


def categorize_variance(
    actual: float,
    forecast: float,
    actual_volume: float,
    forecast_volume: float,
    actual_price: float,
    forecast_price: float,
) -> VarianceDrivers:
    """Categorize variance into drivers"""
    return FinancialModels.categorize_variance(
        actual, forecast, actual_volume, forecast_volume, actual_price, forecast_price
    )
