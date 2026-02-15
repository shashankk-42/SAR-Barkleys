import { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import Sidebar from './components/Sidebar'
import Login from './pages/Login'
import AdminDashboard from './pages/AdminDashboard'
import Dashboard from './pages/Dashboard'
import AlertQueue from './pages/AlertQueue'
import CaseWorkspace from './pages/CaseWorkspace'
import AuditTrail from './pages/AuditTrail'
import Analytics from './pages/Analytics'

function AppRoutes() {
  const { user, hasPermission } = useAuth()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  if (!user) return <Login />

  return (
    <div className={`app-layout ${sidebarOpen ? 'sidebar-open' : ''}`}>
      <Sidebar open={sidebarOpen} onToggle={() => setSidebarOpen(!sidebarOpen)} />
      <main className="main-content">
        <Routes>
          <Route path="/admin" element={
            hasPermission('can_manage_cases') ? <AdminDashboard /> : <Navigate to="/dashboard" />
          } />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/alerts" element={<AlertQueue />} />
          <Route path="/cases/:caseId" element={<CaseWorkspace />} />
          <Route path="/audit/:caseId" element={
            hasPermission('can_view_audit_trail') ? <AuditTrail /> : <Navigate to="/dashboard" />
          } />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="*" element={
            <Navigate to={hasPermission('can_manage_cases') ? '/admin' : '/dashboard'} />
          } />
        </Routes>
      </main>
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
