# AEGIS — The Simple Explanation

---

## The Problem (A Story)

### Meet Ravi. He catches financial criminals for a living.

Ravi Kumar works in the **Compliance department** of a large bank. His job? Find suspicious money movement and report it to the government before criminals get away.

One Monday morning, Ravi's screen flashes an alert:

> **ALERT**: Customer **Rajesh Mehta** (Import/Export business owner) received **₹50 lakhs from 47 different accounts** in just 7 days. Then, within 24 hours, he wired **₹48 lakhs to a company in UAE**.

Ravi knows this smells like **money laundering** — someone is collecting dirty money from many small sources, pooling it, and sending it offshore before anyone notices.

But here's the painful part — Ravi can't just say "this looks suspicious" and press a button. He has to write a **Suspicious Activity Report (SAR)**.

### What Ravi Has to Do (The Old Way)

```
Step 1: Open 4-6 different bank systems                          ⏱ 30-45 min
        → Pull customer profile, KYC documents, account history,
          transaction records, past alerts

Step 2: Read through hundreds of transactions manually           ⏱ 30-60 min
        → Find the patterns, note the dates, amounts, countries

Step 3: Write a detailed narrative in Word                       ⏱ 2-3 hours
        → "Who is the suspect? What did they do? When?
           Where did the money go? Why is it suspicious?
           How does it match known crime patterns?"

Step 4: Send to senior analyst for review                        ⏱ 30 min
        → Senior says "rewrite paragraph 3, add more detail"
        → Ravi rewrites. Send again.

Step 5: Compliance Officer approves                              ⏱ 15 min

Step 6: Manually copy-paste the narrative into the               ⏱ 30 min
        government's filing portal (FinCEN / FIU-IND)

Total: 4-8 hours. Per case. Ravi handles 3 cases a day.
```

Now multiply this across a large bank that files **thousands of SARs per year**. Every analyst is doing this same tedious work — pulling data, writing paragraphs, getting reviews, fixing edits, filing to regulators.

### Three Big Problems

| Problem | Why It Hurts |
|---------|-------------|
| **It's slow** | 4-8 hours per SAR. Banks have backlogs of hundreds of cases. |
| **Quality varies** | A junior analyst writes a very different SAR than a senior. Regulators notice. |
| **No one remembers why** | 6 months later, a regulator asks "why did you call this money laundering?" Ravi can't remember his exact reasoning. There's no record of *why* he wrote what he wrote. |

Banks have been fined **hundreds of millions of dollars** for poor SAR quality.

---

## How AEGIS Solves This (Same Story, New Way)

Now let's replay Ravi's Monday — but this time, his bank has **AEGIS**.

### Step 1: Alert Appears → Ravi Opens AEGIS

Same alert. Rajesh Mehta. 47 transfers. ₹48L wire to UAE.

Ravi opens the **Streamlit dashboard**, sees the case, and clicks **"Generate Narrative"**.

### Step 2: AEGIS Does 13 Things in Under 60 Seconds

Behind the scenes, a **13-step AI pipeline** fires:

```
① Pulls all of Rajesh's data automatically (customer, KYC, accounts, transactions, alerts)
② Sends it to an AI model (running locally — no data leaves the bank)
   → AI spots: "47 sources, rapid aggregation, immediate offshore wire"
③ Matches patterns to known crime types → "Layering" (confidence: 92%)
④ Writes a full 8-section SAR narrative with proper regulatory language
⑤ Records WHY each sentence was written and which data point caused it
⑥ Scores its own confidence: "I'm 85% sure about this narrative"
⑦ Scans the narrative for bias — no racial/ethnic/gender language crept in
⑧ Screens "Rajesh Mehta" and "Gulf Trading FZE" against global sanctions lists (OFAC, UN, EU)
⑨ Checks if UAE is on the FATF grey/blacklist → Yes, enhanced monitoring country
⑩ Builds a relationship map: Rajesh → 47 accounts → Gulf Trading → UAE
   → Finds a hub entity connecting 3 other suspicious cases
⑪ Stamps every action with a tamper-proof hash chain (like a mini blockchain)
⑫ Generates the actual FinCEN XML and FIU-IND JSON filing documents — ready to submit
⑬ Writes a plain-English explanation: "Here's why I flagged this, what evidence I used,
   and what would change my mind"
```

### Step 3: Ravi Reviews, Edits, Approves

Ravi reads the AI-generated draft. It's good — he fixes one sentence, adds a personal observation. Takes **15 minutes** instead of 3 hours.

His edit is tracked (who changed what, when, and the exact diff).

