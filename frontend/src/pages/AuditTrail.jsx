import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { CASES } from '../data/mockData'
import { Shield, ChevronDown, ChevronUp, Clock, Database, CheckCircle } from 'lucide-react'

export default function AuditTrail() {
    const { caseId } = useParams()
    const caseData = CASES.find(c => c.id === caseId) || CASES[0]
    const [expandedSteps, setExpandedSteps] = useState(new Set([1]))

    const toggleStep = (step) => {
        setExpandedSteps(prev => {
            const next = new Set(prev)
            if (next.has(step)) next.delete(step)
            else next.add(step)
            return next
        })
    }

    if (!caseData.auditTrail) {
        return (
            <>
                <div className="page-header"><h1>Audit Trail</h1></div>
                <div className="page-body">
                    <div className="card">
                        <div className="card-body" style={{ textAlign: 'center', padding: 48 }}>
                            <Shield size={40} style={{ color: 'var(--text-muted)', marginBottom: 12 }} />
                            <p style={{ color: 'var(--text-muted)' }}>No audit trail data available for this case.</p>
                        </div>
                    </div>
                </div>
            </>
        )
    }

    return (
        <>
            <div className="page-header">
                <h1>Audit Trail — {caseData.id}</h1>
                <div className="page-header-actions">
                    <button className="btn btn-secondary btn-sm" onClick={() => setExpandedSteps(new Set(caseData.auditTrail.map(s => s.step)))}>
                        Expand All
                    </button>
                    <button className="btn btn-secondary btn-sm" onClick={() => setExpandedSteps(new Set())}>
                        Collapse All
                    </button>
                </div>
            </div>

            <div className="page-body">
                {/* Summary Bar */}
                <div className="stats-row animate-fade" style={{ marginBottom: 20 }}>
                    <div className="stat-card">
                        <div className="stat-icon chartreuse"><Shield size={20} /></div>
                        <div className="stat-info">
                            <h3>{caseData.auditTrail.length}</h3>
                            <p>Pipeline Steps</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon green"><CheckCircle size={20} /></div>
                        <div className="stat-info">
                            <h3>{caseData.auditTrail.filter(s => s.status === 'completed').length}</h3>
                            <p>Completed</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><Database size={20} /></div>
                        <div className="stat-info">
                            <h3>{caseData.auditTrail.reduce((acc, s) => acc + s.dataPoints, 0)}</h3>
                            <p>Data Points Processed</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon amber"><Clock size={20} /></div>
                        <div className="stat-info">
                            <h3>{caseData.auditTrail.filter(s => s.duration).reduce((acc, s) => acc + parseFloat(s.duration), 0).toFixed(1)}s</h3>
                            <p>Total Processing Time</p>
                        </div>
                    </div>
                </div>

                {/* Audit Steps */}
                {caseData.auditTrail.map(step => {
                    const isExpanded = expandedSteps.has(step.step)
                    return (
                        <div className="audit-step animate-fade" key={step.step} style={{ animationDelay: `${step.step * 0.05}s` }}>
                            <div className="audit-step-header" onClick={() => toggleStep(step.step)}>
                                <div className="audit-step-num">{step.step}</div>
                                <div className="audit-step-title">{step.name}</div>
                                <div className="audit-step-meta">
                                    {step.status === 'completed' ? (
                                        <span style={{ display: 'flex', alignItems: 'center', gap: 4, color: 'var(--success)' }}>
                                            <CheckCircle size={14} /> {step.duration}
                                        </span>
                                    ) : (
                                        <span className="status-badge in-review">Pending</span>
                                    )}
                                </div>
                                <div style={{ color: 'var(--text-muted)', marginLeft: 8 }}>
                                    {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                                </div>
                            </div>

                            {isExpanded && (
                                <div className="audit-step-body animate-fade">
                                    <div className="audit-detail-row">
                                        <span className="audit-detail-label">Timestamp</span>
                                        <span className="audit-detail-value">
                                            {step.timestamp ? new Date(step.timestamp).toLocaleString() : 'Pending'}
                                        </span>
                                    </div>
                                    <div className="audit-detail-row">
                                        <span className="audit-detail-label">Duration</span>
                                        <span className="audit-detail-value">{step.duration || 'N/A'}</span>
                                    </div>
                                    <div className="audit-detail-row">
                                        <span className="audit-detail-label">Data Points</span>
                                        <span className="audit-detail-value">{step.dataPoints}</span>
                                    </div>
                                    <div className="audit-detail-row">
                                        <span className="audit-detail-label">Status</span>
                                        <span className="audit-detail-value">
                                            <span className={`status-badge ${step.status === 'completed' ? 'approved' : 'in-review'}`}>
                                                {step.status}
                                            </span>
                                        </span>
                                    </div>
                                    <div style={{ marginTop: 10, padding: '12px 14px', background: 'var(--bg-input)', borderRadius: 'var(--radius-sm)', fontSize: '0.82rem', lineHeight: 1.6, color: 'var(--text-secondary)' }}>
                                        <div style={{ fontWeight: 600, fontSize: '0.72rem', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: 4 }}>
                                            Reasoning
                                        </div>
                                        {step.details}
                                    </div>
                                </div>
                            )}
                        </div>
                    )
                })}
            </div>
        </>
    )
}
