import axios from "axios";

const API = axios.create({
  baseURL: "https://financial-planning-and-analysis-platform.onrender.com",
});

export const runAnalysis = async (company: string) => {
  const res = await API.get(`/analysis/${company}`);
  return res.data;
};

export const getPortfolioSummary = async () => {
  const res = await API.get(`/portfolio/summary`);
  const summary = res.data;
  return {
    totalRevenue: summary.total_revenue || 0,
    totalEbitda: summary.total_ebitda || 0,
    totalEmployees: summary.total_employees || 0,
    portfolioHealth: summary.companies_on_track || 0,
    companyMetrics: (summary.company_metrics || []).map(
      (metric: {
        company: string;
        revenue: number;
        actual_ebitda?: number;
        ebitda?: number;
        employees: number;
        employee_growth_pct?: number;
        health_score?: number;
        revenue_growth?: number;
      }) => ({
        company: metric.company,
        revenue: metric.revenue,
        actualEbitda: metric.actual_ebitda ?? metric.ebitda ?? 0,
        employees: metric.employees,
        employeeGrowthPct: metric.employee_growth_pct ?? 0,
        healthScore: metric.health_score ?? 0,
        revenueGrowth: metric.revenue_growth ?? 0,
      })
    ),
    revenueChartData: (summary.revenue_chart_data || []).map(
      (d: { month: string; actual: number; budget: number; forecast: number }) => ({
        month: d.month,
        actual: d.actual,
        budget: d.budget,
        forecast: d.forecast,
      })
    ),
  };
};

export const getPortfolioHealth = async () => {
  const res = await API.get(`/portfolio/health`);
  return res.data;
};

export const getPortfolioTrends = async () => {
  const res = await API.get(`/portfolio/trends`);
  return res.data;
};

export const healthCheck = async () => {
  const res = await API.get(`/health`);
  return res.data;
};

// Email endpoints
export const sendTestEmail = async (toEmail: string) => {
  const res = await API.post(`/email/send-test?to_email=${encodeURIComponent(toEmail)}`);
  return res.data;
};

export const sendKpiAlertEmail = async (company: string) => {
  const res = await API.post(`/email/send-kpi-alert/${company}`);
  return res.data;
};

export const sendForecastSummaryEmail = async (company: string) => {
  const res = await API.post(`/email/send-forecast-summary/${company}`);
  return res.data;
};

export const sendWeeklySummaryEmail = async () => {
  const res = await API.post(`/email/send-weekly-summary`);
  return res.data;
};
