import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import Sidebar from './components/Sidebar'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import AdminDashboard from './pages/AdminDashboard'
import AlertQueue from './pages/AlertQueue'
import CaseWorkspace from './pages/CaseWorkspace'
import AuditTrail from './pages/AuditTrail'
import Analytics from './pages/Analytics'
import { useState } from 'react'

function AppRoutes() {
  const { user, hasPermission } = useAuth()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  // Not logged in → show Login
  if (!user) return <Login />

  // Decide default landing page based on role
  const defaultRoute = hasPermission('can_manage_cases') ? '/admin' : '/dashboard'

  return (
    <div className={`app-layout ${sidebarOpen ? 'sidebar-open' : ''}`}>
      <Sidebar open={sidebarOpen} onToggle={() => setSidebarOpen(o => !o)} />
      <div className="main-content">
        <Routes>
          <Route path="/" element={<Navigate to={defaultRoute} />} />
          <Route path="/dashboard" element={<Dashboard />} />
          {/* Admin / Compliance Officer / Senior Analyst see Admin Dashboard */}
          {hasPermission('can_manage_cases') && (
            <Route path="/admin" element={<AdminDashboard />} />
          )}
          <Route path="/alerts" element={<AlertQueue />} />
          <Route path="/cases/:id" element={<CaseWorkspace />} />
          {hasPermission('can_view_audit_trail') && (
            <Route path="/audit/:id" element={<AuditTrail />} />
          )}
          <Route path="/analytics" element={<Analytics />} />
          {/* Fallback */}
          <Route path="*" element={<Navigate to={defaultRoute} />} />
        </Routes>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
