# SAR Narrative Generator with Explainable AI Audit Trail

## Submission Document — Hackathon 2026

---

## 1. Executive Summary

Financial institutions file over **3.6 million Suspicious Activity Reports annually** (FinCEN 2024). Each SAR narrative takes a trained compliance analyst **2–4 hours** to draft — an exercise that is highly repetitive, error-prone, and under constant regulatory scrutiny. At enterprise scale, the Compliance function manages thousands of such filings across jurisdictions, creating a persistent tension between **quality**, **speed**, and **auditability**.

This solution introduces **AEGIS** — **A**udit-**E**xplainable **G**enerative **I**ntelligence for **S**ARs — a production-grade AI system that:

1. **Generates** draft SAR narratives from transaction alerts + customer data in **under 60 seconds** (vs. 2–4 hours manually)
2. **Explains every decision** through a dual-layer audit trail — answering not just *what* was written, but *why*, satisfying regulatory expectations for AI transparency
3. **Never fails** — a three-tier LLM fallback (local → cloud → template) guarantees output even during infrastructure outages
4. **Preserves human authority** — analysts review, edit, and approve every narrative before filing; the AI augments, never replaces

**Impact projection at enterprise scale:**

| Metric | Current State | With AEGIS | Improvement |
|--------|--------------|------------|-------------|
| Time per SAR narrative | 2–4 hours | 15–30 min (review + edit) | **75–87% reduction** |
| Analyst capacity | ~3 SARs/day/analyst | ~10 SARs/day/analyst | **3.3× throughput** |
| Consistency | Variable across analysts | Standardised structure | **Elimination of formatting defects** |
| Audit readiness | Manual documentation | Auto-generated reasoning trail | **100% decision traceability** |
| Regulatory risk | High (human error) | Low (structured + auditable) | **Reduced regulatory exposure** |

---

## 2. Problem Statement

### 2.1 The Regulatory Landscape

Under the Bank Secrecy Act (BSA), the EU Anti-Money Laundering Directives, and India's Prevention of Money Laundering Act (PMLA), financial institutions must file SARs when they detect transactions that may involve proceeds of crime, terrorism financing, or sanctions evasion. These filings are:

- **Time-bound**: 30 days from detection (FinCEN), 7 days for STRs (RBI/FIU-IND)
- **Narrative-intensive**: Regulators require a free-text narrative explaining **Who, What, When, Where, Why, and How**
- **High-stakes**: Deficient SARs result in enforcement actions — major banks have faced hundreds of millions in fines related to transaction monitoring deficiencies

### 2.2 The Operational Pain

Today's SAR drafting process at a large bank looks like this:

```
Transaction Monitoring System triggers alert
    → Alert triaged by L1 analyst (15 min)
    → Case created, data gathered manually from 4–6 systems (30–45 min)
    → L2 analyst writes narrative from scratch in Word/Excel (2–3 hours)
    → Senior analyst reviews, requests revisions (30 min + rework)
    → Compliance officer approves (15 min)
    → Filed to regulator
    
Total elapsed time: 4–8 hours per SAR
```

The bottleneck is Step 3: **narrative drafting**. Analysts spend the majority of their time doing mechanical work — assembling facts into paragraphs — rather than applying investigative judgment. This creates three cascading problems:

1. **Capacity constraints**: Compliance teams cannot scale linearly with alert volume
2. **Quality variance**: Narrative quality depends on individual analyst skill; a junior analyst's SAR looks drastically different from a senior's
3. **Audit gaps**: When regulators examine *why* a narrative was written a certain way, analysts often cannot reconstruct their reasoning 6 months later

### 2.3 Why Existing Solutions Fall Short

| Approach | Limitation |
|----------|-----------|
| **Template libraries** (Word macros) | Static templates cannot adapt to case-specific patterns; still requires extensive manual editing |
| **Rule-based generators** | Produce robotic, formulaic text that examiners flag as low-quality; cannot reason about novel patterns |
| **Generic ChatGPT/Copilot** | No audit trail; no domain-specific knowledge; data leakage risk; no workflow integration; hallucination risk |
| **Vendor AML platforms** (Actimize, Quantexa) | Focused on detection, not narrative generation; expensive; limited explainability |

### 2.4 What We're Solving

AEGIS addresses the **specific gap** between alert detection and SAR filing:

```
    ┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
    │  EXISTING        │     │  ★ AEGIS ★       │     │  EXISTING        │
    │  Transaction     │ ──→ │  Narrative Gen   │ ──→ │  Case Mgmt /     │
    │  Monitoring      │     │  + Audit Trail   │     │  Filing System   │
    │  (Actimize etc.) │     │  + Human Review  │     │  (FinCEN BSA/    │
    └──────────────────┘     └──────────────────┘     │   goAML etc.)    │
                                                      └──────────────────┘
```

It does NOT replace transaction monitoring or case management — it **fills the narrative generation gap** between them, with built-in explainability that no existing tool provides.

