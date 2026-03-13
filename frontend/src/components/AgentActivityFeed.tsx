interface AgentActivity {
  id: string;
  agent: string;
  action: string;
  timestamp: string;
  status: "completed" | "running" | "pending" | "error";
}

interface AgentActivityFeedProps {
  activities: AgentActivity[];
  isLoading?: boolean;
}

const AGENT_COLORS: Record<string, string> = {
  "Revenue Forecasting": "#60a5fa",
  "KPI Tracking": "#f87171",
  "Variance Explanation": "#fbbf24",
  "Scenario Modeling": "#a78bfa",
  "Budget Builder": "#34d399",
  "Strategic Orchestrator": "#f472b6",
  "Reporting": "#818cf8",
  "Initiative Tracker": "#fcd34d",
  "Benchmark": "#6ee7b7",
  "Expense Agent": "#fb7185",
};

export default function AgentActivityFeed({
  activities,
  isLoading = false,
}: AgentActivityFeedProps) {
  return (
    <div
      style={{
        backgroundColor: "#0f1117",
        border: "1px solid #2d3142",
        borderRadius: "8px",
        padding: "16px",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      {/* Header */}
      <div style={{ marginBottom: "16px" }}>
        <div style={{ fontSize: "14px", fontWeight: "bold", color: "#e0e0e0" }}>
          Agent Activity
        </div>
        <div style={{ fontSize: "11px", color: "#8896b0" }}>
          Real-time autonomous operations
        </div>
      </div>

      {/* Activity List */}
      <div
        style={{
          flex: 1,
          overflow: "auto",
          display: "flex",
          flexDirection: "column",
          gap: "12px",
        }}
      >
        {isLoading || activities.length === 0 ? (
          <div
            style={{
              flex: 1,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#8896b0",
              fontSize: "12px",
            }}
          >
            {isLoading ? "Loading agent activity..." : "No recent activity"}
          </div>
        ) : (
          activities.map((activity, index) => {
            const agentColor = AGENT_COLORS[activity.agent] || "#60a5fa";
            const statusIcon =
              activity.status === "completed"
                ? "✓"
                : activity.status === "running"
                  ? "⟳"
                  : activity.status === "error"
                    ? "✕"
                    : "•";
            const statusColor =
              activity.status === "completed"
                ? "#86efac"
                : activity.status === "running"
                  ? "#fbbf24"
                  : activity.status === "error"
                    ? "#f87171"
                    : "#8896b0";

            return (
              <div
                key={`${activity.id}-${index}`}
                style={{
                  padding: "12px",
                  backgroundColor: "#1a1d2e",
                  borderRadius: "6px",
                  borderLeft: `3px solid ${agentColor}`,
                  fontSize: "11px",
                }}
              >
                {/* Agent + Status */}
                <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "6px" }}>
                  <span style={{ color: agentColor, fontWeight: "bold" }}>
                    {activity.agent}
                  </span>
                  <span
                    style={{
                      color: statusColor,
                      fontSize: "10px",
                      fontWeight: "bold",
                    }}
                  >
                    {statusIcon} {activity.status.toUpperCase()}
                  </span>
                </div>

                {/* Action */}
                <div style={{ color: "#d1d5db", marginBottom: "6px", lineHeight: "1.4" }}>
                  {activity.action}
                </div>

                {/* Timestamp */}
                <div style={{ color: "#6b7280", fontSize: "10px" }}>
                  {activity.timestamp}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Footer */}
      {activities.length > 0 && (
        <div
          style={{
            marginTop: "12px",
            paddingTop: "12px",
            borderTop: "1px solid #2d3142",
            fontSize: "10px",
            color: "#8896b0",
          }}
        >
          Last {activities.length} operations
        </div>
      )}
    </div>
  );
}