Senior analyst reviews → approves in 5 minutes.

Compliance Officer clicks approve. The filing XML is already generated — submit directly.

### Step 4: Regulator Asks Questions? No Problem.

Six months later, a regulator asks: *"Why did your system call this money laundering?"*

AEGIS answers:

> "47 inward transfers from unique counterparties in 7 days (Pattern: Rapid Fund Aggregation). Immediate offshore wire of 96% of funds to UAE, a FATF grey-list jurisdiction. If the counterparties had been fewer than 10, the system would NOT have flagged this."

Every decision has a receipt. Every sentence has a data citation. Every edit has a timestamp.

### The Difference

| | Old Way | With AEGIS |
|---|---------|-----------|
| **Time** | 4-8 hours | 15-30 minutes |
| **Capacity** | ~3 SARs/day/analyst | ~10 SARs/day/analyst |
| **Consistency** | Varies by analyst skill | Standardized structure every time |
| **Audit trail** | "I don't remember why I wrote that" | Full decision log with data citations |
| **Sanctions check** | Separate system, manual | Automatic, integrated |
| **Filing** | Manual copy-paste to portal | Auto-generated XML/JSON, ready to submit |
| **Explainability** | None | Counterfactual analysis, regulatory citations |

---

## Project Structure — What Each Folder Does

Here's every folder and file, what it does, and how it fits into Ravi's story.

