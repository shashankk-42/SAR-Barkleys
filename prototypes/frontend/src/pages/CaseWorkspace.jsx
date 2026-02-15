import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
    Bold, Italic, Underline, List, AlignLeft, Quote,
    Sparkles, RefreshCw, Save, Send, ChevronRight,
    CheckCircle2, Eye, FileText, Network, Upload,
    User, CreditCard, Activity, AlertTriangle
} from 'lucide-react'

const steps = [
    { num: 1, label: 'Alert Intake' },
    { num: 2, label: 'Investigation' },
    { num: 3, label: 'Generate Narrative' },
    { num: 4, label: 'G1 Review' },
    { num: 5, label: 'G2 Final' },
]

const transactions = [
    { id: 'TXN-001', from: 'A/C ***4521', amount: '₹1,20,000', date: '2026-02-05', type: 'NEFT' },
    { id: 'TXN-002', from: 'A/C ***7832', amount: '₹98,000', date: '2026-02-05', type: 'IMPS' },
    { id: 'TXN-003', from: 'A/C ***1290', amount: '₹1,45,000', date: '2026-02-06', type: 'NEFT' },
    { id: 'TXN-004', from: 'A/C ***6634', amount: '₹89,000', date: '2026-02-06', type: 'IMPS' },
    { id: 'TXN-005', from: 'A/C ***3378', amount: '₹2,10,000', date: '2026-02-07', type: 'RTGS' },
    { id: 'TXN-006', from: 'A/C ***9901', amount: '₹1,05,000', date: '2026-02-07', type: 'NEFT' },
    { id: 'TXN-007', from: 'A/C ***5543', amount: '₹75,000', date: '2026-02-08', type: 'IMPS' },
]

const narrativeHTML = `<p><strong>Subject Information:</strong> The subject of this report, <strong>Rajan Mehta</strong> (DOB: 15-Mar-1978), maintains a savings account (A/C No. XXXX-1234) at the Mumbai Central branch since March 2019. The account was opened for personal banking purposes.</p>

<p><strong>Suspicious Activity:</strong> Between February 5–12, 2026, the subject's account received a total of <span class="citation" title="Click to view source transactions">₹50,00,000 from 47 different accounts</span> across multiple banks via NEFT, IMPS, and RTGS transfers. The individual transaction amounts ranged from ₹75,000 to ₹2,10,000, with most amounts structured below the ₹2,00,000 threshold.</p>

<div class="ai-suggestion"><div class="ai-icon">AI</div><div><strong>Suggestion:</strong> Consider adding details about the customer's stated occupation and expected account activity to strengthen the narrative. Typical monthly credits for this profile: ₹1,20,000.</div></div>

<p><strong>Pattern Analysis:</strong> The transaction pattern is consistent with the <span class="citation" title="Typology: Layering through multiple accounts">money laundering typology of "layering"</span>, where illicit funds are moved through multiple intermediary accounts to obscure the origin. Notably:</p>

<ul>
<li>47 unique sender accounts were identified across 12 different banks</li>
<li>All transactions occurred within a 7-day window</li>
<li>Immediately following the deposits, <span class="citation" title="Wire transfer: ₹48,50,000 to Dubai on Feb 10">₹48,50,000 was wire-transferred to a foreign account</span> in Dubai, UAE</li>
</ul>

<p><strong>Customer Response:</strong> When contacted on February 10, 2026, the subject stated the funds were "business investments from partners" but could not provide supporting documentation or identify the sending parties.</p>

<p><strong>Conclusion:</strong> Based on the unusual volume, pattern of structured deposits below reporting thresholds, rapid movement of funds to a foreign jurisdiction, and the customer's inability to provide legitimate business justification, this activity is assessed as <strong>highly suspicious</strong> and consistent with potential money laundering.</p>`