---

## 3. Solution Architecture

### 3.1 High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                         PRESENTATION LAYER                           │
│   ┌────────────┐    ┌──────────────┐    ┌─────────────────────────┐ │
│   │ Streamlit  │    │  FastAPI /   │    │  Future: React/Angular  │ │
│   │ Analyst UI │    │  REST + Docs │    │  or enterprise portal   │ │
│   └─────┬──────┘    └──────┬───────┘    └─────────────────────────┘ │
└─────────┼──────────────────┼────────────────────────────────────────┘
          │                  │
          ▼                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│                       APPLICATION LAYER                              │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │                      FastAPI Backend                            │ │
│  │ ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌───────────────────┐  │ │
│  │ │JWT Auth  │ │   RBAC   │ │  Domain   │ │  Request Audit    │  │ │
│  │ │(Stateless│ │ (5 Roles │ │ Isolation │ │  Middleware        │  │ │
│  │ │ Tokens)  │ │ 9 Perms) │ │(4 Domains)│ │  (All Access Log) │  │ │
│  │ └──────────┘ └──────────┘ └───────────┘ └───────────────────┘  │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                │                                     │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │           SAR Generation Pipeline (13 Steps)                    │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐   │ │
│  │  │① Data    │→ │② Pattern │→ │③ Typology│→ │④ Narrative   │   │ │
│  │  │Collect   │  │ Analysis │  │ Matching │  │ Generation   │   │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────┬───────┘   │ │
│  │                                                     │          │ │
│  │                              ┌──────────────────────┘          │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑤ Audit Reasoning Engine          │             │ │
│  │              │   • Per-section data citations    │             │ │
│  │              │   • Rule match documentation     │             │ │
│  │              │   • Language choice justification │             │ │
│  │              │   • Confidence scoring            │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑥ Confidence Calibration          │             │ │
│  │              │   • Data completeness scoring     │             │ │
│  │              │   • Model quality assessment      │             │ │
│  │              │   • Auto-escalation triggers      │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑦ Bias Detection Scan             │             │ │
│  │              │   • Nationality/ethnicity check   │             │ │
│  │              │   • Gender stereotyping check     │             │ │
│  │              │   • Speculative language check    │             │ │
│  │              │   • Risk language validation      │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑧ Sanctions Screening             │             │ │
│  │              │   • OpenSanctions API (30+ lists) │             │ │
│  │              │   • OFAC, UN, EU, UK HMT          │             │ │
│  │              │   • Fuzzy matching fallback        │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑨ Typology Intelligence           │             │ │
│  │              │   • FATF grey/blacklist risk      │             │ │
│  │              │   • Temporal anomaly detection    │             │ │
│  │              │   • 9 extended typologies         │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑩ Network Analysis                │             │ │
│  │              │   • Entity relationship graph     │             │ │
│  │              │   • Hub & circular flow detection │             │ │
│  │              │   • Risk propagation              │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑪ Hash Integrity (Tamper-Proof)   │             │ │
│  │              │   • SHA-256 blockchain chain      │             │ │
│  │              │   • Immutable action recording    │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑫ Regulatory Auto-Filing          │             │ │
│  │              │   • FinCEN XML / FIU-IND JSON    │             │ │
│  │              │   • goAML XML / Deadline calc     │             │ │
│  │              └──────────────┬────────────────────┘             │ │
│  │                              ▼                                 │ │
│  │              ┌───────────────────────────────────┐             │ │
│  │              │ ⑬ Explainability Engine           │             │ │
│  │              │   • Decision tree + counterfactual│             │ │
│  │              │   • Data lineage + citations      │             │ │
│  │              │   • Plain-English for regulators  │             │ │
│  │              └───────────────────────────────────┘             │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                                                      │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────────────┐    │
│  │ Confidence    │  │ Bias         │  │  Alert Engine          │    │
│  │ Calibration   │  │ Detection    │  │  (Deadlines, Risk,     │    │
│  │ Module        │  │ Framework    │  │   Low Confidence)      │    │
│  └───────────────┘  └───────────────┘  └───────────────────────┘    │
└──────────────────────────────────────────────────────────────────────┘
          │              │              │
          ▼              ▼              ▼
