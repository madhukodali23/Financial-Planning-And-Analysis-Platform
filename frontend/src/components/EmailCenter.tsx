import React, { useState } from 'react';
import { sendTestEmail as apiSendTestEmail, sendKpiAlertEmail, sendForecastSummaryEmail, sendWeeklySummaryEmail } from '../services/api';
import './EmailCenter.css';

interface EmailTemplate {
  id: string;
  name: string;
  type: 'kpi_alert' | 'variance_report' | 'weekly_summary' | 'initiative_update';
  subject: string;
  recipient: string;
  lastSent?: Date;
  status: 'enabled' | 'disabled';
  frequency: 'daily' | 'weekly' | 'monthly';
}

interface EmailLog {
  id: string;
  recipient: string;
  subject: string;
  templateType: string;
  sentDate: Date;
  status: 'sent' | 'failed' | 'bounced';
}

interface EmailCenterProps {
  company: string;
}

const EmailCenter: React.FC<EmailCenterProps> = ({ company }) => {
  const [templates, setTemplates] = useState<EmailTemplate[]>([]);

  const [emailLogs, setEmailLogs] = useState<EmailLog[]>([]);
  const [sending, setSending] = useState(false);

  const [selectedTemplate, setSelectedTemplate] = useState<string | null>(null);
  const [editingTemplate, setEditingTemplate] = useState<EmailTemplate | null>(null);
  const [showNewTemplate, setShowNewTemplate] = useState(false);

  const toggleTemplateStatus = (id: string) => {
    setTemplates(
      templates.map((t) =>
        t.id === id ? { ...t, status: t.status === 'enabled' ? 'disabled' : 'enabled' } : t
      )
    );
  };

  const saveTemplate = (template: EmailTemplate) => {
    if (editingTemplate) {
      setTemplates(templates.map((t) => (t.id === template.id ? template : t)));
    } else {
      setTemplates([...templates, { ...template, id: String(templates.length + 1) }]);
    }
    setEditingTemplate(null);
    setShowNewTemplate(false);
  };

  const deleteTemplate = (id: string) => {
    setTemplates(templates.filter((t) => t.id !== id));
  };

  const getTemplateIcon = (
    _type: EmailTemplate['type']
  ): string => {
    return '';
  };

  const sendTestEmail = async (templateId: string) => {
    const template = templates.find((t) => t.id === templateId);
    if (!template) return;

    setSending(true);
    try {
      let result;
      if (template.type === 'kpi_alert') {
        result = await sendKpiAlertEmail(company);
      } else if (template.type === 'variance_report') {
        result = await sendForecastSummaryEmail(company);
      } else if (template.type === 'weekly_summary') {
        result = await sendWeeklySummaryEmail();
      } else {
        result = await apiSendTestEmail(template.recipient);
      }

      const newLog: EmailLog = {
        id: String(emailLogs.length + 1),
        recipient: template.recipient,
        subject: template.subject,
        templateType: template.type,
        sentDate: new Date(),
        status: result?.status === 'success' ? 'sent' : 'failed',
      };
      setEmailLogs([newLog, ...emailLogs]);
      setTemplates(templates.map(t => t.id === templateId ? { ...t, lastSent: new Date() } : t));
    } catch {
      const newLog: EmailLog = {
        id: String(emailLogs.length + 1),
        recipient: template.recipient,
        subject: template.subject,
        templateType: template.type,
        sentDate: new Date(),
        status: 'failed',
      };
      setEmailLogs([newLog, ...emailLogs]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="email-center">
      <div className="email-header">
        <h2>Email Notifications</h2>
        <button className="new-template-btn" onClick={() => setShowNewTemplate(!showNewTemplate)}>
          {showNewTemplate ? '✕ Close' : '+ New Template'}
        </button>
      </div>

      {/* New Template Form */}
      {showNewTemplate && (
        <TemplateForm
          template={editingTemplate}
          onSave={saveTemplate}
          onCancel={() => {
            setShowNewTemplate(false);
            setEditingTemplate(null);
          }}
        />
      )}

      <div className="email-content-grid">
        {/* Templates Section */}
        <div className="templates-section">
          <h3>Email Templates ({templates.length})</h3>
          <div className="templates-list">
            {templates.map((template) => (
              <div
                key={template.id}
                className={`template-card ${selectedTemplate === template.id ? 'selected' : ''} ${
                  template.status === 'disabled' ? 'disabled' : ''
                }`}
                onClick={() => setSelectedTemplate(template.id)}
              >
                <div className="template-header">
                  <div className="template-title">
                    <span className="template-icon">{getTemplateIcon(template.type)}</span>
                    <div>
                      <div className="template-name">{template.name}</div>
                      <div className="template-freq">{template.frequency.charAt(0).toUpperCase() + template.frequency.slice(1)}</div>
                    </div>
                  </div>
                  <button
                    className={`status-toggle ${template.status}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleTemplateStatus(template.id);
                    }}
                  >
                    {template.status === 'enabled' ? '✓' : 'OFF'}
                  </button>
                </div>

                <div className="template-info">
                  <div className="info-item">
                    <span className="info-label">Recipient:</span>
                    <span className="info-value">{template.recipient}</span>
                  </div>
                  {template.lastSent && (
                    <div className="info-item">
                      <span className="info-label">Last Sent:</span>
                      <span className="info-value">{template.lastSent.toLocaleDateString()}</span>
                    </div>
                  )}
                </div>

                {selectedTemplate === template.id && (
                  <div className="template-actions">
                    <button
                      className="action-btn test-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        sendTestEmail(template.id);
                      }}
                      disabled={sending}
                    >
                      {sending ? 'Sending...' : 'Send Test'}
                    </button>
                    <button
                      className="action-btn edit-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        setEditingTemplate(template);
                        setShowNewTemplate(true);
                      }}
                    >
                      Edit
                    </button>
                    <button
                      className="action-btn delete-btn"
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteTemplate(template.id);
                      }}
                    >
                      Delete
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Template Preview & Logs */}
        <div className="preview-logs-section">
          {/* Template Preview */}
          {selectedTemplate && (
            <div className="template-preview">
              <h3>Template Preview</h3>
              <div className="preview-box">
                <div className="preview-subject">
                  <strong>Subject:</strong>
                  <div className="preview-text">
                    {templates.find((t) => t.id === selectedTemplate)?.subject}
                  </div>
                </div>
                <div className="preview-body">
                  <strong>Body:</strong>
                  <div className="preview-text sample-body">
                    Dear Finance Team,<br />
                    <br />
                    Please find attached the latest KPI summary. Key highlights:
                    <br />• Revenue: On track vs. target<br />• EBITDA: 2% below target<br />
                    • Headcount: Within plan<br />
                    <br />
                    Action items:<br />• Review expense drivers<br />• Consider cost optimization initiatives
                    <br />
                    <br />
                    Best regards,<br />
                    FP&A Bot
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Email Logs */}
          <div className="email-logs">
            <h3>Recent Emails ({emailLogs.length})</h3>
            <div className="logs-table">
              <table>
                <thead>
                  <tr>
                    <th>Recipient</th>
                    <th>Subject</th>
                    <th>Sent Date</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {emailLogs.map((log) => (
                    <tr key={log.id} className={`status-${log.status}`}>
                      <td className="recipient-cell">{log.recipient}</td>
                      <td className="subject-cell">{log.subject}</td>
                      <td className="date-cell">
                        {log.sentDate.toLocaleDateString()} {log.sentDate.toLocaleTimeString()}
                      </td>
                      <td>
                        <span className={`status-badge ${log.status}`}>
                          {log.status === 'sent' ? '✓ Sent' : log.status === 'failed' ? '✗ Failed' : '⚠️ Bounced'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

interface TemplateFormProps {
  template?: EmailTemplate | null;
  onSave: (template: EmailTemplate) => void;
  onCancel: () => void;
}

const TemplateForm: React.FC<TemplateFormProps> = ({ template, onSave, onCancel }) => {
  const [formData, setFormData] = useState(
    template || {
      id: '',
      name: '',
      type: 'kpi_alert',
      subject: '',
      recipient: '',
      status: 'enabled',
      frequency: 'daily',
    }
  );

  return (
    <div className="template-form-container">
      <div className="template-form">
        <div className="form-group">
          <label>Template Name</label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g., Daily KPI Alert"
          />
        </div>

        <div className="form-group">
          <label>Template Type</label>
          <select value={formData.type} onChange={(e) => setFormData({ ...formData, type: e.target.value as any })}>
            <option value="kpi_alert">KPI Alert</option>
            <option value="variance_report">Variance Report</option>
            <option value="weekly_summary">Weekly Summary</option>
            <option value="initiative_update">Initiative Update</option>
          </select>
        </div>

        <div className="form-group">
          <label>Frequency</label>
          <select value={formData.frequency} onChange={(e) => setFormData({ ...formData, frequency: e.target.value as any })}>
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
          </select>
        </div>

        <div className="form-group">
          <label>Subject Line</label>
          <input
            type="text"
            value={formData.subject}
            onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
            placeholder="e.g., Daily KPI Status - {{date}}"
          />
        </div>

        <div className="form-group">
          <label>Recipients (comma-separated)</label>
          <input
            type="email"
            value={formData.recipient}
            onChange={(e) => setFormData({ ...formData, recipient: e.target.value })}
            placeholder="email@company.com"
          />
        </div>

        <div className="form-actions">
          <button className="save-btn" onClick={() => onSave(formData as EmailTemplate)}>
            Save Template
          </button>
          <button className="cancel-btn" onClick={onCancel}>
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
};

export default EmailCenter;
