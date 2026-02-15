import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ALERTS, ANALYSTS, CASES, DASHBOARD_STATS } from '../data/mockData'
import {
    AlertTriangle, FileText, Clock, CheckCircle, TrendingUp,
    Users, ArrowRight, Zap
} from 'lucide-react'

export default function AdminDashboard() {
    const navigate = useNavigate()
    const stats = DASHBOARD_STATS.admin
    const [selectedAlert, setSelectedAlert] = useState(null)
    const unassigned = ALERTS.filter(a => a.status === 'unassigned')

    const handleAssign = (alertId, analystId) => {
        setSelectedAlert(null)
        // Mock: in real app, this would call API
    }

    return (
        <>
            <div className="page-header">
                <h1>Admin Dashboard</h1>
                <div className="page-header-actions">
                    <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                        Last updated: {new Date().toLocaleTimeString()}
                    </span>
                </div>
            </div>

            <div className="page-body">
                {/* Stats Row */}
                <div className="stats-row animate-fade">
                    <div className="stat-card">
                        <div className="stat-icon chartreuse"><FileText size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.totalCases}</h3>
                            <p>Total Cases</p>
                            <span className="trend up">↑ 12% vs last month</span>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon amber"><Clock size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.pendingReview}</h3>
                            <p>Pending Review</p>
                            <span className="trend down">↑ 3 new today</span>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon red"><AlertTriangle size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.criticalAlerts}</h3>
                            <p>Critical Alerts</p>
                            <span className="trend down animate-pulse">● Active</span>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon green"><CheckCircle size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.filedThisMonth}</h3>
                            <p>Filed This Month</p>
                            <span className="trend up">↑ 8% vs target</span>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><TrendingUp size={22} /></div>
                        <div className="stat-info">
                            <h3>{stats.complianceRate}</h3>
                            <p>Compliance Rate</p>
                        </div>
                    </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '24px' }}>
                    {/* Unassigned Alerts */}
                    <div className="card animate-fade" style={{ animationDelay: '0.1s' }}>
                        <div className="card-header">
                            <h2><Zap size={16} style={{ marginRight: 6, color: 'var(--warning)' }} />Unassigned Alerts ({unassigned.length})</h2>
                        </div>
                        <div className="card-body" style={{ padding: 0 }}>
                            <table className="data-table">
                                <thead>
                                    <tr>
                                        <th>Alert ID</th>
                                        <th>Type</th>
                                        <th>Severity</th>
                                        <th>Amount</th>
                                        <th></th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {unassigned.map(alert => (
                                        <tr key={alert.id}>
                                            <td style={{ fontWeight: 600, fontFamily: 'monospace', fontSize: '0.78rem' }}>{alert.id}</td>
                                            <td>{alert.type}</td>
                                            <td><span className={`severity-badge ${alert.severity}`}>{alert.severity}</span></td>
                                            <td style={{ fontWeight: 600 }}>{alert.amount}</td>
                                            <td>
                                                <button
                                                    className="btn btn-primary btn-sm"
                                                    onClick={() => setSelectedAlert(selectedAlert === alert.id ? null : alert.id)}
                                                >
                                                    Assign
                                                </button>
                                                {selectedAlert === alert.id && (
                                                    <div style={{
                                                        position: 'absolute', background: 'var(--bg-card)', border: '1px solid var(--border)',
                                                        borderRadius: 'var(--radius-md)', padding: '12px', boxShadow: 'var(--shadow-lg)',
                                                        zIndex: 20, marginTop: 4, minWidth: 200
                                                    }}>
                                                        <div style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: 6, textTransform: 'uppercase' }}>
                                                            Select Analyst
                                                        </div>
                                                        {ANALYSTS.filter(a => a.caseload < a.maxLoad).map(analyst => (
                                                            <button
                                                                key={analyst.id}
                                                                onClick={() => handleAssign(alert.id, analyst.id)}
                                                                style={{
                                                                    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                                                                    width: '100%', padding: '8px 10px', background: 'none', border: 'none',
                                                                    borderRadius: 'var(--radius-sm)', cursor: 'pointer', fontFamily: 'var(--font)',
                                                                    fontSize: '0.82rem', transition: 'background 0.1s'
                                                                }}
                                                                onMouseEnter={e => e.target.style.background = 'var(--bg-input)'}
                                                                onMouseLeave={e => e.target.style.background = 'none'}
                                                            >
                                                                <span style={{ fontWeight: 600 }}>{analyst.name}</span>
                                                                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                                                                    {analyst.caseload}/{analyst.maxLoad} cases
                                                                </span>
                                                            </button>
                                                        ))}
                                                    </div>
                                                )}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>

                    {/* Active Cases */}
                    <div className="card animate-fade" style={{ animationDelay: '0.15s' }}>
                        <div className="card-header">
                            <h2><FileText size={16} style={{ marginRight: 6 }} />Active Cases</h2>
                            <button className="btn btn-ghost btn-sm" onClick={() => navigate('/alerts')}>
                                View All <ArrowRight size={14} />
                            </button>
                        </div>
                        <div className="card-body" style={{ padding: 0 }}>
                            <table className="data-table">
                                <thead>
                                    <tr>
                                        <th>Case</th>
                                        <th>Typology</th>
                                        <th>Status</th>
                                        <th>Analyst</th>
                                        <th>G1</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {CASES.map(c => (
                                        <tr key={c.id} onClick={() => navigate(`/cases/${c.id}`)}>
                                            <td style={{ fontWeight: 600, fontFamily: 'monospace', fontSize: '0.78rem' }}>{c.id.replace('SAR-2024-', '')}</td>
                                            <td>{c.typology}</td>
                                            <td><span className={`status-badge ${c.status}`}>{c.status.replace('-', ' ')}</span></td>
                                            <td>{c.assignedName}</td>
                                            <td>
                                                {c.g1Score ? (
                                                    <span style={{
                                                        fontWeight: 700,
                                                        color: c.g1Score >= 85 ? 'var(--success)' : c.g1Score >= 70 ? 'var(--warning)' : 'var(--danger)'
                                                    }}>
                                                        {c.g1Score}
                                                    </span>
                                                ) : '—'}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                {/* Analyst Performance Grid */}
                <div className="card animate-fade" style={{ animationDelay: '0.2s' }}>
                    <div className="card-header">
                        <h2><Users size={16} style={{ marginRight: 6 }} />Analyst Performance</h2>
                    </div>
                    <div className="card-body">
                        <div className="analyst-grid">
                            {ANALYSTS.map(analyst => (
                                <div className="analyst-card" key={analyst.id}>
                                    <div className="analyst-card-header">
                                        <div className="analyst-avatar">
                                            {analyst.name.split(' ').map(n => n[0]).join('')}
                                        </div>
                                        <div>
                                            <div className="analyst-name">{analyst.name}</div>
                                            <div className="analyst-role">{analyst.role.replace('_', ' ')}</div>
                                        </div>
                                    </div>
                                    <div className="analyst-stats">
                                        <div className="analyst-stat">
                                            <div className="value" style={{
                                                color: analyst.g2Score >= 90 ? 'var(--success)' : analyst.g2Score >= 80 ? 'var(--warning)' : 'var(--danger)'
                                            }}>{analyst.g2Score}</div>
                                            <div className="label">G2 Score</div>
                                        </div>
                                        <div className="analyst-stat">
                                            <div className="value">{analyst.caseload}/{analyst.maxLoad}</div>
                                            <div className="label">Caseload</div>
                                        </div>
                                    </div>
                                    <div className="analyst-tags">
                                        {analyst.expertise.map(tag => (
                                            <span className="analyst-tag" key={tag}>{tag}</span>
                                        ))}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
