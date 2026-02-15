import { createContext, useContext, useState } from 'react'

const AuthContext = createContext(null)

// Demo users matching barkleys backend RBAC roles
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
        allowed_domains: ['customer', 'transaction', 'case', 'audit'],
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
        allowed_domains: ['customer', 'transaction', 'case', 'audit'],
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
        allowed_domains: ['customer', 'transaction', 'case'],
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
        allowed_domains: ['customer', 'transaction', 'case'],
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
        allowed_domains: ['audit'],
    },
}

// All analysts available for case assignment
export const ALL_ANALYSTS = [
    { id: 'usr-004', name: 'Priya Sharma', role: 'analyst', g2Score: 91, caseload: 3, maxLoad: 8, expertise: ['Structuring', 'Wire Fraud'] },
    { id: 'usr-006', name: 'Amit Reddy', role: 'analyst', g2Score: 87, caseload: 5, maxLoad: 8, expertise: ['Money Laundering', 'Smurfing'] },
    { id: 'usr-007', name: 'Neha Kapoor', role: 'analyst', g2Score: 84, caseload: 2, maxLoad: 8, expertise: ['Identity Fraud', 'Wire Fraud'] },
    { id: 'usr-008', name: 'Rohit Desai', role: 'analyst', g2Score: 82, caseload: 6, maxLoad: 8, expertise: ['Structuring', 'Smurfing'] },
    { id: 'usr-009', name: 'Kavya Nair', role: 'analyst', g2Score: 89, caseload: 4, maxLoad: 8, expertise: ['Money Laundering', 'Wire Fraud'] },
    { id: 'usr-003', name: 'Vikram Joshi', role: 'senior_analyst', g2Score: 93, caseload: 2, maxLoad: 5, expertise: ['All'] },
]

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
    const canViewAllCases = () => hasPermission('can_view_all_cases')

    return (
        <AuthContext.Provider value={{ user, login, logout, hasPermission, isAdmin, canManageCases, canViewAllCases }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const ctx = useContext(AuthContext)
    if (!ctx) throw new Error('useAuth must be inside AuthProvider')
    return ctx
}
