# Prototype 2 Features: frontend (Frontend-Only Prototype)

**Location**: `prototypes/frontend/`

**Type**: Frontend-Only Implementation (React/Vite) - UI Mockup

---

## Core Features

### 1. Authentication & Authorization

**Client-Side Authentication** (Demo/Mock):
- Hardcoded user credentials for demo
- 5 User roles with permission matrices:
  - Admin (full access)
  - Compliance Officer (no user management)
  - Senior Analyst (limited export)
  - Analyst (can't approve narratives)
  - Auditor (read-only)

**Features**:
- Login/logout functionality
- Session persistence (localStorage/state)
- Permission-based UI rendering
- Role-based default landing pages

### 2. User Interface Pages

#### 2.1 Login Page
- Clean, professional login form
- Demo account selector dropdown
- Role-based credentials
- Error handling for invalid credentials

#### 2.2 Dashboard (Analyst View)
- Personal case list (assigned to logged-in user)
- Recent cases with pipeline status
- Quick stats:
  - Cases assigned
  - Cases in review
  - Cases completed this week
- Case filtering and search
- 5-step pipeline visualization
- Direct navigation to case workspace

#### 2.3 Admin Dashboard
- **Complete case overview** across all analysts
- **Alert queue** with unassigned alerts
- **AI-powered case assignment** recommendations based on:
  - Analyst G2 score (performance metric)
  - Current caseload vs. max capacity
  - Analyst expertise matching alert typology
- **Bulk case assignment**
- **System-wide statistics**:
  - Total alerts
  - Alert distribution by severity
  - Analyst workload distribution
- **Case filtering** by status, typology, severity

#### 2.4 Alert Queue
- List of all transaction monitoring alerts
- Alert details:
  - Alert ID
  - Alert type/typology
  - Customer name and ID
  - Amount flagged
  - Date detected
  - Severity (critical, high, medium, low)
  - Status (unassigned, assigned)
  - Description
- **Create case from alert** action
- **Status filter** (unassigned, assigned, all)
- **Severity badges** with color coding
- **Assignment tracking**

#### 2.5 Case Workspace (3-Panel Editor)

**Left Panel - Data Panel**:
- **Customer Profile Card**:
  - Customer avatar with initials
  - Name, account number, branch
  - Risk rating badge
  - Typology badges
  - Quick stats (DOB, PAN, avg monthly activity, prior SARs)
- **Tabbed data views**:
  - **Transactions** tab - List of flagged transactions with amount, date, type, flags
  - **KYC** tab - Customer KYC information
  - **Network** tab - Entity relationships (placeholder)
  - **Evidence** tab - Supporting documents (placeholder)

**Center Panel - Narrative Editor**:
- **Rich text editor** with toolbar:
  - Bold, Italic, Underline
  - Lists, Alignment
  - AI sparkle icon (generate/regenerate)
- **Editable narrative** with HTML rendering
- **Inline citations** (clickable references to source data)
- **AI suggestions** embedded in narrative
- **Export** and **Print** buttons
- **Content editing** - full contentEditable support

**Right Panel - AI Assistant**:
- **Pipeline step tracker** (5 steps with progress indicators)
- **G1/G2 grading scores** (if available)
- **AI suggestions panel**:
  - Contextual writing suggestions
  - Missing information alerts
  - Typology enhancement recommendations
- **Quick actions**:
  - Regenerate section
  - Add citation
  - Check completeness

**Header**:
- Case ID and title
- Customer name and typology
- Creation date
- **Audit Trail** button
- **Submit for Review** button

#### 2.6 Audit Trail Page
- **Complete step-by-step audit log** for a case
- For each step:
  - Step number and name
  - Timestamp
  - Duration
  - Status (completed, failed, in-progress)
  - Number of data points processed
  - Detailed explanation
  - User who performed action
- **Visual step flow** (pipeline visualization)
- **Expandable detail cards**
- **Timeline view**
- **Export audit log** functionality

#### 2.7 Analytics Page
- **System-wide analytics** dashboard
- **Monthly trends chart** (cases over time)
- **Typology distribution** (pie chart or bar chart)
- **Time-to-completion metrics**
- **Analyst performance leaderboard**
- **Export analytics** data

### 3. UI/UX Design

**Modern, Professional Design**:
- **Dark theme** with accent colors
- **Consistent color scheme**:
  - Primary: Blue accent
  - Success: Green
  - Warning: Orange/Yellow
  - Danger: Red
  - Backgrounds: Dark grays
- **Responsive layout** (sidebar + main content)
- **Smooth animations**:
  - Fade-in effects
  - Hover transitions
  - Loading states
- **Icon library**: lucide-react (modern, consistent icons)
- **Typography**: Clean, readable fonts with proper hierarchy
- **Spacing**: Consistent padding and margins
- **Shadows and borders**: Subtle depth effects

### 4. Components

#### 4.1 Sidebar
- Collapsible/expandable
- User profile section at top
- Navigation menu with icons:
  - Dashboard
  - Admin Dashboard (role-restricted)
  - Alert Queue
  - Analytics
  - Audit Trail (role-restricted)
- Active route highlighting
- Logout button at bottom
- Role-based menu item visibility

#### 4.2 Status Badges
- Color-coded severity/status indicators
- Variants: success, warning, danger, info, active, high, critical, medium, low

#### 4.3 Pipeline Step Tracker
- 5-step horizontal progress indicator
- Step states: completed (green checkmark), active (blue), not-started (gray)
- Connecting lines between steps
- Clickable steps (if applicable)

#### 4.4 Data Field Display
- Label + value pairs
- Clean, scannable layout
- Responsive design

### 5. Mock Data

**Hardcoded demo data for**:
- 5 demo user accounts with different roles
- 6+ analysts with G2 scores, caseload, expertise
- 7+ alerts with varying severities and types
- 3+ complete cases with:
  - Customer profiles
  - KYC data
  - Transaction lists
  - Full narratives (8 sections)
  - G1 grading reports
  - Complete audit trails
- Analytics data (monthly trends, typology distribution, analyst performance)

### 6. Routing

**React Router** with:
- Protected routes based on permissions
- Role-based redirects
- Dynamic routes (case ID, audit ID)
- 404 fallback
- Default landing page based on role

### 7. State Management

**React Context API**:
- `AuthContext` for user authentication and permissions
- Local state management with `useState`
- No external state library (Redux, Zustand, etc.)

### 8. No Backend Integration

**Important**: This prototype is **frontend-only**:
- No API calls
- No real authentication
- No database
- All data is hardcoded in component files
- No persistence across sessions

---

## Technical Stack

**Frontend**:
- React 18+
- Vite (build tool)
- React Router DOM
- lucide-react (icons)
- CSS3 with CSS Variables

**Build Tools**:
- Vite
- ESLint
- npm/package.json

---

## Purpose

This prototype demonstrates:
- **UI/UX design** for SAR workflow
- **User interaction patterns** for analysts and compliance officers
- **Visual representation** of the 5-step pipeline
- **Role-based interface** variations
- **Case workspace layout** (3-panel editor)
- **Mock data structure** for all entities

---

## Limitations

❌ **No backend** - all data is static/hardcoded
❌ **No real authentication** - credentials are in source code
❌ **No API integration** - can't generate real SARs
❌ **No database** - no data persistence
❌ **No LLM integration** - AI features are simulated
❌ **No real audit trail** - audit data is pre-written
❌ **No multi-agent system** - grading and investigation are static
❌ **No advanced features** - network analysis, sanctions screening, etc. are placeholders

---

## Lines of Code

**Frontend**: ~2,000 lines
**Pages**: 7 files
**Components**: 1 file (Sidebar)
**Context**: 1 file (AuthContext)

---

## Status

✅ **UI/UX Mockup** - Demonstrates interface design and workflow
❌ **Not production-ready** - Requires backend integration
🎨 **Visual prototype** for stakeholder demos