┌─────────────┐  ┌─────────────┐  ┌──────────────┐
│  LLM Layer  │  │  RAG Layer  │  │  Data Layer  │
│ ┌─────────┐ │  │ ┌─────────┐ │  │ ┌──────────┐ │
│ │ Tier 1  │ │  │ │ChromaDB │ │  │ │PostgreSQL│ │
│ │ Ollama  │ │  │ │ Local   │ │  │ │(Production│ │
│ │ (Local) │ │  │ └─────────┘ │  │ │ /SQLite  │ │
│ ├─────────┤ │  │ Collections:│  │ │  Dev)    │ │
│ │ Tier 2  │ │  │ • Reg Temp  │  │ ├──────────┤ │
│ │ OpenAI/ │ │  │ • Typology  │  │ │13 Models │ │
│ │ Bedrock │ │  │ • Past SARs │  │ │16 Indexes│ │
│ ├─────────┤ │  │ • Guidelines│  │ │4 Domains │ │
│ │ Tier 3  │ │  └─────────────┘  │ │UUIDs     │ │
│ │Template │ │                    │ │Soft Del  │ │
│ │Fallback │ │                    │ │UTC Time  │ │
│ └─────────┘ │                    └──────────────┘
└─────────────┘
```

### 3.2 Design Patterns Employed

| Pattern | Where Applied | Why |
|---------|--------------|-----|
| **Strategy Pattern** | LLM Provider (Ollama/OpenAI/Bedrock) | Swap AI backends without changing pipeline logic |
| **Pipeline Pattern** | 13-step SAR generation | Each step is independently auditable and testable |
| **Chain of Responsibility** | Three-tier LLM fallback | Graceful degradation without service interruption |
| **Repository Pattern** | SQLAlchemy ORM layer | Database-agnostic data access (SQLite ↔ PostgreSQL) |
| **Singleton** | Settings, VectorStore | Single configuration source, one ChromaDB instance |
| **Decorator Pattern** | RBAC `require_permission()` | Clean separation of auth logic from business logic |
| **Observer Pattern** | Audit middleware | Every domain access is logged without coupling to business code |
| **Domain-Driven Design** | 4 bounded contexts (Customer/Transaction/Case/Audit) | Data isolation, regulatory compliance |

### 3.3 Data Flow — End to End

```
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │                        ANALYST WORKFLOW                                     │
 │                                                                             │
 │  ① SELECT CASE        ② GENERATE          ③ REVIEW & EDIT                 │
 │  ┌─────────────┐     ┌──────────────┐     ┌──────────────────────────┐     │
 │  │ Browse open │ ──→ │ Click        │ ──→ │ Read AI-generated draft  │     │
 │  │ cases with  │     │ "Generate    │     │ Inline edit sections     │     │
 │  │ alerts      │     │  Narrative"  │     │ Add analyst observations │     │
 │  └─────────────┘     └──────┬───────┘     └────────────┬─────────────┘     │
 │                              │                          │                   │
 │                              ▼                          ▼                   │
 │  ┌─────────────────── SYSTEM PROCESSES ──────────────────────────────┐     │
 │  │                                                                   │     │
 │  │  ①→② Data Collection           ③ Human edits are:               │     │
 │  │      Customer + KYC + Accts     • Tracked with diff              │     │
 │  │      + Txns + Alerts            • Timestamped                    │     │
 │  │      (audit: data sources)      • Attributed to user             │     │
 │  │                                  • Added to audit trail           │     │
 │  │  ②→③ LLM Analysis                                               │     │
 │  │      Pattern identification     ④ APPROVAL                      │     │
 │  │      Typology matching          • Senior/Officer approves        │     │
 │  │      (audit: patterns found)    • Or rejects with feedback       │     │
 │  │                                  • Status: APPROVED → FILED      │     │
 │  │  ③→④ Narrative Generation       (audit: approver, timestamp,     │     │
 │  │      Section-by-section          notes)                          │     │
 │  │      with data citations                                         │     │
 │  │      (audit: per-section                                         │     │
 │  │       reasoning)                                                 │     │
 │  └──────────────────────────────────────────────────────────────────┘     │
 └─────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Software Design Deep-Dive

### 4.1 Database Schema — 13 Models Across 4 Domains

We apply **Domain-Driven Design (DDD)** to enforce data boundaries:

```
┌─────────────────────────────────────────────────────┐
│                    AUTH DOMAIN                       │
│  ┌──────────┐                                       │
│  │   User   │ (5 roles, domain ACLs, bcrypt)        │
│  └──────────┘                                       │
├─────────────────────────────────────────────────────┤
│                  CUSTOMER DOMAIN                     │
│  ┌──────────┐    ┌──────────────┐                   │
│  │ Customer │───→│ CustomerKYC  │                   │
│  │          │    │ (PII, AML)   │                   │
│  └──────────┘    └──────────────┘                   │
├─────────────────────────────────────────────────────┤
│                TRANSACTION DOMAIN                    │
│  ┌──────────┐    ┌─────────────┐   ┌─────────────┐ │
│  │ Account  │───→│ Transaction │──→│  Txn Alert  │ │
│  │          │    │ (67+ seeds) │   │ (5 seeds)   │ │
│  └──────────┘    └─────────────┘   └─────────────┘ │
├─────────────────────────────────────────────────────┤
│                   CASE DOMAIN                        │
│  ┌──────────┐    ┌──────────────┐  ┌─────────────┐ │
│  │ SARCase  │───→│SARNarrative  │  │SARCaseAlert │ │
│  │(4 seeds) │    │ (versioned)  │  │ (link tbl)  │ │
│  └──────────┘    └──────────────┘  └─────────────┘ │
├─────────────────────────────────────────────────────┤
│                   AUDIT DOMAIN                       │
│  ┌──────────────┐    ┌────────────────────┐         │
│  │  AuditLog    │    │ AuditTrailEntry    │         │
│  │  (who/what)  │    │ (why/how - per     │         │
│  │              │    │  generation step)  │         │
│  └──────────────┘    └────────────────────┘         │
├─────────────────────────────────────────────────────┤
│                   ALERT DOMAIN                       │
│  ┌─────────────────┐                                │
│  │  SystemAlert    │ (deadline, risk, confidence)   │
│  └─────────────────┘                                │
└─────────────────────────────────────────────────────┘
```

