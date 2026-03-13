import React, { useState } from 'react';
import type { Report as ReportData } from '../types';
import './ReportsExports.css';

interface ReportItem {
  id: string;
  name: string;
  type: 'board_pack' | 'variance' | 'kpi_dashboard' | 'initiative_tracker';
  generatedDate: Date;
  size: string;
  status: 'ready' | 'generating';
}

interface ReportsExportsProps {
  company: string;
  reportData?: ReportData;
}

const ReportsExports: React.FC<ReportsExportsProps> = ({ company, reportData }) => {
  const [reports, setReports] = useState<ReportItem[]>([]);

  const [generatingType, setGeneratingType] = useState<string | null>(null);
  const [exportFormat, setExportFormat] = useState<'pdf' | 'excel'>('pdf');

  const generateReport = (type: ReportItem['type']) => {
    setGeneratingType(type);

    // Simulate generation delay
    setTimeout(() => {
      const newReport: ReportItem = {
        id: String(reports.length + 1),
        name: `${type === 'board_pack' ? 'Board Pack' : type === 'variance' ? 'Variance Report' : type === 'kpi_dashboard' ? 'KPI Dashboard' : 'Initiative Tracker'} - ${new Date().toLocaleDateString()}`,
        type,
        generatedDate: new Date(),
        size: Math.random() > 0.5 ? '2.4 MB' : '1.8 MB',
        status: 'ready',
      };

      setReports([newReport, ...reports]);
      setGeneratingType(null);
    }, 3000);
  };

  const downloadReport = (reportId: string) => {
    const report = reports.find(r => r.id === reportId);
    if (report) {
      // Simulate download
      const link = document.createElement('a');
      link.href = `#`;
      link.download = `${report.name}.${exportFormat}`;
      link.click();
      console.log(`Downloading: ${report.name}.${exportFormat}`);
    }
  };

  const deleteReport = (reportId: string) => {
    setReports(reports.filter(r => r.id !== reportId));
  };

  const getReportIcon = (type: ReportItem['type']): string => {
    const icons = {
      board_pack: '',
      variance: '',
      kpi_dashboard: '',
      initiative_tracker: '',
    };
    return icons[type];
  };

  const getReportDescription = (type: ReportItem['type']): string => {
    const descriptions = {
      board_pack: 'Executive summary with P&L, variances, and KPI scorecard',
      variance: 'Detailed variance analysis with driver breakdown',
      kpi_dashboard: 'KPI performance dashboard with trends and benchmarks',
      initiative_tracker: 'Strategic initiative status and ROI tracking',
    };
    return descriptions[type];
  };

  return (
    <div className="reports-exports">
      <div className="reports-header">
        <h2>Reports & Exports</h2>
        <div className="export-format-selector">
          <label>Export Format:</label>
          <select value={exportFormat} onChange={(e) => setExportFormat(e.target.value as any)}>
            <option value="pdf">PDF</option>
            <option value="excel">Excel (.xlsx)</option>
          </select>
        </div>
      </div>

      {/* AI Report Summary from Backend */}
      {reportData && reportData.summary && (
        <div style={{
          backgroundColor: '#111827',
          border: '1px solid #2d3142',
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
        }}>
          <h3 style={{ fontSize: '16px', marginBottom: '12px', color: '#e0e0e0' }}>
            AI Executive Summary — {company}
          </h3>
          <p style={{ fontSize: '13px', color: '#d1d5db', lineHeight: '1.6', marginBottom: '16px' }}>
            {reportData.summary}
          </p>

          {reportData.key_insights.length > 0 && (
            <div style={{ marginBottom: '12px' }}>
              <h4 style={{ fontSize: '13px', color: '#60a5fa', marginBottom: '8px' }}>Key Insights</h4>
              {reportData.key_insights.map((insight, i) => (
                <div key={i} style={{ fontSize: '12px', color: '#d1d5db', padding: '8px', backgroundColor: '#1a1d2e', borderRadius: '4px', marginBottom: '4px' }}>
                  <strong style={{ color: insight.priority === 'high' ? '#ef4444' : '#fbbf24' }}>[{insight.priority}]</strong> {insight.title} — {insight.description}
                </div>
              ))}
            </div>
          )}

          {reportData.risks.length > 0 && (
            <div style={{ marginBottom: '12px' }}>
              <h4 style={{ fontSize: '13px', color: '#ef4444', marginBottom: '8px' }}>Risks</h4>
              {reportData.risks.map((risk, i) => (
                <div key={i} style={{ fontSize: '12px', color: '#d1d5db', padding: '8px', backgroundColor: '#1a1d2e', borderRadius: '4px', marginBottom: '4px' }}>
                  <strong>[{risk.priority}]</strong> {risk.title} — {risk.description}
                </div>
              ))}
            </div>
          )}

          {reportData.recommendations.length > 0 && (
            <div>
              <h4 style={{ fontSize: '13px', color: '#10b981', marginBottom: '8px' }}>Recommendations</h4>
              {reportData.recommendations.map((rec, i) => (
                <div key={i} style={{ fontSize: '12px', color: '#d1d5db', padding: '8px', backgroundColor: '#1a1d2e', borderRadius: '4px', marginBottom: '4px' }}>
                  <strong>[{rec.priority}]</strong> {rec.title} — {rec.description}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Generate Reports Section */}
      <div className="generate-section">
        <h3>Generate New Report</h3>
        <div className="report-templates">
          <div className="template-card">
            <h4>Board Pack (Executive Summary)</h4>
            <p>Professional presentation with P&L, variance analysis, and KPI scorecard. Ideal for board meetings.</p>
            <button
              className="generate-btn"
              onClick={() => generateReport('board_pack')}
              disabled={generatingType !== null}
            >
              {generatingType === 'board_pack' ? (
                <>
                  <span className="spinner"></span> Generating...
                </>
              ) : (
                'Generate PDF'
              )}
            </button>
          </div>

          <div className="template-card">
            <h4>Variance Analysis</h4>
            <p>Deep-dive into revenue and expense variances with detailed driver analysis and commentary.</p>
            <button
              className="generate-btn"
              onClick={() => generateReport('variance')}
              disabled={generatingType !== null}
            >
              {generatingType === 'variance' ? (
                <>
                  <span className="spinner"></span> Generating...
                </>
              ) : (
                'Generate PDF'
              )}
            </button>
          </div>

          <div className="template-card">
            <h4>KPI Dashboard</h4>
            <p>Interactive KPI dashboard with monthly trends, benchmarks, and performance status.</p>
            <button
              className="generate-btn"
              onClick={() => generateReport('kpi_dashboard')}
              disabled={generatingType !== null}
            >
              {generatingType === 'kpi_dashboard' ? (
                <>
                  <span className="spinner"></span> Generating...
                </>
              ) : (
                'Generate Excel'
              )}
            </button>
          </div>

          <div className="template-card">
            <h4>Initiative Tracker</h4>
            <p>Strategic initiatives status, ROI analysis, and progress tracking vs. business case.</p>
            <button
              className="generate-btn"
              onClick={() => generateReport('initiative_tracker')}
              disabled={generatingType !== null}
            >
              {generatingType === 'initiative_tracker' ? (
                <>
                  <span className="spinner"></span> Generating...
                </>
              ) : (
                'Generate PDF'
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Recent Reports Section */}
      <div className="reports-list-section">
        <h3>Recent Reports ({reports.length})</h3>
        <div className="reports-list">
          {reports.length === 0 ? (
            <div className="empty-state">
              <p>No reports generated yet. Create one above to get started.</p>
            </div>
          ) : (
            reports.map((report) => (
              <div key={report.id} className={`report-item status-${report.status}`}>
                <div className="report-icon">{getReportIcon(report.type)}</div>
                <div className="report-details">
                  <div className="report-name">{report.name}</div>
                  <div className="report-desc">{getReportDescription(report.type)}</div>
                  <div className="report-meta">
                    <span className="meta-item">
                      {report.generatedDate.toLocaleDateString()}
                    </span>
                    <span className="meta-item">
                      {report.size}
                    </span>
                    <span className={`status-badge ${report.status}`}>
                      {report.status === 'ready' ? '✓ Ready' : 'Generating...'}
                    </span>
                  </div>
                </div>
                <div className="report-actions">
                  {report.status === 'ready' && (
                    <>
                      <button
                        className="action-btn download-btn"
                        onClick={() => downloadReport(report.id)}
                      >
                        Download
                      </button>
                      <button
                        className="action-btn delete-btn"
                        onClick={() => deleteReport(report.id)}
                      >
                        Delete
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Email Distribution Section */}
      <div className="email-distribution-section">
        <h3>Share Report via Email</h3>
        <div className="email-form">
          <div className="form-group">
            <label>Select Report to Share:</label>
            <select className="form-select">
              <option>Choose a report...</option>
              {reports.filter(r => r.status === 'ready').map(r => (
                <option key={r.id} value={r.id}>{r.name}</option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label>Recipients (comma-separated):</label>
            <input
              type="email"
              placeholder="john@company.com, jane@company.com"
              className="form-input"
            />
          </div>

          <div className="form-group">
            <label>Message:</label>
            <textarea
              placeholder="Add a message to recipients..."
              className="form-textarea"
              rows={3}
            ></textarea>
          </div>

          <button className="send-btn">Send via Email</button>
        </div>
      </div>
    </div>
  );
};

export default ReportsExports;
