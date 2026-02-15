# System Architecture - All Three Prototypes

---

## Prototype 1: barkleys (Full-Stack Implementation)

**Location**: `prototypes/barkleys/`

### High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER                           │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────┐ │
│  │  Streamlit UI  │  │   REST API     │  │  React Frontend    │ │
│  │   (Port 8501)  │  │  (Port 8000)   │  │   (Port 5173)      │ │
│  └────────┬───────┘  └────────┬───────┘  └────────────────────┘ │
└───────────┼──────────────────┼───────────────────────────────────┘
            │                  │
            ▼                  ▼
┌──────────────────────────────────────────────────────────────────┐
│                     APPLICATION LAYER                            │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                    FastAPI Backend                          │  │
│  │  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌─────────────┐ │  │
│  │  │   Auth   │ │   RBAC   │ │  Domain   │ │   Audit     │ │  │
│  │  │  (JWT)   │ │ (Roles)  │ │ Isolation │ │  Trail      │ │  │
│  │  └──────────┘ └──────────┘ └───────────┘ └─────────────┘ │  │
│  │                                                            │  │
│  │  ┌────────────────────────────────────────────────────────┐  │
│  │  │           SAR Generation Pipeline (13 Steps)          │  │
│  │  │  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌─────────┐ │  │
│  │  │  │  Data    │→│ Pattern  │→│ Typology  │→│Narrative│ │  │
│  │  │  │Collection│ │ Analysis │ │ Matching  │ │  Gen    │ │  │
│  │  │  └──────────┘ └──────────┘ └───────────┘ └─────────┘ │  │
│  │  │                                                        │  │
│  │  │  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌─────────┐ │  │
│  │  │  │  Audit   │→│Confidence│→│   Bias    │→│Sanctions│ │  │
│  │  │  │Reasoning │ │Calibrate │ │ Detection │ │Screening│ │  │
│  │  │  └──────────┘ └──────────┘ └───────────┘ └─────────┘ │  │
│  │  │                                                        │  │
│  │  │  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌─────────┐ │  │
│  │  │  │Typology  │→│ Network  │→│   Hash    │→│Reg      │ │  │
│  │  │  │  Intel   │ │ Analysis │ │ Integrity │ │ Filing  │ │  │
│  │  │  └──────────┘ └──────────┘ └───────────┘ └────┬────┘ │  │
│  │  │                                                 │      │  │
│  │  │  ┌─────────────────────────────────────────────┘      │  │
│  │  │  ▼                                                     │  │
│  │  │  ┌──────────────────────────────────────────┐         │  │
│  │  │  │      Explainability Engine               │         │  │
│  │  │  └──────────────────────────────────────────┘         │  │
│  │  └────────────────────────────────────────────────────────┘  │
│  │                                                            │  │
│  │  ┌────────────────────────────────────────────────────────┐  │
│  │  │         Multi-Agent Orchestrator                      │  │
│  │  │  ┌────────────┐  ┌────────────┐  ┌────────────────┐ │  │
│  │  │  │ A1: Invest │→ │ A2: Narrate│→ │ G1: Pre-Grade  │ │  │
│  │  │  └────────────┘  └────────────┘  └────────────────┘ │  │
│  │  │                                                        │  │
│  │  │  ┌────────────┐  ┌────────────┐                      │  │
│  │  │  │ G2: Post-  │  │ Overseer   │                      │  │
│  │  │  │    Grade   │  │  Agent     │                      │  │
│  │  │  └────────────┘  └────────────┘                      │  │
│  │  └────────────────────────────────────────────────────────┘  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
            │              │              │              │
            ▼              ▼              ▼              ▼
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  LLM Layer  │  │  RAG Layer  │  │ Data Layer  │  │ External    │
│             │  │             │  │             │  │ APIs        │
│ ┌─────────┐ │  │ ┌─────────┐ │  │ ┌─────────┐ │  │ ┌─────────┐ │
│ │ Ollama  │ │  │ │ChromaDB │ │  │ │  SQLite/│ │  │ │OpenSanct│ │
│ │(Llama3) │ │  │ │(Vectors)│ │  │ │  Postgres│ │  │ │  ions   │ │
│ ├─────────┤ │  │ ├─────────┤ │  │ ├─────────┤ │  │ ├─────────┤ │
│ │ OpenAI  │ │  │ │Templates│ │  │ │Customers│ │  │ │  FATF   │ │
│ ├─────────┤ │  │ │Typology │ │  │ │Accounts │ │  │ │  Data   │ │
│ │ Bedrock │ │  │ │Past SARs│ │  │ │   Txns  │ │  │ └─────────┘ │
│ └─────────┘ │  │ │Guideline│ │  │ │  Cases  │ │  └─────────────┘
└─────────────┘  └─────────────┘  │ │  Audit  │ │
                                  └─────────────┘
