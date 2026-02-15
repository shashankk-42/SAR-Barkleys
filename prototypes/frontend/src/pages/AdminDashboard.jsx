import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth, ALL_ANALYSTS } from '../context/AuthContext'
import {
    Users, FileText, AlertTriangle, Shield, BarChart3,
    ArrowUpRight, UserPlus, Check, ChevronDown, Search,
    RefreshCw, Zap, Clock, TrendingUp
} from 'lucide-react'

// All cases in the system — admin sees everything
const ALL_CASES = [
    { id: 'SAR-847392', customer: 'Rajan Mehta', type: 'Structuring', amount: '₹50,00,000', step: 3, status: 'active', priority: 'high', assignedTo: 'Priya Sharma', assignedId: 'usr-004', g2Score: null, created: '2026-02-12' },
    { id: 'SAR-847210', customer: 'Priya Kapoor', type: 'Wire Fraud', amount: '₹12,40,000', step: 5, status: 'completed', priority: 'medium', assignedTo: 'Priya Sharma', assignedId: 'usr-004', g2Score: 91, created: '2026-02-11' },
    { id: 'SAR-846998', customer: 'Amit Singh', type: 'Money Laundering', amount: '₹1,20,00,000', step: 2, status: 'active', priority: 'high', assignedTo: 'Amit Reddy', assignedId: 'usr-006', g2Score: null, created: '2026-02-11' },
    { id: 'SAR-846750', customer: 'Neha Gupta', type: 'Identity Fraud', amount: '₹8,50,000', step: 4, status: 'active', priority: 'medium', assignedTo: 'Neha Kapoor', assignedId: 'usr-007', g2Score: null, created: '2026-02-10' },
    { id: 'SAR-846501', customer: 'Vikram Patel', type: 'Structuring', amount: '₹35,00,000', step: 5, status: 'filed', priority: 'low', assignedTo: 'Rohit Desai', assignedId: 'usr-008', g2Score: 88, created: '2026-02-09' },
    { id: 'SAR-846200', customer: 'Sunita Agarwal', type: 'Structuring', amount: '₹58,80,000', step: 1, status: 'pending', priority: 'high', assignedTo: null, assignedId: null, g2Score: null, created: '2026-02-12' },
    { id: 'SAR-846150', customer: 'Mohammed Khan', type: 'Money Laundering', amount: '₹25,00,000', step: 3, status: 'active', priority: 'high', assignedTo: 'Kavya Nair', assignedId: 'usr-009', g2Score: null, created: '2026-02-10' },
    { id: 'SAR-846001', customer: 'Deepak Joshi', type: 'Smurfing', amount: '₹67,00,000', step: 4, status: 'active', priority: 'medium', assignedTo: 'Amit Reddy', assignedId: 'usr-006', g2Score: null, created: '2026-02-09' },
    { id: 'SAR-845900', customer: 'Anita Rao', type: 'Wire Fraud', amount: '₹15,00,000', step: 2, status: 'active', priority: 'medium', assignedTo: null, assignedId: null, g2Score: null, created: '2026-02-12' },
    { id: 'SAR-845800', customer: 'Rajesh Kumar', type: 'Smurfing', amount: '₹42,00,000', step: 5, status: 'filed', priority: 'low', assignedTo: 'Kavya Nair', assignedId: 'usr-009', g2Score: 85, created: '2026-02-08' },
]

const stepLabels = ['Intake', 'Investigate', 'Generate', 'G1 Review', 'G2 Final']

function getRecommendedAnalyst(caseType) {
    // Grading-based assignment: sort by expertise match → G2 score → lowest workload
    const scored = ALL_ANALYSTS
        .filter(a => a.caseload < a.maxLoad)
        .map(a => {
            const expertiseMatch = a.expertise.includes('All') || a.expertise.includes(caseType) ? 20 : 0
            const g2Bonus = a.g2Score * 0.5
            const loadPenalty = (a.caseload / a.maxLoad) * 30
            return { ...a, score: expertiseMatch + g2Bonus - loadPenalty }
        })
        .sort((a, b) => b.score - a.score)
    return scored
}

