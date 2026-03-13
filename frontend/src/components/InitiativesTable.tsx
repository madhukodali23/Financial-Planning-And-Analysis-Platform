import type { Initiative } from "../types";

interface Props {
  initiatives: Initiative[];
}

function StatusBadge({ status }: { status: string }) {
  const lower = status.toLowerCase();
  let cls = "default-badge";
  if (lower.includes("progress")) cls = "in-progress";
  else if (lower.includes("plan")) cls = "planning";
  else if (lower.includes("complet")) cls = "completed";
  else if (lower.includes("evaluat")) cls = "planning";
  else if (lower.includes("paus")) cls = "default-badge";
  return <span className={`badge ${cls}`}>{status.replace(/_/g, ' ')}</span>;
}

export default function InitiativesTable({ initiatives }: Props) {
  return (
    <div className="card">
      <div className="card-header">
        Strategic Initiatives
        <span
          style={{ marginLeft: "auto", fontSize: 12, color: "#8896b0", fontWeight: 400 }}
        >
          {initiatives.length} total
        </span>
      </div>
      <div className="table-wrapper">
        {initiatives.length === 0 ? (
          <div className="empty-table">No initiatives found — run analysis to load data</div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Initiative</th>
                <th>Category</th>
                <th>ROI</th>
                <th>Variance</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {initiatives.map((item, i) => (
                <tr key={i}>
                  <td style={{ fontWeight: 500 }}>{item.name}</td>
                  <td style={{ fontSize: 12, color: "#8896b0" }}>{item.category.replace(/_/g, ' ')}</td>
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <span style={{ color: "#10b981", fontWeight: 600, fontSize: 13 }}>
                        {item.current_return.roi_percentage.toFixed(1)}%
                      </span>
                      <div className="progress-bar-bg">
                        <div
                          className="progress-bar-fill"
                          style={{
                            width: `${Math.min(item.current_return.roi_percentage, 100)}%`,
                          }}
                        />
                      </div>
                    </div>
                  </td>
                  <td>
                    <span style={{
                      color: item.variance_to_plan >= 0 ? '#10b981' : '#ef4444',
                      fontWeight: 500,
                      fontSize: 12,
                    }}>
                      {item.variance_to_plan >= 0 ? '+' : ''}{item.variance_to_plan.toFixed(1)}%
                    </span>
                  </td>
                  <td>
                    <StatusBadge status={item.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
