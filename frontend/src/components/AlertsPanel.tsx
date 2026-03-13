import type { KpiAlert, BudgetAlert, ValidationAlert } from "../types";

interface Props {
  kpiAlerts: KpiAlert[];
  budgetAlerts: BudgetAlert[];
  validationAlerts?: ValidationAlert[];
}

export default function AlertsPanel({ kpiAlerts, budgetAlerts, validationAlerts = [] }: Props) {
  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical":
        return "#ef4444";
      case "warning":
        return "#f59e0b";
      case "watch":
        return "#eab308";
      case "on_track":
        return "#10b981";
      default:
        return "#8896b0";
    }
  };

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case "improving":
        return "↑";
      case "deteriorating":
        return "↓";
      default:
        return "→";
    }
  };

  return (
    <div className="alerts-grid">
      {/* KPI Alerts */}
      <div className="card">
        <div className="card-header">
          KPI Alerts
          <span style={{ marginLeft: "auto", fontSize: 12, color: "#8896b0", fontWeight: 400 }}>
            {kpiAlerts.filter((a) => a.severity !== "on_track").length} off-track
          </span>
        </div>
        <div className="table-wrapper">
          {kpiAlerts.length === 0 ? (
            <div className="no-alerts">✓ All KPIs on track</div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>KPI Metric</th>
                  <th>Actual</th>
                  <th>Target</th>
                  <th>Variance</th>
                  <th>Status</th>
                  <th>Trend</th>
                </tr>
              </thead>
              <tbody>
                {kpiAlerts.map((alert, i) => (
                  <tr key={i}>
                    <td style={{ fontWeight: 500 }}>{alert.kpi_name}</td>
                    <td style={{ color: "#60a5fa" }}>{alert.actual_value.toFixed(2)}</td>
                    <td style={{ color: "#8896b0" }}>{alert.target_value.toFixed(2)}</td>
                    <td style={{ color: getSeverityColor(alert.severity) }}>
                      {alert.variance_pct > 0 ? "+" : ""}
                      {alert.variance_pct.toFixed(1)}%
                    </td>
                    <td>
                      <span
                        className="badge off-track"
                        style={{
                          backgroundColor: getSeverityColor(alert.severity),
                          color: "#fff",
                          padding: "4px 8px",
                          borderRadius: "4px",
                          fontSize: "11px",
                          textTransform: "capitalize",
                        }}
                      >
                        {alert.severity}
                      </span>
                    </td>
                    <td>{getTrendIcon(alert.trend)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Budget Alerts */}
      <div className="card">
        <div className="card-header">
          Budget Alerts
          <span style={{ marginLeft: "auto", fontSize: 12, color: "#8896b0", fontWeight: 400 }}>
            {budgetAlerts.length} flagged
          </span>
        </div>
        <div className="table-wrapper">
          {budgetAlerts.length === 0 ? (
            <div className="no-alerts">✓ All budgets within limits</div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Department</th>
                  <th>Company</th>
                  <th>Issue</th>
                </tr>
              </thead>
              <tbody>
                {budgetAlerts.map((alert, i) => (
                  <tr key={i}>
                    <td style={{ fontWeight: 500 }}>{alert.department}</td>
                    <td style={{ color: "#8896b0" }}>{alert.company}</td>
                    <td>
                      <span className="badge off-track">⚠ {alert.issue}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Validation Alerts */}
      <div className="card">
        <div className="card-header">
          Financial Validation
          <span style={{ marginLeft: "auto", fontSize: 12, color: "#8896b0", fontWeight: 400 }}>
            {validationAlerts.length} checks flagged
          </span>
        </div>
        <div className="table-wrapper">
          {validationAlerts.length === 0 ? (
            <div className="no-alerts">✓ No financial validation breaches</div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Severity</th>
                  <th>Message</th>
                </tr>
              </thead>
              <tbody>
                {validationAlerts.map((alert, i) => (
                  <tr key={i}>
                    <td style={{ fontWeight: 500 }}>{alert.type}</td>
                    <td>
                      <span
                        className="badge off-track"
                        style={{
                          backgroundColor: alert.severity === "critical" ? "#ef4444" : "#f59e0b",
                          color: "#fff",
                          padding: "4px 8px",
                          borderRadius: "4px",
                          fontSize: "11px",
                          textTransform: "capitalize",
                        }}
                      >
                        {alert.severity}
                      </span>
                    </td>
                    <td>{alert.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
