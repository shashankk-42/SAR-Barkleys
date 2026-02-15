import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
    LayoutDashboard, AlertTriangle, FileText, BarChart3,
    Settings, Shield, ChevronLeft, ChevronRight, LogOut,
    Users, UserCircle
} from 'lucide-react'

export default function Sidebar({ open, onToggle }) {
    const location = useLocation()
    const navigate = useNavigate()
    const { user, logout, hasPermission } = useAuth()

    const roleLabel = user?.role?.replace(/_/g, ' ')
    const roleColor = {
        admin: '#ef4444',
        compliance_officer: '#8b5cf6',
        senior_analyst: '#0ea5e9',
        analyst: '#10b981',
        auditor: '#f59e0b',
    }[user?.role] || '#94a3b8'

    const navItems = [
        // Admin/CO/Senior see the admin dashboard
        ...(hasPermission('can_manage_cases') ? [
            { label: 'Admin Panel', icon: Users, path: '/admin' },
        ] : []),
        { label: 'My Dashboard', icon: LayoutDashboard, path: '/dashboard' },
        { label: 'Alert Queue', icon: AlertTriangle, path: '/alerts', badge: 47 },
        { label: 'My Cases', icon: FileText, path: '/cases/847392' },
        ...(hasPermission('can_view_audit_trail') ? [
            { label: 'Audit Trail', icon: Shield, path: '/audit/847392' },
        ] : []),
        { label: 'Analytics', icon: BarChart3, path: '/analytics' },
    ]

    return (
        <aside className="sidebar">
            <div className="sidebar-brand">
                <div className="logo-icon">S</div>
                <span className="brand-text">SAR Sentinel</span>
            </div>

            {/* User Info */}
            <div className="sidebar-user">
                <div className="sidebar-user-avatar" style={{ borderColor: roleColor }}>
                    {user?.name?.split(' ').map(n => n[0]).join('')}
                </div>
                <div className="sidebar-user-info">
                    <div className="sidebar-user-name">{user?.name}</div>
                    <div className="sidebar-user-role" style={{ color: roleColor }}>{roleLabel}</div>
                </div>
            </div>

            <nav className="sidebar-nav">
                <div className="nav-section-title">Navigation</div>
                {navItems.map(item => (
                    <button
                        key={item.path}
                        className={`nav-item ${location.pathname === item.path ||
                            (item.path !== '/' && location.pathname.startsWith(item.path.split('/').slice(0, 2).join('/'))) ? 'active' : ''}`}
                        onClick={() => navigate(item.path)}
                    >
                        <item.icon size={18} />
                        <span className="nav-label">{item.label}</span>
                        {item.badge && <span className="badge">{item.badge}</span>}
                    </button>
                ))}

                <div className="nav-section-title" style={{ marginTop: 'auto' }}>System</div>
                <button className="nav-item">
                    <Settings size={18} />
                    <span className="nav-label">Settings</span>
                </button>
                <button className="nav-item" onClick={() => { logout(); navigate('/') }}>
                    <LogOut size={18} />
                    <span className="nav-label">Logout</span>
                </button>
            </nav>

            <div className="sidebar-toggle">
                <button onClick={onToggle}>
                    {open ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
                </button>
            </div>
        </aside>
    )
}
