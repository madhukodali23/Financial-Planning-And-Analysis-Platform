import { useState, useEffect } from "react";
import { runAnalysis, getPortfolioSummary, getPortfolioTrends } from "./services/api";
import type { AnalysisResult } from "./types";
import Sidebar from "./components/Sidebar";
import Header from "./components/Header";
import PortfolioOverview from "./components/PortfolioOverview";
import KeyMetricsTrend from "./components/KeyMetricsTrend";
import AgentActivityFeed from "./components/AgentActivityFeed";
import AlertsPanel from "./components/AlertsPanel";
import BenchmarksChart from "./components/BenchmarksChart";
import InitiativesTable from "./components/InitiativesTable";
import CompanyDetailView from "./components/CompanyDetailView";
import ScenarioBuilder from "./components/ScenarioBuilder";
import ReportsExports from "./components/ReportsExports";
import EmailCenter from "./components/EmailCenter";

const COMPANIES = [
  { id: "cloudcrm_inc",        label: "CloudCRM Inc" },
  { id: "ecommerce_logistics", label: "E-Commerce Logistics" },
  { id: "fintech_payments",    label: "Fintech Payments" },
  { id: "healthcaretech",      label: "HealthcareTech" },
  { id: "manufacturetech_co",  label: "ManufactureTech Co" },
  { id: "industrial_services", label: "Industrial Services Group" },
];

type NavTab =
  | "dashboard"
  | "companies"
  | "kpi-scorecard"
  | "scenarios"
  | "initiatives"
  | "reports"
  | "email"
  | "agent-activity";

interface AgentActivity {
  id: string;
  agent: string;
  action: string;
  timestamp: string;
  status: "completed" | "running" | "pending" | "error";
}

interface PortfolioData {
  totalRevenue: number;
  totalEbitda: number;
  totalEmployees: number;
  portfolioHealth: number;
  companyMetrics: Array<{
    company: string;
    revenue: number;
    actualEbitda: number;
    employees: number;
    employeeGrowthPct: number;
    healthScore: number;
    revenueGrowth: number;
  }>;
  revenueChartData: Array<{
    month: string;
    actual: number;
    budget: number;
    forecast: number;
  }>;
}

