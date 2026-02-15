# SAR Management System — Workflow Notes

## Admin Layer

**AI App** — Assign alerts to an employee:
- Based on **Performance / Experience / G2**
- Any **case-specific specialty**

---

## Pipeline Steps

### Step 1: Alert Intake
The employee receives the **Transaction Alert + KYC + extra info**.
- A **small LLM** creates a **combined JSON file** (11B model).

---

### Step 2: Investigation (End-to-End Tools) — [7B Model]
- Ex: **Name search** and other investigative tools
- **Explanation + Removing false positives** (using the **5 W's**)
- *[As modal]* **Evidence + Knowledge Retrieval (RAG)** — a specialized model

> **Output:** A consolidation file of all the gathered info  
> *(Admin layer ends here)*

---

### Step 3: Generating the Main Narrative — [13B Model]
- A **fluent and official report** with case-specific template in the main template
- It will explain all the questions asked with **specific citations** (with highlight & dropdown)

> **Output:** The final file is generated

---

### Step 4: AI Grading — G1 — [7B Model]
- AI will **check & grade (G1)** the report on the required fields

> **Output:** A window with the highlights & citations + an **edit option for employee**

---

### Step 5: AI Grading — G2 — [11B Model]
- AI will again **check & grade (G2)** the report
- **G2** is used to **measure the changes** made by the employee

> **Output:** Final Report → Output

---

## Stand-Out Points

- **Multi-AI Agentic System**
- **External Search**
- **Credit-Based Evaluation & Correction**
- **AI-Powered Inline Suggestions** while editing + citations
- **End-to-End System for SAR Management**
- **Analyst Profile-Based Assignment**

---

> *An overseeing LLM will provide **audit logs**.*
