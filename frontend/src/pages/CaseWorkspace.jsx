import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { CASES } from '../data/mockData'
import {
    Bold, Italic, Underline, List, AlignLeft, Type, Sparkles,
    CheckCircle, XCircle, Download, Printer
} from 'lucide-react'

const PIPELINE_LABELS = ['Alert Intake', 'Investigation', 'Narrative Draft', 'G1 Grading', 'G2 Grading']

export default function CaseWorkspace() {
    const { caseId } = useParams()
    const { hasPermission } = useAuth()
    const caseData = CASES.find(c => c.id === caseId) || CASES[0]

    const [activeDataTab, setActiveDataTab] = useState('customer')
    const dataTabs = ['customer', 'kyc', 'transactions']

    if (!caseData.customer?.dob) {
        // Minimal case — show limited view
        return (
            <>
                <div className="page-header">
                    <h1>Case: {caseData.id}</h1>
                </div>
                <div className="page-body">
                    <div className="card">
                        <div className="card-body" style={{ textAlign: 'center', padding: 48 }}>
                            <h3 style={{ color: 'var(--text-secondary)', marginBottom: 8 }}>Pipeline Step {caseData.pipelineStep} of 5</h3>
                            <p style={{ color: 'var(--text-muted)' }}>
                                This case is still in progress. Typology: <strong>{caseData.typology}</strong> · Customer: <strong>{caseData.customer.name}</strong>
                            </p>
                            <span className={`status-badge ${caseData.status}`} style={{ marginTop: 12, display: 'inline-flex' }}>
                                {caseData.status.replace('-', ' ')}
                            </span>
                        </div>
                    </div>
                </div>
            </>
        )
    }

    return (
        <>
            {/* Pipeline Steps */}
            <div className="step-pipeline">
                {PIPELINE_LABELS.map((label, i) => (
                    <div key={i} style={{ display: 'flex', alignItems: 'center' }}>
                        <div className={`step ${i + 1 < caseData.pipelineStep ? 'completed' : i + 1 === caseData.pipelineStep ? 'active' : ''}`}>
                            <div className="step-num">
                                {i + 1 < caseData.pipelineStep ? <CheckCircle size={14} /> : i + 1}
                            </div>
                            {label}
                        </div>
                        {i < 4 && <div className={`step-connector ${i + 1 < caseData.pipelineStep ? 'done' : ''}`} />}
                    </div>
                ))}
            </div>

            {/* 3-Column Editor Layout */}
            <div className="editor-layout">
                {/* LEFT: Data Panel */}
                <div className="data-panel">
                    <div className="data-panel-tabs">
                        {dataTabs.map(tab => (
                            <button
                                key={tab}
                                className={`data-panel-tab ${activeDataTab === tab ? 'active' : ''}`}
                                onClick={() => setActiveDataTab(tab)}
                            >
                                {tab.toUpperCase()}
                            </button>
                        ))}
                    </div>
                    <div className="data-panel-content">
                        {activeDataTab === 'customer' && caseData.customer && (
                            <div className="animate-fade">
                                {Object.entries(caseData.customer).map(([key, val]) => (
                                    <div className="data-field" key={key}>
                                        <label>{key.replace(/([A-Z])/g, ' $1').trim()}</label>
                                        <div className="value">{val}</div>
                                    </div>
                                ))}
                            </div>
                        )}
                        {activeDataTab === 'kyc' && caseData.kyc && (
                            <div className="animate-fade">
                                {Object.entries(caseData.kyc).map(([key, val]) => (
                                    <div className="data-field" key={key}>
                                        <label>{key.replace(/([A-Z])/g, ' $1').trim()}</label>
                                        <div className="value">{val}</div>
                                    </div>
                                ))}
                            </div>
                        )}
                        {activeDataTab === 'transactions' && caseData.transactions && (
                            <div className="animate-fade">
                                {caseData.transactions.map(txn => (
                                    <div key={txn.id} style={{
                                        padding: '10px 0', borderBottom: '1px solid var(--border-light)',
                                    }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 3 }}>
                                            <span style={{ fontWeight: 600, fontSize: '0.82rem' }}>{txn.type}</span>
                                            <span style={{ fontWeight: 700, fontSize: '0.85rem' }}>{txn.amount}</span>
                                        </div>
                                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                                            {txn.date} · {txn.branch}
                                        </div>
                                        {txn.flag && (
                                            <div style={{
                                                fontSize: '0.72rem', color: 'var(--danger)', fontWeight: 500, marginTop: 3,
                                                padding: '2px 6px', background: 'var(--danger-light)', borderRadius: 'var(--radius-sm)', display: 'inline-block'
                                            }}>
                                                ⚠ {txn.flag}
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                </div>

                {/* CENTER: Narrative Editor */}
                <div className="narrative-panel">
                    <div className="editor-toolbar">
                        <button className="toolbar-btn"><Bold size={14} /></button>
                        <button className="toolbar-btn"><Italic size={14} /></button>
                        <button className="toolbar-btn"><Underline size={14} /></button>
                        <div className="toolbar-divider" />
                        <button className="toolbar-btn"><List size={14} /></button>
                        <button className="toolbar-btn"><AlignLeft size={14} /></button>
                        <div className="toolbar-divider" />
                        <button className="toolbar-btn active"><Sparkles size={14} /></button>
                        <div style={{ flex: 1 }} />
                        <button className="btn btn-ghost btn-sm"><Download size={14} /> Export</button>
                        <button className="btn btn-ghost btn-sm"><Printer size={14} /> Print</button>
                    </div>

                    <div className="editor-area" contentEditable suppressContentEditableWarning>
                        {caseData.narrative?.sections.map((section, i) => (
                            <div key={i}>
                                <h3>{section.title}</h3>
                                <p>
                                    {section.content}
                                    {i === 1 && <span className="citation">[TXN-001–006]</span>}
                                    {i === 3 && <span className="citation">[FinCEN-2024-A001]</span>}
                                </p>
                                {i === 2 && (
                                    <div className="ai-suggestion">
                                        <div className="ai-icon">AI</div>
                                        <div>
                                            <strong>Suggestion:</strong> Consider adding the time gap between same-day deposits to strengthen the structuring pattern evidence.
                                        </div>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>

                    <div className="editor-footer">
                        <div className="completeness-bar">
                            <span>{caseData.narrative?.completeness}% Complete</span>
                            <div className="completeness-track">
                                <div className="completeness-fill" style={{ width: `${caseData.narrative?.completeness}%` }} />
                            </div>
                            <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                                {caseData.narrative?.wordCount} words
                            </span>
                        </div>
                        <div style={{ display: 'flex', gap: 8 }}>
                            {hasPermission('can_approve_narrative') && (
                                <>
                                    <button className="btn btn-danger btn-sm"><XCircle size={14} /> Reject</button>
                                    <button className="btn btn-success btn-sm"><CheckCircle size={14} /> Approve</button>
                                </>
                            )}
                        </div>
                    </div>
                </div>

                {/* RIGHT: Grading Panel */}
                <div className="grading-panel">
                    <h3 style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: 16 }}>Quality Grading</h3>

                    {/* G1 Grade */}
                    {caseData.g1Grading && (
                        <div className="grade-card animate-fade">
                            <h4>G1 — Automated</h4>
                            <div className={`grade-score ${caseData.g1Grading.overall >= 85 ? 'high' : caseData.g1Grading.overall >= 70 ? 'medium' : 'low'}`}>
                                {caseData.g1Grading.overall}<span style={{ fontSize: '0.9rem', fontWeight: 500 }}>/100</span>
                            </div>
                            <div className="grade-bar">
                                <div
                                    className={`grade-bar-fill ${caseData.g1Grading.overall >= 85 ? 'high' : caseData.g1Grading.overall >= 70 ? 'medium' : 'low'}`}
                                    style={{ width: `${caseData.g1Grading.overall}%` }}
                                />
                            </div>
                            <div style={{ marginTop: 12 }}>
                                {caseData.g1Grading.dimensions.map(dim => (
                                    <div className="grade-detail" key={dim.name}>
                                        <span>{dim.name}</span>
                                        <span style={{
                                            fontWeight: 700,
                                            color: dim.score >= 85 ? 'var(--success)' : dim.score >= 70 ? 'var(--warning)' : 'var(--danger)'
                                        }}>
                                            {dim.score}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* G2 Grade */}
                    <div className="grade-card" style={{ opacity: caseData.g2Score ? 1 : 0.5 }}>
                        <h4>G2 — Human Review</h4>
                        {caseData.g2Score ? (
                            <div className={`grade-score ${caseData.g2Score >= 85 ? 'high' : 'medium'}`}>
                                {caseData.g2Score}<span style={{ fontSize: '0.9rem', fontWeight: 500 }}>/100</span>
                            </div>
                        ) : (
                            <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', padding: '8px 0' }}>
                                ⏳ Awaiting human review
                            </div>
                        )}
                    </div>

                    {/* Confidence */}
                    <div style={{ marginTop: 16, padding: '12px', background: 'var(--bg-input)', borderRadius: 'var(--radius-sm)' }}>
                        <div style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: 6 }}>
                            AI Confidence
                        </div>
                        <div style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--success)' }}>94%</div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                            Based on data completeness, pattern strength, and typology match confidence.
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
