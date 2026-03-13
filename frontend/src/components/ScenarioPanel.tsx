interface Props {
  scenarios: string;
}

export default function ScenarioPanel({ scenarios }: Props) {
  return (
    <div>
      <div className="section-title">Scenario Analysis</div>
      <div className="card">
        <div className="card-header">
          3-Scenario Revenue Projection
          <span
            style={{ marginLeft: "auto", fontSize: 11, color: "#8896b0", fontWeight: 400 }}
          >
            Base · Upside · Downside
          </span>
        </div>
        <div className="card-body">
          <div className="narrative-text">{scenarios}</div>
        </div>
      </div>
    </div>
  );
}
