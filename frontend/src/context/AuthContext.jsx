import { createContext, useContext, useState } from 'react'

const AuthContext = createContext(null)

// Demo users matching RBAC roles from problem statement
const DEMO_USERS = {
    admin: {
        id: 'usr-001', username: 'admin', name: 'Administrator',
        role: 'admin', password: 'admin123',
        permissions: {
            can_generate_narrative: true, can_edit_narrative: true,
            can_approve_narrative: true, can_view_audit_trail: true,
            can_manage_users: true, can_manage_cases: true,
            can_view_all_cases: true, can_view_alerts: true, can_export_data: true,
        },
    },
    compliance_officer: {
        id: 'usr-002', username: 'compliance_officer', name: 'Meera Iyer',
        role: 'compliance_officer', password: 'officer123',
        permissions: {
            can_generate_narrative: true, can_edit_narrative: true,
            can_approve_narrative: true, can_view_audit_trail: true,
            can_manage_users: false, can_manage_cases: true,
            can_view_all_cases: true, can_view_alerts: true, can_export_data: true,
        },
    },
    senior_analyst: {
        id: 'usr-003', username: 'senior_analyst', name: 'Vikram Joshi',
        role: 'senior_analyst', password: 'senior123',
        permissions: {
            can_generate_narrative: true, can_edit_narrative: true,
            can_approve_narrative: true, can_view_audit_trail: true,
            can_manage_users: false, can_manage_cases: true,
            can_view_all_cases: true, can_view_alerts: true, can_export_data: false,
        },
    },
    analyst1: {
        id: 'usr-004', username: 'analyst1', name: 'Priya Sharma',
        role: 'analyst', password: 'analyst123',
        permissions: {
            can_generate_narrative: true, can_edit_narrative: true,
            can_approve_narrative: false, can_view_audit_trail: false,
            can_manage_users: false, can_manage_cases: false,
            can_view_all_cases: false, can_view_alerts: true, can_export_data: false,
        },
    },
    auditor: {
        id: 'usr-005', username: 'auditor', name: 'Sanjay Menon',
        role: 'auditor', password: 'auditor123',
        permissions: {
            can_generate_narrative: false, can_edit_narrative: false,
            can_approve_narrative: false, can_view_audit_trail: true,
            can_manage_users: false, can_manage_cases: false,
            can_view_all_cases: true, can_view_alerts: true, can_export_data: true,
        },
    },
}

export function AuthProvider({ children }) {
    const [user, setUser] = useState(null)

    const login = (username, password) => {
        const found = DEMO_USERS[username]
        if (found && found.password === password) {
            const { password: _, ...userData } = found
            setUser(userData)
            return { success: true }
        }
        return { success: false, error: 'Invalid username or password' }
    }

    const logout = () => setUser(null)
    const hasPermission = (perm) => user?.permissions?.[perm] ?? false
    const isAdmin = () => user?.role === 'admin'
    const canManageCases = () => hasPermission('can_manage_cases')

    return (
        <AuthContext.Provider value={{ user, login, logout, hasPermission, isAdmin, canManageCases }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const ctx = useContext(AuthContext)
    if (!ctx) throw new Error('useAuth must be inside AuthProvider')
    return ctx
}
