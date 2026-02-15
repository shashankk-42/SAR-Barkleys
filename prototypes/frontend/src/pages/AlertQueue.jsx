import { useState } from 'react'
import { Search, Filter, ArrowUpDown, UserPlus, Zap } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

const alerts = [
    { id: 'ALT-90234', customer: 'Rajan Mehta', type: 'Structuring', amount: '₹50,00,000', accounts: 47, date: '2026-02-12', priority: 'high', assigned: null },
    { id: 'ALT-90189', customer: 'Deepak Verma', type: 'Wire Fraud', amount: '₹22,00,000', accounts: 3, date: '2026-02-11', priority: 'high', assigned: null },
    { id: 'ALT-90145', customer: 'Sunita Rao', type: 'Money Laundering', amount: '₹1,05,00,000', accounts: 12, date: '2026-02-11', priority: 'high', assigned: 'Priya S.' },
    { id: 'ALT-90102', customer: 'Karan Patel', type: 'Structuring', amount: '₹18,50,000', accounts: 22, date: '2026-02-10', priority: 'medium', assigned: null },
    { id: 'ALT-90078', customer: 'Anita Sharma', type: 'Identity Fraud', amount: '₹4,20,000', accounts: 2, date: '2026-02-10', priority: 'medium', assigned: 'Vikram J.' },
    { id: 'ALT-90034', customer: 'Rajesh Kumar', type: 'Smurfing', amount: '₹67,00,000', accounts: 34, date: '2026-02-09', priority: 'high', assigned: null },
    { id: 'ALT-89990', customer: 'Meera Iyer', type: 'Wire Fraud', amount: '₹11,00,000', accounts: 5, date: '2026-02-09', priority: 'low', assigned: null },
]

export default function AlertQueue() {
    const [filter, setFilter] = useState('all')
    const navigate = useNavigate()

    const filtered = filter === 'all' ? alerts :
        filter === 'unassigned' ? alerts.filter(a => !a.assigned) :
            alerts.filter(a => a.priority === filter)

    return (
        <>
            <div className="page-header">
                <h1>Alert Queue</h1>
                <div style={{ display: 'flex', gap: 8 }}>
                    <button className="btn btn-primary"><Zap size={15} /> Auto-Assign All</button>
                </div>
            </div>

            <div className="page-body animate-in">
                {/* Filters */}
                <div className="filter-row">
                    <div className="search-bar">
                        <Search size={15} color="var(--text-muted)" />
                        <input placeholder="Search alerts..." />
                    </div>
                    {['all', 'unassigned', 'high', 'medium', 'low'].map(f => (
                        <button
                            key={f}
                            className={`btn btn-sm ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
                            onClick={() => setFilter(f)}
                            style={{ textTransform: 'capitalize' }}
                        >
                            {f}
                        </button>
                    ))}
                    <select className="filter-select">
                        <option>All Types</option>
                        <option>Structuring</option>
                        <option>Wire Fraud</option>
                        <option>Money Laundering</option>
                        <option>Smurfing</option>
                    </select>
                </div>

                {/* Alert Table */}
                <div className="card">
                    <div className="card-body" style={{ padding: 0 }}>
                        <table className="data-table">
                            <thead>
                                <tr>
                                    <th><ArrowUpDown size={12} style={{ marginRight: 4 }} /> Alert ID</th>
                                    <th>Customer</th>
                                    <th>Type</th>
                                    <th>Amount</th>
                                    <th>Linked Accounts</th>
                                    <th>Date</th>
                                    <th>Priority</th>
                                    <th>Assigned To</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filtered.map(a => (
                                    <tr key={a.id}>
                                        <td style={{ fontWeight: 600 }}>{a.id}</td>
                                        <td>{a.customer}</td>
                                        <td><span className="status-badge active">{a.type}</span></td>
                                        <td style={{ fontFamily: 'monospace', fontWeight: 500 }}>{a.amount}</td>
                                        <td style={{ textAlign: 'center' }}>{a.accounts}</td>
                                        <td style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>{a.date}</td>
                                        <td><span className={`status-badge ${a.priority}`}>{a.priority}</span></td>
                                        <td>
                                            {a.assigned ? (
                                                <span style={{ fontSize: '0.85rem' }}>{a.assigned}</span>
                                            ) : (
                                                <span style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>Unassigned</span>
                                            )}
                                        </td>
                                        <td>
                                            <div style={{ display: 'flex', gap: 6 }}>
                                                {!a.assigned && (
                                                    <button className="btn btn-sm btn-primary" title="Assign to me">
                                                        <UserPlus size={13} /> Take
                                                    </button>
                                                )}
                                                <button className="btn btn-sm btn-secondary" onClick={() => navigate('/cases/847392')}>
                                                    Open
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
        </>
    )
}
