interface StatCardProps {
  title: string;
  value: string;
  label: string;
  icon: string;
  color?: "blue" | "green" | "red" | "amber" | "purple";
  trend?: { direction: "up" | "down"; percentage: number };
  onClick?: () => void;
}

const colorMap = {
  blue: { bg: "rgba(59, 130, 246, 0.1)", border: "#3b82f6", text: "#60a5fa" },
  green: { bg: "rgba(16, 185, 129, 0.1)", border: "#10b981", text: "#86efac" },
  red: { bg: "rgba(239, 68, 68, 0.1)", border: "#ef4444", text: "#f87171" },
  amber: { bg: "rgba(245, 158, 11, 0.1)", border: "#f59e0b", text: "#fbbf24" },
  purple: { bg: "rgba(139, 92, 246, 0.1)", border: "#8b5cf6", text: "#c4b5fd" },
};

export default function StatCard({
  title,
  value,
  label,
  icon,
  color = "blue",
  trend,
  onClick
}: StatCardProps) {
  const colorStyle = colorMap[color];

  return (
    <div
      className="stat-card"
      style={{
        background: `linear-gradient(135deg, var(--bg-tertiary) 0%, rgba(26, 29, 46, 0.7) 100%)`,
        borderLeft: `4px solid ${colorStyle.border}`,
        cursor: onClick ? "pointer" : "default",
      }}
      onClick={onClick}
    >
      {/* Header with icon and trend */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "16px" }}>
        <div style={{ fontSize: "32px", opacity: 0.8 }}>{icon}</div>
        {trend && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "4px",
              fontSize: "11px",
              fontWeight: "600",
              color: trend.direction === "up" ? "#86efac" : "#f87171",
              background: trend.direction === "up" ? "rgba(16, 185, 129, 0.15)" : "rgba(239, 68, 68, 0.15)",
              padding: "4px 8px",
              borderRadius: "4px",
            }}
          >
            <span>{trend.direction === "up" ? "↑" : "↓"}</span>
            <span>{trend.percentage}%</span>
          </div>
        )}
      </div>

      {/* Title */}
      <div
        style={{
          fontSize: "11px",
          color: "#a0b0c0",
          fontWeight: "600",
          textTransform: "uppercase",
          letterSpacing: "0.8px",
          marginBottom: "8px",
          display: "block",
        }}
      >
        {title}
      </div>

      {/* Main Value */}
      <div
        style={{
          fontSize: "28px",
          fontWeight: "750",
          color: "#e0e0e0",
          marginBottom: "8px",
          letterSpacing: "-1px",
          fontFamily: "'Roboto Mono', monospace",
        }}
      >
        {value}
      </div>

      {/* Label / Subtext */}
      <div
        style={{
          fontSize: "11px",
          color: "#7a8a9f",
          display: "block",
          lineHeight: "1.5",
        }}
      >
        {label}
      </div>
    </div>
  );
}