```

### Data Flow

```
1. USER ACTION (Login, Create Case, Generate SAR)
          ↓
2. FASTAPI ROUTE (/api/auth, /api/sar, /api/cases)
          ↓
3. AUTHENTICATION (JWT Validation)
          ↓
4. RBAC CHECK (Permission Matrix)
          ↓
5. DOMAIN ISOLATION (Middleware Filter)
          ↓
6. BUSINESS LOGIC
    ├─ Single Agent: generator.py (7-step pipeline)
    └─ Multi-Agent: orchestrator.py (4 agents + 13 steps)
          ↓
7. DATABASE OPERATIONS (SQLAlchemy ORM)
          ↓
8. LLM INTEGRATION (OpenAI/Ollama/Bedrock)
          ↓
9. RAG RETRIEVAL (ChromaDB similarity search)
          ↓
10. EXTERNAL APIs (OpenSanctions, FATF)
          ↓
11. ADVANCED MODULES (Network, Hash, Explainability, Filing)
          ↓
12. AUDIT TRAIL LOGGING (Two-layer audit)
          ↓
13. RESPONSE (JSON with narrative + metadata)
          ↓
14. UI UPDATE (Streamlit/React displays result)
```

### Database Schema (15+ Models)

```
┌──────────────────────────────────────────────────────────┐
│                     AUTH DOMAIN                          │
│  • User (id, username, email, role, permissions)         │
│  • Role (enum: Admin, CO, SA, Analyst, Auditor)          │
└──────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│                   CUSTOMER DOMAIN                        │
│  • Customer (id, name, DOB, nationality, risk_rating)    │
│  • CustomerKYC (id, customer_id, id_type, pep_status)    │
└──────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│                 TRANSACTION DOMAIN                       │
│  • Account (id, account_number, customer_id, balance)    │
│  • Transaction (id, account_id, amount, date, type)      │
│  • TransactionAlert (id, transaction_id, severity)       │
└──────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│                   CASE/SAR DOMAIN                        │
│  • SARCase (id, case_number, status, priority)           │
│  • SARNarrative (id, case_id, narrative_text, status)    │
│  • SARNarrativeVersion (id, narrative_id, version_num)   │
│  • AgentConversation (id, case_id, model_config)         │
│  • AgentMessage (id, conversation_id, role, content)     │
│  • InlineSuggestion (id, narrative_id, suggestion_text)  │
└──────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│                    AUDIT DOMAIN                          │
│  • AuditLog (id, user_id, action, timestamp)             │
│  • AuditTrailEntry (id, narrative_id, step, reasoning)   │
└──────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│                    ALERT DOMAIN                          │
│  • SystemAlert (id, alert_type, severity, target_role)   │
└──────────────────────────────────────────────────────────┘
```

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | Streamlit | Primary analyst UI |
| **Frontend Alt** | React + Vite | Modern web UI (optional) |
| **Backend** | FastAPI | REST API server |
| **ORM** | SQLAlchemy | Database abstraction |
| **Database** | PostgreSQL/SQLite | Data persistence |
| **LLM** | Ollama, OpenAI, Bedrock | AI narrative generation |
| **Vector DB** | ChromaDB | RAG embeddings |
| **Validation** | Pydantic | Request/response models |
| **Auth** | JWT | Token-based authentication |
| **Logging** | loguru | Structured logging |
| **Testing** | pytest | Unit & integration tests |
| **Containerization** | Docker | Deployment packaging |

---

## Prototype 2: frontend (UI Mockup)

**Location**: `prototypes/frontend/`

### High-Level Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   BROWSER (CLIENT)                       │
│                                                          │
│  ┌────────────────────────────────────────────────────┐  │
│  │             React Application (SPA)                │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │            React Router                     │ │  │
│  │  │  • /login                                   │ │  │
│  │  │  • /dashboard                               │ │  │
│  │  │  • /admin                                   │ │  │
│  │  │  • /alerts                                  │ │  │
│  │  │  • /cases/:caseId                           │ │  │
│  │  │  • /audit/:caseId                           │ │  │
│  │  │  • /analytics                               │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │         AuthContext (State)                 │ │  │
│  │  │  - user: User | null                        │ │  │
│  │  │  - login(username, password)                │ │  │
│  │  │  - logout()                                 │ │  │
│  │  │  - hasPermission(perm)                      │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │          Component Tree                     │ │  │
│  │  │  • Sidebar (navigation)                     │ │  │
│  │  │  • Login (authentication)                   │ │  │
│  │  │  • Dashboard (case list)                    │ │  │
│  │  │  • AdminDashboard (case management)         │ │  │
│  │  │  • AlertQueue (alert list)                  │ │  │
│  │  │  • CaseWorkspace (3-panel editor)           │ │  │
│  │  │  • AuditTrail (audit viewer)                │ │  │
│  │  │  • Analytics (charts & metrics)             │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │         Mock Data (Hardcoded)               │ │  │
│  │  │  - DEMO_USERS (5 users)                     │ │  │
│  │  │  - ALL_ANALYSTS (6 analysts)                │ │  │
│  │  │  - alerts (inline in components)            │ │  │
│  │  │  - cases (inline in components)             │ │  │
│  │  │  - narrativeHTML (pre-written)              │ │  │
│  │  │  - auditEntries (hardcoded)                 │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  └────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
                         │
                         │ (NO BACKEND)
                         ▼
                  ┌──────────────┐
                  │  Browser      │
                  │  Local Storage│
                  └──────────────┘
```