**Key design decisions:**
- **UUIDs as primary keys**: Safe for horizontal scaling and database merges across regions
- **Soft deletes only** (`is_active` flags): Regulated financial data must never be hard-deleted
- **UTC timestamps everywhere**: Consistent across time zones for global operations
- **JSON columns** for flexible metadata (`case_data_snapshot`, `details`, `human_edits`)
- **16 database indexes**: Optimised for the queries compliance analysts run most (by status, date, severity)

### 4.2 The 13-Step Generation Pipeline

Each step is a pure function that takes inputs, produces outputs, and records an audit trail entry.

```
Step │ Name                   │ Input                            │ Output                    │ Audit Record
═════╪════════════════════════╪══════════════════════════════════╪═══════════════════════════╪════════════════════════
  1  │ Data Collection        │ case_id                          │ Consolidated case_data    │ Data sources, counts
  2  │ Pattern Analysis       │ case_data + RAG context          │ Identified patterns       │ Patterns, data points
  3  │ Typology Matching      │ Patterns                         │ Matched typologies        │ Rules matched, confidence
  4  │ Narrative Generation   │ Everything above + prompt        │ 8-section SAR text        │ Model, prompt version
  5  │ Audit Reasoning        │ Narrative + source data          │ Per-section justification │ Language choices, citations
  6  │ Confidence Calibrate   │ All pipeline outputs             │ Weighted confidence score │ Score, risk level, alerts
  7  │ Bias Detection         │ Generated narrative text         │ Bias flags + report       │ Flags, recommendations
  8  │ Sanctions Screening    │ Case data + narrative entities   │ Screening report          │ Entities, matches, lists
  9  │ Typology Intelligence  │ Case data + patterns             │ Advanced typology report  │ FATF risk, anomalies
 10  │ Network Analysis       │ Case data (entities/txns)        │ Entity relationship graph │ Hubs, cycles, clusters
 11  │ Hash Integrity         │ Case data + narrative            │ SHA-256 hash chain        │ Chain status, blocks
 12  │ Regulatory Filing      │ Narrative + typologies + data    │ Filing-ready XML/JSON     │ Format, completeness
 13  │ Explainability         │ Full pipeline result             │ Plain-English explanation │ Decision tree, citations
```

This step-by-step architecture means:
- A regulator can trace any sentence in the narrative back to the specific data point that caused it
- If the LLM fails at any step, preceding steps are preserved (partial progress, not total failure)
- Each step can be independently benchmarked, tuned, or replaced

### 4.3 Three-Tier LLM Fallback (Zero-Downtime Guarantee)

```
                    ┌──────────────────────┐
                    │    Request arrives    │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
              ┌─────│  Tier 1: Ollama      │
              │     │  (Local, on-prem)    │
              │     │  Llama 3.1 8B        │
              │     └──────────────────────┘
              │               │ ✗ timeout/error
              │     ┌─────────▼────────────┐
              │     │  Tier 2: Cloud LLM   │
              │     │  (OpenAI / Bedrock)  │
              │     └──────────────────────┘
              │               │ ✗ API key missing/error
              │     ┌─────────▼────────────┐
              │     │  Tier 3: Template    │
              │     │  (Deterministic)     │
              │     │  Rule-based fallback │
              │     └──────────────────────┘
              │               │
              │    ┌──────────▼──────────┐
              └───→│  Narrative produced  │  ← ALWAYS succeeds
                   │  (quality varies,    │
                   │   audit trail notes  │
                   │   which tier was     │
                   │   used)              │
                   └─────────────────────┘
```

**Why this matters**: In production, LLM services have ~99.5% uptime. For a compliance function that must meet filing deadlines, even 0.5% downtime is unacceptable. The template fallback ensures the system **never blocks a filing**.

### 4.4 RAG Pipeline — Regulatory Intelligence

