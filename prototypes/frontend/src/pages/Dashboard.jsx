import {
    AlertTriangle, FileText, Clock, CheckCircle2,
    TrendingUp, Users, ArrowUpRight
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'

const recentCases = [
    { id: 'SAR-847392', customer: 'Rajan Mehta', type: 'Structuring', step: 3, status: 'active', amount: '₹50,00,000', priority: 'high' },
    { id: 'SAR-847210', customer: 'Priya Kapoor', type: 'Wire Fraud', step: 5, status: 'completed', amount: '₹12,40,000', priority: 'medium' },
    { id: 'SAR-846998', customer: 'Amit Singh', type: 'Money Laundering', step: 2, status: 'active', amount: '₹1,20,00,000', priority: 'high' },
    { id: 'SAR-846750', customer: 'Neha Gupta', type: 'Identity Fraud', step: 4, status: 'active', amount: '₹8,50,000', priority: 'medium' },
    { id: 'SAR-846501', customer: 'Vikram Joshi', type: 'Structuring', step: 5, status: 'filed', amount: '₹35,00,000', priority: 'low' },
]

const stepLabels = ['Intake', 'Investigate', 'Generate', 'G1 Review', 'G2 Final']

export default function Dashboard() {
    const navigate = useNavigate()

    return (
        <>
            <div className="page-header">
                <h1>Dashboard</h1>
                <div style={{ display: 'flex', gap: 8 }}>
                    <div className="search-bar">
                        <input placeholder="Search cases, customers..." />
                    </div>
                    <button className="btn btn-primary" onClick={() => navigate('/alerts')}>
                        <AlertTriangle size={15} /> View Alerts
                    </button>
                </div>
            </div>

            <div className="page-body animate-in">
                {/* Stats */}
                <div className="stats-row">
                    <div className="stat-card">
                        <div className="stat-icon amber"><AlertTriangle size={22} /></div>
                        <div className="stat-info">
                            <h3>47</h3>
                            <p>Pending Alerts</p>
                            <span className="trend up">↑ 12% this week</span>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><FileText size={22} /></div>
                        <div className="stat-info">
                            <h3>12</h3>
                            <p>Active Cases</p>
                            <span className="trend down">↓ 3 from yesterday</span>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon green"><CheckCircle2 size={22} /></div>
                        <div className="stat-info">
                            <h3>89</h3>
                            <p>SARs Filed (MTD)</p>
                            <span className="trend up">↑ 24% vs last month</span>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon purple"><Clock size={22} /></div>
                        <div className="stat-info">
                            <h3>42 min</h3>
                            <p>Avg. Time / SAR</p>
                            <span className="trend up">↓ 68% improvement</span>
                        </div>
                    </div>
                </div>

                {/* Performance Quick View */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: 20 }}>
                    {/* Cases Table */}
                    <div className="card">
                        <div className="card-header">
                            <h2>My Active Cases</h2>
                            <button className="btn btn-sm btn-secondary">View All</button>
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
                                        <th>Status</th>
                                        <th></th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {recentCases.map(c => (
                                        <tr key={c.id}>
                                            <td style={{ fontWeight: 600 }}>{c.id}</td>
                                            <td>{c.customer}</td>
                                            <td>{c.type}</td>
                                            <td style={{ fontFamily: 'monospace', fontWeight: 500 }}>{c.amount}</td>
                                            <td>
                                                <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                                                    {c.step}/5 · {stepLabels[c.step - 1]}
                                                </span>
                                            </td>
                                            <td><span className={`status-badge ${c.priority}`}>{c.priority}</span></td>
                                            <td><span className={`status-badge ${c.status}`}>{c.status}</span></td>
                                            <td>
                                                <button className="btn btn-sm btn-secondary" onClick={() => navigate('/cases/847392')}>
                                                    Open <ArrowUpRight size={13} />
                                                </button>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>

                    {/* Right side quick stats */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                        {/* G2 Performance */}
                        <div className="card">
                            <div className="card-header"><h2>My G2 Performance</h2></div>
                            <div className="card-body" style={{ textAlign: 'center' }}>
                                <div style={{ fontSize: '2.5rem', fontWeight: 800, color: 'var(--success)' }}>87</div>
                                <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: 12 }}>Average G2 Score</div>
                                <div className="grade-bar" style={{ marginBottom: 8 }}>
                                    <div className="grade-bar-fill high" style={{ width: '87%' }}></div>
                                </div>
                                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                                    <span>0</span><span>Target: 85</span><span>100</span>
                                </div>
                            </div>
                        </div>

                        {/* Quick Actions */}
                        <div className="card">
                            <div className="card-header"><h2>Quick Actions</h2></div>
                            <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                                <button className="btn btn-primary" style={{ width: '100%', justifyContent: 'center' }} onClick={() => navigate('/alerts')}>
                                    <AlertTriangle size={15} /> Pick New Alert
                                </button>
                                <button className="btn btn-secondary" style={{ width: '100%', justifyContent: 'center' }} onClick={() => navigate('/cases/847392')}>
                                    <FileText size={15} /> Resume Case #847392
                                </button>
                                <button className="btn btn-secondary" style={{ width: '100%', justifyContent: 'center' }}>
                                    <TrendingUp size={15} /> View My Stats
                                </button>
                            </div>
                        </div>

                        {/* Team Activity */}
                        <div className="card">
                            <div className="card-header"><h2>Team Activity</h2></div>
                            <div className="card-body" style={{ fontSize: '0.82rem' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10, color: 'var(--text-secondary)' }}>
                                    <Users size={14} /> <span><b>Priya S.</b> filed SAR-846501 — 12 min ago</span>
                                </div>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10, color: 'var(--text-secondary)' }}>
                                    <Users size={14} /> <span><b>Admin</b> assigned 5 new alerts — 1 hr ago</span>
                                </div>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--text-secondary)' }}>
                                    <Users size={14} /> <span><b>Vikram J.</b> completed investigation — 2 hrs ago</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
