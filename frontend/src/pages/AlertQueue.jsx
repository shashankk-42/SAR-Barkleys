import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ALERTS, ANALYSTS } from '../data/mockData'
import { useAuth } from '../context/AuthContext'
import { AlertTriangle, Search, Filter } from 'lucide-react'

export default function AlertQueue() {
    const navigate = useNavigate()
    const { hasPermission } = useAuth()
    const [filter, setFilter] = useState('all')
    const [search, setSearch] = useState('')

    const filtered = ALERTS.filter(a => {
        if (filter !== 'all' && a.severity !== filter) return false
        if (search && !a.customer.toLowerCase().includes(search.toLowerCase()) && !a.id.toLowerCase().includes(search.toLowerCase())) return false
        return true
    })

    return (
        <>
            <div className="page-header">
                <h1>Alert Queue</h1>
                <div className="page-header-actions">
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <div style={{ position: 'relative' }}>
                            <Search size={15} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                            <input
                                type="search"
                                placeholder="Search alerts..."
                                value={search}
                                onChange={e => setSearch(e.target.value)}
                                style={{ paddingLeft: 32, width: 220 }}
                            />
                        </div>
                        <select value={filter} onChange={e => setFilter(e.target.value)}>
                            <option value="all">All Severity</option>
                            <option value="critical">Critical</option>
                            <option value="high">High</option>
                            <option value="medium">Medium</option>
                            <option value="low">Low</option>
                        </select>
                    </div>
                </div>
            </div>

            <div className="page-body">
                <div className="card animate-fade">
                    <div className="card-header">
                        <h2>
                            <AlertTriangle size={16} style={{ marginRight: 6, color: 'var(--warning)' }} />
                            Transaction Alerts ({filtered.length})
                        </h2>
                    </div>
                    <div className="card-body" style={{ padding: 0 }}>
                        <table className="data-table">
                            <thead>
                                <tr>
                                    <th>Alert ID</th>
                                    <th>Type</th>
                                    <th>Severity</th>
                                    <th>Customer</th>
                                    <th>Amount</th>
                                    <th>Date</th>
                                    <th>Status</th>
                                    <th>Description</th>
                                </tr>
                            </thead>
                            <tbody>
                                {filtered.map(alert => (
                                    <tr key={alert.id} onClick={() => {
                                        const matchingCase = alert.status === 'assigned'
                                        if (matchingCase) navigate('/cases/SAR-2024-847392')
                                    }}>
                                        <td style={{ fontWeight: 600, fontFamily: 'monospace', fontSize: '0.78rem' }}>{alert.id}</td>
                                        <td>{alert.type}</td>
                                        <td><span className={`severity-badge ${alert.severity}`}>{alert.severity}</span></td>
                                        <td style={{ fontWeight: 500 }}>{alert.customer}</td>
                                        <td style={{ fontWeight: 600 }}>{alert.amount}</td>
                                        <td style={{ color: 'var(--text-secondary)', fontSize: '0.82rem' }}>{alert.date}</td>
                                        <td>
                                            <span className={`status-badge ${alert.status === 'assigned' ? 'in-review' : 'new'}`}>
                                                {alert.status === 'assigned' ? `→ ${ANALYSTS.find(a => a.id === alert.assignedTo)?.name || 'Assigned'}` : 'Unassigned'}
                                            </span>
                                        </td>
                                        <td style={{ maxWidth: 260, fontSize: '0.78rem', color: 'var(--text-secondary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                            {alert.description}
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