```
                    ┌──────────────────────┐
                    │   Query: Case data   │
                    │   + Alert patterns   │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │  Embedding Model     │
                    │  (all-MiniLM-L6-v2)  │
                    │  LOCAL — no data     │
                    │  leaves network      │
                    └──────────┬───────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
    ┌─────────▼──────┐ ┌──────▼──────┐ ┌───────▼──────┐
    │ Collection 1:  │ │Collection 2:│ │Collection 3: │
    │ Regulatory     │ │ Typology    │ │ Past SARs    │
    │ Templates      │ │ Library     │ │ (Anonymised) │
    │                │ │             │ │              │
    │ • FinCEN Guide │ │ • Layering  │ │ • Completed  │
    │ • RBI/FIU STR  │ │ • Structure │ │   SARs for   │
    │ • Best Practice│ │ • TF, PEP,  │ │   reference  │
    │ • PMLA Guide   │ │   Crypto... │ │   style      │
    └────────────────┘ └─────────────┘ └──────────────┘
```

**Key choice**: sentence-transformers runs locally. Even in RAG, no customer data or case data is sent to external embedding services.

### 4.5 Prompt Engineering — Anti-Bias & Scope Controls

The system prompt includes explicit guardrails:

```
ANTI-BIAS CONTROLS (embedded in every prompt):
 ✗ IGNORE: race, ethnicity, religion, gender, national origin
 ✓ FOCUS: financial patterns, transaction anomalies, regulatory indicators
 ✓ SCOPE: Only analyze data provided; do not speculate beyond evidence
 ✓ CITE:  Every claim must reference [DATA: field=value]
 ✓ CONFIDENCE: Rate each finding as HIGH / MEDIUM / LOW
```

Prompt versions are tracked (`v2.1`, `v2.2`) and recorded in the audit trail, so future regulatory inquiries can determine exactly which prompt produced a given narrative.

### 4.6 Security Architecture

```
 ┌──────────────────────────────────────────────────┐
 │                SECURITY LAYERS                    │
 │                                                   │
 │  Layer 1: Authentication (JWT + bcrypt)           │
 │  ├── Stateless tokens (60 min expiry)            │
 │  ├── bcrypt password hashing (cost=12)           │
 │  └── Login attempts audited                      │
 │                                                   │
 │  Layer 2: RBAC (5 roles × 9 permissions)         │
 │  ├── Analyst: generate + edit                    │
 │  ├── Senior Analyst: + approve                   │
 │  ├── Compliance Officer: + all cases             │
 │  ├── Auditor: read-only audit access             │
 │  └── Admin: full access                          │
 │                                                   │
 │  Layer 3: Domain Isolation (4 domains)            │
 │  ├── Customer PII isolated from case analysts    │
 │  ├── Transaction data firewalled                 │
 │  ├── Audit data read-only                        │
 │  └── Every cross-domain access logged            │
 │                                                   │
 │  Layer 4: Data Protection                         │
 │  ├── LLM runs locally (Ollama) — no data egress  │
 │  ├── Embeddings computed locally                  │
 │  ├── No PII in vector store                      │
 │  └── Soft deletes only (regulatory retention)    │
 └──────────────────────────────────────────────────┘
```

---

## 5. Innovation & Novel Approaches

### 5.1 Explainable AI Audit Trail (Primary Innovation)

**The core insight**: Regulators don't just want to know *what* the AI wrote — they want to know *why*. No existing AML solution provides this.

AEGIS introduces a **dual-layer audit trail**:

| Layer | Records | Who Uses It | Retention |
|-------|---------|-------------|-----------|
| **System Audit Log** | Who accessed what, when, from where | Compliance team, Internal Audit | 5+ years |
| **Reasoning Trail** | Per-step: data points used, patterns detected, rules matched, language justifications, confidence scores | Regulators, Examiners | 5+ years |

**Example reasoning trail entry for a single narrative section:**

```json
{
  "step": 4,
  "step_name": "narrative_generation",
  "section": "description_of_suspicious_activity",
  "data_points_used": [
    {"type": "transaction", "ref": "TXN-2025-0100", "field": "amount", "value": "106382.98"},
    {"type": "transaction", "ref": "TXN-2025-0200", "field": "counterparty_country", "value": "UAE"},
    {"type": "alert", "ref": "ALT-2025-001", "field": "rule_name", "value": "Multiple inward remittances"}
  ],
  "rules_matched": [
    {"rule": "Rapid Fund Aggregation", "confidence": 0.92},
    {"rule": "Immediate Offshore Transfer", "confidence": 0.88}
  ],
  "language_justification": "Used 'rapid aggregation from 47 disparate sources' because 47 unique inward counterparties were identified within 7 calendar days — exceeding the institution's threshold of 10 unique sources in 30 days",
  "confidence_score": 0.85,
  "model": "ollama/llama3.1:8b",
  "prompt_version": "v2.1"
}
```

This is **unprecedented** in AML tooling. When an examiner asks "Why did you describe this as layering?" — the system can answer with specific data citations, pattern matches, and confidence scores.

### 5.2 Section-by-Section Generation with Granular Confidence

Unlike tools that generate entire narratives in one LLM call, AEGIS generates each section independently:

