interface HeaderProps {
  company: string;
  companies: { id: string; label: string }[];
  onCompanyChange: (company: string) => void;
  onAnalysis: () => void;
  loading: boolean;
}

export default function Header({
  company,
  companies,
  onCompanyChange,
  onAnalysis,
  loading,
}: HeaderProps) {
  return (
    <header
      style={{
        backgroundColor: "#0f1117",
        borderBottom: "1px solid #2d3142",
        padding: "16px 24px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "24px",
      }}
    >
      {/* Left: Brand */}
      <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
        <span style={{ fontSize: "28px" }}></span>
        <div style={{ color: "#e0e0e0" }}>
          <div style={{ fontSize: "16px", fontWeight: "bold" }}>
            FP&A Intelligence Platform
          </div>
          <div style={{ fontSize: "12px", color: "#8896b0" }}>
            AI-Powered Financial Planning & Analysis
          </div>
        </div>
      </div>

      {/* Right: Controls */}
      <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
        {/* Status Pill */}
        <div
          style={{
            padding: "6px 12px",
            backgroundColor: "#1f6f3a",
            color: "#86efac",
            borderRadius: "20px",
            fontSize: "11px",
            fontWeight: "bold",
          }}
        >
          ● Live
        </div>

        {/* Model Info */}
        <div
          style={{
            padding: "6px 12px",
            backgroundColor: "#1a1d2e",
            color: "#e0e0e0",
            borderRadius: "6px",
            fontSize: "11px",
          }}
        >
          Gemini 2.5 Flash Lite
        </div>

        {/* Company Selector */}
        <select
          value={company}
          onChange={(e) => onCompanyChange(e.target.value)}
          style={{
            padding: "8px 12px",
            backgroundColor: "#232a3d",
            color: "#e0e0e0",
            border: "1px solid #2d3142",
            borderRadius: "6px",
            fontSize: "12px",
            cursor: "pointer",
            fontWeight: "500",
          }}
        >
          {companies.map((c) => (
            <option key={c.id} value={c.id}>
              {c.label}
            </option>
          ))}
        </select>

        {/* Run Analysis Button */}
        <button
          onClick={onAnalysis}
          disabled={loading}
          style={{
            padding: "8px 16px",
            backgroundColor: loading ? "#4b5563" : "#3b82f6",
            color: "#e0e0e0",
            border: "none",
            borderRadius: "6px",
            fontSize: "12px",
            fontWeight: "600",
            cursor: loading ? "not-allowed" : "pointer",
            display: "flex",
            alignItems: "center",
            gap: "8px",
            opacity: loading ? 0.7 : 1,
          }}
        >
          {loading ? (
            <>
              <span className="spinner" style={{ display: "inline-block" }} />
              Running…
            </>
          ) : (
            <>▶ Run Analysis</>
          )}
        </button>
      </div>
    </header>
  );
}