```
barkleys/
│
├── run.py                          ← START HERE. Runs the whole app.
├── requirements.txt                ← Python packages needed
├── .env / .env.example             ← Configuration (database, API keys, etc.)
├── Dockerfile                      ← Package app into a container
├── docker-compose.yml              ← Run everything (app + database + AI) in one command
│
├── config/                         ← App settings
│   └── settings.py                 ← Database URL, LLM provider, secret keys
│
├── database/                       ← Where all the data lives
│   ├── models.py                   ← 13 database tables (customers, accounts,
│   │                                  transactions, cases, audit logs, etc.)
│   ├── connection.py               ← Connect to SQLite (dev) or PostgreSQL (prod)
│   └── seed_data.py                ← 4 realistic demo cases pre-loaded
│                                      (Rajesh Mehta, Sunita Agarwal,
│                                       Mohammed Khan, Deepak Joshi)
│
├── sar_engine/                     ← THE BRAIN. All 13 pipeline steps live here.
│   ├── generator.py                ← The orchestrator. Runs all 13 steps in order.
│   │                                  Takes a case_id → returns complete SAR package.
│   ├── prompts.py                  ← The exact instructions sent to the AI model.
│   │                                  Anti-bias controls, citation requirements,
│   │                                  section-by-section generation prompts.
│   ├── typologies.py               ← 7 crime pattern definitions (layering,
│   │                                  structuring, trade-based ML, PEP, crypto, etc.)
│   │                                  Used in Step 3 to match patterns to known types.
│   ├── confidence.py               ← Step 6. Scores how confident the AI is.
│   │                                  Weights: data completeness (30%), pattern
│   │                                  clarity (25%), model quality (20%),
│   │                                  typology (15%), alerts (10%).
│   │                                  Below 0.7 → mandatory senior review.
│   ├── bias_detection.py           ← Step 7. Scans for discriminatory language.
│   │                                  Checks: nationality, religion, gender,
│   │                                  speculation, unsupported risk claims.
│   │
│   │  ─── NEW ADVANCED MODULES ───
│   │
│   ├── sanctions_screening.py      ← Step 8. Checks every person/company mentioned
│   │                                  against global watchlists using the free
│   │                                  OpenSanctions API (OFAC, UN, EU, UK lists).
│   │                                  Falls back to local fuzzy matching if offline.
│   ├── typology_intelligence.py    ← Step 9. Deep analysis beyond basic matching.
│   │                                  FATF grey/blacklist country checks,
│   │                                  temporal anomaly detection (velocity spikes,
│   │                                  structuring patterns, round amounts),
│   │                                  9 extended crime typologies with FATF references.
│   ├── network_analysis.py         ← Step 10. Builds a relationship graph.
│   │                                  Nodes = people, accounts, companies, addresses.
│   │                                  Finds: hub entities (connectors), circular
│   │                                  money flows (A→B→C→A), clusters of related
│   │                                  suspicious actors. Like a mini-Palantir.
│   ├── hash_integrity.py           ← Step 11. Tamper-proofing.
│   │                                  Every action (create, edit, approve, file)
│   │                                  gets a SHA-256 hash linked to the previous one.
│   │                                  Like a blockchain — if anyone changes a past
│   │                                  record, the chain breaks and we know.
│   ├── regulatory_filing.py        ← Step 12. Generates the ACTUAL filing documents
│   │                                  regulators accept:
│   │                                  • FinCEN BSA SAR (XML) — for US filings
│   │                                  • FIU-IND STR (JSON) — for India/RBI filings
│   │                                  • goAML (XML) — for international/UNODC filings
│   │                                  Also calculates filing deadlines and detects
│   │                                  when you need to file in multiple countries.
│   ├── explainability.py           ← Step 13. "Explain Like I'm a Regulator."
│   │                                  Decision trees, data lineage (trace any sentence
│   │                                  back to the exact data point), counterfactual
│   │                                  analysis ("what if there were only 5 transfers?"),
│   │                                  and maps each finding to specific laws
│   │                                  (18 USC 1956, FATF Rec. 20, PMLA Sec. 3, etc.)
│   └── __init__.py                 ← Exports all modules for easy importing
│
├── rag/                            ← Retrieval-Augmented Generation (AI memory)
│   └── vector_store.py             ← ChromaDB vector database.
│                                      Stores regulatory templates, past SARs, and
│                                      typology definitions. When the AI writes a
│                                      narrative, it first searches here for relevant
│                                      examples and guidelines to follow.
│                                      Embeddings run locally (sentence-transformers)
│                                      — no data sent to external servers.
│
├── chroma_db/                      ← The actual vector database files on disk
│   └── (binary data)                  ChromaDB stores its indexes here
│
├── api/                            ← The REST API (how the frontend talks to the brain)
│   ├── main.py                     ← FastAPI app. Starts the server, connects DB,
│   │                                  seeds demo data, sets up CORS.
│   ├── routes/                     ← API endpoints organized by function:
│   │   ├── auth_routes.py          ← Login, get current user (JWT tokens)
│   │   ├── sar_routes.py           ← Generate / edit / approve / reject narratives
│   │   ├── case_routes.py          ← List cases, get case details, transactions
│   │   ├── audit_routes.py         ← View audit trails, reasoning logs, domain access
│   │   └── alert_routes.py         ← Get alerts, mark read, check filing deadlines
│   └── middleware/
│       └── domain_isolation.py     ← Security wall. Ensures an analyst can't access
│                                      customer PII if they only have "case" permission.
│                                      Logs every cross-domain access attempt.
│
├── auth/                           ← Authentication & Authorization
│   ├── jwt_handler.py              ← Creates and verifies login tokens (JWT).
│   │                                  Tokens expire after 60 minutes.
│   └── rbac.py                     ← Role-Based Access Control.
│                                      5 roles: Admin, Compliance Officer,
│                                      Senior Analyst, Analyst, Auditor.
│                                      Each role has specific permissions
│                                      (who can generate, edit, approve, view audit).
│
├── audit/                          ← Audit Trail System
│   └── trail.py                    ← Dual-layer audit:
│                                      Layer 1 — System logs (who did what, when)
│                                      Layer 2 — Reasoning trail (why the AI decided
│                                      what it decided, per-step, with data citations)
│                                      This is what you show a regulator.
│
├── alerts/                         ← Alert Engine
│   └── alert_engine.py             ← Monitors: filing deadlines approaching,
│                                      low-confidence narratives needing review,
│                                      high-risk cases requiring escalation.
│                                      Creates system alerts for analysts.
│
├── frontend/                       ← What the user sees
│   └── app.py                      ← Streamlit dashboard. 5 pages:
│                                      1. SAR Generator — pick a case, generate, review
│                                      2. Case Management — browse all cases
│                                      3. Audit Trail Viewer — inspect AI reasoning
│                                      4. Alert Dashboard — deadlines, risk alerts
│                                      5. Admin Panel — user management
│                                      Plus tabbed panels for: Sanctions results,
│                                      Network graph, Typology intel, Hash integrity,
│                                      Filing documents, and Explainability report.
│
├── tests/                          ← Automated tests
│   └── test_sar_engine.py          ← Tests for the SAR generation pipeline
│
├── docs/                           ← Documentation
│   ├── SOLUTION.md                 ← Full technical solution document (for judges)
│   ├── FEATURES.md                 ← Detailed feature documentation (all 13 steps)
│   └── doc.md                      ← This file. The simple explanation.
│
└── sar_generator.db                ← SQLite database file (auto-created on first run)
```

---

## How It All Connects — The Flow

Here's what happens when Ravi clicks "Generate Narrative":

