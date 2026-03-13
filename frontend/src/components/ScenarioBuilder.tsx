import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import type { ScenarioData } from '../types';
import './ScenarioBuilder.css';
import { formatCurrencyMillions } from '../utils/financial';

interface Scenario {
  name: string;
  type: 'base' | 'upside' | 'downside';
  assumptions: {
    revenueGrowth: number;
    marginImprovement: number;
    headcountGrowth: number;
  };
  projections: Array<{
    month: string;
    revenue: number;
    ebitda: number;
  }>;
}

interface ScenarioBuilderProps {
  data?: {
    baseRevenue?: number;
    baseEbitda?: number;
  };
  scenarioData?: ScenarioData;
}

const DEFAULT_BASE_REVENUE = 50000;
const DEFAULT_BASE_EBITDA = 12000;

const ScenarioBuilder: React.FC<ScenarioBuilderProps> = ({ data, scenarioData }) => {
  const baseRevenue = data?.baseRevenue || DEFAULT_BASE_REVENUE;
  const baseEbitda = data?.baseEbitda || DEFAULT_BASE_EBITDA;

  // Build initial scenarios from backend data if available
  const buildScenariosFromData = (): Scenario[] => {
    if (scenarioData?.scenarios && scenarioData.scenarios.length > 0) {
      return scenarioData.scenarios.map(s => ({
        name: s.scenario_type === 'base' ? 'Base Case' : s.scenario_type === 'upside' ? 'Upside Case' : 'Downside Case',
        type: s.scenario_type,
        assumptions: {
          revenueGrowth: s.assumptions.length > 0
            ? (s.assumptions.find(a => a.category.includes('revenue'))?.assumption_value ?? 8)
            : 8,
          marginImprovement: s.assumptions.length > 0
            ? (s.assumptions.find(a => a.category.includes('margin'))?.assumption_value ?? 0)
            : 0,
          headcountGrowth: s.assumptions.length > 0
            ? (s.assumptions.find(a => a.category.includes('headcount'))?.assumption_value ?? 5)
            : 5,
        },
        projections: [],
      }));
    }
    return [{
      name: 'Base Case',
      type: 'base' as const,
      assumptions: { revenueGrowth: 8, marginImprovement: 0, headcountGrowth: 5 },
      projections: [],
    }];
  };

  const [scenarios, setScenarios] = useState<Scenario[]>(buildScenariosFromData());

  const [selectedScenario, setSelectedScenario] = useState(0);
  const [showComparison, setShowComparison] = useState(false);

  // Generate projections based on assumptions
  const generateProjections = (scenario: Scenario): Array<{ month: string; revenue: number; ebitda: number }> => {
    const { revenueGrowth, marginImprovement, headcountGrowth } = scenario.assumptions;
    const growthRate = revenueGrowth / 100;
    const marginRate = marginImprovement / 100;
    const headcountRate = headcountGrowth / 100;
    const seasonality = [0.98, 0.99, 1.01, 1.03, 1.05, 1.04, 1.03, 1.02, 1.00, 0.99, 0.98, 1.02];
    const baseMargin = baseRevenue > 0 ? baseEbitda / baseRevenue : 0.20;

    return Array.from({ length: 12 }, (_, i) => {
      const month = i + 1;
      const trendRevenue = baseRevenue * (1 + (growthRate / 12) * month);
      const headcountLift = 1 + (headcountRate / 24) * month;
      const seasonalRevenue = trendRevenue * seasonality[i % 12];
      const revenue = seasonalRevenue * headcountLift;

      const costSpike = month % 5 === 0 ? 0.015 : 0;
      const marginProgression = marginRate * (month / 12);
      const margin = Math.max(0.03, Math.min(0.5, baseMargin + marginProgression - costSpike));
      const ebitda = revenue * margin;

      return {
        month: `M${month}`,
        revenue: Math.round(revenue),
        ebitda: Math.round(ebitda),
      };
    });
  };

  // Initialize projections on mount
  useEffect(() => {
    setScenarios(prev =>
      prev.map(s => ({
        ...s,
        projections: s.projections.length === 0 ? generateProjections(s) : s.projections,
      }))
    );
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const updateScenario = (index: number, field: string, value: any) => {
    const updated = [...scenarios];
    if (field.startsWith('assumptions.')) {
      const assumptionField = field.split('.')[1];
      updated[index].assumptions = {
        ...updated[index].assumptions,
        [assumptionField]: value,
      };
    } else {
      (updated[index] as any)[field] = value;
    }
    updated[index].projections = generateProjections(updated[index]);
    setScenarios(updated);
  };

  const addScenario = () => {
    const newScenario: Scenario = {
      name: `Scenario ${scenarios.length}`,
      type: scenarios.length === 1 ? 'upside' : 'downside',
      assumptions: { revenueGrowth: 12, marginImprovement: 2, headcountGrowth: 8 },
      projections: [],
    };
    newScenario.projections = generateProjections(newScenario);
    setScenarios([...scenarios, newScenario]);
  };

  const currentScenario = scenarios[selectedScenario];
  const allProjections = scenarios.every(s => s.projections.length > 0)
    ? scenarios[0].projections.map((_, idx) => ({
        month: `M${idx + 1}`,
        ...Object.fromEntries(
          scenarios.map((s) => [s.name, { revenue: s.projections[idx].revenue, ebitda: s.projections[idx].ebitda }])
        ),
      }))
    : [];

  return (
    <div className="scenario-builder">
      {/* Backend Scenario Summary */}
      {scenarioData && scenarioData.scenarios.length > 0 && (
        <div style={{
          backgroundColor: '#111827',
          border: '1px solid #2d3142',
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
        }}>
          <h3 style={{ fontSize: '16px', marginBottom: '16px', color: '#e0e0e0' }}>
            AI Scenario Analysis — {scenarioData.company}
          </h3>
          <div style={{ fontSize: '12px', color: '#93c5fd', marginBottom: '12px' }}>
            Projected Financials
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: `repeat(${scenarioData.scenarios.length}, 1fr)`, gap: '16px', marginBottom: '16px' }}>
            {scenarioData.scenarios.map((s, idx) => (
              <div key={idx} style={{
                backgroundColor: '#1a1d2e',
                borderRadius: '8px',
                padding: '16px',
                border: `1px solid ${s.scenario_type === 'upside' ? '#10b981' : s.scenario_type === 'downside' ? '#ef4444' : '#3b82f6'}`,
              }}>
                <div style={{ fontSize: '13px', fontWeight: 'bold', color: s.scenario_type === 'upside' ? '#10b981' : s.scenario_type === 'downside' ? '#ef4444' : '#3b82f6', marginBottom: '8px', textTransform: 'capitalize' }}>
                  {s.scenario_type} Case ({(s.probability_weight * 100).toFixed(0)}% prob.)
                </div>
                <div style={{ fontSize: '12px', color: '#d1d5db', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div>Revenue: {formatCurrencyMillions(s.revenue_projection)}</div>
                  <div>Expenses: {formatCurrencyMillions(s.expense_projection)}</div>
                  <div style={{ fontWeight: 'bold' }}>Forecast EBITDA: {formatCurrencyMillions(s.ebitda_projection)}</div>
                </div>
                {s.key_drivers.length > 0 && (
                  <div style={{ fontSize: '11px', color: '#8896b0', marginTop: '8px' }}>
                    Drivers: {s.key_drivers.slice(0, 3).join(', ')}
                  </div>
                )}
              </div>
            ))}
          </div>
          {scenarioData.recommendation && (
            <div style={{ fontSize: '12px', color: '#d1d5db', padding: '12px', backgroundColor: '#1a1d2e', borderRadius: '6px' }}>
              <strong style={{ color: '#60a5fa' }}>AI Recommendation:</strong> {scenarioData.recommendation}
            </div>
          )}
        </div>
      )}

      {scenarios.length === 0 ? (
        <div style={{ color: '#8896b0', padding: '20px', textAlign: 'center' }}>
          Run analysis to load base case scenario data
        </div>
      ) : (
        <>
          <div className="scenario-header">
            <h2>Scenario Modeling</h2>
            <button className="compare-btn" onClick={() => setShowComparison(!showComparison)}>
              {showComparison ? 'Hide Comparison' : 'Compare Scenarios'}
            </button>
          </div>

          <div className="scenario-tabs">
            {scenarios.map((scenario, idx) => (
              <button
                key={idx}
                className={`scenario-tab ${idx === selectedScenario ? 'active' : ''}`}
                onClick={() => setSelectedScenario(idx)}
              >
                <div className="tab-label">{scenario.name}</div>
                <div className="tab-type">{scenario.type}</div>
              </button>
            ))}
            <button className="add-scenario-btn" onClick={addScenario}>
              + Add Scenario
            </button>
          </div>

          {/* Scenario Editor */}
          {!showComparison && (
            <div className="scenario-editor">
                <div className="editor-header">
                  <input
                    type="text"
                    value={currentScenario.name}
                    onChange={(e) => updateScenario(selectedScenario, 'name', e.target.value)}
                    className="scenario-name-input"
                  />
                  <select
                    value={currentScenario.type}
                    onChange={(e) => updateScenario(selectedScenario, 'type', e.target.value as any)}
                    className="scenario-type-select"
                  >
                    <option value="base">Base Case</option>
                    <option value="upside">Upside</option>
                    <option value="downside">Downside</option>
                  </select>
              </div>

                <div className="assumptions-grid">
                  <div className="assumption-card">
                    <label>Revenue Growth Rate</label>
                    <div className="assumption-input-group">
                      <input
                        type="range"
                        min="-20"
                        max="50"
                        value={currentScenario.assumptions.revenueGrowth}
                        onChange={(e) =>
                          updateScenario(selectedScenario, 'assumptions.revenueGrowth', Number(e.target.value))
                        }
                        className="slider"
                      />
                      <input
                        type="number"
                        value={currentScenario.assumptions.revenueGrowth}
                        onChange={(e) =>
                          updateScenario(selectedScenario, 'assumptions.revenueGrowth', Number(e.target.value))
                        }
                        className="input-value"
                      />
                      <span>%</span>
                    </div>
                  </div>

                  <div className="assumption-card">
                    <label>Margin Improvement</label>
                    <div className="assumption-input-group">
                      <input
                        type="range"
                        min="-5"
                        max="10"
                        value={currentScenario.assumptions.marginImprovement}
                        onChange={(e) =>
                          updateScenario(selectedScenario, 'assumptions.marginImprovement', Number(e.target.value))
                        }
                        className="slider"
                      />
                      <input
                        type="number"
                        value={currentScenario.assumptions.marginImprovement}
                        onChange={(e) =>
                          updateScenario(selectedScenario, 'assumptions.marginImprovement', Number(e.target.value))
                        }
                        className="input-value"
                      />
                      <span>pp</span>
                    </div>
                  </div>

                  <div className="assumption-card">
                    <label>Headcount Growth</label>
                    <div className="assumption-input-group">
                      <input
                        type="range"
                        min="0"
                        max="20"
                        value={currentScenario.assumptions.headcountGrowth}
                        onChange={(e) =>
                          updateScenario(selectedScenario, 'assumptions.headcountGrowth', Number(e.target.value))
                        }
                        className="slider"
                      />
                      <input
                        type="number"
                        value={currentScenario.assumptions.headcountGrowth}
                        onChange={(e) =>
                          updateScenario(selectedScenario, 'assumptions.headcountGrowth', Number(e.target.value))
                        }
                        className="input-value"
                      />
                      <span>%</span>
                    </div>
                  </div>
              </div>

                {/* Impact Chart */}
                <div className="impact-chart">
                  <h3>Financial Impact (12 months)</h3>
                  <ResponsiveContainer width="100%" height={300}>
                    <LineChart data={currentScenario.projections}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis dataKey="month" stroke="#9CA3AF" />
                      <YAxis stroke="#9CA3AF" />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #4B5563' }}
                        labelStyle={{ color: '#E5E7EB' }}
                      />
                      <Legend />
                      <Line type="monotone" dataKey="revenue" stroke="#3B82F6" strokeWidth={2} />
                      <Line type="monotone" dataKey="ebitda" stroke="#10B981" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

          {/* Comparison View */}
          {showComparison && (
            <div className="scenario-comparison">
              <h3>Scenario Comparison</h3>

              {/* Summary Table */}
              <div className="comparison-table-container">
            <table className="comparison-table">
              <thead>
                <tr>
                  <th>Scenario</th>
                  <th>Revenue Growth</th>
                  <th>Margin Impact</th>
                  <th>Year 1 Revenue</th>
                  <th>Year 1 EBITDA</th>
                </tr>
              </thead>
              <tbody>
                {scenarios.map((scenario, idx) => {
                  const lastProjection = scenario.projections[scenario.projections.length - 1];
                  return (
                    <tr key={idx} className={`scenario-row ${scenario.type}`}>
                      <td className="scenario-name-cell">{scenario.name}</td>
                      <td>{scenario.assumptions.revenueGrowth}%</td>
                      <td>{scenario.assumptions.marginImprovement > 0 ? '+' : ''}{scenario.assumptions.marginImprovement}pp</td>
                      <td>{formatCurrencyMillions(lastProjection.revenue)}</td>
                      <td>{formatCurrencyMillions(lastProjection.ebitda)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
              </div>

              {/* Comparison Chart */}
              <div className="comparison-chart">
                <h4>Revenue Projection Comparison</h4>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={allProjections}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis dataKey="month" stroke="#9CA3AF" />
                    <YAxis stroke="#9CA3AF" />
                    <Tooltip contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #4B5563' }} />
                    <Legend />
                    {scenarios.map((scenario, idx) => (
                      <Line
                        key={idx}
                        type="monotone"
                        dataKey={`${scenario.name}.revenue`}
                        stroke={['#3B82F6', '#10B981', '#EF4444'][idx % 3]}
                        strokeWidth={2}
                        dot={false}
                      />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};

export default ScenarioBuilder;
