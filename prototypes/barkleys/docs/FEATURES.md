# AEGIS — Advanced Features & Capabilities

## Complete Feature Documentation | Hackathon 2026

---

## Table of Contents

1. [Feature Overview](#1-feature-overview)
2. [13-Step Generation Pipeline](#2-13-step-generation-pipeline)
3. [Sanctions Screening](#3-sanctions-screening)
4. [Typology Intelligence Engine](#4-typology-intelligence-engine)
5. [Hash Integrity (Tamper-Proofing)](#5-hash-integrity-tamper-proofing)
6. [Network Analysis Engine (Ultra USP)](#6-network-analysis-engine-ultra-usp)
7. [Regulatory Auto-Filing (Ultra USP)](#7-regulatory-auto-filing-ultra-usp)
8. [Explainability Engine (Ultra USP)](#8-explainability-engine-ultra-usp)
9. [Free API & Third-Party Integrations](#9-free-api--third-party-integrations)
10. [What Makes AEGIS Different — 3 Ultra USPs](#10-what-makes-aegis-different--3-ultra-usps)
11. [Module Architecture & Data Flow](#11-module-architecture--data-flow)
12. [Changelog](#12-changelog)

---

## 1. Feature Overview

AEGIS has evolved from a 7-step SAR generation pipeline into a **13-step intelligence platform** that not only generates narratives, but also screens entities against global sanctions lists, maps hidden financial networks, produces filing-ready regulatory documents, and explains every AI decision in plain English.

### Feature Matrix

| Feature | Module | Status | Free API | Lines |
|---------|--------|--------|----------|-------|
| Data Collection | `generator.py` | ✅ Production | — | Core |
| Pattern Analysis | `generator.py` | ✅ Production | — | Core |
| Typology Matching | `typologies.py` | ✅ Production | — | Core |
| Narrative Generation | `generator.py` | ✅ Production | Ollama (local) | Core |
| Audit Reasoning | `generator.py` | ✅ Production | — | Core |
| Confidence Calibration | `confidence.py` | ✅ Production | — | ~210 |
| Bias Detection | `bias_detection.py` | ✅ Production | — | ~230 |
| **Sanctions Screening** | `sanctions_screening.py` | ✅ New | OpenSanctions | ~310 |
| **Typology Intelligence** | `typology_intelligence.py` | ✅ New | FATF Data | ~480 |
| **Hash Integrity** | `hash_integrity.py` | ✅ New | — | ~340 |
| **Network Analysis** | `network_analysis.py` | ✅ New (USP) | — | ~420 |
| **Regulatory Auto-Filing** | `regulatory_filing.py` | ✅ New (USP) | — | ~350 |
| **Explainability Engine** | `explainability.py` | ✅ New (USP) | — | ~470 |

**Total new code**: ~2,370 lines across 6 modules

---

## 2. 13-Step Generation Pipeline

The pipeline has been expanded from 7 steps to 13 fully auditable steps:

```
Step │ Name                    │ Module                    │ Output
═════╪═════════════════════════╪═══════════════════════════╪════════════════════════════════
  1  │ Data Collection         │ generator.py              │ Consolidated case_data
  2  │ Pattern Analysis        │ generator.py + LLM        │ Identified suspicious patterns
  3  │ Typology Matching       │ typologies.py             │ Matched typologies + confidence
  4  │ Narrative Generation    │ generator.py + LLM/RAG    │ 8-section SAR narrative
  5  │ Audit Reasoning         │ generator.py              │ Per-section justifications
  6  │ Confidence Calibration  │ confidence.py             │ Weighted confidence score
  7  │ Bias Detection          │ bias_detection.py         │ Bias flags + report
  8  │ Sanctions Screening     │ sanctions_screening.py    │ Entity screening report
  9  │ Typology Intelligence   │ typology_intelligence.py  │ Advanced typology analysis
 10  │ Network Analysis        │ network_analysis.py       │ Entity relationship graph
 11  │ Hash Integrity          │ hash_integrity.py         │ Tamper-proof hash chain
 12  │ Regulatory Filing Prep  │ regulatory_filing.py      │ Filing-ready XML/JSON
 13  │ Explainability Report   │ explainability.py         │ Plain-English explanation
     │ Save Narrative          │ generator.py              │ Persisted to database
```

### Pipeline Architecture

```
┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐
│① Data    │→ │② Pattern │→ │③ Typology│→ │④ Narrative   │
│Collect   │  │ Analysis │  │ Matching │  │ Generation   │
└──────────┘  └──────────┘  └──────────┘  └──────┬───────┘
                                                  │
            ┌─────────────────────────────────────┘
            ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│⑤ Audit       │→ │⑥ Confidence  │→ │⑦ Bias        │
│  Reasoning   │  │  Calibration │  │  Detection   │
└──────────────┘  └──────────────┘  └──────┬───────┘
                                            │
            ┌───────────────────────────────┘
            ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│⑧ Sanctions   │→ │⑨ Typology    │→ │⑩ Network     │
│  Screening   │  │  Intelligence│  │  Analysis    │
└──────────────┘  └──────────────┘  └──────┬───────┘
                                            │
            ┌───────────────────────────────┘
            ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│⑪ Hash        │→ │⑫ Regulatory  │→ │⑬ Explain-    │
│  Integrity   │  │  Filing Prep │  │  ability     │
└──────────────┘  └──────────────┘  └──────┬───────┘
                                            │
                                            ▼
                                    ┌──────────────┐
                                    │  Save & Audit│
                                    └──────────────┘
```

### Fault Tolerance

Every step from 8–13 is wrapped in try/except with graceful degradation:
- If any advanced step fails, the preceding results are preserved
- Failures are logged to the audit trail with the specific error
- The core narrative (Steps 1–7) is never affected by advanced analysis failures
- Each step returns `None` on failure, and the frontend handles missing data gracefully

---

## 3. Sanctions Screening

**Module**: `sar_engine/sanctions_screening.py`  
**Class**: `SanctionsScreener`  
**~310 lines**

### What It Does

Screens every entity mentioned in a SAR case against global sanctions and watchlists in real-time. Entities are automatically extracted from the case data and narrative text, then checked against multiple databases.

### Architecture

```
┌──────────────────────────┐
│    Entity Extraction     │
│  ┌────────────────────┐  │
│  │ Case Data Entities │  │  customer name, counterparties
│  │ Narrative NER      │  │  regex-based extraction from text
│  │ Deduplication      │  │  normalize + deduplicate
│  └────────┬───────────┘  │
└───────────┼──────────────┘
            ▼
┌──────────────────────────┐
│   Screening Pipeline     │
│  ┌────────────────────┐  │
│  │ OpenSanctions API  │  │  Primary: 30+ global lists
│  │ (api.opensanctions │  │  OFAC, UN, EU, UK HMT
│  │  .org/match)       │  │
│  ├────────────────────┤  │
│  │ Local Watchlist    │  │  Fallback: institution's
│  │ (fuzzy matching)   │  │  internal watchlist
│  └────────┬───────────┘  │
└───────────┼──────────────┘
            ▼
┌──────────────────────────┐
│   Screening Report       │
│  • Overall status        │  CLEAR / POTENTIAL_MATCH / MATCH
│  • Per-entity results    │  confidence, matched list, score
│  • Match categories      │  EXACT (≥95), STRONG (≥85), POTENTIAL (≥70)
│  • Screening timestamp   │  ISO-8601 audit record
└──────────────────────────┘
```

### Entity Extraction

Entities are extracted from three sources:

1. **Case data fields**: `customer_name`, `counterparty_name`, `counterparties` list
2. **Narrative text**: Regex NER for capitalized multi-word names (e.g., "Rajesh Mehta", "Gulf Trading FZE")
3. **Deduplication**: Normalized (lowercased, stripped) to avoid duplicate screening

### Match Confidence Levels

| Category | Score Range | Action |
|----------|------------|--------|
| **EXACT** | ≥ 95% | Immediate escalation to Compliance Officer |
| **STRONG** | 85–94% | Flag for senior analyst review |
| **POTENTIAL** | 70–84% | Note in narrative, analyst to verify |
| **NO MATCH** | < 70% | Clear — logged in audit trail |

### API Integration — OpenSanctions

| Property | Value |
|----------|-------|
| **Endpoint** | `https://api.opensanctions.org/match/default` |
| **Method** | POST |
| **Cost** | Free (open-source intelligence) |
| **Coverage** | 30+ sanctions lists (OFAC SDN, UN Security Council, EU Consolidated, UK HMT, etc.) |
| **Rate Limit** | Generous free tier for non-commercial/compliance use |
| **Fallback** | If API unavailable → local fuzzy matching against built-in watchlist |

### Sample Output

```json
{
  "overall_status": "POTENTIAL_MATCH",
  "total_entities_screened": 4,
  "match_count": 1,
  "entity_results": [
    {
      "entity_name": "Gulf Trading FZE",
      "status": "POTENTIAL_MATCH",
      "confidence": 0.78,
      "matched_list": "opensanctions",
      "match_category": "potential"
    },
    {
      "entity_name": "Rajesh Mehta",
      "status": "CLEAR",
      "confidence": 0.0,
      "matched_list": null,
      "match_category": "no_match"
    }
  ],
  "screening_timestamp": "2025-07-21T14:30:00Z"
}
```

---

## 4. Typology Intelligence Engine

**Module**: `sar_engine/typology_intelligence.py`  
**Class**: `TypologyIntelligenceEngine`  
**~480 lines**

### What It Does

Goes beyond simple rule-based typology matching (Step 3) to provide **deep intelligence analysis**: FATF grey/blacklist geographic risk assessment, temporal anomaly detection, emerging pattern recognition, and cross-typology correlation scoring with regulatory references.

### Architecture

```
┌────────────────────────────────────────────────────┐
│              Typology Intelligence Engine            │
│                                                      │
│  ┌────────────────┐  ┌────────────────────────────┐ │
│  │ 9 Extended     │  │ FATF Reference Database    │ │
│  │ Typologies     │  │ • Grey list (19 countries) │ │
│  │ • Money launder│  │ • Black list (6 countries) │ │
│  │ • Structuring  │  │ • Country code mapping     │ │
│  │ • Layering     │  │ • Risk scoring criteria    │ │
│  │ • TF           │  └────────────────────────────┘ │
│  │ • PEP/Corrupt  │                                 │
│  │ • Trade-based  │  ┌────────────────────────────┐ │
│  │ • Cyber        │  │ Intelligence Modules       │ │
│  │ • Trafficking  │  │ • Geographic risk analysis │ │
│  │ • Shell company│  │ • Temporal anomaly detect  │ │
│  └────────────────┘  │ • Emerging pattern recog   │ │
│                      │ • Cross-typology scoring   │ │
│                      └────────────────────────────┘ │
└────────────────────────────────────────────────────┘
```

### Extended Typology Set (9 Types)

| # | Typology | FATF Reference | Key Indicators |
|---|----------|---------------|----------------|
| 1 | Money Laundering | FATF Rec. 3, 20 | Large cash, structuring, layering |
| 2 | Structuring/Smurfing | FinCEN Advisory 2020-A2 | Just-below-threshold deposits |
| 3 | Layering | FATF ML/TF Typologies 2023 | Rapid fund movement, shell companies |
| 4 | Terrorist Financing | FATF Rec. 5, Special Rec. IX | Small regular transfers to high-risk zones |
| 5 | PEP Corruption | FATF Rec. 12, 22 | Unexplained wealth, government contracts |
| 6 | Trade-Based ML | FATF Trade-Based ML Report | Over/under invoicing, mismatched goods |
| 7 | Cyber-Enabled Fraud | FATF Virtual Assets Guidance | Crypto exchanges, rapid conversion |
| 8 | Human Trafficking | FATF Report on Financial Flows | Multiple payroll deposits, cash-intensive |
| 9 | Shell Company ML | FATF Concealment Report | Nominee directors, no physical presence |

### FATF Geographic Risk Database

**Grey List (19 jurisdictions)** — Enhanced due diligence required:
Albania, Barbados, Burkina Faso, Cameroon, Croatia, DRC, Gibraltar, Haiti, Jamaica, Jordan, Mali, Mozambique, Nigeria, Panama, Philippines, Senegal, South Sudan, Tanzania, Vietnam

**High-Risk Jurisdictions (6)** — Counter-measures applied:
Iran, DPRK, Myanmar, Syria, Yemen, Afghanistan

### Temporal Anomaly Detection

The engine detects three categories of temporal anomalies:

1. **Velocity Spikes**: Transaction frequency > 3× the average over any period
2. **Structuring Patterns**: Multiple transactions with less than 5% variance between them (indicating just-below-threshold splitting)
3. **Round Amount Clusters**: ≥ 3 transactions with perfectly round amounts (multiples of 1000) — a statistical anomaly indicator

### Sample Output

```json
{
  "risk_score": 0.82,
  "matched_typologies": [
    {
      "typology": "Layering",
      "confidence": 0.92,
      "fatf_reference": "FATF ML/TF Typologies Report 2023",
      "indicators": ["rapid_fund_movement", "multiple_intermediaries", "offshore_transfer"]
    }
  ],
  "geographic_risks": [
    {
      "jurisdiction": "UAE",
      "risk_level": "grey_list",
      "fatf_status": "Enhanced monitoring since 2022"
    }
  ],
  "temporal_anomalies": [
    {
      "type": "velocity_spike",
      "description": "47 transactions in 7 days vs average of 5/week",
      "severity": "HIGH"
    }
  ],
  "emerging_patterns": [
    {
      "pattern": "Rapid fund aggregation followed by single offshore transfer",
      "confidence": 0.88,
      "regulatory_reference": "FATF Red Flag Indicators #12"
    }
  ]
}
```

---

## 5. Hash Integrity (Tamper-Proofing)

**Module**: `sar_engine/hash_integrity.py`  
**Class**: `HashIntegrityEngine`  
**~340 lines**

### What It Does

Creates a **blockchain-inspired SHA-256 hash chain** for every SAR case, ensuring that narratives cannot be tampered with after generation. Every action (creation, edit, approval, filing) is recorded as a block in an immutable chain, with each block cryptographically linked to the previous one.

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Hash Integrity Chain                          │
│                                                                  │
│  Block 0 (Genesis)     Block 1              Block 2              │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐    │
│  │ index: 0     │     │ index: 1     │     │ index: 2     │    │
│  │ prev: "0"    │────→│ prev: hash_0 │────→│ prev: hash_1 │    │
│  │ action:      │     │ action:      │     │ action:      │    │
│  │ CASE_CREATED │     │ NARRATIVE_   │     │ NARRATIVE_   │    │
│  │ data_hash:   │     │ GENERATED    │     │ EDITED       │    │
│  │ sha256(data) │     │ data_hash:   │     │ data_hash:   │    │
│  │ hash: sha256 │     │ sha256(narr) │     │ sha256(edit) │    │
│  │ (block)      │     │ hash: sha256 │     │ hash: sha256 │    │
│  └──────────────┘     │ (block)      │     │ (block)      │    │
│                       └──────────────┘     └──────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### Tracked Actions

| Action | Trigger | Data Hashed |
|--------|---------|-------------|
| `CASE_CREATED` | Case initialization | Case metadata + initial data snapshot |
| `NARRATIVE_GENERATED` | Pipeline completion | Full narrative text |
| `NARRATIVE_EDITED` | Analyst edit | Edited text + diff from previous version |
| `NARRATIVE_APPROVED` | Senior/Officer approval | Approved text + approver identity |
| `NARRATIVE_REJECTED` | Rejection with feedback | Rejection reason + feedback text |
| `NARRATIVE_FILED` | Regulatory submission | Filed document hash + filing reference |
| `DATA_MODIFIED` | Case data update | Modified data fields + before/after values |

### Verification

Two levels of verification are supported:

1. **Single Block Verification**: Recalculates hash of a specific block and compares — O(1)
2. **Full Chain Verification**: Walks the entire chain verifying:
   - Sequential index ordering (no missing blocks)
   - Hash linkage (each block's `previous_hash` matches prior block's `hash`)
   - Data integrity (recalculated hash matches stored hash)
   - Result: `VALID` / `TAMPERED` with specific failure point

### Text Diff Tracking

When narratives are edited, the engine computes and stores a structured diff:

```json
{
  "diff_type": "narrative_edit",
  "changes": [
    {
      "section": "description_of_suspicious_activity",
      "action": "modified",
      "before_hash": "abc123...",
      "after_hash": "def456..."
    }
  ],
  "editor": "analyst1",
  "timestamp": "2025-07-21T14:35:00Z"
}
```

### Why This Matters for Compliance

- **Regulatory Requirement**: FinCEN and FCA require that filed SARs cannot be altered post-submission. Hash chains prove immutability.
- **Audit Evidence**: Auditors can verify the complete history of a narrative — every edit, approval, and filing — through the hash chain.
- **Forensic Capability**: If tampering is suspected, full chain verification identifies the exact block that was altered.

---

## 6. Network Analysis Engine (Ultra USP)

**Module**: `sar_engine/network_analysis.py`  
**Class**: `NetworkAnalysisEngine`  
**~420 lines**

### What It Does

Automatically constructs an **entity relationship graph** from case data and detects hidden connections, hub entities, circular money flows, and risk propagation patterns. This transforms AEGIS from a document generator into a **financial intelligence platform**.

### No Other Hackathon Solution Does This

While most SAR tools generate text, AEGIS builds a **graph database of relationships** and applies network science algorithms to uncover patterns that narrative-only tools completely miss:

- An entity sending money to 15 different accounts that all share the same phone number
- Circular flows where money returns to the originator through 3 intermediate accounts
- Hub entities that connect otherwise unrelated suspicious cases

### Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                     Network Analysis Engine                        │
│                                                                    │
│  ┌─────────────────────┐    ┌──────────────────────────────────┐  │
│  │  Graph Construction │    │  Analysis Algorithms             │  │
│  │                     │    │                                  │  │
│  │  Nodes:             │    │  1. Hub Detection                │  │
│  │  • customer         │    │     (degree centrality)          │  │
│  │  • counterparty     │    │                                  │  │
│  │  • account          │    │  2. Cluster Discovery            │  │
│  │  • address          │    │     (BFS connected components)   │  │
│  │  • phone            │    │                                  │  │
│  │  • employer         │    │  3. Circular Flow Detection      │  │
│  │                     │    │     (DFS cycle finding, max 5)   │  │
│  │  Edges:             │    │                                  │  │
│  │  • owns_account     │    │  4. Risk Propagation             │  │
│  │  • transfers_to     │    │     (2-hop BFS from flagged)     │  │
│  │  • lives_at         │    │                                  │  │
│  │  • works_for        │    │  5. Visualization Output         │  │
│  │  • contacted_by     │    │     (D3.js-ready nodes + edges)  │  │
│  └─────────────────────┘    └──────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────┘
```

### Graph Construction

The engine automatically extracts nodes and edges from case data:

**Node Types**:
| Type | Source | Example |
|------|--------|---------|
| `customer` | `case_data.customer` | "Rajesh Mehta" |
| `counterparty` | `case_data.transactions[].counterparty` | "Gulf Trading FZE" |
| `account` | `case_data.accounts[]` | "ACC-1001-CUR" |
| `address` | `case_data.customer.address` | "Mumbai, MH" |
| `phone` | `case_data.customer.phone` | "+91-XXXXXXXXXX" |
| `employer` | `case_data.customer.employer` | "Mehta Enterprises" |

**Edge Types**:
| Type | From → To | Weight |
|------|-----------|--------|
| `owns_account` | customer → account | 1.0 |
| `transfers_to` | account → counterparty | transaction amount (normalized) |
| `lives_at` | customer → address | 1.0 |
| `works_for` | customer → employer | 1.0 |

### Analysis Algorithms

#### 1. Hub Detection (Degree Centrality)
Identifies entities with disproportionately many connections. Threshold: top entities by connection count.
- **Use case**: Find "connector" entities that link multiple suspicious networks

#### 2. Cluster Discovery (BFS)
Groups connected nodes into clusters using breadth-first search.
- **Use case**: Determine if a case involves one network or multiple disconnected groups

#### 3. Circular Flow Detection (DFS)
Finds cycles in the transaction graph using depth-first search (max depth: 5).
- **Use case**: Detect money laundering schemes where funds return to the originator through intermediaries

#### 4. Risk Propagation (2-Hop BFS)
When an entity is flagged as suspicious, propagates risk scores to connected entities within 2 hops, with decay.
- **Use case**: Identify entities that may be unknowingly involved in suspicious networks

### Visualization Output

The engine produces D3.js-compatible output for frontend rendering:

```json
{
  "nodes": [
    {"id": "customer_rajesh_mehta", "type": "customer", "risk_score": 0.85},
    {"id": "account_acc-1001", "type": "account", "risk_score": 0.75},
    {"id": "counterparty_gulf_trading", "type": "counterparty", "risk_score": 0.60}
  ],
  "edges": [
    {"source": "customer_rajesh_mehta", "target": "account_acc-1001", "type": "owns_account"},
    {"source": "account_acc-1001", "target": "counterparty_gulf_trading", "type": "transfers_to", "weight": 4800000}
  ],
  "metrics": {
    "total_nodes": 52,
    "total_edges": 67,
    "clusters": 3,
    "density": 0.048
  },
  "hub_entities": ["counterparty_gulf_trading"],
  "circular_flows": [
    ["acc-1001", "counterparty_a", "acc-2003", "counterparty_b", "acc-1001"]
  ]
}
```

---

## 7. Regulatory Auto-Filing (Ultra USP)

**Module**: `sar_engine/regulatory_filing.py`  
**Class**: `RegulatoryAutoFiler`  
**~350 lines**

### What It Does

Automatically generates **filing-ready regulatory documents** in the actual formats required by regulators worldwide. AEGIS doesn't just generate narratives — it produces the complete filing package that can be submitted directly to FinCEN, FIU-IND, or goAML.

### This Is Unprecedented at Hackathon Level

Most AML tools generate narratives and leave the filing process to manual copy-paste into regulatory portals. AEGIS generates the **actual XML/JSON documents** in the regulatory schema:

| Jurisdiction | Regulator | Format | Schema |
|-------------|-----------|--------|--------|
| 🇺🇸 United States | FinCEN | BSA SAR XML | FinCEN SAR XML specification |
| 🇮🇳 India | FIU-IND (RBI) | STR JSON | RBI STR filing format |
| 🌐 International | UNODC | goAML XML | UNODC goAML XML schema |

### Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                    Regulatory Auto-Filer                        │
│                                                                │
│  ┌──────────────┐    ┌────────────────────────────────────┐   │
│  │ Input:       │    │ Format Generators                  │   │
│  │ • Narrative  │    │                                    │   │
│  │ • Case data  │    │  ┌──────────────────────────────┐  │   │
│  │ • Patterns   │──→ │  │ FinCEN BSA XML Generator    │  │   │
│  │ • Typologies │    │  │ • SAR Activity Type codes   │  │   │
│  │ • Confidence │    │  │ • Subject/financial inst    │  │   │
│  │              │    │  │ • Narrative attachment      │  │   │
│  └──────────────┘    │  └──────────────────────────────┘  │   │
│                      │                                    │   │
│                      │  ┌──────────────────────────────┐  │   │
│                      │  │ FIU-IND STR JSON Generator  │  │   │
│                      │  │ • RBI STR format            │  │   │
│                      │  │ • PAN/Aadhaar references    │  │   │
│                      │  │ • INR currency handling     │  │   │
│                      │  └──────────────────────────────┘  │   │
│                      │                                    │   │
│                      │  ┌──────────────────────────────┐  │   │
│                      │  │ goAML XML Generator         │  │   │
│                      │  │ • UNODC schema compliance   │  │   │
│                      │  │ • International standard    │  │   │
│                      │  └──────────────────────────────┘  │   │
│                      └────────────────────────────────────┘   │
│                                                                │
│  ┌────────────────────────────────────────────────────────┐   │
│  │ Filing Intelligence                                    │   │
│  │ • Completeness scoring (0.0 – 1.0)                     │   │
│  │ • Filing deadline calculation                          │   │
│  │ • Dual-filing detection (multi-jurisdiction activity)  │   │
│  │ • Missing field identification                         │   │
│  └────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

### Filing Deadlines by Jurisdiction

| Jurisdiction | Deadline | Regulation |
|-------------|----------|------------|
| 🇺🇸 US (FinCEN) | 30 calendar days | BSA / 31 CFR 1020.320 |
| 🇮🇳 India (FIU-IND) | 7 working days | PMLA 2002, RBI Master Direction |
| 🇬🇧 UK (NCA) | ASAP (no fixed deadline) | POCA 2002 / Terrorism Act 2000 |
| 🇪🇺 EU | 14 calendar days | 6AMLD / national transposition |

### Dual-Filing Detection

When a case involves cross-border activity (e.g., money transferred from India to UAE), the engine automatically detects that **multiple jurisdictions** may require separate filings:

```
Case: Rajesh Mehta → Gulf Trading FZE (UAE)
┌──────────────────────────────────────────┐
│  DUAL FILING DETECTED                     │
│                                           │
│  Filing 1: FIU-IND STR (India)           │
│  Deadline: 7 working days                │
│  Reason: Indian entity, INR transactions │
│                                           │
│  Filing 2: goAML (UAE/International)     │
│  Deadline: 14 calendar days              │
│  Reason: UAE counterparty involvement    │
└──────────────────────────────────────────┘
```

### Completeness Scoring

Each generated filing is scored for completeness (0.0 – 1.0) based on required fields:

| Field Category | Weight | Fields Checked |
|---------------|--------|----------------|
| Subject Info | 0.25 | Name, ID, DOB, address |
| Financial Data | 0.25 | Account numbers, amounts, dates |
| Narrative | 0.20 | SAR narrative text present |
| Typology | 0.15 | Activity type mapped to regulatory codes |
| Supporting | 0.15 | Alert references, pattern descriptions |

---

## 8. Explainability Engine (Ultra USP)

**Module**: `sar_engine/explainability.py`  
**Class**: `ExplainabilityEngine`  
**~470 lines**

### What It Does

The **"Explain Like I'm a Regulator"** module transforms every AI decision in the pipeline into a **plain-English explanation** with decision trees, data lineage, evidence strength scoring, counterfactual analysis, and regulatory citation mapping.

### Why This Is a Game-Changer

When a regulator asks "Why did your system flag this as money laundering?" — most AI systems can only say "the model predicted it." AEGIS can answer:

> "The system identified this as money laundering (confidence: 0.92) because:
> 1. 47 inward transfers from unique counterparties in 7 days (Pattern: Rapid Fund Aggregation)
> 2. Immediate offshore wire of 96% of aggregated funds to UAE (Pattern: Layering)
> 3. UAE is on the FATF grey list for enhanced monitoring
> 
> If the number of counterparties had been fewer than 10, the system would NOT have flagged this activity.
> 
> Relevant regulations: FATF Recommendation 20, PMLA Section 12, BSA 31 CFR 1020.320"

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Explainability Engine                         │
│                                                                  │
│  ┌───────────────────┐  ┌────────────────────────────────────┐  │
│  │  Decision Tree     │  │  Data Lineage Tracker             │  │
│  │  Visualization     │  │                                    │  │
│  │                    │  │  Input: case_data                  │  │
│  │  trigger_factor    │  │    → Pattern Analysis              │  │
│  │  ├── evidence_1    │  │    → Typology Match                │  │
│  │  ├── evidence_2    │  │    → Narrative Section             │  │
│  │  └── conclusion    │  │    → Final Decision                │  │
│  └───────────────────┘  └────────────────────────────────────┘  │
│                                                                  │
│  ┌───────────────────┐  ┌────────────────────────────────────┐  │
│  │  Evidence Stacker  │  │  Counterfactual Analysis           │  │
│  │                    │  │                                    │  │
│  │  Per-factor:       │  │  "What if X was different?"        │  │
│  │  • strength score  │  │  • Fewer transactions → no flag   │  │
│  │  • data source     │  │  • Domestic transfer → lower risk │  │
│  │  • weight in       │  │  • KYC complete → higher conf     │  │
│  │    final decision  │  └────────────────────────────────────┘  │
│  └───────────────────┘                                           │
│                                                                  │
│  ┌───────────────────┐  ┌────────────────────────────────────┐  │
│  │  Regulatory        │  │  Plain English Generator           │  │
│  │  Citation Map      │  │                                    │  │
│  │                    │  │  Converts technical analysis into  │  │
│  │  Typology →        │  │  regulator-friendly language:      │  │
│  │  specific laws,    │  │  • Key findings (bullet points)    │  │
│  │  FATF recs,        │  │  • Risk summary (1 paragraph)      │  │
│  │  USC sections      │  │  • Recommendation (file/no file)   │  │
│  └───────────────────┘  └────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Five Explainability Components

#### 1. Decision Tree Visualization
Constructs a tree showing the path from raw data to final decision:
```
Root: SAR Assessment for Case CASE-001
├── Trigger: 47 inward transfers in 7 days
│   ├── Evidence: Each from unique counterparty
│   ├── Evidence: Generic descriptions ("Payment for services")
│   └── Assessment: SUSPICIOUS (high volume, low variety)
├── Trigger: ₹48L wire to UAE within 24 hours
│   ├── Evidence: 96% of aggregated funds
│   ├── Evidence: UAE = FATF grey list
│   └── Assessment: SUSPICIOUS (rapid offshore movement)
└── Conclusion: RECOMMEND FILING (confidence: 0.92)
```

#### 2. Data Lineage Tracking
Maps every piece of data through the pipeline:
```
transaction.amount = ₹50,00,000
  → Used in: Pattern Analysis (Step 2) → "large aggregation"
  → Used in: Typology Match (Step 3) → "layering" indicator
  → Used in: Narrative (Step 4) → "aggregate value of ₹50,00,000"
  → Used in: Confidence (Step 6) → high-value flag (+0.15)
```

#### 3. Evidence Strength Stacking
Ranks all evidence by strength and relevance:

| Evidence | Strength | Source | Weight |
|----------|----------|--------|--------|
| 47 unique counterparties | 0.95 | Transaction data | 0.30 |
| Immediate offshore transfer | 0.90 | Transaction sequence | 0.25 |
| UAE = FATF grey list | 0.85 | Geographic risk | 0.20 |
| Generic invoice descriptions | 0.75 | Transaction metadata | 0.15 |
| High-risk customer rating | 0.70 | KYC data | 0.10 |

#### 4. Counterfactual Analysis
Answers "What if things were different?":
- **"What if there were only 5 counterparties?"** → Risk score drops to 0.45. System would NOT recommend filing.
- **"What if the transfer was domestic?"** → Risk score drops to 0.65. System would flag for review but not recommend immediate filing.
- **"What if KYC was complete?"** → Confidence score increases by 0.08. Decision unchanged.

#### 5. Regulatory Citation Mapping
Maps each typology to specific legal references:

| Typology | Regulatory References |
|----------|----------------------|
| Money Laundering | 18 USC 1956, FATF Rec. 3 & 20, PMLA 2002 Sec. 3 |
| Terrorist Financing | 18 USC 2339B, FATF Special Rec. IX, UAPA 1967 |
| Structuring | 31 USC 5324, FinCEN Advisory 2020-A2 |
| PEP Corruption | FCPA 15 USC 78dd, FATF Rec. 12 & 22, Prevention of Corruption Act 1988 |
| Trade-Based ML | FATF Trade-Based ML Report 2006, Customs Act 1962 |
| Cyber/Virtual Assets | FATF Updated Guidance on Virtual Assets 2021, IT Act 2000 Sec. 66 |

---

## 9. Free API & Third-Party Integrations

### Currently Integrated

| Integration | Type | Cost | Purpose | Module |
|-------------|------|------|---------|--------|
| **OpenSanctions API** | REST API | Free | Entity screening against 30+ global sanctions/watchlists | `sanctions_screening.py` |
| **Ollama** | Local server | Free | Local LLM inference (Llama 3.1 8B) | `generator.py` |
| **sentence-transformers** | Python library | Free | Local embedding generation (all-MiniLM-L6-v2) | `rag/vector_store.py` |
| **ChromaDB** | Python library | Free | Vector database for RAG | `rag/vector_store.py` |
| **FATF Data** | Hardcoded dataset | Free | Grey/blacklist jurisdictions, regulatory references | `typology_intelligence.py` |

### OpenSanctions API — Deep Dive

| Property | Detail |
|----------|--------|
| **URL** | `https://api.opensanctions.org/match/default` |
| **Method** | `POST` with JSON body `{"queries": {"q1": {"schema": "Person", "properties": {"name": ["Entity Name"]}}}}` |
| **Authentication** | None required for basic usage |
| **Rate Limits** | Free tier: sufficient for compliance screening |
| **Coverage** | OFAC SDN, UN Security Council, EU Consolidated List, UK HMT, Interpol Red Notices, PEP databases, 30+ lists |
| **Response** | Match scores (0–100), entity details, source list IDs |
| **Fallback** | Local fuzzy matching (difflib.SequenceMatcher) if API unavailable |
| **Data License** | Open data (CC BY 4.0 / public domain sanctions data) |

### Recommended Future Integrations (All Free)

| Integration | API | Purpose | Effort |
|-------------|-----|---------|--------|
| **World Bank Sanctions** | REST | Additional sanctions list coverage | Low |
| **OFAC SDN List** | CSV download | Offline OFAC screening | Low |
| **IP Geolocation** | ip-api.com | Verify transaction origin locations | Low |
| **Exchange Rates** | exchangerate-api.com | Convert multi-currency transactions | Low |
| **Company Registries** | OpenCorporates API | Verify company existence and ownership | Medium |
| **PEP Databases** | EveryPolitician | Cross-reference politically exposed persons | Medium |

---

## 10. What Makes AEGIS Different — 3 Ultra USPs

### USP #1 — Regulatory Auto-Filing

**No other hackathon project generates actual filing-ready documents.**

While competitors stop at narrative generation, AEGIS produces the **actual XML/JSON files** that regulators accept. A compliance officer can take the AEGIS output and submit it directly to:
- FinCEN (BSA SAR XML)
- FIU-IND (STR JSON)
- UNODC goAML (XML)

This eliminates the entire "copy narrative into filing template" step — saving an additional 30-60 minutes per filing.

**Competitive advantage**: Even commercial AML platforms (Actimize, Quantexa) don't auto-generate filing documents. They produce case files, not regulatory submissions.

### USP #2 — Network Intelligence

**No other hackathon project builds entity relationship graphs from case data.**

AEGIS doesn't just analyze individual transactions — it constructs a **graph of relationships** and applies network science algorithms:

- **Hub Detection**: Finds "connector" entities in money laundering networks
- **Circular Flow Detection**: Identifies money laundering loops (A → B → C → A)
- **Risk Propagation**: Flags clean-looking entities connected to suspicious ones
- **Cluster Analysis**: Groups related entities into investigable networks

This is the kind of analysis that tools like Palantir and Chainalysis do — but AEGIS does it as an integrated part of the SAR pipeline, automatically.

**Competitive advantage**: Transforms AEGIS from a "document generator" into a "financial intelligence platform." The network graph provides investigative leads that narrative-only tools cannot.

### USP #3 — Regulator-Ready Explainability

**No other hackathon project provides counterfactual analysis for AI decisions.**

The Explainability Engine goes far beyond "here's what the AI found." It answers the questions regulators actually ask:

1. **"Why did you flag this?"** → Decision tree with evidence chain
2. **"What data did you use?"** → Complete data lineage from source to conclusion
3. **"How confident are you?"** → Evidence strength stacking with weights
4. **"Would you still flag this if X was different?"** → Counterfactual analysis
5. **"Which regulations apply?"** → Specific USC sections, FATF recommendations, PMLA provisions

This level of explainability is what differentiates a prototype from a production-grade system. Regulators are increasingly requiring AI explainability (EU AI Act, US OCC guidance), and AEGIS is already there.

---

## 11. Module Architecture & Data Flow

### Module Dependency Graph

```
generator.py (orchestrator)
├── sanctions_screening.py    ← Step 8
│   └── uses: httpx (OpenSanctions API), difflib (fuzzy matching)
├── typology_intelligence.py  ← Step 9
│   └── uses: FATF data (hardcoded), re (regex), statistics
├── network_analysis.py       ← Step 10
│   └── uses: collections (graph), itertools, statistics
├── hash_integrity.py         ← Step 11
│   └── uses: hashlib (SHA-256), json, dataclasses
├── regulatory_filing.py      ← Step 12
│   └── uses: xml.etree (XML generation), json, datetime
└── explainability.py         ← Step 13
    └── uses: dataclasses, typing, datetime
```

### Data Flow Through New Modules

```
Pipeline Result (Steps 1-7)
│
├── case_data ──────────────→ Sanctions Screening (extract entities)
│                              └── screening_report
│
├── case_data + patterns ───→ Typology Intelligence (deep analysis)
│                              └── intel_report
│
├── case_data ──────────────→ Network Analysis (build graph)
│                              └── network_report
│
├── case_data + narrative ──→ Hash Integrity (create chain)
│                              └── integrity_report
│
├── narrative + typologies ─→ Regulatory Filing (generate docs)
│   + jurisdiction            └── filing_package
│
└── full pipeline result ───→ Explainability Engine (explain all)
                               └── explainability_report
```

### Frontend Display

The Streamlit frontend displays all new module outputs in an organized tabbed interface:

| Tab | Contents |
|-----|----------|
| 🛡️ Sanctions | Overall status, per-entity screening results, match details |
| 🌐 Network | Metrics (nodes/edges/clusters), hub entities, circular flows |
| 📊 Typology Intel | Risk score, matched typologies with confidence bars, geographic risks, temporal anomalies |
| 🔒 Integrity | Chain status, block count, genesis/latest hash, verification |
| 📋 Filing | Completeness score, deadline, dual-filing alerts, XML/JSON preview |

Plus a dedicated **Explainability Report** section with plain-English summary, key findings, and counterfactual analysis.

---

## 12. Changelog

### Version 2.0 — Advanced Intelligence Release

**Date**: July 2025

#### New Modules Added

| Change | File | Description |
|--------|------|-------------|
| NEW | `sar_engine/sanctions_screening.py` | Real-time entity screening against OpenSanctions + local watchlist |
| NEW | `sar_engine/typology_intelligence.py` | Advanced typology analysis with FATF data, geographic risk, temporal anomalies |
| NEW | `sar_engine/hash_integrity.py` | Blockchain-inspired SHA-256 hash chain for tamper-proofing |
| NEW | `sar_engine/network_analysis.py` | Entity relationship graph with hub detection, circular flow detection |
| NEW | `sar_engine/regulatory_filing.py` | Auto-generate FinCEN XML, FIU-IND JSON, goAML XML |
| NEW | `sar_engine/explainability.py` | Decision trees, data lineage, counterfactual analysis, regulatory citations |

#### Modified Files

| Change | File | Description |
|--------|------|-------------|
| MODIFIED | `sar_engine/__init__.py` | Added exports for all 6 new modules |
| MODIFIED | `sar_engine/generator.py` | Pipeline expanded from 7 → 13 steps; new module instantiation; updated return dict |
| MODIFIED | `frontend/app.py` | Added 5-tab Advanced Analysis panel + Explainability Report section |

#### Pipeline Changes

| Before (v1.0) | After (v2.0) |
|---------------|--------------|
| 7-step pipeline | 13-step pipeline |
| Narrative + Audit only | + Sanctions + Typology Intel + Network + Hash + Filing + Explainability |
| No sanctions screening | Real-time OpenSanctions screening |
| Static typology matching | Dynamic FATF-backed intelligence |
| No tamper detection | SHA-256 hash chain integrity |
| No network analysis | Full entity relationship graph |
| Manual regulatory filing | Auto-generated filing documents |
| Limited explainability | Full counterfactual + citation mapping |

#### Dependency Changes

| Package | Purpose | Status |
|---------|---------|--------|
| `httpx` | HTTP client for OpenSanctions API | May need to add to requirements.txt |

#### Architecture Impact

- **Zero breaking changes**: All new steps wrapped in try/except; failures don't affect core Steps 1–7
- **Backward compatible**: Existing API contracts unchanged; new data appended to response
- **Frontend graceful degradation**: Missing data from new modules is handled with "Not available" fallback

---

*AEGIS — Audit-Explainable Generative Intelligence for SARs*  
*Built for Hackathon 2026 | 13-Step Pipeline | 6 Advanced Modules | 3 Ultra USPs*
