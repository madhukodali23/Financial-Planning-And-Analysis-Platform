import type { Report } from "../types";

interface Props {
  insight: string;
  report: Report;
}

export default function InsightReport({ insight, report }: Props) {
  return (
    <div>
      {/* Executive Summary */}
      <div className="card">
        <div className="card-header">
          Executive Summary
        </div>
        <div className="card-body">
          <p style={{ fontSize: 14, lineHeight: 1.75, color: "#8896b0" }}>
            {report.summary || "No summary available."}
          </p>
        </div>
      </div>

      <div className="insight-grid">
        {/* Key Insights */}
        <div className="card">
          <div className="card-header">
            <span style={{ color: "#4f7ef7" }}>✦</span> Key Insights
          </div>
          <div className="card-body">
            <ul className="insight-list insight-insights">
              {report.key_insights.length > 0 ? (
                report.key_insights.map((item, i) => (
                  <li key={i}>
                    <em className="bullet">✦</em>
                    {typeof item === 'string' ? item : `${item.title}: ${item.description}`}
                  </li>
                ))
              ) : (
                <li><em className="bullet">✦</em>No insights available.</li>
              )}
            </ul>
          </div>
        </div>

        {/* Risks */}
        <div className="card">
          <div className="card-header" style={{ color: "#f43f5e" }}>
            <span>▲</span> Risk Factors
          </div>
          <div className="card-body">
            <ul className="insight-list insight-risks">
              {report.risks.length > 0 ? (
                report.risks.map((item, i) => (
                  <li key={i}>
                    <em className="bullet">▲</em>
                    {typeof item === 'string' ? item : `${item.title}: ${item.description}`}
                  </li>
                ))
              ) : (
                <li><em className="bullet">▲</em>No risks identified.</li>
              )}
            </ul>
          </div>
        </div>

        {/* Recommendations — full width */}
        <div className="card full-span">
          <div className="card-header" style={{ color: "#10b981" }}>
            <span>→</span> Recommendations
          </div>
          <div className="card-body">
            <div className="recs-grid">
              {report.recommendations.length > 0 ? (
                report.recommendations.map((item, i) => (
                  <div
                    key={i}
                    style={{
                      display: "flex",
                      gap: 9,
                      fontSize: 13,
                      lineHeight: 1.55,
                      color: "#8896b0",
                      alignItems: "flex-start",
                    }}
                  >
                    <em
                      style={{
                        color: "#10b981",
                        flexShrink: 0,
                        marginTop: 2,
                        fontStyle: "normal",
                      }}
                    >
                      →
                    </em>
                    {typeof item === 'string' ? item : `${item.title}: ${item.description}`}
                  </div>
                ))
              ) : (
                <p style={{ color: "#8896b0", fontSize: 13 }}>No recommendations available.</p>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* AI Strategic Insight */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="card-header">
          AI Strategic Insight
          <span
            style={{ marginLeft: "auto", fontSize: 11, color: "#8896b0", fontWeight: 400 }}
          >
            Powered by Gemini 2.5 Flash Lite
          </span>
        </div>
        <div className="card-body">
          <div className="narrative-text">{insight}</div>
        </div>
      </div>
    </div>
  );
}
