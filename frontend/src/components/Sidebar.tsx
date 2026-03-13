import { useState } from "react";

interface NavItem {
  id: string;
  label: string;
  icon: string;
  disabled?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { id: "dashboard", label: "Dashboard", icon: "" },
  { id: "companies", label: "Companies", icon: "" },
  { id: "kpi-scorecard", label: "KPI Scorecard", icon: "" },
  { id: "scenarios", label: "Scenarios", icon: "" },
  { id: "initiatives", label: "Initiatives", icon: "" },
  { id: "reports", label: "Reports", icon: "" },
  { id: "email", label: "Email Center", icon: "" },
  { id: "agent-activity", label: "Agent Activity", icon: "" },
];

interface SidebarProps {
  activeTab: string;
  onTabChange: (tab: string) => void;
}

export default function Sidebar({ activeTab, onTabChange }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside
      className={`sidebar ${collapsed ? "collapsed" : ""}`}
      style={{
        width: collapsed ? "60px" : "200px",
        backgroundColor: "#1a1d2e",
        color: "#e0e0e0",
        padding: "16px",
        height: "100vh",
        overflow: "hidden",
        transition: "width 0.3s ease",
        display: "flex",
        flexDirection: "column",
        borderRight: "1px solid #2d3142",
      }}
    >
      {/* Logo/Brand */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: "32px",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          {!collapsed && (
            <div>
              <div style={{ fontSize: "14px", fontWeight: "bold" }}>
                Summit
              </div>
              <div style={{ fontSize: "10px", color: "#8896b0" }}>FP&A</div>
            </div>
          )}
        </div>
      </div>

      {/* Subtitle */}
      {!collapsed && (
        <div style={{ fontSize: "11px", color: "#8896b0", marginBottom: "24px" }}>
          Autonomous Planning Platform
        </div>
      )}

      {/* Navigation */}
      <nav style={{ flex: 1, display: "flex", flexDirection: "column", gap: "8px" }}>
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            onClick={() => onTabChange(item.id)}
            style={{
              padding: "12px 14px",
              backgroundColor: activeTab === item.id ? "#2d3a5e" : "transparent",
              color: activeTab === item.id ? "#60a5fa" : "#8896b0",
              border: "none",
              cursor: "pointer",
              borderRadius: "6px",
              display: "flex",
              alignItems: "center",
              gap: "12px",
              fontSize: "13px",
              fontWeight: activeTab === item.id ? "500" : "400",
              transition: "all 0.2s ease",
              width: "100%",
              opacity: item.disabled ? 0.5 : 1,
              pointerEvents: item.disabled ? "none" : "auto",
            }}
            onMouseEnter={(e) => {
              if (!item.disabled)
                (e.currentTarget as HTMLElement).style.backgroundColor =
                  activeTab === item.id ? "#2d3a5e" : "#232a3d";
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.backgroundColor =
                activeTab === item.id ? "#2d3a5e" : "transparent";
            }}
          >
            {!collapsed && <span>{item.label}</span>}
          </button>
        ))}
      </nav>

      {/* Collapse Toggle */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        style={{
          padding: "10px",
          backgroundColor: "#232a3d",
          color: "#8896b0",
          border: "none",
          borderRadius: "6px",
          cursor: "pointer",
          fontSize: "14px",
          marginTop: "auto",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          width: "100%",
        }}
      >
        {collapsed ? "→" : "←"}
      </button>
    </aside>
  );
}
