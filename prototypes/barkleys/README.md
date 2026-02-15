# SAR Narrative Generator with Audit Trail

An enterprise-grade AI system that generates regulatory-compliant Suspicious Activity Report (SAR) narratives from transaction alerts and customer data, with complete audit trail explainability.

---

## Table of Contents

1. [System Architecture](#system-architecture)
2. [Design Decisions & Trade-offs](#design-decisions--trade-offs)
3. [Component Overview](#component-overview)
4. [Workflow & Pipeline](#workflow--pipeline)
5. [Audit Trail System](#audit-trail-system)
6. [Security & Access Control](#security--access-control)
7. [Quick Start](#quick-start)
8. [Production Deployment](#production-deployment)
9. [Scaling Strategy](#scaling-strategy)
10. [Failure Handling](#failure-handling)
11. [Operational Best Practices](#operational-best-practices)
12. [API Reference](#api-reference)
13. [Sample Scenarios](#sample-scenarios)

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        PRESENTATION LAYER                        │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │  Streamlit UI │  │   REST API   │  │  Future: React/Angular │ │
│  │  (Port 8501)  │  │  (Port 8000) │  │  via same API          │ │
│  └──────┬───────┘  └──────┬───────┘  └────────────────────────┘ │
└─────────┼─────────────────┼──────────────────────────────────────┘
          │                 │
          ▼                 ▼
┌──────────────────────────────────────────────────────────────────┐
│                      APPLICATION LAYER                           │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                    FastAPI Backend                          │  │
│  │  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌─────────────┐ │  │
│  │  │   Auth   │ │   RBAC   │ │  Domain   │ │   Audit     │ │  │
│  │  │  (JWT)   │ │ (Roles)  │ │ Isolation │ │  Logging    │ │  │
│  │  └──────────┘ └──────────┘ └───────────┘ └─────────────┘ │  │
│  └────────────────────────────────────────────────────────────┘  │
│                              │                                   │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │              SAR Generation Pipeline                       │  │
│  │  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌─────────────┐ │  │
│  │  │  Data    │→│ Pattern  │→│ Typology  │→│  Narrative  │ │  │
│  │  │Collection│ │ Analysis │ │ Matching  │ │ Generation  │ │  │
│  │  └──────────┘ └──────────┘ └───────────┘ └──────┬──────┘ │  │
│  │                                                  │        │  │
│  │  ┌──────────────────────────────────────────────┐│        │  │
│  │  │         Audit Reasoning Engine               ││        │  │
│  │  │  (Records WHY each decision was made)        │◄        │  │
│  │  └──────────────────────────────────────────────┘         │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
          │              │              │
          ▼              ▼              ▼
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  LLM Layer  │  │  RAG Layer  │  │ Data Layer  │
│             │  │             │  │             │
│ ┌─────────┐ │  │ ┌─────────┐ │  │ ┌─────────┐ │
│ │ Ollama  │ │  │ │ChromaDB │ │  │ │ SQLite/ │ │
│ │(Llama3) │ │  │ │(Vectors)│ │  │ │PostgreSQL│ │
│ ├─────────┤ │  │ ├─────────┤ │  │ ├─────────┤ │
│ │ OpenAI  │ │  │ │Templates│ │  │ │Customers│ │
│ ├─────────┤ │  │ │Typology │ │  │ │Accounts │ │
│ │ Bedrock │ │  │ │Past SARs│ │  │ │   Txns  │ │
│ └─────────┘ │  │ │Guidelines│ │  │ │  Cases  │ │
└─────────────┘  └─────────────┘  │ │  Audit  │ │
                                  └─────────────┘
```

### Data Flow

```
Transaction Alert → Case Creation → Data Consolidation → LLM Analysis
    → Pattern Identification → Typology Matching → Narrative Generation
    → Human Review/Edit → Approval → Filing
    
    [Every step ↑ is recorded in the Audit Trail]
```

---

## Design Decisions & Trade-offs

### 1. LLM Provider Strategy: Pluggable Architecture
**Decision**: Support Ollama (local), OpenAI, and AWS Bedrock with automatic fallback to template-based generation.

**Justification**: Banking data is sensitive; local LLM deployment (Ollama with Llama 3.1) ensures no data leaves the perimeter. OpenAI/Bedrock provide higher quality when security permits. The template fallback ensures the system NEVER fails to produce output, even if all LLMs are unavailable.

**Trade-off**: Local models (8B params) produce lower quality narratives than cloud models. Mitigated by structured prompting and section-by-section generation with quality checks.

### 2. Database: SQLite (dev) / PostgreSQL (prod)
**Decision**: SQLAlchemy ORM with SQLite for development, PostgreSQL for production.

**Justification**: SQLite enables zero-config development and demo. PostgreSQL provides ACID compliance, concurrent access, and enterprise-grade reliability needed for production. The ORM abstraction makes switching transparent.

**Trade-off**: SQLite has limited concurrent write performance. Acceptable for dev/demo; PostgreSQL required for production.

### 3. Vector Store: ChromaDB with Local Embeddings
**Decision**: ChromaDB with sentence-transformers (all-MiniLM-L6-v2) for local embeddings.

**Justification**: Local embeddings keep all data on-premises. ChromaDB is lightweight, persistent, and sufficient for the regulatory template corpus (~100s of documents, not millions). sentence-transformers is the standard for local embedding.

**Trade-off**: Local embeddings have lower quality than OpenAI ada-002. Acceptable because the RAG corpus is small and domain-specific — keyword matching would almost suffice.

### 4. Section-by-Section Generation
**Decision**: Generate each SAR section independently rather than the full narrative in one pass.

**Justification**: Enables granular audit trails (we know exactly which data influenced each section), allows section-level confidence scoring, and keeps individual prompts within context window limits for smaller models.

**Trade-off**: More LLM calls per narrative (higher latency). Mitigated by the fallback template system that generates sections instantly when LLMs are slow/unavailable.

### 5. Domain Isolation via Application Layer
**Decision**: Enforce data domain boundaries (customer/transaction/case/audit) at the application layer, not the database layer.

**Justification**: Application-layer enforcement is more flexible and auditable. Every cross-domain access attempt is logged. Database-level isolation (separate schemas/databases) would be ideal for production but adds significant operational complexity.

**Trade-off**: Relies on application code for isolation rather than infrastructure. Defense-in-depth: middleware logs all access, RBAC restricts by role, and audit trails record everything.

### 6. Audit Trail: Two-Level System
**Decision**: Separate system audit logs (who did what) from SAR reasoning trails (why the AI decided what).

**Justification**: Regulators need both: (a) evidence that proper procedures were followed (system logs), and (b) explanation of AI decision-making (reasoning trails). These serve different audiences (compliance officers vs. regulators) and have different retention requirements.

---

## Component Overview

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend API | FastAPI (Python) | REST API, business logic, orchestration |
| Frontend | Streamlit | Interactive UI for analysts |
| Database | SQLite / PostgreSQL | Case data, users, audit logs |
| Vector Store | ChromaDB | RAG: templates, typologies, past SARs |
| LLM | Ollama/OpenAI/Bedrock | Narrative text generation |
| Embeddings | sentence-transformers | Local vector embeddings for RAG |
| Auth | JWT + bcrypt | Authentication and session management |
| RBAC | Custom middleware | Role-based permission enforcement |
| Audit | Custom engine | Dual-level audit trail system |
| Alerts | Custom engine | Deadline, risk, confidence alerts |
| Confidence | Weighted scoring | Multi-factor generation quality scoring |
| Bias Detection | Pattern scanning | Discriminatory language detection |
| Sanctions Screening | OpenSanctions API | Real-time entity watchlist screening |
| Typology Intelligence | FATF Data Engine | Advanced typology analysis + geographic risk |
| Hash Integrity | SHA-256 chains | Blockchain-inspired tamper-proofing |
| Network Analysis | Graph algorithms | Entity relationship + circular flow detection |
| Regulatory Filing | XML/JSON generators | FinCEN/FIU-IND/goAML auto-filing |
| Explainability Engine | Decision analysis | Counterfactual analysis + regulatory citations |

---

## Workflow & Pipeline

### SAR Generation Pipeline (13 Steps)

```
STEP 1: DATA COLLECTION
├── Query customer profile from DB
├── Query KYC records
├── Query all linked accounts
├── Query transactions for those accounts
├── Query linked transaction alerts
├── Build consolidated case_data dictionary
└── AUDIT: Record data sources, counts, completeness

STEP 2: PATTERN ANALYSIS
├── Send consolidated data to LLM with analysis prompt
├── LLM identifies suspicious patterns
├── Parse structured response (JSON)
├── Fallback: Rule-based heuristic analysis if LLM fails
└── AUDIT: Record patterns found, data points used, model info

STEP 3: TYPOLOGY MATCHING
├── Match patterns against typology database (7 typologies)
├── Score confidence for each match
├── Include regulatory references
└── AUDIT: Record matched typologies, confidence scores

STEP 4: NARRATIVE GENERATION
├── Retrieve regulatory templates from ChromaDB (RAG)
├── Retrieve similar past SARs from ChromaDB (RAG)
├── Generate narrative with structured prompt
├── Parse into 8 named sections
├── Fallback: Template-based narrative if LLM fails
└── AUDIT: Record model used, prompt version, generation method

STEP 5: AUDIT REASONING
├── For each narrative section:
│   ├── Record which data points influenced it
│   ├── Record which rules/patterns were matched
│   ├── Record why specific language was chosen
│   └── Record confidence level
└── AUDIT: Meta-audit of the reasoning process itself

STEP 6: CONFIDENCE CALIBRATION
├── Score data completeness (weight: 0.30)
├── Score pattern clarity (weight: 0.25)
├── Score model response quality (weight: 0.20)
├── Score typology coverage (weight: 0.15)
├── Score alert quality (weight: 0.10)
├── Compute weighted overall confidence score
├── If score < 0.7 → flag for SENIOR REVIEW
├── If score < 0.5 → flag MANUAL REQUIRED
└── AUDIT: Record score breakdown, risk level, recommendations

STEP 7: BIAS DETECTION
├── Scan narrative for nationality/ethnicity references
├── Scan for religious references
├── Scan for gender stereotyping
├── Scan for speculative language (e.g., "likely", "appears to")
├── Scan for unsupported risk characterization
├── Skip matches inside [DATA:] citation markers
├── Report per-section bias flags with severity
└── AUDIT: Record flags found, clean/flagged status, assessment

STEP 8: SANCTIONS SCREENING
├── Extract entities from case data + narrative text
├── Screen against OpenSanctions API (30+ global lists)
├── Fallback: Local fuzzy matching if API unavailable
├── Classify matches: EXACT (≥95%), STRONG (≥85%), POTENTIAL (≥70%)
└── AUDIT: Record entities screened, matches found, confidence

STEP 9: TYPOLOGY INTELLIGENCE
├── Analyse case against 9 extended typologies with FATF references
├── Geographic risk assessment (FATF grey/blacklist check)
├── Temporal anomaly detection (velocity spikes, structuring, round amounts)
├── Emerging pattern recognition + cross-typology scoring
└── AUDIT: Record risk score, matched typologies, geographic risks

STEP 10: NETWORK ANALYSIS
├── Build entity relationship graph (nodes: customers, counterparties, accounts)
├── Hub detection via degree centrality
├── Cluster discovery via BFS connected components
├── Circular flow detection via DFS (max depth 5)
├── Risk propagation (2-hop BFS from flagged entities)
└── AUDIT: Record graph metrics, hubs found, circular flows

STEP 11: HASH INTEGRITY
├── Create genesis block (SHA-256) with case data snapshot
├── Create narrative block linked to genesis
├── Verify full chain integrity (sequential + hash linkage)
└── AUDIT: Record chain status, block count, verification result

STEP 12: REGULATORY FILING PREP
├── Determine applicable jurisdictions (US/India/International)
├── Generate filing-ready documents (FinCEN XML / FIU-IND JSON / goAML XML)
├── Score completeness of filing package
├── Calculate filing deadline
├── Detect dual-filing requirements (multi-jurisdiction cases)
└── AUDIT: Record filing format, completeness, deadline

STEP 13: EXPLAINABILITY REPORT
├── Build decision tree from trigger factors + evidence
├── Track data lineage through pipeline
├── Stack evidence with strength scores
├── Generate counterfactual analyses ("what if X was different?")
├── Map typologies to specific regulatory citations
├── Produce plain-English summary for regulators
└── AUDIT: Record explanation completeness, key findings
```

### Human Review Workflow

```
Draft Generated → Analyst Reviews & Edits → Senior Analyst Reviews
    → Compliance Officer Approves/Rejects → If Approved: Filed
    → If Rejected: Back to Analyst with feedback
```

---

## Audit Trail System

### Why Audit Trail Matters

Regulators do not trust black-box AI. The audit trail provides:

1. **Data Provenance**: Which data points influenced each narrative section
2. **Decision Transparency**: Which rules/patterns were matched and with what confidence
3. **Language Justification**: Why specific wording was chosen
4. **Model Accountability**: Which LLM model, prompt version, and temperature was used
5. **Human Oversight**: Who edited what, when, and why
6. **Temporal Record**: Complete chronological chain of all actions

### Audit Trail Entry Structure

Each generation step produces an audit entry with:

```json
{
  "step_number": 2,
  "step_name": "pattern_analysis",
  "description": "LLM analyzed transaction patterns...",
  "data_points_used": [
    {"type": "transaction", "id": "TXN-001", "field": "amount", "value": "5000000"}
  ],
  "rules_matched": [
    {"rule": "rapid_fund_movement", "confidence": 0.92}
  ],
  "language_justification": "Used 'rapid aggregation' because 47 transfers in 7 days...",
  "confidence_score": 0.85,
  "reasoning_trace": "Raw LLM reasoning output..."
}
```

---

## Security & Access Control

### Role Hierarchy

| Role | Generate | Edit | Approve | View Audit | Manage Cases | Export |
|------|----------|------|---------|------------|-------------|--------|
| Admin | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Compliance Officer | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Senior Analyst | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| Analyst | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Auditor | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ |

### Domain Isolation

Data is segmented into domains to prevent leakage:
- **Customer Domain**: PII, KYC data
- **Transaction Domain**: Account and transaction records
- **Case Domain**: SAR cases and narratives
- **Audit Domain**: Logs and trails

Each user has `allowed_domains` controlling which domains they can access.

---

## Quick Start

### Prerequisites
- Python 3.10+
- (Optional) Ollama for local LLM

### 1. Install Dependencies

```bash
cd barkleys
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
copy .env.example .env
# Edit .env if needed (defaults work for SQLite + Ollama)
```

### 3. (Optional) Start Ollama

```bash
# Install Ollama from https://ollama.ai
ollama pull llama3.1:8b
ollama serve
```

> **Note**: The system works WITHOUT Ollama using template-based fallback generation. Ollama provides higher quality AI-generated narratives.

### 4. Start the Application

```bash
# Option A: Start both API and Frontend
python run.py

# Option B: Start separately
# Terminal 1 - API:
set PYTHONPATH=. && uvicorn api.main:app --reload --port 8000

# Terminal 2 - Frontend:
set PYTHONPATH=. && streamlit run frontend/app.py --server.port 8501
```

### 5. Access the Application

- **Frontend UI**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

### Demo Credentials

| Username | Password | Role |
|----------|----------|------|
| admin | admin123 | Admin (full access) |
| analyst1 | analyst123 | Analyst |
| senior_analyst | senior123 | Senior Analyst |
| compliance_officer | officer123 | Compliance Officer |
| auditor | auditor123 | Auditor (read-only) |

---

## Production Deployment

### Docker Compose (Recommended)

```bash
# Start all services (PostgreSQL + API + Frontend + Ollama)
docker-compose up -d

# Pull the LLM model into Ollama container
docker exec sar-ollama ollama pull llama3.1:8b

# View logs
docker-compose logs -f api
```

### AWS Deployment

```
┌─────────────────────────────────────────────────┐
│                    AWS VPC                       │
│  ┌──────────┐  ┌──────────┐  ┌───────────────┐ │
│  │   ALB    │  │   ECS    │  │  RDS          │ │
│  │(port 443)│→│(Fargate) │→│(PostgreSQL)   │ │
│  └──────────┘  │ API+UI   │  └───────────────┘ │
│                └──────────┘                     │
│                     │        ┌───────────────┐  │
│                     ├───────→│  OpenSearch   │  │
│                     │        │ (Vectors)     │  │
│                     │        └───────────────┘  │
│                     ├───────→│  Bedrock      │  │
│                     │        │ (LLM)         │  │
│                     │        └───────────────┘  │
│                     └───────→│  S3           │  │
│                              │ (Documents)   │  │
│                              └───────────────┘  │
└─────────────────────────────────────────────────┘
```

Replace components:
- SQLite → Amazon RDS (PostgreSQL)
- ChromaDB → Amazon OpenSearch Serverless
- Ollama → Amazon Bedrock (Claude/Titan)
- Streamlit → AWS Amplify hosted

---

## Scaling Strategy

### Horizontal Scaling

```
              ┌─────────────┐
              │ Load Balancer│
              └──────┬──────┘
         ┌───────────┼───────────┐
         ▼           ▼           ▼
    ┌─────────┐ ┌─────────┐ ┌─────────┐
    │ API-1   │ │ API-2   │ │ API-3   │  ← Stateless
    │(Worker) │ │(Worker) │ │(Worker) │     workers
    └────┬────┘ └────┬────┘ └────┬────┘
         │           │           │
         └───────────┼───────────┘
                     │
              ┌──────┴──────┐
              │ Shared DB   │  ← Single source of truth
              │ (PostgreSQL)│
              └─────────────┘
```

**Key Design for Scalability:**

1. **Stateless API Workers**: No in-memory state; all state in PostgreSQL/ChromaDB. Multiple workers can process different cases simultaneously.

2. **Database Connection Pooling**: SQLAlchemy pool_size=20, max_overflow=10 per worker. With 4 workers, supports ~120 concurrent DB connections.

3. **LLM Request Isolation**: Each generation request is independent. Multiple users can generate narratives concurrently.

4. **Shared ChromaDB**: Vector store is mounted as a shared volume across instances (or replaced by OpenSearch in cloud).

5. **UUID Primary Keys**: All entities use UUIDs, ensuring no ID collisions across horizontal instances.

---

## Failure Handling

| Failure Scenario | Detection | Response | Recovery |
|-----------------|-----------|----------|----------|
| LLM unavailable | Connection timeout | Auto-fallback to template-based generation | Monitor, restart Ollama |
| LLM produces malformed JSON | JSON parse failure | Rule-based fallback analysis | Log and alert |
| Database connection lost | SQLAlchemy pool_pre_ping | Retry with exponential backoff | Connection pool auto-reconnects |
| ChromaDB unavailable | Exception in retrieval | Use hardcoded regulatory context | Restart ChromaDB, re-seed |
| Low model confidence | Confidence < 0.7 | Generate system alert for human review | Analyst manually reviews |
| Token expiration | 401 response | Frontend redirects to login | Re-authenticate |
| Domain access violation | RBAC check failure | Block request, log attempt, alert admin | Review user permissions |
| Filing deadline missed | Scheduled deadline check | CRITICAL alert to compliance officer | Escalation procedure |

### Graceful Degradation Strategy

```
Full AI Mode (Ollama/OpenAI available)
  └── Degraded AI Mode (LLM errors, fallback to templates)
      └── Manual Mode (UI works, all data accessible, no auto-generation)
```

The system is designed so that **no single component failure prevents SAR filing**. Even if the entire AI pipeline is down, analysts can still:
- View case data and transactions
- Manually write narratives in the text editor
- Submit for approval through the normal workflow
- Full audit trail is still recorded

---

## Operational Best Practices

### Daily Operations
1. **Check filing deadlines**: Run `/api/alerts/check-deadlines` daily
2. **Review system alerts**: Monitor the Alerts dashboard
3. **Audit domain access logs**: Check for unauthorized cross-domain access
4. **Monitor LLM availability**: Health check at `/api/health`

### Security Hardening (Production)
1. Replace `SECRET_KEY` with a cryptographically random value
2. Restrict CORS origins from `*` to specific frontend domain
3. Enable HTTPS/TLS termination at the load balancer
4. Use PostgreSQL with encrypted connections (sslmode=require)
5. Implement rate limiting on auth endpoints
6. Enable audit log archival (S3/cold storage after 90 days)
7. Network-level isolation: LLM and DB in private subnets only

### Monitoring & Observability
- **Health**: `GET /api/health` (for load balancer probes)
- **Metrics**: Track generation time, success rate, fallback rate
- **Logs**: Structured logging via Loguru (JSON format for production)
- **Alerts**: Built-in alert engine for business-critical events

### Data Retention
- Audit logs: Retain for minimum 5 years (BSA requirement)
- SAR narratives: Retain for minimum 5 years after filing
- Soft deletes only: No hard deletes allowed on regulated data

---

## API Reference

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Authenticate and get JWT |
| GET | `/api/auth/me` | Get current user profile |

### SAR Narratives
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/sar/generate` | Generate narrative for a case |
| PUT | `/api/sar/edit` | Edit a narrative draft |
| POST | `/api/sar/approve` | Approve narrative for filing |
| POST | `/api/sar/reject` | Reject and request revision |
| GET | `/api/sar/narrative/{id}` | Get specific narrative |
| GET | `/api/sar/case/{id}/narratives` | List case narrative versions |

### Cases
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/cases/` | List cases (filtered by role) |
| GET | `/api/cases/{id}` | Full case details |
| GET | `/api/cases/{id}/transactions` | Case transactions |

### Audit
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/audit/trail/{case_id}` | Reasoning audit trail |
| GET | `/api/audit/logs/{case_id}` | Action audit logs |
| GET | `/api/audit/domain/{domain}` | Domain access monitoring |
| GET | `/api/audit/summary` | Audit statistics |

### Alerts
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/alerts/` | Get user alerts |
| POST | `/api/alerts/{id}/read` | Mark alert read |
| POST | `/api/alerts/{id}/dismiss` | Dismiss alert |
| POST | `/api/alerts/check-deadlines` | Check filing deadlines |

---

## Sample Scenarios

### Scenario 1: Rajesh Mehta - 47-Source Fund Aggregation

A customer receives ₹50 lakhs from 47 different accounts in one week, then immediately transfers ₹48 lakhs abroad to UAE.

**Generated narrative covers**: Subject identification, chronological transaction pattern, typology match (Layering/Rapid Fund Movement), counterparty analysis, FATF jurisdiction risk, and data-cited conclusions.

### Scenario 2: Sunita Agarwal - Structuring

12 cash deposits of ₹4.9-4.95 lakhs each (just under ₹5L threshold) over 24 days.

**Generated narrative covers**: CTR threshold avoidance pattern, structuring typology match, inconsistency with real estate business profile.

### Scenario 3: Mohammed Khan - Crypto Layering

₹25 lakhs received from a crypto exchange, ₹24 lakhs wired to Singapore within 24 hours.

**Generated narrative covers**: Virtual asset nexus, pass-through activity, rapid offshore transfer, crypto laundering typology.

### Scenario 4: Deepak Joshi - PEP Corruption

Retired government PEP receives ₹1.2 crore in "consultancy fees" from infrastructure companies.

**Generated narrative covers**: PEP status, income-activity mismatch (pension vs ₹1.2Cr), corruption indicators, government contractor nexus.

---

## Technology Stack Summary

| Layer | Technology | Justification |
|-------|-----------|---------------|
| **LLM** | Ollama (Llama 3.1 8B) | Local deployment, data stays on-premises |
| **Framework** | LangChain | Standardized LLM orchestration, provider portability |
| **Vector DB** | ChromaDB | Lightweight, persistent, sufficient for regulatory corpus |
| **Embeddings** | sentence-transformers | Local, no data leaves network |
| **Backend** | FastAPI | High performance, auto-docs, async support |
| **Frontend** | Streamlit | Rapid prototyping, interactive widgets |
| **Database** | SQLite/PostgreSQL | Zero-config dev → enterprise prod |
| **Auth** | JWT + bcrypt | Stateless, scalable authentication |
| **Deployment** | Docker Compose | Reproducible, environment-agnostic |

---

## License

Internal use only. Contains regulatory compliance logic.