```
Section                          │ Confidence │ Data Points │ Audit Entries
═════════════════════════════════╪════════════╪═════════════╪═══════════════
Subject Information              │    0.95    │      8      │      3
Suspicious Activity Summary      │    0.90    │     12      │      4
Relationship to Institution      │    0.88    │      6      │      3
Description of Suspicious Act.   │    0.82    │     47      │      8
Typology Analysis                │    0.85    │      5      │      3
Supporting Evidence              │    0.91    │     14      │      5
Actions Taken                    │    0.95    │      2      │      2
Conclusion                       │    0.87    │     10      │      4
```

**Why this is novel**:
- Analysts see which sections the AI is confident about and which need extra human attention
- Low-confidence sections trigger system alerts for mandatory senior review
- Each section's audit trail is independently queryable

### 5.3 Confidence Calibration System

The system includes a dedicated confidence calibration module that:

1. **Scores confidence** per generation step based on data completeness, pattern clarity, and model response quality
2. **Triggers alerts** when confidence drops below thresholds:
   - `< 0.7`: System alert → mandatory senior analyst review
   - `< 0.5`: Generation paused → manual narrative required
3. **Calibration factors** include:
   - Data completeness (missing KYC fields reduce confidence)
   - Pattern ambiguity (multiple conflicting typologies reduce confidence)
   - Model uncertainty (fallback mode reduces confidence)
   - Historical accuracy (future: learn from approved vs. rejected narratives)

### 5.4 Bias Detection Framework

Financial crime has a well-documented bias problem. AEGIS addresses this at multiple levels:

1. **Prompt-level**: Explicit instructions to ignore protected characteristics
2. **Output-level**: Automated scanning of generated narratives for:
   - Nationality-based language ("typically associated with...")
   - Religious/ethnic references
   - Gender-stereotyping language
   - Disproportionate risk language not supported by data
3. **Audit-level**: Bias detection results recorded in the audit trail
4. **Design-level**: The system can only cite data it was given — it cannot "profile" because it has no access to population-level data

### 5.5 Environment-Aware Prompts

AEGIS adapts its prompt instructions based on where it's deployed:

| Environment | Prompt Adaptation |
|-------------|-------------------|
| `on-premises` | "You are operating in an air-gapped environment. All data processing occurs within the institution's secure perimeter." |
| `aws` | "You are deployed on AWS. All data is encrypted at rest (KMS) and in transit (TLS 1.2+). Bedrock is within the same VPC." |
| `multi-cloud` | "Components are distributed across providers. Ensure no PII crosses cloud boundaries in your analysis." |

This is recorded in the audit trail — a regulator can verify that the system knew where it was running and applied appropriate data handling.

---

## 6. Feasibility & Operational Maturity

### 6.1 It Works Today

The solution is not theoretical. Every component is implemented and functional:

| Component | Status | Lines of Code | Tests |
|-----------|--------|--------------|-------|
| Database (13 models) | ✅ Working | 350 | Schema validation |
| SAR Generator (13-step pipeline) | ✅ Working | 1,150 | Unit + integration |
| Confidence Calibrator | ✅ Working | 210 | Score validation |
| Bias Detection Engine | ✅ Working | 230 | Pattern matching |
| Sanctions Screening | ✅ Working | 310 | API + fuzzy match |
| Typology Intelligence | ✅ Working | 480 | FATF data + anomaly |
| Hash Integrity (Tamper-Proof) | ✅ Working | 340 | Chain verification |
| Network Analysis Engine | ✅ Working | 420 | Graph algorithms |
| Regulatory Auto-Filing | ✅ Working | 350 | XML/JSON gen |
| Explainability Engine | ✅ Working | 470 | Decision trees |
| Audit Trail (dual-layer) | ✅ Working | 185 | Trail integrity |
| RAG Pipeline | ✅ Working | 395 | Retrieval accuracy |
| FastAPI Backend (20+ endpoints) | ✅ Working | 900 | API contract |
| Streamlit Frontend (5 pages) | ✅ Working | 870 | Manual QA |
| Auth + RBAC | ✅ Working | 230 | Permission matrix |
| Docker Deployment | ✅ Working | 80 | Container builds |
| Seed Data (4 realistic scenarios) | ✅ Included | 350 | Data integrity |
| **Total** | | **~6,320** | |

### 6.2 Deployment Path — From PoC to Production

```
PHASE 1: PROOF OF CONCEPT (Current — Hackathon)
├── SQLite database
├── Ollama local LLM (or template fallback)
├── Single-server Docker Compose
├── 4 realistic scenarios with seed data
├── Full UI with all workflows
└── Target: < 1 week to demo

PHASE 2: PILOT (3–6 months post-approval)
├── PostgreSQL (managed) with connection pooling
├── Integrate with institution's TMS alert feed (API/Kafka)
├── Replace Streamlit with React / Next.js production frontend
├── Add SSO integration (SAML / OIDC / Active Directory)
├── Deploy on cloud (AWS/Azure/GCP) with VPC isolation
├── Train on 100 historical SARs for RAG fine-tuning
└── Target: 2 analysts using daily

PHASE 3: PRODUCTION (6–12 months)
├── Kubernetes (EKS/AKS/GKE) with auto-scaling
├── Cloud LLM (Bedrock/Azure OpenAI/Vertex AI) within same cloud
├── Managed vector store (OpenSearch/Pinecone/Weaviate)
├── Multi-region for global compliance teams
├── Integrate with filing systems (FinCEN BSA, goAML, FIU-IND)
├── Model monitoring and confidence calibration feedback loop
└── Target: All compliance analysts across the institution
```

