import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import type { Benchmark } from "../types";

interface Props {
  benchmarks: Benchmark[];
}

export default function BenchmarksChart({ benchmarks }: Props) {
  const data = benchmarks.map((b) => {
    // For ratios/percentages (values < 10), show as percentages
    const isPercentage = Math.abs(b.industry_median) < 10;
    const format = (v: number) => isPercentage ? Number((v * 100).toFixed(1)) : Number(v.toFixed(0));
    return {
      name: b.metric.replace(/_/g, " "),
      "Company": format(b.company_value),
      "Industry Median": format(b.industry_median),
      "Top Quartile (P75)": format(b.industry_p75),
      position: b.position,
      isPercentage,
    };
  });

  return (
    <div className="card">
      <div className="card-header">
        Market Benchmarks
        <span
          style={{ marginLeft: "auto", fontSize: 11, color: "#8896b0", fontWeight: 400 }}
        >
          Industry vs Top Quartile
        </span>
      </div>
      <div className="card-body" style={{ padding: "16px 8px 8px 8px" }}>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart
            data={data}
            margin={{ top: 5, right: 20, left: 0, bottom: 70 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#2d3a52" />
            <XAxis
              dataKey="name"
              tick={{ fill: "#8896b0", fontSize: 11 }}
              angle={-35}
              textAnchor="end"
              interval={0}
            />
            <YAxis
              tick={{ fill: "#8896b0", fontSize: 11 }}
              tickFormatter={(v: number) => `${v}%`}
            />
            <Tooltip
              contentStyle={{
                background: "#1a2235",
                border: "1px solid #2d3a52",
                borderRadius: 8,
                color: "#e8edf5",
              }}
              formatter={(value) => [`${value}%`]}
            />
            <Legend
              wrapperStyle={{ color: "#8896b0", fontSize: 12, paddingTop: 8 }}
            />
            <Bar
              dataKey="Company"
              fill="#fbbf24"
              radius={[4, 4, 0, 0]}
            />
            <Bar
              dataKey="Industry Median"
              fill="#4f7ef7"
              radius={[4, 4, 0, 0]}
            />
            <Bar
              dataKey="Top Quartile (P75)"
              fill="#10b981"
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