export default function App() {
  const [company, setCompany] = useState("cloudcrm_inc");
  const [loading, setLoading] = useState(false);
  const [portfolioLoading, setPortfolioLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<AnalysisResult | null>(null);
  const [portfolioData, setPortfolioData] = useState<PortfolioData | null>(null);
  const [trendData, setTrendData] = useState<{ companies: string[]; metrics: string[]; data: Record<string, unknown>[] } | null>(null);
  const [activeTab, setActiveTab] = useState<NavTab>("dashboard");
  const [agentActivities, setAgentActivities] = useState<AgentActivity[]>([]);

  // Fetch portfolio summary on mount
  useEffect(() => {
    const loadPortfolio = async () => {
      setPortfolioLoading(true);
      try {
        const [summary, trends] = await Promise.all([
          getPortfolioSummary(),
          getPortfolioTrends(),
        ]);
        setPortfolioData(summary);
        setTrendData(trends);
        console.log("Portfolio data loaded:", summary);
      } catch (e) {
        console.error("Failed to fetch portfolio summary:", e);
        setError("Backend is not running. Make sure http://localhost:8000 is accessible.");
      } finally {
        setPortfolioLoading(false);
      }
    };
    loadPortfolio();
  }, []);

  const handleRun = async () => {
    setLoading(true);
    setError(null);

    const companyName = COMPANIES.find((c) => c.id === company)?.label ?? company;
    const ts = () => new Date().toLocaleTimeString();

    // All agents that will be orchestrated
    const AGENT_NAMES = [
      { key: "Revenue Forecasting", action: "Forecasting revenue" },
      { key: "Expense Agent", action: "Modeling expenses" },
      { key: "KPI Tracking", action: "Monitoring KPIs" },
      { key: "Scenario Modeling", action: "Generating scenarios" },
      { key: "Variance Explanation", action: "Analyzing variance" },
      { key: "Budget Builder", action: "Validating budgets" },
      { key: "Initiative Tracker", action: "Evaluating initiatives" },
      { key: "Benchmark", action: "Benchmarking metrics" },
      { key: "Reporting", action: "Generating report" },
    ];

    // Create orchestrator + all agent activities as pending
    const baseId = Date.now();
    const orchestratorActivity: AgentActivity = {
      id: `${baseId}-orchestrator`,
      agent: "Strategic Orchestrator",
      action: `Orchestrating analysis for ${companyName}...`,
      timestamp: ts(),
      status: "running",
    };
    const agentEntries: AgentActivity[] = AGENT_NAMES.map((a, i) => ({
      id: `${baseId}-${i}`,
      agent: a.key,
      action: `${a.action} for ${companyName}...`,
      timestamp: ts(),
      status: "pending" as const,
    }));

    setAgentActivities((prev) => [orchestratorActivity, ...agentEntries, ...prev]);

    // Simulate phased progress
    const updateAgent = (agentKey: string, status: AgentActivity["status"], action?: string) => {
      setAgentActivities((prev) =>
        prev.map((a) =>
          a.id === `${baseId}-${AGENT_NAMES.findIndex((n) => n.key === agentKey)}`
            ? { ...a, status, timestamp: ts(), ...(action ? { action } : {}) }
            : a
        )
      );
    };

    // Phase 1: Core agents start running
    const phase1 = ["Revenue Forecasting", "Expense Agent", "KPI Tracking", "Scenario Modeling"];
    phase1.forEach((key) => updateAgent(key, "running"));

    try {
      const result = await runAnalysis(company);
      setData(result as AnalysisResult);

      const executed = (result as AnalysisResult).agents_executed ?? [];
      const errors = (result as AnalysisResult).errors ?? [];

      // Update each agent based on backend response
      AGENT_NAMES.forEach(({ key }) => {
        if (executed.includes(key)) {
          updateAgent(key, "completed", `${key} completed for ${companyName}`);
        } else {
          const relatedError = errors.find((e) => e.toLowerCase().includes(key.toLowerCase().split(" ")[0]));
          updateAgent(key, "error", relatedError ?? `${key} unavailable`);
        }
      });

      // Mark orchestrator completed
      setAgentActivities((prev) =>
        prev.map((a) =>
          a.id === `${baseId}-orchestrator`
            ? { ...a, status: "completed", action: `Analysis completed for ${companyName} — ${executed.length} agents succeeded`, timestamp: ts() }
            : a
        )
      );
    } catch {
      setError("Failed to fetch analysis. Make sure the backend is running on http://localhost:8000.");

      // Mark all as error
      AGENT_NAMES.forEach(({ key }) => updateAgent(key, "error", `Failed for ${companyName}`));
      setAgentActivities((prev) =>
        prev.map((a) =>
          a.id === `${baseId}-orchestrator`
            ? { ...a, status: "error", action: `Analysis failed for ${companyName}`, timestamp: ts() }
            : a
        )
      );
    } finally {
      setLoading(false);
    }
  };

  const companyLabel = COMPANIES.find((c) => c.id === company)?.label ?? company;
  const selectedCompanyMetrics = portfolioData?.companyMetrics?.find((metric) => metric.company === company);

  return (
    <div
      style={{
        display: "flex",
        height: "100vh",
        backgroundColor: "#0f1117",
        color: "#e0e0e0",
        overflow: "hidden",
      }}
    >
      {/* Sidebar */}
      <Sidebar activeTab={activeTab} onTabChange={(tab) => setActiveTab(tab as NavTab)} />

      {/* Main Content */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {/* Header */}
        <Header
          company={company}
          companies={COMPANIES}
          onCompanyChange={setCompany}
          onAnalysis={handleRun}
          loading={loading}
        />

        {/* Main Area */}
        <main
          style={{
            flex: 1,
            overflow: "auto",
            backgroundColor: "#0a0d12",
            padding: "24px",
            display: "flex",
            flexDirection: "column",
            gap: "24px",
          }}
        >
          {/* Error Banner */}
          {error && (
            <div
              style={{
                padding: "12px 16px",
                backgroundColor: "#7f1d1d",
                color: "#fca5a5",
                borderRadius: "6px",
                fontSize: "12px",
              }}
            >
              ⚠ {error}
            </div>
          )}

          {/* Dashboard Tab */}
          {activeTab === "dashboard" && (
            <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
              <div style={{ fontSize: "20px", fontWeight: "bold", color: "#e0e0e0" }}>
                Portfolio Dashboard
              </div>
              <div style={{ fontSize: "12px", color: "#8896b0" }}>
                Summit Growth Partners — 6 Portfolio Companies
              </div>

              {/* Portfolio Overview */}
              <PortfolioOverview data={portfolioData ?? undefined} isLoading={portfolioLoading} />

              {/* Two Column: Chart + Activity Feed */}
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "2fr 1fr",
                  gap: "24px",
                }}
              >
                {/* Multi-company trend chart */}
                <KeyMetricsTrend trendData={trendData} isLoading={portfolioLoading} />

                {/* Agent Activity Feed */}
                <AgentActivityFeed
                  activities={agentActivities}
                  isLoading={loading || agentActivities.some((a) => a.status === "running")}
                />
              </div>

              {/* Analysis Data if Available */}
              {data && (
                <div
                  style={{
                    backgroundColor: "#0f1117",
                    border: "1px solid #2d3142",
                    borderRadius: "8px",
                    padding: "20px",
                  }}
                >
                  <div style={{ fontSize: "14px", fontWeight: "bold", color: "#e0e0e0", marginBottom: "16px" }}>
                    🤖 AI Revenue Forecast: {companyLabel}
                  </div>
                  <div style={{ color: "#d1d5db", fontSize: "12px", lineHeight: "1.6" }}>
                    {data.financials.revenue_forecast}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Companies Tab */}
          {activeTab === "companies" && (
            portfolioLoading ? (
              <div style={{ color: "#8896b0" }}>Loading company metrics...</div>
            ) : selectedCompanyMetrics ? (
              <CompanyDetailView
                company={{
                  name: companyLabel,
                  revenue: selectedCompanyMetrics.revenue,
                  ebitda: selectedCompanyMetrics.actualEbitda,
                  employees: selectedCompanyMetrics.employees,
                  growth: Math.round((selectedCompanyMetrics.revenueGrowth || 0) * 100),
                  employeeGrowth: selectedCompanyMetrics.employeeGrowthPct,
                }}
              />
            ) : (
              <div style={{ color: "#8896b0" }}>
                Company metrics unavailable. Make sure portfolio summary loaded successfully.
              </div>
            )
          )}

          {/* KPI Scorecard Tab */}
          {activeTab === "kpi-scorecard" && (
            <div>
              <h2 style={{ fontSize: "20px", fontWeight: "bold", marginBottom: "20px" }}>
                KPI Scorecard
              </h2>
              {data ? (
                <AlertsPanel
                  kpiAlerts={data.alerts.kpi_alerts}
                  budgetAlerts={data.alerts.budget_alerts}
                  validationAlerts={data.alerts.validation_alerts ?? []}
                />
              ) : (
                <div style={{ color: "#8896b0" }}>
                  Run analysis to view KPI alerts
                </div>
              )}
            </div>
          )}

          {/* Scenarios Tab */}
          {activeTab === "scenarios" && (
            <ScenarioBuilder
              data={data ? {
                baseRevenue: data.financials.revenue_analysis?.forecast_base,
                baseEbitda: data.financials.forecast_ebitda
                  ?? (data.financials.expense_forecast?.total_operating_expense
                    ? (data.financials.revenue_analysis?.forecast_base ?? 0) - (data.financials.expense_forecast.total_operating_expense / 12)
                    : undefined),
              } : undefined}
              scenarioData={data?.analysis.scenarios}
            />
          )}

          {/* Initiatives Tab */}
          {activeTab === "initiatives" && (
            <div>
              <h2 style={{ fontSize: "20px", fontWeight: "bold", marginBottom: "20px" }}>
                Strategic Initiatives
              </h2>
              {data ? (
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "1fr 1fr",
                    gap: "24px",
                  }}
                >
                  <InitiativesTable initiatives={data.strategic.initiatives} />
                  <BenchmarksChart benchmarks={data.strategic.benchmarks} />
                </div>
              ) : (
                <div style={{ color: "#8896b0" }}>
                  Run analysis to view initiatives
                </div>
              )}
            </div>
          )}

          {/* Reports Tab */}
          {activeTab === "reports" && <ReportsExports company={company} reportData={data?.insights.report} />}

          {/* Email Tab */}
          {activeTab === "email" && <EmailCenter company={company} />}

          {/* Agent Activity Tab */}
          {activeTab === "agent-activity" && (
            <div>
              <h2 style={{ fontSize: "20px", fontWeight: "bold", marginBottom: "20px" }}>
                Agent Activity Log
              </h2>
              <AgentActivityFeed
                activities={agentActivities}
                isLoading={loading || agentActivities.some((a) => a.status === "running")}
              />
            </div>
          )}
        </main>
      </div>
    </div>
  );
}