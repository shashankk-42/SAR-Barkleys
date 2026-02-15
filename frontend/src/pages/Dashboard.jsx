import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { CASES, DASHBOARD_STATS } from '../data/mockData'
import { FileText, Clock, CheckCircle, TrendingUp, ArrowRight } from 'lucide-react'

const PIPELINE_LABELS = ['Alert Intake', 'Investigation', 'Narrative', 'G1 Grade', 'G2 Grade']

export default function Dashboard() {
    const navigate = useNavigate()
    const { user } = useAuth()
    const stats = DASHBOARD_STATS.analyst

    // Filter cases for the logged-in user (or show all for admin/CO)
    const myCases = CASES

    return (
        <>
            <div className="page-header">
                <h1>My Dashboard</h1>
                <div className="page-header-actions">
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
                        Welcome back, <strong>{user?.name}</strong>
                    </span>
                </div>
            </div>

            <div className="page-body">
                {/* Stats */}
                <div className="stats-row animate-fade">
                    <div className="stat-card">
                        <div className="stat-icon chartreuse"><FileText size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.myCases}</h3>
                            <p>My Cases</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon amber"><Clock size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.pendingAction}</h3>
                            <p>Pending Action</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon green"><CheckCircle size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.completedThisWeek}</h3>
                            <p>Completed This Week</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><TrendingUp size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.avgG1Score}</h3>
                            <p>Avg G1 Score</p>
                            <span className="trend up">↑ 3 pts vs last month</span>
                        </div>
                    </div>
                </div>

                {/* Case Cards */}
                <div className="card animate-fade" style={{ animationDelay: '0.1s' }}>
                    <div className="card-header">
                        <h2>Assigned Cases</h2>
                    </div>
                    <div className="card-body" style={{ padding: 0 }}>
                        <table className="data-table">
                            <thead>
                                <tr>
                                    <th>Case ID</th>
                                    <th>Customer</th>
                                    <th>Typology</th>
                                    <th>Pipeline Progress</th>
                                    <th>Status</th>
                                    <th>G1</th>
                                    <th>G2</th>
                                    <th></th>
                                </tr>
                            </thead>
                            <tbody>
                                {myCases.map(c => (
                                    <tr key={c.id} onClick={() => navigate(`/cases/${c.id}`)}>
                                        <td style={{ fontWeight: 600, fontFamily: 'monospace', fontSize: '0.78rem' }}>
                                            {c.id.replace('SAR-2024-', '')}
                                        </td>
                                        <td>{c.customer.name}</td>
                                        <td>{c.typology}</td>
                                        <td>
                                            <div style={{ display: 'flex', gap: 3, alignItems: 'center' }}>
                                                {PIPELINE_LABELS.map((label, i) => (
                                                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 3 }}>
                                                        <div
                                                            title={label}
                                                            style={{
                                                                width: 24, height: 24, borderRadius: '50%', fontSize: '0.65rem',
                                                                fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center',
                                                                background: i + 1 <= c.pipelineStep
                                                                    ? (i + 1 < c.pipelineStep ? 'var(--success)' : 'var(--accent)')
                                                                    : 'var(--border)',
                                                                color: i + 1 <= c.pipelineStep
                                                                    ? (i + 1 < c.pipelineStep ? 'white' : 'var(--text-primary)')
                                                                    : 'var(--text-muted)',
                                                            }}
                                                        >
                                                            {i + 1}
                                                        </div>
                                                        {i < 4 && (
                                                            <div style={{
                                                                width: 12, height: 2,
                                                                background: i + 1 < c.pipelineStep ? 'var(--success)' : 'var(--border)',
                                                            }} />
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        </td>
                                        <td><span className={`status-badge ${c.status}`}>{c.status.replace('-', ' ')}</span></td>
                                        <td>
                                            {c.g1Score ? (
                                                <span style={{
                                                    fontWeight: 700,
                                                    color: c.g1Score >= 85 ? 'var(--success)' : c.g1Score >= 70 ? 'var(--warning)' : 'var(--danger)'
                                                }}>{c.g1Score}</span>
                                            ) : '—'}
                                        </td>
                                        <td>
                                            {c.g2Score ? (
                                                <span style={{
                                                    fontWeight: 700,
                                                    color: c.g2Score >= 85 ? 'var(--success)' : c.g2Score >= 70 ? 'var(--warning)' : 'var(--danger)'
                                                }}>{c.g2Score}</span>
                                            ) : '—'}
                                        </td>
                                        <td>
                                            <button className="btn btn-ghost btn-sm" onClick={e => { e.stopPropagation(); navigate(`/cases/${c.id}`) }}>
                                                <ArrowRight size={14} />
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </>
    )
}