### 6.3 Integration Points

```
ENTERPRISE SYSTEMS                │  AEGIS INTEGRATION
═════════════════════════════════╪══════════════════════════════
Transaction Monitoring (TMS)      │  REST API / Kafka ingestion
Core Banking System               │  Customer/Account data pull
Case Management Platform          │  Bidirectional case sync
Filing (FinCEN BSA / goAML)       │  Export narrative in XML/JSON
Identity Provider (SSO)           │  JWT ↔ SAML/OIDC bridge
SIEM (Splunk / ELK / Datadog)     │  Audit log forwarding
Data Lake / Warehouse             │  Historical SAR analytics
```

### 6.4 Infrastructure Requirements

**Minimal (PoC/Pilot):**
| Resource | Specification | Monthly Cost (est.) |
|----------|--------------|---------------------|
| Application Server | 4 vCPU, 16GB RAM, 50GB SSD | ~$120 (t3.xlarge) |
| Database | RDS PostgreSQL, db.t3.medium | ~$70 |
| LLM (Bedrock) | Claude Sonnet, ~500 SARs/month | ~$150 |
| Vector Store | ChromaDB on same server | $0 (bundled) |
| **Total** | | **~$340/month** |

**Production (enterprise scale):**
| Resource | Specification | Monthly Cost (est.) |
|----------|--------------|---------------------|
| EKS Cluster | 3 nodes, m5.xlarge | ~$450 |
| RDS PostgreSQL | db.r5.large, Multi-AZ | ~$400 |
| Bedrock | Claude, ~5,000 SARs/month | ~$1,500 |
| OpenSearch | 2-node, r5.large | ~$500 |
| **Total** | | **~$2,850/month** |

At **5,000 SARs/month**, the cost per SAR is **$0.57** — versus the **$150–300** human labour cost per SAR today.

---

## 7. Technology Stack — Scalability & Design Rationale

### 7.1 Stack Selection Rationale

Every technology was chosen for **scalability, security, and portability** — the system runs anywhere from a single laptop to a multi-region cloud deployment:

| Technology | Why Chosen | Scalability Factor |
|-----------|-----------|-------------------|
| **Python 3.11** | Industry standard for AI/ML; largest ecosystem of LLM libraries | Widest talent pool; proven at scale at Netflix, Instagram, Stripe |
| **FastAPI** | Async-native, auto-generated OpenAPI docs, 70k+ req/s with uvicorn | Horizontal scaling via stateless workers; production-proven |
| **PostgreSQL** | Most advanced open-source RDBMS; ACID, JSONB, full-text search | Manages TBs; read replicas, partitioning, connection pooling |
| **SQLAlchemy 2.0** | Async-capable ORM; database-agnostic | Swap backends (SQLite → PostgreSQL → CockroachDB) without code change |
| **Docker + K8s** | Container orchestration standard | Auto-scaling, rolling deploys, self-healing |
| **ChromaDB → Pinecone/Weaviate** | Lightweight PoC vector DB → managed production | Scales from 1K to 100M+ vectors |
| **Ollama (Llama 3.1)** | Local LLM; zero data egress; privacy-first | GPU-scalable; swap to cloud LLMs in config |
| **LangChain** | LLM orchestration abstraction | Provider-agnostic: switch Ollama↔OpenAI↔Bedrock↔Azure in one line |
| **sentence-transformers** | Local embeddings; no external API dependency | CPU/GPU; batched inference; distilled models for speed |
| **Streamlit** | Rapid PoC UI; zero frontend boilerplate | Production path: React/Next.js via same REST API |
| **JWT + bcrypt** | Stateless auth; industry-standard password hashing | No session state = infinite horizontal scaling |

### 7.2 Cloud-Agnostic Architecture

The system is designed to deploy on **any cloud or on-premises infrastructure**:

```
              ┌─────────────────────────────────────────────┐
              │          AEGIS — Cloud Agnostic              │
              ├─────────────┬──────────────┬────────────────┤
              │    AWS       │    Azure      │    GCP         │
              │              │               │                │
              │  EKS         │  AKS          │  GKE           │
              │  RDS         │  Azure DB     │  Cloud SQL     │
              │  Bedrock     │  Azure OpenAI │  Vertex AI     │
              │  OpenSearch  │  AI Search    │  Vertex Search │
              │  S3          │  Blob Storage │  GCS           │
              └─────────────┴──────────────┴────────────────┘
                              │
              ┌───────────────┴───────────────┐
              │  On-Premises / Air-Gapped     │
              │  Docker Compose + Ollama      │
              │  PostgreSQL + ChromaDB        │
              │  (Zero cloud dependency)      │
              └───────────────────────────────┘
```

