# Prototype 1 Features: barkleys (Full-Stack Implementation)

**Location**: `prototypes/barkleys/`

**Type**: Complete Backend + Frontend Implementation with Advanced AI Features

---

## Core Features

### 1. Authentication & Authorization
- **JWT-based authentication** with secure token handling
- **Role-Based Access Control (RBAC)** with 5 roles:
  - Admin
  - Compliance Officer
  - Senior Analyst
  - Analyst
  - Auditor
- **Domain isolation** - prevents data leakage across domains (customer, transaction, case, audit)
- **Permission matrix** - 9 distinct permissions per role
- **Session management** with last login tracking

### 2. Database & Data Models
- **SQLAlchemy ORM** with 15+ data models
- **PostgreSQL/SQLite** support (development and production)
- **Complete schema** includes:
  - Users & Roles
  - Customers & KYC data
  - Accounts & Transactions
  - Transaction Alerts
  - SAR Cases & Narratives
  - Audit Logs & Audit Trail Entries
  - Agent Conversations (multi-agent system)
  - System Alerts
- **Soft deletes** - regulatory data never destroyed
- **UUID primary keys** for horizontal scaling
- **Comprehensive relationships** between entities

### 3. SAR Generation Pipeline (13 Steps)

#### Standard Pipeline (Steps 1-7)
1. **Data Collection** - Consolidates case data from multiple sources
2. **Pattern Analysis** - Uses LLM to identify suspicious patterns
3. **Typology Matching** - Matches against 9 money laundering typologies
4. **Narrative Generation** - Creates 8-section SAR narrative with LLM/RAG
5. **Audit Reasoning** - Records justification for each decision
6. **Confidence Calibration** - Multi-factor weighted confidence scoring
7. **Bias Detection** - Identifies demographic and geographic bias

#### Advanced Pipeline (Steps 8-13)
8. **Sanctions Screening** - Real-time entity screening against global watchlists
9. **Typology Intelligence** - Advanced pattern recognition with FATF data
10. **Network Analysis** - Entity relationship mapping and hidden connections
11. **Hash Integrity** - Tamper-proof blockchain-style hash chains
12. **Regulatory Filing Prep** - Auto-generates filing-ready documents (XML/JSON)
13. **Explainability Report** - Plain-English explanation of AI decisions

### 4. Multi-Agent Orchestration

**4 Specialized AI Agents**:
- **A1: Investigator Agent** - Conducts thorough investigations using 5W+H framework
- **A2: Narrator Agent** - Generates fluent, regulatory-compliant narratives
- **G1: Grader Agent (Pre-Edit)** - Grades narrative before analyst edits
- **G2: Grader Agent (Post-Edit)** - Grades narrative after analyst edits
- **Overseer Agent** - Provides pipeline oversight and quality control

**Features**:
- Conversation tracking with complete message history
- Model flexibility (can use different LLMs for each agent)
- Inline suggestions for analysts
- Credit system based on G2 scores
- Profile assignment based on analyst expertise

### 5. LLM Integration

**Three-Tier Fallback System**:
1. **Local LLM** - Ollama with Llama 3.1 (primary)
2. **Cloud LLM** - OpenAI GPT-4 or AWS Bedrock Claude (fallback)
3. **Template-based** - Guaranteed output even if all LLMs fail

**Features**:
- Pluggable architecture for any LLM provider
- Environment-aware prompts (on-premises, cloud, multi-cloud)
- Structured prompting with JSON outputs
- Temperature and token controls
- Streaming support

### 6. RAG (Retrieval-Augmented Generation)

**Vector Store**: ChromaDB
- **Regulatory guidelines** - FinCEN, FATF, BSA/AML regulations
- **Past SAR examples** - Learn from historical filings
- **Typology templates** - Pre-defined patterns and structures
- **Embedding provider** - OpenAI/Ollama/Sentence Transformers

**Features**:
- Automatic seeding of default data
- Similarity search for relevant context
- Collection-based organization
- Metadata filtering

### 7. Advanced Analysis Modules

#### 7.1 Sanctions Screening
- **OpenSanctions API integration** (30+ global lists)
- Entity extraction from case data and narrative
- Fuzzy matching with confidence scoring
- Match categories: EXACT (≥95%), STRONG (≥85%), POTENTIAL (≥70%)
- OFAC, UN, EU, UK HMT sanctions lists

#### 7.2 Typology Intelligence
- **9 Extended typologies** with FATF references
- **Geographic risk assessment** (FATF grey/blacklists)
- **Temporal anomaly detection** (velocity spikes, structuring patterns)
- **Emerging pattern recognition**
- **Cross-typology correlation scoring**

#### 7.3 Network Analysis (Ultra USP)
- **Transaction network graphs** (nodes + edges)
- **Hub detection** - identifies key entities connecting clusters
- **Circular flow detection** - finds A→B→C→A money laundering patterns
- **Shared attribute clustering** - common addresses, phones, employers
- **Risk propagation** - spreads risk scores across connected entities
- **Visualization-ready output** for D3.js/Cytoscape

