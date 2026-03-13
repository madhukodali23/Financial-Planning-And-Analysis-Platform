import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts";
import StatCard from "./StatCard";
import { formatCurrencyMillions, formatInteger, formatPercent } from "../utils/financial";

interface PortfolioData {
  totalRevenue: number;
  totalEbitda: number;
  totalEmployees: number;
  portfolioHealth: number;
  revenueChartData: Array<{
    month: string;
    actual: number;
    budget: number;
    forecast: number;
  }>;
}

interface PortfolioOverviewProps {
  data?: PortfolioData;
  isLoading?: boolean;
}

export default function PortfolioOverview({ data, isLoading = false }: PortfolioOverviewProps) {
  if (isLoading) {
    return (
      <div style={{ color: "#8896b0", padding: "20px" }}>
        Loading portfolio data...
      </div>
    );
  }

  if (!data) {
    return (
      <div style={{ color: "#8896b0", padding: "20px" }}>
        Portfolio overview data not available. Make sure the backend is running.
      </div>
    );
  }
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
      {/* Stat Cards Grid */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
          gap: "16px",
        }}
      >
        <StatCard
          title="Total Revenue"
          value={formatCurrencyMillions(data.totalRevenue)}
          label="6 companies"
          icon=""
          color="blue"
        />
        <StatCard
          title="Total EBITDA"
          value={formatCurrencyMillions(data.totalEbitda)}
          label={`${formatPercent(data.totalRevenue > 0 ? (data.totalEbitda / data.totalRevenue) * 100 : 0)} margin`}
          icon=""
          color="purple"
        />
        <StatCard
          title="Total Employees"
          value={formatInteger(data.totalEmployees)}
          label="All companies"
          icon=""
          color="green"
        />
        <StatCard
          title="Portfolio Health"
          value={`${data.portfolioHealth}/6`}
          label="On track"
          icon=""
          color={data.portfolioHealth >= 5 ? "green" : data.portfolioHealth >= 3 ? "amber" : "red"}
        />
      </div>

      {/* Revenue Chart Section */}
      <div
        style={{
          backgroundColor: "#0f1117",
          border: "1px solid #2d3142",
          borderRadius: "8px",
          padding: "20px",
        }}
      >
        {/* Chart Header */}
        <div style={{ marginBottom: "20px" }}>
          <div style={{ fontSize: "14px", fontWeight: "bold", color: "#e0e0e0" }}>
             Portfolio Revenue – Actual vs Budget vs Forecast
          </div>
          <div style={{ fontSize: "11px", color: "#8896b0" }}>
            12-month trailing & 12-month forward projection
          </div>
        </div>

        {/* Chart */}
        {isLoading ? (
          <div
            style={{
              height: "300px",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#8896b0",
            }}
          >
            Loading chart data...
          </div>
        ) : data.revenueChartData && data.revenueChartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={data.revenueChartData}>
              <defs>
                <linearGradient id="colorActual" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorBudget" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorForecast" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ec4899" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#ec4899" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#2d3142" />
              <XAxis dataKey="month" stroke="#8896b0" />
              <YAxis stroke="#8896b0" tickFormatter={(value: number) => formatCurrencyMillions(value)} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1a1d2e",
                  border: "1px solid #2d3142",
                  borderRadius: "6px",
                  color: "#e0e0e0",
                }}
                formatter={(value) => formatCurrencyMillions(Number(value ?? 0), 2)}
              />
              <Legend />
              <Area
                type="monotone"
                dataKey="actual"
                stroke="#3b82f6"
                fillOpacity={1}
                fill="url(#colorActual)"
                name="Actual"
              />
              <Area
                type="monotone"
                dataKey="budget"
                stroke="#8b5cf6"
                fillOpacity={1}
                fill="url(#colorBudget)"
                name="Budget"
              />
              <Area
                type="monotone"
                dataKey="forecast"
                stroke="#ec4899"
                fillOpacity={1}
                fill="url(#colorForecast)"
                name="Forecast"
              />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div
            style={{
              height: "300px",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#8896b0",
            }}
          >
            Historical chart data not available yet. Run analysis for detailed metrics.
          </div>
        )}
      </div>
    </div>
  );
}