### 7.3 Security Compliance

| Requirement | How AEGIS Addresses It |
|-------------|----------------------|
| **Data Classification** | All customer PII stays in database; only anonymised features sent to LLM |
| **Encryption at Rest** | Database-level (PostgreSQL TDE / RDS encryption), ChromaDB on encrypted EBS |
| **Encryption in Transit** | TLS 1.2+ enforced via ALB; internal service mesh |
| **Access Control** | RBAC with 5 roles; principle of least privilege; domain isolation |
| **Audit Trail** | Immutable, timestamped, attributed; 5+ year retention |
| **Data Residency** | Ollama runs locally; cloud LLMs stay within same region/VPC; no cross-border data flow |
| **Vendor Risk** | Ollama is open-source, self-hosted; cloud LLMs within BAA; no external SaaS dependencies |

---

## 8. Demo Scenarios & Sample Output

### Scenario — Rajesh Mehta: 47-Source Fund Aggregation

**Input Alert**: "47 inward transfers from unique accounts totaling ₹50L within 7 days, followed by ₹48L wire to UAE"

**Generated Narrative (abbreviated)**:

> **SUBJECT INFORMATION**
> This SAR concerns Rajesh Mehta (Customer ID: CUST-2024-0001), an Indian national, DOB 15-Mar-1978. The subject's stated occupation is Import/Export Business Owner. [DATA: customer_id=CUST-2024-0001] [DATA: risk_rating=high]
>
> **DESCRIPTION OF SUSPICIOUS ACTIVITY**
> During the review period (2025-12-01 to 2025-12-09), the subject's current account (ACC-1001-CUR) received 47 inward NEFT transfers from 47 unique counterparties, each designated as "Entity-N Traders" with generic invoice descriptions ("Payment for services - Inv#20XX"). The aggregate value of these transfers was ₹50,00,000 (approx. USD 59,500). Within 24 hours of the final inward transfer, the subject initiated a single international wire of ₹48,00,000 to Gulf Trading FZE (Emirates NBD, UAE — account AE070331234567890123456). [DATA: txn_ref=TXN-2025-0200] [DATA: counterparty_country=UAE]
>
> **TYPOLOGY ANALYSIS**
> The identified activity maps to **Layering** (FATF Typology, Confidence: 0.92): Use of multiple intermediary transfers to obscure the trail. Matched indicators: multiple rapid transfers, fund aggregation from disparate sources, immediate offshore movement.

**Generated Audit Trail** (for the section above):

```json
{
  "step": 4,
  "section": "description_of_suspicious_activity",
  "data_points_used": 49,
  "rules_matched": ["rapid_fund_aggregation (0.92)", "immediate_offshore_transfer (0.88)"],
  "language_justification": "Described as '47 unique counterparties' because accounts.counterparty_name had 47 distinct values. Used 'within 24 hours' because TXN-0200 date minus last inward date = 0.7 days.",
  "confidence": 0.85
}
```

---

## 9. Future Roadmap

| Quarter | Feature | Impact |
|---------|---------|--------|
| Q1 2026 | Pilot with 2 compliance teams | Prove 3× analyst throughput |
| Q2 2026 | Kafka integration with TMS | Real-time alert ingestion |
| Q2 2026 | ~~Graph analytics for network detection~~ | ✅ **DONE** — Network Analysis Engine (Step 10) |
| Q2 2026 | ~~Multi-jurisdictional filing formats~~ | ✅ **DONE** — FinCEN XML, FIU-IND JSON, goAML XML (Step 12) |
| Q3 2026 | Confidence calibration feedback loop | Learn from approvals/rejections to improve quality |
| Q3 2026 | Real-time sanctions screening via API | ✅ **DONE** — OpenSanctions API integration (Step 8) |
| Q4 2026 | Voice-of-analyst feedback system | Analysts rate narrative quality; model improves |
| Q1 2027 | Interactive network graph visualization | D3.js frontend for entity relationship explorer |

---

## 10. Conclusion

AEGIS transforms SAR narrative drafting from a **manual, inconsistent, unauditable** process into an **AI-augmented, standardised, fully-explainable** workflow.

It does so by combining three capabilities that no existing solution offers together:

1. **Generative AI** with domain-specific prompt engineering for regulatory-quality narrative text
2. **Explainable AI audit trail** that documents not just what was generated, but why — satisfying the most demanding regulatory expectations
3. **Production-grade engineering** with zero-downtime guarantees, RBAC, domain isolation, and a clear path from PoC to enterprise deployment

The system is built, functional, and ready for pilot deployment. Every line of code exists. Every claim is backed by implementation.

---

*Built for Hackathon 2026 | Team AEGIS*
