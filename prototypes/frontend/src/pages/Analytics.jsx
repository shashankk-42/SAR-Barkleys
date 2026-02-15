import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line } from 'recharts'
import { TrendingUp, FileText, Clock, Users } from 'lucide-react'

const monthlyData = [
    { month: 'Sep', filed: 62, pending: 18 },
    { month: 'Oct', filed: 71, pending: 22 },
    { month: 'Nov', filed: 68, pending: 15 },
    { month: 'Dec', filed: 84, pending: 19 },
    { month: 'Jan', filed: 78, pending: 25 },
    { month: 'Feb', filed: 89, pending: 47 },
]

const typeData = [
    { name: 'Structuring', value: 34, color: '#0ea5e9' },
    { name: 'Wire Fraud', value: 22, color: '#8b5cf6' },
    { name: 'Money Laundering', value: 28, color: '#ef4444' },
    { name: 'Identity Fraud', value: 10, color: '#f59e0b' },
    { name: 'Other', value: 6, color: '#94a3b8' },
]

const timeData = [
    { month: 'Sep', manual: 320, ai: 55 },
    { month: 'Oct', manual: 310, ai: 48 },
    { month: 'Nov', manual: 300, ai: 44 },
    { month: 'Dec', manual: 330, ai: 42 },
    { month: 'Jan', manual: 310, ai: 40 },
    { month: 'Feb', manual: 340, ai: 38 },
]

const analysts = [
    { name: 'Priya S.', cases: 18, avgG2: 91, avgTime: '35 min' },
    { name: 'Vikram J.', cases: 15, avgG2: 87, avgTime: '42 min' },
    { name: 'Amit R.', cases: 14, avgG2: 84, avgTime: '48 min' },
    { name: 'Neha K.', cases: 12, avgG2: 89, avgTime: '39 min' },
    { name: 'Sanjay M.', cases: 10, avgG2: 82, avgTime: '52 min' },
]

export default function Analytics() {
    return (
        <>
            <div className="page-header">
                <h1>Analytics</h1>
                <div style={{ display: 'flex', gap: 8 }}>
                    <select className="filter-select"><option>Last 6 Months</option><option>Last 12 Months</option><option>YTD</option></select>
                </div>
            </div>

            <div className="page-body animate-in">
                {/* Stats Row */}
                <div className="stats-row">
                    <div className="stat-card">
                        <div className="stat-icon green"><TrendingUp size={22} /></div>
                        <div className="stat-info"><h3>452</h3><p>Total SARs Filed (6mo)</p></div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><Clock size={22} /></div>
                        <div className="stat-info"><h3>42 min</h3><p>Avg Time / SAR (AI-assisted)</p></div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon purple"><FileText size={22} /></div>
                        <div className="stat-info"><h3>87.2</h3><p>Avg G2 Score</p></div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon amber"><Users size={22} /></div>
                        <div className="stat-info"><h3>12</h3><p>Active Analysts</p></div>
                    </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>
                    {/* Monthly Filing Chart */}
                    <div className="card">
                        <div className="card-header"><h2>Monthly SAR Filings</h2></div>
                        <div className="card-body">
                            <ResponsiveContainer width="100%" height={250}>
                                <BarChart data={monthlyData}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                    <XAxis dataKey="month" fontSize={12} />
                                    <YAxis fontSize={12} />
                                    <Tooltip contentStyle={{ borderRadius: 8, border: '1px solid #e2e8f0' }} />
                                    <Bar dataKey="filed" fill="#0ea5e9" radius={[4, 4, 0, 0]} name="Filed" />
                                    <Bar dataKey="pending" fill="#f59e0b" radius={[4, 4, 0, 0]} name="Pending" />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* SAR Types Pie */}
                    <div className="card">
                        <div className="card-header"><h2>SAR Types Distribution</h2></div>
                        <div className="card-body" style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
                            <ResponsiveContainer width="50%" height={250}>
                                <PieChart>
                                    <Pie data={typeData} cx="50%" cy="50%" outerRadius={90} innerRadius={50} paddingAngle={3} dataKey="value">
                                        {typeData.map((d, i) => <Cell key={i} fill={d.color} />)}
                                    </Pie>
                                    <Tooltip />
                                </PieChart>
                            </ResponsiveContainer>
                            <div style={{ fontSize: '0.82rem' }}>
                                {typeData.map((d, i) => (
                                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                                        <div style={{ width: 10, height: 10, borderRadius: 2, background: d.color }} />
                                        <span>{d.name}</span>
                                        <span style={{ marginLeft: 'auto', fontWeight: 600 }}>{d.value}%</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
                    {/* Time Savings Chart */}
                    <div className="card">
                        <div className="card-header"><h2>Time Savings: Manual vs AI-Assisted (min/SAR)</h2></div>
                        <div className="card-body">
                            <ResponsiveContainer width="100%" height={250}>
                                <LineChart data={timeData}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                    <XAxis dataKey="month" fontSize={12} />
                                    <YAxis fontSize={12} />
                                    <Tooltip contentStyle={{ borderRadius: 8, border: '1px solid #e2e8f0' }} />
                                    <Line type="monotone" dataKey="manual" stroke="#ef4444" strokeWidth={2} name="Manual (min)" dot={{ r: 4 }} />
                                    <Line type="monotone" dataKey="ai" stroke="#10b981" strokeWidth={2} name="AI-Assisted (min)" dot={{ r: 4 }} />
                                </LineChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* Analyst Leaderboard */}
                    <div className="card">
                        <div className="card-header"><h2>Analyst Performance</h2></div>
                        <div className="card-body" style={{ padding: 0 }}>
                            <table className="data-table">
                                <thead>
                                    <tr><th>Analyst</th><th>Cases (MTD)</th><th>Avg G2</th><th>Avg Time</th></tr>
                                </thead>
                                <tbody>
                                    {analysts.map((a, i) => (
                                        <tr key={i}>
                                            <td style={{ fontWeight: 600 }}>{i === 0 ? '🥇 ' : i === 1 ? '🥈 ' : i === 2 ? '🥉 ' : ''}{a.name}</td>
                                            <td>{a.cases}</td>
                                            <td><span className={`status-badge ${a.avgG2 >= 85 ? 'completed' : 'pending'}`}>{a.avgG2}</span></td>
                                            <td>{a.avgTime}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