```
Ravi's Browser (Streamlit frontend/app.py)
    │
    │  clicks "Generate Narrative" for Case CASE-001
    │
    ▼
FastAPI Backend (api/routes/sar_routes.py)
    │
    │  checks: Is Ravi logged in? (auth/jwt_handler.py)
    │  checks: Does Ravi have permission to generate? (auth/rbac.py)
    │  checks: Can Ravi access this case's data domain? (api/middleware/domain_isolation.py)
    │  logs: "Ravi requested generation for CASE-001" (audit/trail.py)
    │
    ▼
SAR Engine (sar_engine/generator.py)
    │
    │  Step 1:  Pull data from database/models.py
    │  Step 2:  Send to AI (Ollama local LLM) with prompts from prompts.py
    │  Step 3:  Match against typologies.py crime patterns
    │  Step 4:  AI writes narrative, using templates from rag/vector_store.py
    │  Step 5:  Record reasoning for each section (audit/trail.py)
    │  Step 6:  Score confidence (confidence.py)
    │  Step 7:  Check for bias (bias_detection.py)
    │  Step 8:  Screen entities against sanctions (sanctions_screening.py → OpenSanctions API)
    │  Step 9:  Deep typology analysis (typology_intelligence.py → FATF data)
    │  Step 10: Build entity network graph (network_analysis.py)
    │  Step 11: Stamp hash chain (hash_integrity.py)
    │  Step 12: Generate filing documents (regulatory_filing.py → XML/JSON)
    │  Step 13: Generate explanation report (explainability.py)
    │  Save:   Store narrative + audit trail in database
    │
    ▼
Response sent back to Ravi's browser
    │
    ▼
Streamlit shows:
    • Full SAR narrative (8 sections, editable)
    • Confidence score with breakdown
    • Bias scan results
    • Sanctions screening results (tabs)
    • Network analysis (hubs, circular flows)
    • Typology intelligence (FATF risk, anomalies)
    • Hash integrity (tamper-proof chain)
    • Filing-ready documents (XML/JSON preview)
    • Explainability report (plain English + counterfactuals)
```

---

## The 4 Demo Cases (Pre-loaded)

The system comes with 4 realistic cases so you can see it work immediately:

| # | Customer | What They Did | Crime Type |
|---|----------|--------------|------------|
| 1 | **Rajesh Mehta** | Received ₹50L from 47 accounts in 7 days, wired ₹48L to UAE | Layering / Rapid Fund Movement |
| 2 | **Sunita Agarwal** | 12 cash deposits of ₹4.9L each (just under ₹5L reporting threshold) | Structuring / Smurfing |
| 3 | **Mohammed Khan** | ₹25L from crypto exchange, ₹24L wired to Singapore in 24 hours | Crypto Laundering |
| 4 | **Deepak Joshi** | Retired government PEP received ₹1.2Cr in "consultancy fees" | PEP Corruption |

---

## Key Tech Choices (And Why)

| What | Tool Used | Why This One |
|------|-----------|-------------|
| AI Brain | **Ollama** (Llama 3.1, runs locally) | Bank data never leaves the building. Free. |
| If Ollama is down | **OpenAI / AWS Bedrock** (cloud) | Better quality when security permits |
| If everything is down | **Template engine** (no AI needed) | System NEVER fails to produce output |
| Backend | **FastAPI** (Python) | Fast, auto-generates API docs, async |                                                                                       
| Frontend | **Streamlit** | Quick to build, interactive, good for demos |
| Database | **SQLite** (dev) / **PostgreSQL** (prod) | Zero-config for demo, enterprise-grade for real |
| Vector Search | **ChromaDB** + **sentence-transformers** | RAG memory, all running locally |
| Sanctions API | **OpenSanctions** | Free, covers 30+ global watchlists |
| Filing Formats | **XML/JSON generators** (built-in) | FinCEN, FIU-IND, goAML — actual regulatory schemas |
| Auth | **JWT + bcrypt** | Industry standard, stateless, scalable |

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Install Ollama for AI-powered narratives
#    Without Ollama, system uses template-based fallback — still works fine
ollama pull llama3.1:8b

# 3. Run
python run.py

# 4. Open browser
#    Dashboard: http://localhost:8501
#    API Docs:  http://localhost:8000/docs
#    Login:     admin / admin123
```

---

## One-Line Summary

> **AEGIS takes a bank alert, automatically writes the suspicious activity report, screens names against sanctions, maps hidden networks, tamper-proofs everything, generates the actual government filing document, and explains every AI decision in plain English — in under 60 seconds.**

---

*Built for Hackathon 2026 | Team AEGIS*
