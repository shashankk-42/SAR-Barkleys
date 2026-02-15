import { ANALYTICS } from '../data/mockData'
import { BarChart3, TrendingUp, Users } from 'lucide-react'
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
    LineChart, Line, PieChart, Pie, Cell, Legend
} from 'recharts'

const CHART_COLORS = ['#a0a0a0', '#f59e0b', '#22c55e', '#8b5cf6', '#ef4444']

export default function Analytics() {
    return (
        <>
            <div className="page-header">
                <h1>Analytics</h1>
            </div>

            <div className="page-body">
                {/* Top row: Pie + Bar */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>
                    {/* Cases by Status */}
                    <div className="card animate-fade">
                        <div className="card-header">
                            <h2><BarChart3 size={16} style={{ marginRight: 6 }} />Cases by Status</h2>
                        </div>
                        <div className="card-body" style={{ height: 280 }}>
                            <ResponsiveContainer width="100%" height="100%">
                                <PieChart>
                                    <Pie
                                        data={ANALYTICS.casesByStatus}
                                        cx="50%" cy="50%"
                                        innerRadius={60} outerRadius={100}
                                        paddingAngle={3}
                                        dataKey="value"
                                        label={({ name, value }) => `${name}: ${value}`}
                                        labelLine={false}
                                    >
                                        {ANALYTICS.casesByStatus.map((entry, i) => (
                                            <Cell key={i} fill={entry.fill} />
                                        ))}
                                    </Pie>
                                    <Tooltip
                                        contentStyle={{
                                            background: '#1a1a1a', border: 'none', borderRadius: 8,
                                            color: '#fff', fontSize: '0.82rem'
                                        }}
                                    />
                                    <Legend
                                        verticalAlign="bottom"
                                        iconSize={8}
                                        wrapperStyle={{ fontSize: '0.75rem' }}
                                    />
                                </PieChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* Cases by Typology */}
                    <div className="card animate-fade" style={{ animationDelay: '0.1s' }}>
                        <div className="card-header">
                            <h2>Cases by Typology</h2>
                        </div>
                        <div className="card-body" style={{ height: 280 }}>
                            <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={ANALYTICS.casesByTypology} layout="vertical" margin={{ left: 20 }}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                                    <XAxis type="number" tick={{ fontSize: 12, fill: 'var(--text-muted)' }} />
                                    <YAxis type="category" dataKey="name" tick={{ fontSize: 12, fill: 'var(--text-secondary)' }} width={100} />
                                    <Tooltip
                                        contentStyle={{
                                            background: '#1a1a1a', border: 'none', borderRadius: 8,
                                            color: '#fff', fontSize: '0.82rem'
                                        }}
                                    />
                                    <Bar dataKey="count" fill="#1a1a1a" radius={[0, 4, 4, 0]} barSize={20} />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                </div>

                {/* Monthly Trend */}
                <div className="card animate-fade" style={{ animationDelay: '0.15s', marginBottom: 20 }}>
                    <div className="card-header">
                        <h2><TrendingUp size={16} style={{ marginRight: 6 }} />Monthly Trend</h2>
                    </div>
                    <div className="card-body" style={{ height: 300 }}>
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={ANALYTICS.monthlyTrend}>
                                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                                <XAxis dataKey="month" tick={{ fontSize: 12, fill: 'var(--text-muted)' }} />
                                <YAxis tick={{ fontSize: 12, fill: 'var(--text-muted)' }} />
                                <Tooltip
                                    contentStyle={{
                                        background: '#1a1a1a', border: 'none', borderRadius: 8,
                                        color: '#fff', fontSize: '0.82rem'
                                    }}
                                />
                                <Line type="monotone" dataKey="alerts" stroke="#1a1a1a" strokeWidth={2} dot={{ r: 4, fill: '#1a1a1a' }} name="Alerts" />
                                <Line type="monotone" dataKey="filed" stroke="#D4F53C" strokeWidth={2} dot={{ r: 4, fill: '#D4F53C' }} name="Filed SARs" />
                                <Legend iconSize={8} wrapperStyle={{ fontSize: '0.78rem' }} />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Analyst Leaderboard */}
                <div className="card animate-fade" style={{ animationDelay: '0.2s' }}>
                    <div className="card-header">
                        <h2><Users size={16} style={{ marginRight: 6 }} />Analyst Leaderboard</h2>
                    </div>
                    <div className="card-body" style={{ padding: 0 }}>
                        <table className="data-table">
                            <thead>
                                <tr>
                                    <th>Rank</th>
                                    <th>Analyst</th>
                                    <th>G2 Score</th>
                                    <th>Cases Completed</th>
                                    <th>Performance</th>
                                </tr>
                            </thead>
                            <tbody>
                                {ANALYTICS.analystPerformance.map((analyst, i) => (
                                    <tr key={analyst.name}>
                                        <td>
                                            <span style={{
                                                width: 24, height: 24, borderRadius: '50%', display: 'inline-flex',
                                                alignItems: 'center', justifyContent: 'center', fontSize: '0.72rem', fontWeight: 700,
                                                background: i === 0 ? 'var(--accent)' : i === 1 ? 'var(--border)' : i === 2 ? '#f4d9a0' : 'transparent',
                                                color: i < 3 ? 'var(--text-primary)' : 'var(--text-muted)'
                                            }}>
                                                {i + 1}
                                            </span>
                                        </td>
                                        <td style={{ fontWeight: 600 }}>{analyst.name}</td>
                                        <td>
                                            <span style={{
                                                fontWeight: 700,
                                                color: analyst.score >= 90 ? 'var(--success)' : analyst.score >= 80 ? 'var(--warning)' : 'var(--danger)'
                                            }}>
                                                {analyst.score}
                                            </span>
                                        </td>
                                        <td>{analyst.cases}</td>
                                        <td>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                                <div style={{ width: 100, height: 6, background: 'var(--border)', borderRadius: 'var(--radius-pill)', overflow: 'hidden' }}>
                                                    <div style={{
                                                        width: `${analyst.score}%`, height: '100%', borderRadius: 'var(--radius-pill)',
                                                        background: analyst.score >= 90 ? 'var(--success)' : analyst.score >= 80 ? 'var(--accent)' : 'var(--warning)',
                                                    }} />
                                                </div>
                                                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>{analyst.score}%</span>
                                            </div>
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