#### 7.4 Hash Integrity
- **Blockchain-style tamper detection**
- SHA-256 hash chains linking all narrative versions
- **Integrity actions**: CREATED, EDITED, APPROVED, REVIEWED, FILED
- **Verification API** - proves data hasn't been altered
- Timestamp-based audit trail

#### 7.5 Explainability Engine (Ultra USP)
- **Plain-English explanations** of AI decisions
- **Data source citations** - shows which data points influenced narrative
- **Model reasoning** - explains LLM logic
- **Alternative scenarios** - what-if analysis
- **Regulatory mapping** - links decisions to specific regulations
- **Risk explanation** - breaks down risk scores

#### 7.6 Regulatory Auto-Filing (Ultra USP)
- **Multi-jurisdiction support**: FinCEN (USA), FIU-IND (India), FCA (UK), AUSTRAC (Australia)
- **Auto-generates filing documents** in required formats (XML, JSON, PDF)
- **Deadline tracking** with automated alerts
- **Validation checks** for required fields
- **Submission readiness scoring**

### 8. Audit Trail System

**Two-Layer Audit**:
1. **Database Audit Log** - High-level actions (login, case created, narrative generated)
2. **Detailed Audit Trail** - Step-by-step reasoning for each SAR section

**Features**:
- Complete decision traceability
- User action tracking
- Data access logs
- Timestamp precision (UTC)
- Immutable records
- Query API for compliance reviews

### 9. Alert Engine

**System Alert Types**:
- Filing deadline approaching
- High-risk case creation
- Low model confidence warnings
- Narrative approval requirements
- Unusual data access patterns

**Features**:
- Severity levels: LOW, MEDIUM, HIGH, CRITICAL
- Role-based targeting
- Dismissible with reason tracking
- Dashboard integration

### 10. API Architecture

**FastAPI Backend** with:
- RESTful API design
- Automatic OpenAPI documentation
- CORS middleware
- Domain isolation middleware
- Health check endpoints
- Configuration endpoints
- Versioned routes (v1, v2)

**Route Groups**:
- `/api/auth` - Authentication
- `/api/cases` - Case management
- `/api/sar` - SAR narrative generation
- `/api/sar/v2` - Multi-agent generation
- `/api/audit` - Audit trail access
- `/api/alerts` - System alerts

### 11. Frontend (Streamlit)

**Features**:
- Simple, analyst-friendly UI
- Real-time narrative generation
- Case dashboard
- Audit trail viewer
- User management (admin only)

**Note**: Primary frontend is Streamlit (Python-based), not the React prototype in the same folder.

### 12. Testing

- **Unit tests** for SAR engine
- **Integration tests** for multi-agent system
- pytest framework
- Test database seeding

### 13. DevOps

- **Docker support** (Dockerfile + docker-compose.yml)
- Environment configuration via .env
- Logging with loguru
- Health monitoring
- Graceful shutdown handling

---

## Technical Stack

**Backend**:
- Python 3.10+
- FastAPI
- SQLAlchemy
- Pydantic
- ChromaDB
- Ollama / OpenAI / AWS Bedrock

**Frontend**:
- Streamlit (primary)
- React/Vite (secondary, in frontend/ folder)

**Database**:
- PostgreSQL (production)
- SQLite (development)

**LLM**:
- Ollama (Llama 3.1 8B/70B)
- OpenAI GPT-4
- AWS Bedrock Claude

**Vector Store**:
- ChromaDB

**External APIs**:
- OpenSanctions (sanctions screening)
- FATF data (typology intelligence)

---

## Unique Selling Points (USPs)

### Ultra USP #1: Network Analysis
- Enterprise-grade entity relationship mapping comparable to **Quantexa, Palantir, SAS Visual Investigator**
- Built-in, open-source, no licensing fees

### Ultra USP #2: Regulatory Auto-Filing
- One-click generation of filing-ready documents for multiple jurisdictions
- Automatic deadline tracking and validation

### Ultra USP #3: Explainability Engine
- Meets regulatory AI transparency requirements
- Plain-English explanations for non-technical compliance officers
- Full audit defensibility

---

## Documentation

- **README.md** - Setup and quick start
- **FEATURES.md** - Complete feature documentation (937 lines)
- **SOLUTION.md** - Hackathon submission document (774 lines)
- **doc.md** - Technical architecture
- **workflow_notes.md** - Development notes

---

## Lines of Code

**Backend**: ~15,000+ lines
**SAR Engine**: ~6,000+ lines
**New Advanced Modules**: ~2,370 lines (steps 8-13)

---

## Status

✅ **Production-ready** with comprehensive feature set and enterprise-grade capabilities
