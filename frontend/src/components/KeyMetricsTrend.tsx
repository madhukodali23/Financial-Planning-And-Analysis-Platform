import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { formatCurrencyMillions } from "../utils/financial";

const COLORS = [
  "#4f7ef7",
  "#10b981",
  "#f59e0b",
  "#ef4444",
  "#8b5cf6",
  "#ec4899",
];

interface KeyMetricsTrendProps {
  trendData: {
    companies: string[];
    metrics: string[];
    data: Record<string, unknown>[];
  } | null;
  isLoading?: boolean;
}

export default function KeyMetricsTrend({ trendData, isLoading = false }: KeyMetricsTrendProps) {
  if (isLoading) {
    return (
      <div
        style={{
          backgroundColor: "#0f1117",
          border: "1px solid #2d3142",
          borderRadius: "8px",
          padding: "20px",
          minHeight: "350px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "#8896b0",
        }}
      >
        Loading trend data...
      </div>
    );
  }

  if (!trendData || trendData.data.length === 0) {
    return (
      <div
        style={{
          backgroundColor: "#0f1117",
          border: "1px solid #2d3142",
          borderRadius: "8px",
          padding: "20px",
          minHeight: "350px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "#8896b0",
        }}
      >
        No trend data available. Make sure the backend is running.
      </div>
    );
  }

  const { companies, data } = trendData;

  // Build revenue line keys per company (e.g. "CloudCRM_revenue")
  const revenueKeys = companies.map((c) => `${c}_revenue`);

  return (
    <div
      style={{
        backgroundColor: "#0f1117",
        border: "1px solid #2d3142",
        borderRadius: "8px",
        padding: "20px",
      }}
    >
      <div style={{ marginBottom: "16px" }}>
        <div style={{ fontSize: "14px", fontWeight: "bold", color: "#e0e0e0" }}>
          Revenue Trends by Company
        </div>
        <div style={{ fontSize: "11px", color: "#8896b0" }}>
          Monthly revenue across portfolio companies
        </div>
      </div>

      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#2d3a52" />
          <XAxis
            dataKey="month"
            tick={{ fill: "#8896b0", fontSize: 10 }}
            interval="preserveStartEnd"
          />
          <YAxis
            tick={{ fill: "#8896b0", fontSize: 10 }}
            tickFormatter={(v: number) => formatCurrencyMillions(v)}
          />
          <Tooltip
            contentStyle={{
              background: "#1a2235",
              border: "1px solid #2d3a52",
              borderRadius: 8,
              color: "#e8edf5",
              fontSize: 11,
            }}
            formatter={(value) => [
              formatCurrencyMillions(Number(value), 2),
            ]}
            labelStyle={{ color: "#8896b0" }}
          />
          <Legend
            wrapperStyle={{ color: "#8896b0", fontSize: 11, paddingTop: 8 }}
          />
          {revenueKeys.map((key, i) => (
            <Line
              key={key}
              type="monotone"
              dataKey={key}
              name={companies[i]}
              stroke={COLORS[i % COLORS.length]}
              strokeWidth={2}
              dot={false}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}