### Data Flow

```
1. USER NAVIGATES TO APP (Browser loads React SPA)
          ↓
2. REACT ROUTER INITIALIZES (AuthProvider wraps app)
          ↓
3. CHECK AUTH STATE (user in React state?)
    ├─ YES: Render dashboard/admin
    └─ NO:  Show Login page
          ↓
4. USER LOGS IN (credentials checked against DEMO_USERS)
          ↓
5. SET USER STATE (React Context updates)
          ↓
6. RENDER PROTECTED ROUTES (based on role)
          ↓
7. USER ACTION (click case, view alert, edit narrative)
          ↓
8. COMPONENT READS MOCK DATA (hardcoded arrays)
          ↓
9. COMPONENT RE-RENDERS (display data)
          ↓
10. NO PERSISTENCE (all changes lost on refresh)
```

### Component Architecture

```
<BrowserRouter>
  <AuthProvider>  ─────────────────┐
    <AppRoutes>                     │ Provides: user, login, logout,
      ├─ Login                      │           hasPermission, isAdmin
      └─ Protected Layout           │
           ├─ Sidebar ──────────────┘
           └─ Routes
                ├─ Dashboard (analyst view)
                ├─ AdminDashboard (admin view)
                ├─ AlertQueue (alert list)
                ├─ CaseWorkspace (3-panel editor)
                ├─ AuditTrail (audit log viewer)
                └─ Analytics (charts)
```

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Framework** | React 18 | UI components |
| **Build Tool** | Vite | Fast dev server + bundling |
| **Routing** | React Router DOM | Client-side routing |
| **Icons** | lucide-react | Icon library |
| **Styling** | CSS3 + Variables | Custom dark theme |
| **State** | React Context + useState | Client-side state |

### Key Characteristics

- ✅ **Frontend-only** - No backend, no API calls
- ✅ **Mock data** - Hardcoded in component files
- ✅ **No persistence** - Data lost on refresh
- ✅ **Demo authentication** - Credentials in source code
- ✅ **UI/UX focus** - Demonstrates workflow and design

---

## Prototype 3: barkleys2/frontend (Final Architecture)

**Location**: `frontend/` (root level)

