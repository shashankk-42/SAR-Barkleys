import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { Shield, Eye, EyeOff, AlertTriangle } from 'lucide-react'

const DEMO_ACCOUNTS = [
    { user: 'admin', pass: 'admin123', role: 'Admin', desc: 'Full access — manages all cases & assigns analysts' },
    { user: 'compliance_officer', pass: 'officer123', role: 'Compliance Officer', desc: 'Approves SARs, views all cases' },
    { user: 'senior_analyst', pass: 'senior123', role: 'Senior Analyst', desc: 'Reviews & approves, manages cases' },
    { user: 'analyst1', pass: 'analyst123', role: 'Analyst', desc: 'Generates & edits narratives' },
    { user: 'auditor', pass: 'auditor123', role: 'Auditor', desc: 'Read-only audit trail & export' },
]

export default function Login() {
    const { login } = useAuth()
    const [username, setUsername] = useState('')
    const [password, setPassword] = useState('')
    const [showPassword, setShowPassword] = useState(false)
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(false)

    const handleSubmit = (e) => {
        e.preventDefault()
        setError('')
        setLoading(true)
        setTimeout(() => {
            const result = login(username, password)
            if (!result.success) setError(result.error)
            setLoading(false)
        }, 600) // simulate network delay
    }

    const quickLogin = (user, pass) => {
        setUsername(user)
        setPassword(pass)
        setTimeout(() => {
            login(user, pass)
        }, 300)
    }

    return (
        <div className="login-page">
            <div className="login-container">
                {/* Left panel — branding */}
                <div className="login-brand-panel">
                    <div className="login-brand-content">
                        <div className="login-logo">
                            <Shield size={32} />
                        </div>
                        <h1>SAR Sentinel</h1>
                        <p className="login-tagline">AI-Powered Suspicious Activity Report Generator with Complete Audit Trail</p>
                        <div className="login-features">
                            <div className="login-feature">
                                <span className="login-feature-icon">🤖</span>
                                <div>
                                    <strong>AI-Generated Narratives</strong>
                                    <span>Llama 3.1 powered with citations</span>
                                </div>
                            </div>
                            <div className="login-feature">
                                <span className="login-feature-icon">📋</span>
                                <div>
                                    <strong>13-Step Pipeline</strong>
                                    <span>Data → Analysis → Generation → Filing</span>
                                </div>
                            </div>
                            <div className="login-feature">
                                <span className="login-feature-icon">🔒</span>
                                <div>
                                    <strong>Complete Audit Trail</strong>
                                    <span>Every AI decision fully explainable</span>
                                </div>
                            </div>
                            <div className="login-feature">
                                <span className="login-feature-icon">⚖️</span>
                                <div>
                                    <strong>Role-Based Access</strong>
                                    <span>5 roles · Domain isolation · JWT auth</span>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Right panel — login form */}
                <div className="login-form-panel">
                    <div className="login-form-content">
                        <h2>Sign In</h2>
                        <p className="login-subtitle">Enter your credentials to access the system</p>

                        {error && (
                            <div className="login-error">
                                <AlertTriangle size={15} /> {error}
                            </div>
                        )}

                        <form onSubmit={handleSubmit}>
                            <div className="login-field">
                                <label>Username</label>
                                <input
                                    type="text"
                                    value={username}
                                    onChange={e => setUsername(e.target.value)}
                                    placeholder="Enter username"
                                    autoFocus
                                />
                            </div>
                            <div className="login-field">
                                <label>Password</label>
                                <div className="login-password-wrap">
                                    <input
                                        type={showPassword ? 'text' : 'password'}
                                        value={password}
                                        onChange={e => setPassword(e.target.value)}
                                        placeholder="Enter password"
                                    />
                                    <button type="button" className="login-eye" onClick={() => setShowPassword(!showPassword)}>
                                        {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                                    </button>
                                </div>
                            </div>
                            <button type="submit" className="btn btn-primary login-submit" disabled={loading}>
                                {loading ? 'Authenticating...' : 'Sign In'}
                            </button>
                        </form>

                        <div className="login-divider"><span>Demo Accounts</span></div>

                        <div className="demo-accounts">
                            {DEMO_ACCOUNTS.map(a => (
                                <button
                                    key={a.user}
                                    className="demo-account-btn"
                                    onClick={() => quickLogin(a.user, a.pass)}
                                >
                                    <div className="demo-account-role">{a.role}</div>
                                    <div className="demo-account-desc">{a.desc}</div>
                                    <div className="demo-account-creds">{a.user} / {a.pass}</div>
                                </button>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