export default function CaseWorkspace() {
    const [currentStep, setCurrentStep] = useState(3)
    const [activeTab, setActiveTab] = useState('transactions')
    const navigate = useNavigate()

    return (
        <>
            {/* Header */}
            <div className="page-header">
                <div>
                    <h1>Case #SAR-847392</h1>
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                        Rajan Mehta · Structuring · Created Feb 12, 2026
                    </span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                    <button className="btn btn-secondary" onClick={() => navigate('/audit/847392')}>
                        <Eye size={15} /> Audit Trail
                    </button>
                    <button className="btn btn-success">
                        <Send size={15} /> Submit for Review
                    </button>
                </div>
            </div>

            {/* Step Pipeline */}
            <div className="step-pipeline">
                {steps.map((s, i) => (
                    <div key={s.num} style={{ display: 'flex', alignItems: 'center' }}>
                        <div
                            className={`step ${s.num < currentStep ? 'completed' : ''} ${s.num === currentStep ? 'active' : ''}`}
                            onClick={() => setCurrentStep(s.num)}
                        >
                            <div className="step-num">
                                {s.num < currentStep ? <CheckCircle2 size={14} /> : s.num}
                            </div>
                            {s.label}
                        </div>
                        {i < steps.length - 1 && (
                            <div className={`step-connector ${s.num < currentStep ? 'done' : ''}`} />
                        )}
                    </div>
                ))}
            </div>

            {/* Editor Layout */}
            <div className="editor-layout">
                {/* Left: Data Panel */}
                <div className="data-panel">
                    {/* Customer Profile Card */}
                    <div style={{ padding: 16, borderBottom: '1px solid var(--border)' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12 }}>
                            <div style={{
                                width: 40, height: 40, borderRadius: '50%',
                                background: 'linear-gradient(135deg, var(--accent), var(--info))',
                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                color: 'white', fontWeight: 700, fontSize: '0.9rem'
                            }}>RM</div>
                            <div>
                                <div style={{ fontWeight: 600, fontSize: '0.92rem' }}>Rajan Mehta</div>
                                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>A/C XXXX-1234 · Mumbai Central</div>
                            </div>
                        </div>
                        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                            <span className="status-badge high">High Risk</span>
                            <span className="status-badge active">Structuring</span>
                        </div>
                        <div style={{ marginTop: 12, fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.8 }}>
                            <div><User size={13} style={{ marginRight: 6 }} /> DOB: 15-Mar-1978</div>
                            <div><CreditCard size={13} style={{ marginRight: 6 }} /> PAN: ABCDE1234F</div>
                            <div><Activity size={13} style={{ marginRight: 6 }} /> Avg Monthly: ₹1,20,000</div>
                            <div><AlertTriangle size={13} style={{ marginRight: 6 }} /> Prior SARs: 0</div>
                        </div>
                    </div>

                    {/* Data Tabs */}
                    <div className="data-panel-tabs">
                        {['transactions', 'KYC', 'network', 'evidence'].map(tab => (
                            <button
                                key={tab}
                                className={`data-panel-tab ${activeTab === tab ? 'active' : ''}`}
                                onClick={() => setActiveTab(tab)}
                            >
                                {tab.charAt(0).toUpperCase() + tab.slice(1)}
                            </button>
                        ))}
                    </div>

                    {/* Transaction List */}
                    <div style={{ padding: 12 }}>
                        {activeTab === 'transactions' && (
                            <>
                                <div style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 8, padding: '0 4px' }}>
                                    47 transactions · ₹50,00,000 total
                                </div>
                                {transactions.map(t => (
                                    <div key={t.id} style={{
                                        padding: '10px 12px', borderRadius: 'var(--radius-sm)',
                                        marginBottom: 4, cursor: 'pointer',
                                        border: '1px solid var(--border)', fontSize: '0.82rem',
                                        transition: 'background 0.1s'
                                    }}
                                        onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-input)'}
                                        onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                                    >
                                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 2 }}>
                                            <span style={{ fontWeight: 600 }}>{t.id}</span>
                                            <span style={{ fontWeight: 600, color: 'var(--danger)' }}>{t.amount}</span>
                                        </div>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                                            <span>From: {t.from}</span>
                                            <span>{t.type} · {t.date}</span>
                                        </div>
                                    </div>
                                ))}
                                <div style={{ textAlign: 'center', padding: 12 }}>
                                    <button className="btn btn-sm btn-secondary">Load all 47 transactions</button>
                                </div>
                            </>
                        )}
                        {activeTab === 'KYC' && (
                            <div style={{ padding: 12, fontSize: '0.85rem', color: 'var(--text-secondary)', lineHeight: 2 }}>
                                <div><strong>Full Name:</strong> Rajan Prakash Mehta</div>
                                <div><strong>Address:</strong> 42, Andheri West, Mumbai 400058</div>
                                <div><strong>Occupation:</strong> Self-employed (Trading)</div>
                                <div><strong>Account Since:</strong> March 2019</div>
                                <div><strong>Annual Income:</strong> ₹12,00,000 (declared)</div>
                                <div><strong>ID Verified:</strong> Aadhaar + PAN ✓</div>
                                <div><strong>Nominee:</strong> Sunita Mehta (Wife)</div>
                            </div>
                        )}
                        {activeTab === 'network' && (
                            <div className="network-graph-container" style={{ margin: 8, minHeight: 300, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                                <div style={{ textAlign: 'center' }}>
                                    <Network size={40} style={{ marginBottom: 8, opacity: 0.4 }} />
                                    <div>Entity Network Graph</div>
                                    <div style={{ fontSize: '0.75rem' }}>47 linked entities detected</div>
                                </div>
                            </div>
                        )}
                        {activeTab === 'evidence' && (
                            <div style={{ padding: 12 }}>
                                <div style={{
                                    border: '2px dashed var(--border)', borderRadius: 'var(--radius-md)',
                                    padding: 30, textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.85rem'
                                }}>
                                    <Upload size={24} style={{ marginBottom: 8, opacity: 0.5 }} />
                                    <div>Drop files here or click to upload</div>
                                    <div style={{ fontSize: '0.72rem', marginTop: 4 }}>PDF, DOC, XLS, Images</div>
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* Center: Narrative Editor */}
                <div className="narrative-panel">
                    <div className="editor-toolbar">
                        <button className="toolbar-btn" title="Bold"><Bold size={15} /></button>
                        <button className="toolbar-btn" title="Italic"><Italic size={15} /></button>
                        <button className="toolbar-btn" title="Underline"><Underline size={15} /></button>
                        <div className="toolbar-divider" />
                        <button className="toolbar-btn" title="List"><List size={15} /></button>
                        <button className="toolbar-btn" title="Align"><AlignLeft size={15} /></button>
                        <button className="toolbar-btn" title="Quote"><Quote size={15} /></button>
                        <div className="toolbar-divider" />
                        <button className="toolbar-btn active" title="AI Suggestions">
                            <Sparkles size={15} />
                        </button>
                        <div style={{ marginLeft: 'auto', display: 'flex', gap: 6 }}>
                            <button className="btn btn-sm btn-secondary"><RefreshCw size={13} /> Regenerate</button>
                            <button className="btn btn-sm btn-primary"><Sparkles size={13} /> AI Enhance</button>
                        </div>
                    </div>

                    <div
                        className="editor-area"
                        contentEditable
                        suppressContentEditableWarning
                        dangerouslySetInnerHTML={{ __html: narrativeHTML }}
                    />

                    <div className="editor-footer">
                        <div className="completeness-bar">
                            <span>Completeness:</span>
                            <div className="completeness-track">
                                <div className="completeness-fill" style={{ width: '78%' }} />
                            </div>
                            <span style={{ fontWeight: 600, color: 'var(--warning)' }}>78%</span>
                        </div>
                        <div style={{ display: 'flex', gap: 8 }}>
                            <button className="btn btn-secondary"><Save size={14} /> Save Draft</button>
                            <button className="btn btn-primary"><Send size={14} /> Submit for G1</button>
                        </div>
                    </div>
                </div>

                {/* Right: Grading Panel */}
                <div className="grading-panel">
                    <h3 style={{ fontSize: '0.92rem', fontWeight: 700, marginBottom: 16 }}>G1 Quality Score</h3>

                    {/* Overall Score */}
                    <div style={{ textAlign: 'center', marginBottom: 20 }}>
                        <div style={{
                            width: 80, height: 80, borderRadius: '50%',
                            border: '4px solid var(--success)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            margin: '0 auto', fontSize: '1.5rem', fontWeight: 800, color: 'var(--success)'
                        }}>85</div>
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 6 }}>Overall Score</div>
                    </div>

                    {/* Breakdown */}
                    <div className="grade-section">
                        <h3>Score Breakdown</h3>
                        {[
                            { label: 'Completeness', score: 78, color: 'mid' },
                            { label: 'Clarity', score: 92, color: 'high' },
                            { label: 'Compliance', score: 88, color: 'high' },
                            { label: 'Citations', score: 82, color: 'mid' },
                        ].map(g => (
                            <div key={g.label} style={{ marginBottom: 14 }}>
                                <div className="grade-item">
                                    <span className="label">{g.label}</span>
                                    <span className="score" style={{ color: g.color === 'high' ? 'var(--success)' : 'var(--warning)' }}>{g.score}/100</span>
                                </div>
                                <div className="grade-bar">
                                    <div className={`grade-bar-fill ${g.color}`} style={{ width: `${g.score}%` }} />
                                </div>
                            </div>
                        ))}
                    </div>

                    <hr style={{ border: 'none', borderTop: '1px solid var(--border)', margin: '16px 0' }} />

                    {/* Issues */}
                    <div className="grade-section">
                        <h3>Issues Found</h3>
                        {[
                            { text: 'Missing customer employment details', severity: 'warning' },
                            { text: 'Add specific regulation references', severity: 'info' },
                            { text: 'Consider including account opening purpose', severity: 'info' },
                        ].map((issue, i) => (
                            <div key={i} style={{
                                padding: '8px 10px', borderRadius: 'var(--radius-sm)',
                                background: issue.severity === 'warning' ? 'var(--warning-light)' : 'var(--accent-light)',
                                color: issue.severity === 'warning' ? '#92400e' : 'var(--accent-dark)',
                                fontSize: '0.78rem', marginBottom: 6, cursor: 'pointer'
                            }}>
                                {issue.severity === 'warning' ? '⚠️' : '💡'} {issue.text}
                            </div>
                        ))}
                    </div>

                    <hr style={{ border: 'none', borderTop: '1px solid var(--border)', margin: '16px 0' }} />

                    {/* Checklist */}
                    <div className="grade-section">
                        <h3>Required Elements</h3>
                        {[
                            { text: 'Subject identification', done: true },
                            { text: 'Suspicious activity description', done: true },
                            { text: 'Transaction details', done: true },
                            { text: 'Customer response/contact', done: true },
                            { text: 'Typology classification', done: true },
                            { text: 'Employment information', done: false },
                            { text: 'Regulatory references', done: false },
                        ].map((item, i) => (
                            <div key={i} style={{
                                display: 'flex', alignItems: 'center', gap: 8,
                                fontSize: '0.82rem', marginBottom: 6, color: item.done ? 'var(--success)' : 'var(--text-muted)'
                            }}>
                                {item.done ? <CheckCircle2 size={14} /> : <span style={{ width: 14, height: 14, border: '2px solid var(--border)', borderRadius: 3, display: 'inline-block' }} />}
                                <span style={{ textDecoration: item.done ? 'none' : 'none' }}>{item.text}</span>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </>
    )
}
