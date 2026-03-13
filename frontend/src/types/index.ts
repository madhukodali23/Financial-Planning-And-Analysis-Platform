export interface ExpenseForecast {
  average_expense?: number;
  forecast_next_month?: number;
  forecast_expense?: number;
  total_operating_expense?: number;
}

export interface ValidationAlert {
  type: string;
  company: string;
  severity: "warning" | "critical" | "info";
  message: string;
  actual?: number;
  threshold?: number;
  min_threshold?: number;
  max_threshold?: number;
  category?: string;
}

export interface AgentExplainability {
  reasoning_summary: string;
  confidence_score: number;
  key_drivers: string[];
}

export interface RevenueAnalysis {
  forecast_base: number;
  forecast_upside: number;
  forecast_downside: number;
  trend_description: string;
  confidence: number;
  year_over_year_growth: number;
}

export interface KpiAlert {
  kpi_name: string;
  actual_value: number;
  target_value: number;
  variance_pct: number;
  severity: "critical" | "warning" | "watch" | "on_track";
  trend: "improving" | "stable" | "deteriorating";
  peer_percentile?: number;
  recommendation?: string;
}

export interface BudgetAlert {
  department: string;
  company: string;
  issue: string;
}

export interface Initiative {
  initiative_id: string;
  name: string;
  category: string;
  status: string;
  business_case_return: InitiativeROI;
  current_return: InitiativeROI;
  variance_to_plan: number;
  risk_factors: string[];
  recommendation?: string;
}

export interface InitiativeROI {
  investment_required: number;
  annual_revenue_impact?: number;
  annual_cost_savings?: number;
  roi_percentage: number;
  payback_months?: number;
}

export interface Benchmark {
  metric: string;
  company_value: number;
  industry_median: number;
  industry_p75: number;
  industry_p25: number;
  position: string;
  gap_to_median: number;
  gap_percentage: number;
  percentile: string;
}

export interface ScenarioAssumption {
  category: string;
  base_case: number;
  assumption_value: number;
  impact: string;
}

export interface ScenarioProjection {
  scenario_type: "base" | "upside" | "downside";
  revenue_projection: number;
  expense_projection: number;
  ebitda_projection: number;
  probability_weight: number;
  assumptions: ScenarioAssumption[];
  key_drivers: string[];
}

export interface ScenarioData {
  company: string;
  recommendation?: string;
  sensitivity_analysis: Record<string, number>;
  scenarios: ScenarioProjection[];
}

export interface VarianceDriver {
  category: string;
  amount: number;
  percentage: number;
  explanation: string;
}

export interface VarianceData {
  metric: string;
  actual: number;
  forecast: number;
  variance_amount: number;
  variance_pct: number;
  materiality: string;
  explanation: string;
  recommended_action?: string;
  drivers: VarianceDriver[];
}

export interface ReportInsight {
  title: string;
  description: string;
  priority: string;
}

export interface Report {
  summary: string;
  key_insights: ReportInsight[];
  risks: ReportInsight[];
  recommendations: ReportInsight[];
  financial_metrics?: Record<string, number>;
}

export interface AnalysisResult {
  company: string;
  financials: {
    revenue_forecast: string | null;
    revenue_analysis?: RevenueAnalysis;
    expense_forecast: ExpenseForecast;
    actual_ebitda?: number;
    forecast_ebitda?: number;
    employees_total?: number;
    employee_growth_pct?: number;
    units?: string;
  };
  alerts: {
    kpi_alerts: KpiAlert[];
    budget_alerts: BudgetAlert[];
    validation_alerts?: ValidationAlert[];
  };
  analysis: {
    scenarios?: ScenarioData;
    variance?: VarianceData[];
  };
  strategic: {
    initiatives: Initiative[];
    benchmarks: Benchmark[];
  };
  insights: {
    insight: string;
    report: Report;
  };
  agent_explainability?: Record<string, AgentExplainability>;
  agents_executed?: string[];
  errors?: string[];
}