export default function AdminDashboard() {
    const { user } = useAuth()
    const navigate = useNavigate()
    const [cases, setCases] = useState(ALL_CASES)
    const [assignModal, setAssignModal] = useState(null) // case id
    const [filterStatus, setFilterStatus] = useState('all')
    const [searchQuery, setSearchQuery] = useState('')

    const filteredCases = cases.filter(c => {
        const matchesStatus = filterStatus === 'all' ||
            (filterStatus === 'unassigned' ? !c.assignedTo : c.status === filterStatus)
        const matchesSearch = !searchQuery ||
            c.customer.toLowerCase().includes(searchQuery.toLowerCase()) ||
            c.id.toLowerCase().includes(searchQuery.toLowerCase()) ||
            c.type.toLowerCase().includes(searchQuery.toLowerCase())
        return matchesStatus && matchesSearch
    })

    const unassignedCount = cases.filter(c => !c.assignedTo).length
    const activeCount = cases.filter(c => c.status === 'active').length
    const filedCount = cases.filter(c => c.status === 'filed').length

    const assignCase = (caseId, analyst) => {
        setCases(prev => prev.map(c =>
            c.id === caseId ? { ...c, assignedTo: analyst.name, assignedId: analyst.id } : c
        ))
        setAssignModal(null)
    }

    const autoAssignAll = () => {
        setCases(prev => prev.map(c => {
            if (c.assignedTo) return c
            const recommended = getRecommendedAnalyst(c.type)
            if (recommended.length === 0) return c
            return { ...c, assignedTo: recommended[0].name, assignedId: recommended[0].id }
        }))
    }

    const currentCase = assignModal ? cases.find(c => c.id === assignModal) : null
    const recommendations = currentCase ? getRecommendedAnalyst(currentCase.type) : []

    return (
        <>
            <div className="page-header">
                <div>
                    <h1>Admin Dashboard</h1>
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                        Logged in as <strong>{user?.name}</strong> · Role: <span className="status-badge completed" style={{ fontSize: '0.7rem', padding: '2px 8px' }}>{user?.role?.replace('_', ' ')}</span>
                    </span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                    <button className="btn btn-secondary" onClick={autoAssignAll}>
                        <Zap size={15} /> Auto-Assign ({unassignedCount} unassigned)
                    </button>
                </div>
            </div>

            <div className="page-body animate-in">
                {/* Stats */}
                <div className="stats-row">
                    <div className="stat-card">
                        <div className="stat-icon amber"><AlertTriangle size={22} /></div>
                        <div className="stat-info"><h3>{unassignedCount}</h3><p>Unassigned Cases</p></div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><FileText size={22} /></div>
                        <div className="stat-info"><h3>{activeCount}</h3><p>Active Cases</p></div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon green"><Shield size={22} /></div>
                        <div className="stat-info"><h3>{filedCount}</h3><p>Filed This Month</p></div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon purple"><Users size={22} /></div>
                        <div className="stat-info"><h3>{ALL_ANALYSTS.length}</h3><p>Active Analysts</p></div>
                    </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: 20 }}>
                    {/* Cases Table */}
                    <div>
                        {/* Filters */}
                        <div className="filter-row" style={{ marginBottom: 16 }}>
                            <div className="search-bar">
                                <Search size={15} color="var(--text-muted)" />
                                <input placeholder="Search cases..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)} />
                            </div>
                            {['all', 'unassigned', 'active', 'completed', 'filed'].map(f => (
                                <button key={f} className={`btn btn-sm ${filterStatus === f ? 'btn-primary' : 'btn-secondary'}`}
                                    onClick={() => setFilterStatus(f)} style={{ textTransform: 'capitalize' }}>
                                    {f}
                                </button>
                            ))}
                        </div>

                        <div className="card">
                            <div className="card-header">
                                <h2>All Cases ({filteredCases.length})</h2>
                            </div>
                            <div className="card-body" style={{ padding: 0 }}>
                                <table className="data-table">
                                    <thead>
                                        <tr>
                                            <th>Case ID</th>
                                            <th>Customer</th>
                                            <th>Type</th>
                                            <th>Amount</th>
                                            <th>Step</th>
                                            <th>Priority</th>
                                            <th>Assigned To</th>
                                            <th>G2 Score</th>
                                            <th>Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {filteredCases.map(c => (
                                            <tr key={c.id} className={!c.assignedTo ? 'row-highlight' : ''}>
                                                <td style={{ fontWeight: 600 }}>{c.id}</td>
                                                <td>{c.customer}</td>
                                                <td><span className="status-badge active">{c.type}</span></td>
                                                <td style={{ fontFamily: 'monospace', fontWeight: 500 }}>{c.amount}</td>
                                                <td>
                                                    <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                                                        {c.step}/5 · {stepLabels[c.step - 1]}
                                                    </span>
                                                </td>
                                                <td><span className={`status-badge ${c.priority}`}>{c.priority}</span></td>
                                                <td>
                                                    {c.assignedTo ? (
                                                        <span style={{ fontSize: '0.85rem', fontWeight: 500 }}>{c.assignedTo}</span>
                                                    ) : (
                                                        <span className="status-badge pending" style={{ cursor: 'pointer' }} onClick={() => setAssignModal(c.id)}>
                                                            ⊕ Assign
                                                        </span>
                                                    )}
                                                </td>
                                                <td>
                                                    {c.g2Score ? (
                                                        <span style={{
                                                            fontWeight: 700, color: c.g2Score >= 85 ? 'var(--success)' : 'var(--warning)',
                                                            fontSize: '0.92rem'
                                                        }}>{c.g2Score}</span>
                                                    ) : (
                                                        <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>—</span>
                                                    )}
                                                </td>
                                                <td>
                                                    <div style={{ display: 'flex', gap: 6 }}>
                                                        {!c.assignedTo ? (
                                                            <button className="btn btn-sm btn-primary" onClick={() => setAssignModal(c.id)}>
                                                                <UserPlus size={13} /> Assign
                                                            </button>
                                                        ) : (
                                                            <button className="btn btn-sm btn-secondary" onClick={() => setAssignModal(c.id)}>
                                                                <RefreshCw size={13} /> Reassign
                                                            </button>
                                                        )}
                                                        <button className="btn btn-sm btn-secondary" onClick={() => navigate('/cases/847392')}>
                                                            <ArrowUpRight size={13} />
                                                        </button>
                                                    </div>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>

                    {/* Right: Analyst Workload */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                        <div className="card">
                            <div className="card-header"><h2>Analyst Workload</h2></div>
                            <div className="card-body">
                                {ALL_ANALYSTS.map(a => (
                                    <div key={a.id} className="analyst-row">
                                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
                                            <div className="analyst-avatar">{a.name.split(' ').map(n => n[0]).join('')}</div>
                                            <div>
                                                <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{a.name}</div>
                                                <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                                                    {a.role.replace('_', ' ')} · G2: <span style={{ fontWeight: 700, color: a.g2Score >= 85 ? 'var(--success)' : 'var(--warning)' }}>{a.g2Score}</span>
                                                </div>
                                            </div>
                                            <div style={{ marginLeft: 'auto', textAlign: 'right' }}>
                                                <div style={{ fontSize: '0.82rem', fontWeight: 600 }}>{a.caseload}/{a.maxLoad}</div>
                                                <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>cases</div>
                                            </div>
                                        </div>
                                        <div className="grade-bar" style={{ height: 6 }}>
                                            <div className={`grade-bar-fill ${a.caseload / a.maxLoad > 0.75 ? 'low' : a.caseload / a.maxLoad > 0.5 ? 'mid' : 'high'}`}
                                                style={{ width: `${(a.caseload / a.maxLoad) * 100}%` }} />
                                        </div>
                                        <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 4 }}>
                                            Expertise: {a.expertise.join(', ')}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        <div className="card">
                            <div className="card-header"><h2>Assignment Algorithm</h2></div>
                            <div className="card-body" style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                                <p style={{ marginBottom: 10, lineHeight: 1.6 }}>
                                    Cases are auto-assigned using a <strong>weighted scoring</strong> algorithm:
                                </p>
                                <div style={{ marginBottom: 6 }}><strong>1.</strong> Expertise match (+20 pts)</div>
                                <div style={{ marginBottom: 6 }}><strong>2.</strong> G2 historical score (×0.5)</div>
                                <div style={{ marginBottom: 6 }}><strong>3.</strong> Current workload penalty (−30 if full)</div>
                                <div style={{ marginTop: 10, padding: '8px 10px', borderRadius: 'var(--radius-sm)', background: 'var(--accent-light)', fontSize: '0.78rem' }}>
                                    💡 Higher G2 scores = more complex cases assigned
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Assignment Modal */}
            {assignModal && (
                <div className="modal-overlay" onClick={() => setAssignModal(null)}>
                    <div className="modal" onClick={e => e.stopPropagation()}>
                        <div className="modal-header">
                            <h2>Assign {currentCase.id}</h2>
                            <button className="modal-close" onClick={() => setAssignModal(null)}>×</button>
                        </div>
                        <div className="modal-body">
                            <div style={{ marginBottom: 16, padding: 12, background: 'var(--bg-input)', borderRadius: 'var(--radius-sm)' }}>
                                <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{currentCase.customer} — {currentCase.type}</div>
                                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Priority: {currentCase.priority} · Amount: {currentCase.amount}</div>
                            </div>

                            <h3 style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: 12, color: 'var(--text-secondary)' }}>
                                Recommended Analysts (by G2 Score & Expertise)
                            </h3>

                            {recommendations.map((a, i) => (
                                <div key={a.id} className={`assign-option ${i === 0 ? 'recommended' : ''}`}
                                    onClick={() => assignCase(currentCase.id, a)}>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flex: 1 }}>
                                        <div className="analyst-avatar">{a.name.split(' ').map(n => n[0]).join('')}</div>
                                        <div>
                                            <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>
                                                {a.name}
                                                {i === 0 && <span className="status-badge completed" style={{ marginLeft: 8, fontSize: '0.68rem' }}>Best Match</span>}
                                            </div>
                                            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                                                G2: <strong>{a.g2Score}</strong> · Load: {a.caseload}/{a.maxLoad} · {a.expertise.join(', ')}
                                            </div>
                                        </div>
                                    </div>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                        <div style={{
                                            width: 36, height: 36, borderRadius: '50%',
                                            background: `conic-gradient(${a.g2Score >= 85 ? 'var(--success)' : 'var(--warning)'} ${a.score * 3}deg, var(--border) 0deg)`,
                                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                                            fontSize: '0.72rem', fontWeight: 700
                                        }}>
                                            {Math.round(a.score)}
                                        </div>
                                        <button className="btn btn-sm btn-primary">
                                            <Check size={13} /> Assign
                                        </button>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            )}
        </>
    )
}
