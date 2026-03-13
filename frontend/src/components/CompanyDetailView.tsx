import React, { useState, useEffect } from 'react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import './CompanyDetailView.css';
import { formatCurrencyMillions, formatInteger, formatPercent } from '../utils/financial';

interface Company {
  name: string;
  revenue: number;
  ebitda: number;
  employees: number;
  growth: number;
  employeeGrowth?: number;
}

interface FinancialMetrics {
  period: string;
  revenue: number;
  expenses: number;
  ebitda: number;
  margin: number;
}

const CompanyDetailView: React.FC<{ company: Company }> = ({ company }) => {
  const [metrics, setMetrics] = useState<FinancialMetrics[]>([]);
  const [editingModel, setEditingModel] = useState(false);
  const [revenueGrowth, setRevenueGrowth] = useState(company.growth);
  const [employeeCount, setEmployeeCount] = useState(company.employees);

  useEffect(() => {
    const seasonality = [0.97, 0.99, 1.03, 1.04, 1.05, 1.02, 1.01, 1.00, 0.98, 0.97, 0.99, 1.04];
    const baseMargin = company.revenue > 0 ? company.ebitda / company.revenue : 0;
    const monthlyGrowth = company.growth / 100 / 12;

    const simulatedData: FinancialMetrics[] = Array.from({ length: 12 }, (_, i) => {
      const month = i + 1;
      const trendRevenue = company.revenue * (1 + monthlyGrowth * month);
      const revenue = trendRevenue * (1 + (seasonality[i] - 1) * 0.4);

      const marginImprovement = (company.growth > 0 ? 0.003 : -0.001) * month;
      const costSpike = month % 5 === 0 ? 0.02 : 0;
      const margin = Math.max(0.02, Math.min(0.5, baseMargin + marginImprovement - costSpike));
      const ebitda = revenue * margin;
      const expenses = revenue - ebitda;

      return {
        period: `M${month}`,
        revenue,
        expenses,
        ebitda,
        margin: revenue > 0 ? (ebitda / revenue) * 100 : 0,
      };
    });

    setMetrics(simulatedData);
  }, [company]);

  const handleSaveModel = () => {
    setEditingModel(false);
    // In production, would call API to save changes
    console.log('Saved revenue growth:', revenueGrowth, 'employees:', employeeCount);
  };

  return (
    <div className="company-detail-view">
      {/* Header */}
      <div className="detail-header">
        <div className="header-content">
          <h1>{company.name}</h1>
          <div className="header-metrics">
            <div className="metric-card">
              <div className="metric-label">Revenue</div>
              <div className="metric-value">{formatCurrencyMillions(company.revenue)}</div>
              <div className="metric-trend positive">{company.growth > 0 ? '↑' : '↓'} {Math.abs(company.growth)}%</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">EBITDA</div>
              <div className="metric-value">{formatCurrencyMillions(company.ebitda)}</div>
              <div className="metric-trend">{formatPercent(company.revenue > 0 ? (company.ebitda / company.revenue) * 100 : 0)} margin</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Employees</div>
              <div className="metric-value">{formatInteger(company.employees)}</div>
              <div className="metric-trend">
                {company.employeeGrowth && company.employeeGrowth < 0 ? '↓' : '↑'} {formatPercent(Math.abs(company.employeeGrowth ?? 0), 1)} YoY
              </div>
            </div>
          </div>
        </div>

        <button
          className={`edit-button ${editingModel ? 'active' : ''}`}
          onClick={() => setEditingModel(!editingModel)}
        >
          {editingModel ? 'Hide Model' : 'Edit Model'}
        </button>
      </div>

      {/* Edit Model Panel */}
      {editingModel && (
        <div className="edit-model-panel">
          <h3>Financial Model Assumptions</h3>

          <div className="form-group">
            <label>Revenue Growth Rate</label>
            <div className="input-group">
              <input
                type="range"
                min="-20"
                max="50"
                value={revenueGrowth}
                onChange={(e) => setRevenueGrowth(Number(e.target.value))}
                className="slider"
              />
              <input
                type="number"
                value={revenueGrowth}
                onChange={(e) => setRevenueGrowth(Number(e.target.value))}
                className="input-value"
              />
              <span className="unit">%</span>
            </div>
          </div>

          <div className="form-group">
            <label>Operating Expense Growth</label>
            <div className="input-group">
              <input
                type="range"
                min="-20"
                max="30"
                value={Math.max(-20, revenueGrowth - 5)}
                onChange={() => {}}
                className="slider"
                disabled
              />
              <span className="derived">{Math.max(-20, revenueGrowth - 5).toFixed(1)}% (auto-calculated)</span>
            </div>
          </div>

          <div className="form-group">
            <label>Headcount Growth</label>
            <div className="input-group">
              <input
                type="number"
                value={employeeCount}
                onChange={(e) => setEmployeeCount(Number(e.target.value))}
                className="number-input"
              />
              <span className="unit">employees</span>
              <span className="derived">+{(Math.round(employeeCount * 0.1))} next year</span>
            </div>
          </div>

          <div className="form-actions">
            <button className="save-btn" onClick={handleSaveModel}>Save Changes</button>
            <button className="cancel-btn" onClick={() => setEditingModel(false)}>Cancel</button>
          </div>
        </div>
      )}

      {/* Charts Section */}
      <div className="charts-grid">
        <div className="chart-container">
          <h3>Revenue & EBITDA Trend</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="period" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #4B5563', borderRadius: '8px' }}
                labelStyle={{ color: '#E5E7EB' }}
                formatter={(value) => formatCurrencyMillions(Number(value ?? 0), 2)}
              />
              <Legend />
              <Line type="monotone" dataKey="revenue" stroke="#3B82F6" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="ebitda" stroke="#10B981" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="chart-container">
          <h3>Operating Expenses Breakdown</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="period" stroke="#9CA3AF" />
              <YAxis stroke="#9CA3AF" />
              <Tooltip
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #4B5563', borderRadius: '8px' }}
                labelStyle={{ color: '#E5E7EB' }}
                formatter={(value) => formatCurrencyMillions(Number(value ?? 0), 2)}
              />
              <Legend />
              <Bar dataKey="expenses" fill="#EF4444" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Metrics Table */}
      <div className="metrics-table-container">
        <h3>Monthly Financial Metrics</h3>
        <div className="metrics-table">
          <table>
            <thead>
              <tr>
                <th>Period</th>
                <th>Revenue</th>
                <th>Expenses</th>
                <th>EBITDA</th>
                <th>Margin %</th>
              </tr>
            </thead>
            <tbody>
              {metrics.map((m, idx) => (
                <tr key={idx}>
                  <td>{m.period}</td>
                  <td>{formatCurrencyMillions(m.revenue)}</td>
                  <td>{formatCurrencyMillions(m.expenses)}</td>
                  <td>{formatCurrencyMillions(m.ebitda)}</td>
                  <td>{formatPercent(m.margin)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default CompanyDetailView;
