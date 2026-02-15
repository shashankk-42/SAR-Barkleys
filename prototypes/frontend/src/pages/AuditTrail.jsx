import { useState } from 'react'
import { Search, Download, Filter, Clock, Bot, User, Settings } from 'lucide-react'

const auditEntries = [
    { time: '14:45:22', type: 'user', actor: 'Priya S.', action: 'Edited Narrative', detail: 'Modified paragraph 3: Added customer employment details', step: 4 },
    { time: '14:42:10', type: 'ai', actor: 'Llama 7B (G1)', action: 'G1 Grading Complete', detail: 'Overall score: 85/100. Issues: Missing employment info, no regulatory references.', step: 4 },
    { time: '14:38:45', type: 'ai', actor: 'Llama 13B', action: 'Narrative Generated', detail: 'Generated 847 words in 12.3s. Template: Money Laundering — Structuring. 6 citations linked.', step: 3 },
    { time: '14:35:12', type: 'ai', actor: 'RAG Pipeline', action: 'Similar Cases Retrieved', detail: 'Found 3 similar cases (92%, 87%, 81% similarity). Knowledge base: regulatory_guidelines_v4.', step: 3 },
    { time: '14:30:01', type: 'user', actor: 'Priya S.', action: 'Investigation Complete', detail: 'Completed 6/6 checklist items. Consolidated file created.', step: 2 },
    { time: '14:22:33', type: 'ai', actor: 'Llama 7B', action: 'OFAC Screening', detail: 'No matches found for "Rajan Mehta" in OFAC/SDN list.', step: 2 },
    { time: '14:20:15', type: 'ai', actor: 'Llama 7B', action: 'PEP Screening', detail: 'Not identified as Politically Exposed Person.', step: 2 },
    { time: '14:15:44', type: 'ai', actor: 'Llama 7B', action: 'False Positive Analysis', detail: '5W Analysis: Pattern unlikely to be legitimate business activity (confidence: 94%).', step: 2 },
    { time: '14:10:02', type: 'ai', actor: 'Llama 11B', action: 'Intake JSON Created', detail: 'Combined alert + KYC + 47 transactions into structured JSON. Data completeness: 96%.', step: 1 },
    { time: '14:08:30', type: 'system', actor: 'System', action: 'Case Assigned', detail: 'Auto-assigned to Priya S. based on: Structuring expertise (G2: 89), current workload (3/8).', step: 1 },
    { time: '14:08:00', type: 'system', actor: 'System', action: 'Alert Received', detail: 'Alert ALT-90234 ingested from Transaction Monitoring System. Priority: High.', step: 1 },
]

const stepLabels = { 1: 'Intake', 2: 'Investigation', 3: 'Generation', 4: 'G1 Review', 5: 'G2 Final' }

export default function AuditTrail() {
    const [filterStep, setFilterStep] = useState('all')
    const [filterType, setFilterType] = useState('all')

    const filtered = auditEntries.filter(e =>
        (filterStep === 'all' || e.step === Number(filterStep)) &&
        (filterType === 'all' || e.type === filterType)
    )

    const getIcon = (type) => {
        if (type === 'ai') return <Bot size={14} />
        if (type === 'user') return <User size={14} />
        return <Settings size={14} />
    }

    return (
        <>
            <div className="page-header">
                <div>
                    <h1>Audit Trail — Case #847392</h1>
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                        Complete decision log · 11 entries · Last updated 14:45
                    </span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                    <button className="btn btn-secondary"><Download size={15} /> Export PDF</button>
                    <button className="btn btn-secondary"><Download size={15} /> Export CSV</button>
                </div>
            </div>

            <div className="page-body animate-in">
                {/* Filters */}
                <div className="filter-row">
                    <div className="search-bar">
                        <Search size={15} color="var(--text-muted)" />
                        <input placeholder="Search audit log..." />
                    </div>
                    <select className="filter-select" value={filterStep} onChange={e => setFilterStep(e.target.value)}>
                        <option value="all">All Steps</option>
                        {Object.entries(stepLabels).map(([k, v]) => <option key={k} value={k}>Step {k}: {v}</option>)}
                    </select>
                    <select className="filter-select" value={filterType} onChange={e => setFilterType(e.target.value)}>
                        <option value="all">All Actors</option>
                        <option value="ai">AI Models</option>
                        <option value="user">Human</option>
                        <option value="system">System</option>
                    </select>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: 20 }}>
                    {/* Timeline */}
                    <div className="card">
                        <div className="card-header"><h2>Decision Timeline</h2></div>
                        <div className="card-body">
                            <div className="audit-timeline">
                                {filtered.map((entry, i) => (
                                    <div key={i} className={`audit-entry ${entry.type}`}>
                                        <div className="audit-time">
                                            <Clock size={11} style={{ marginRight: 4 }} />
                                            {entry.time} · Step {entry.step} ({stepLabels[entry.step]})
                                        </div>
                                        <div className="audit-action">
                                            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                                                {getIcon(entry.type)}
                                                <span style={{
                                                    color: entry.type === 'ai' ? 'var(--info)' : entry.type === 'user' ? 'var(--success)' : 'var(--text-muted)',
                                                    fontSize: '0.78rem', fontWeight: 600, marginRight: 6
                                                }}>{entry.actor}</span>
                                                {entry.action}
                                            </span>
                                        </div>
                                        <div className="audit-detail">{entry.detail}</div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>

                    {/* Summary Panel */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                        <div className="card">
                            <div className="card-header"><h2>Processing Summary</h2></div>
                            <div className="card-body" style={{ fontSize: '0.85rem', lineHeight: 2 }}>
                                <div><strong>Total Time:</strong> 37 min 22 sec</div>
                                <div><strong>AI Processing:</strong> 14 min 18 sec</div>
                                <div><strong>Human Review:</strong> 23 min 04 sec</div>
                                <div><strong>LLM Calls:</strong> 7</div>
                                <div><strong>Models Used:</strong> 3 (7B, 11B, 13B)</div>
                                <div><strong>Citations:</strong> 6 data-linked</div>
                                <div><strong>Edits Made:</strong> 1 (paragraph 3)</div>
                            </div>
                        </div>

                        <div className="card">
                            <div className="card-header"><h2>Data Sources Used</h2></div>
                            <div className="card-body">
                                {[
                                    { label: 'Transaction Data', desc: '47 transactions from TMS', pct: 100 },
                                    { label: 'KYC Profile', desc: 'Customer master data', pct: 100 },
                                    { label: 'OFAC/SDN List', desc: 'Sanctions screening', pct: 100 },
                                    { label: 'Past SARs (RAG)', desc: '3 similar cases retrieved', pct: 92 },
                                    { label: 'Regulatory Guide v4', desc: 'FinCEN guidelines', pct: 100 },
                                ].map((s, i) => (
                                    <div key={i} style={{ marginBottom: 12 }}>
                                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', marginBottom: 2 }}>
                                            <span style={{ fontWeight: 500 }}>{s.label}</span>
                                            <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>{s.pct}% used</span>
                                        </div>
                                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginBottom: 4 }}>{s.desc}</div>
                                        <div className="grade-bar"><div className="grade-bar-fill high" style={{ width: `${s.pct}%` }} /></div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