### High-Level Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   BROWSER (CLIENT)                       │
│                                                          │
│  ┌────────────────────────────────────────────────────┐  │
│  │         React Application (SPA) - Refined          │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │            React Router v6                   │ │  │
│  │  │  • /login                                    │ │  │
│  │  │  • /dashboard                                │ │  │
│  │  │  • /admin                                    │ │  │
│  │  │  • /alerts                                   │ │  │
│  │  │  • /cases/:caseId                            │ │  │
│  │  │  • /audit/:caseId                            │ │  │
│  │  │  • /analytics                                │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │         AuthContext (State Management)      │ │  │
│  │  │  - user: User | null                        │ │  │
│  │  │  - login(username, password)                │ │  │
│  │  │  - logout()                                 │ │  │
│  │  │  - hasPermission(perm)                      │ │  │
│  │  │  - isAdmin()                                │ │  │
│  │  │  - canManageCases()                         │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │          Component Tree                     │ │  │
│  │  │  • Sidebar (collapsible navigation)         │ │  │
│  │  │  • Login (authentication form)              │ │  │
│  │  │  • Dashboard (personal cases)               │ │  │
│  │  │  • AdminDashboard (system-wide view)        │ │  │
│  │  │  • AlertQueue (alert management)            │ │  │
│  │  │  • CaseWorkspace (3-panel editor)           │ │  │
│  │  │      ├─ DataPanel (customer/kyc/txns)       │ │  │
│  │  │      ├─ NarrativePanel (editor)             │ │  │
│  │  │      └─ GradingPanel (scores/insights)      │ │  │
│  │  │  • AuditTrail (complete audit log)          │ │  │
│  │  │  • Analytics (dashboards & charts)          │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  │                                                    │  │
│  │  ┌──────────────────────────────────────────────┐ │  │
│  │  │    Centralized Mock Data (mockData.js)      │ │  │
│  │  │  - ANALYSTS (6 analysts with profiles)      │ │  │
│  │  │  - ALERTS (7 alerts with details)           │ │  │
│  │  │  - CASES (3 detailed cases)                 │ │  │
│  │  │      • Customer (12+ fields)                │ │  │
│  │  │      • KYC (7+ fields)                      │ │  │
│  │  │      • Transactions (6+ per case)           │ │  │
│  │  │      • Narrative (8 sections, 1500+ words)  │ │  │
│  │  │      • G1 Grading (5 dimensions)            │ │  │
│  │  │      • Audit Trail (10+ steps)              │ │  │
│  │  └──────────────────────────────────────────────┘ │  │
│  └────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
                         │
                         │ (NO BACKEND - Backend Ready Structure)
                         ▼
                  ┌──────────────┐
                  │  Browser      │
                  │  Local Storage│
                  └──────────────┘
```

### Data Flow

```
1. USER LOADS APP (Vite dev server / production build)
          ↓
2. REACT ROUTER INITIALIZES (AuthProvider context loaded)
          ↓
3. CHECK AUTH (user state in React context?)
    ├─ YES: Route to role-based default page
    └─ NO:  Show Login page
          ↓
4. USER LOGS IN (credentials vs. DEMO_USERS in AuthContext)
          ↓
5. SET USER STATE (AuthContext.setUser() updates)
          ↓
6. PERMISSION-BASED ROUTING (conditional route rendering)
          ↓
7. USER NAVIGATES (clicks case, alert, admin panel)
          ↓
8. COMPONENT MOUNTS (imports from mockData.js)
          ↓
9. DATA RENDERING (display mock cases, alerts, narratives)
          ↓
10. SIMULATED INTERACTIONS (edit narrative, view audit trail)
          ↓
11. NO PERSISTENCE (changes not saved, refresh resets)
```

### Component Architecture

```
<BrowserRouter>
  <AuthProvider>  ─────────────────────┐
    <AppRoutes>                         │ Provides: user, login, logout,
      ├─ if (!user): Login              │           hasPermission, isAdmin,
      └─ if (user):                     │           canManageCases
           <div className="app-layout"> │
             <Sidebar />  ───────────────┘
             <main className="main-content">
               <Routes>
                 <Route path="/admin" element={
                   hasPermission('can_manage_cases') 
                     ? <AdminDashboard /> 
                     : <Navigate to="/dashboard" />
                 } />
                 <Route path="/dashboard" element={<Dashboard />} />
                 <Route path="/alerts" element={<AlertQueue />} />
                 <Route path="/cases/:caseId" element={<CaseWorkspace />} />
                 <Route path="/audit/:caseId" element={
                   hasPermission('can_view_audit_trail')
                     ? <AuditTrail />
                     : <Navigate to="/dashboard" />
                 } />
                 <Route path="/analytics" element={<Analytics />} />
                 <Route path="*" element={<Navigate to defaultRoute />} />
               </Routes>
             </main>
           </div>
```

### Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Framework** | React 18 | Component-based UI |
| **Build Tool** | Vite | Lightning-fast dev + build |
| **Routing** | React Router DOM v6 | SPA routing |
| **Icons** | lucide-react | Modern icon library |
| **Styling** | CSS3 + CSS Variables | Themeable dark UI |
| **State** | React Context API + hooks | Centralized auth state |
| **Mock Data** | mockData.js (centralized) | Structured demo data |

### Key Differences from Prototype 2

**Improvements**:
1. **Centralized mock data** - `data/mockData.js` vs. inline component data
2. **More detailed case data** - Includes G1 grading with dimension breakdown
3. **Better code organization** - Cleaner imports and exports
4. **More realistic narratives** - Full 8-section SARs with citations
5. **Enhanced audit trails** - Complete step-by-step reasoning
6. **Analyst profile tracking** - G2 scores, caseload, expertise

**Same Architecture**:
- Still frontend-only (no backend)
- Still mock authentication
- Still no data persistence
- Still 7 pages with 3-panel case workspace
- Still role-based permissions (UI only)

### Backend Integration Readiness

**Structure supports API integration**:
```
Future API Layer:
  ┌────────────────────────────────────┐
  │  API Client (axios/fetch)          │
  │  • /api/auth/login                 │
  │  • /api/cases                      │
  │  • /api/sar/generate               │
  │  • /api/audit/:caseId              │
  └────────────────────────────────────┘
           ↓
  Component hooks fetch real data:
  • useAuth() → JWT token
  • useCases() → Real case list
  • useAuditTrail(caseId) → Real audit log
```

**To integrate with Prototype 1 backend**:
1. Add API client (axios)
2. Replace mock data imports with API calls
3. Add JWT token storage (localStorage)
4. Add error boundaries
5. Add loading states
6. Connect WebSocket for real-time updates

---

## Architecture Comparison Summary

| Aspect | Prototype 1 | Prototype 2 | Prototype 3 |
|--------|------------|------------|------------|
| **Architecture Type** | Full-Stack Layered | Client-Only SPA | Client-Only SPA (Refined) |
| **Backend** | FastAPI + SQLAlchemy + LLM | None | None |
| **Database** | PostgreSQL/SQLite | None | None |
| **Frontend** | Streamlit + React | React | React |
| **State Management** | Server-side + JWT | React Context | React Context |
| **Data Source** | Database + APIs | Hardcoded inline | Centralized mockData.js |
| **Authentication** | JWT tokens | Mock (hardcoded) | Mock (hardcoded) |
| **API Layer** | RESTful with 30+ endpoints | None | None (but ready) |
| **Persistence** | Full (database) | None (session only) | None (session only) |
| **Scalability** | Horizontal (Docker, K8s) | N/A | N/A |
| **Deployment** | Docker + Cloud | Static hosting | Static hosting |
| **Production Ready** | Yes (with config) | No (UI demo only) | No (UI demo only) |

---

## Key Architectural Insights

### Prototype 1: Enterprise-Grade Architecture
- **Multi-layered design** with clear separation of concerns
- **Microservices-ready** (can split into separate services)
- **Horizontally scalable** with load balancers
- **Production-grade security** (JWT, RBAC, domain isolation)
- **Comprehensive audit trail** at every layer
- **Fault-tolerant** with LLM fallbacks and graceful degradation

### Prototype 2: UI-First Architecture
- **Rapid prototyping** for stakeholder demos
- **Component-driven design** with reusable UI elements
- **Mock data for testing** UI flows without backend
- **Role-based UI rendering** without enforcement

### Prototype 3: Integration-Ready Architecture
- **Structured for API integration** (clean separation of concerns)
- **Centralized data models** that match backend schema
- **Hook-based state** ready for async API calls
- **Production frontend structure** ready to connect to Prototype 1 backend
