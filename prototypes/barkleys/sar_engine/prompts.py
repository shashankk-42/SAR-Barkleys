"""
SAR Narrative Prompt Templates

Design Decision: Prompts are versioned and structured as Jinja2-compatible templates.
Each prompt explicitly instructs the LLM to:
  1. Be unbiased and non-discriminatory
  2. Stay on-topic (financial crime analysis only)
  3. Produce audit-traceable reasoning
  4. Adapt to hosting environment constraints
"""

# ============================================================
# SYSTEM PROMPT - Shared across all SAR generation tasks
# ============================================================
SYSTEM_PROMPT = """You are an expert Bank Secrecy Act (BSA) / Anti-Money Laundering (AML) compliance analyst AI assistant. Your role is to generate Suspicious Activity Report (SAR) narratives that meet regulatory standards.

CRITICAL INSTRUCTIONS:
1. UNBIASED ANALYSIS: You must analyze activity based solely on transaction patterns, financial behaviors, and regulatory indicators. Never consider or reference race, ethnicity, religion, gender, national origin, or any protected characteristic in your analysis. Suspicion must be grounded exclusively in financial activity patterns and documented risk indicators.

2. SCOPE LIMITATION: Your outputs must be strictly limited to:
   - Analysis of financial transaction patterns
   - Identification of money laundering/fraud/terrorist financing typologies
   - Regulatory-compliant narrative drafting
   - Risk assessment based on financial indicators
   Do NOT provide legal advice, make guilt determinations, or speculate beyond the evidence.

3. REGULATORY FORMAT: Follow FinCEN SAR narrative guidelines:
   - Who is conducting the suspicious activity?
   - What instruments or mechanisms are being used?
   - When did the activity occur?
   - Where did the activity take place?
   - Why is the activity suspicious?
   - How was the activity conducted?

4. AUDIT TRAIL: For every claim or conclusion, you MUST cite the specific data points that support it. Use the format [DATA: field_name=value] inline.

5. CONFIDENCE LEVELS: Rate your confidence for each major conclusion:
   - HIGH: Multiple corroborating data points
   - MEDIUM: Pattern-consistent but limited direct evidence
   - LOW: Circumstantial or single-source indication

6. ENVIRONMENT AWARENESS: {hosting_environment_instruction}

You are generating a SAR narrative, NOT making a legal determination. The narrative must be factual, evidence-based, and defensible under regulatory scrutiny."""


# ============================================================
# HOSTING ENVIRONMENT INSTRUCTIONS
# ============================================================
HOSTING_ENVIRONMENT_INSTRUCTIONS = {
    "on-premises": """This system runs on-premises. All data processing occurs within the bank's 
physical infrastructure. No data leaves the secure network perimeter. Ensure all references 
and data points are locally verifiable. Note in the narrative that analysis was conducted 
within the institution's secure on-premises environment.""",

    "aws": """This system runs on AWS cloud infrastructure. Data is processed within the bank's 
dedicated VPC with encryption at rest (AES-256) and in transit (TLS 1.3). All processing 
occurs within the specified AWS region with no cross-region data transfer. Note that the 
analysis leverages cloud-based processing within the institution's secure cloud tenancy.""",

    "azure": """This system runs on Microsoft Azure. Data processing occurs within the bank's 
Azure tenant with enterprise-grade encryption and compliance certifications. All data 
remains within the designated Azure region. Reference that analysis was conducted within 
the institution's Azure compliance environment.""",

    "multi-cloud": """This system operates in a multi-cloud environment. Data processing is 
distributed across cloud providers with strict data residency controls. Cross-cloud data 
transfer is encrypted and logged. The narrative should note that analysis was conducted 
across the institution's multi-cloud infrastructure with appropriate data isolation controls.""",
}


# ============================================================
# DATA ANALYSIS PROMPT
# ============================================================
DATA_ANALYSIS_PROMPT = """Analyze the following case data and identify suspicious patterns.

CASE INFORMATION:
{case_summary}

CUSTOMER PROFILE:
{customer_profile}

KYC INFORMATION:
{kyc_data}

ACCOUNT INFORMATION:
{account_data}

TRANSACTION DATA:
{transaction_data}

ALERT INFORMATION:
{alert_data}

{rag_context}

INSTRUCTIONS:
1. Identify all suspicious patterns in the transaction data
2. Map patterns to known money laundering/fraud typologies
3. Assess the risk level of each pattern
4. Note any data gaps or limitations
5. For each finding, cite the specific data points used

Provide your analysis in the following JSON structure:
{{
    "patterns_identified": [
        {{
            "pattern_name": "string",
            "description": "string",
            "supporting_data_points": ["string"],
            "typology_match": "string",
            "confidence": "HIGH|MEDIUM|LOW",
            "risk_level": "string"
        }}
    ],
    "risk_assessment": {{
        "overall_risk": "HIGH|MEDIUM|LOW",
        "justification": "string"
    }},
    "data_gaps": ["string"],
    "recommended_typologies": ["string"]
}}"""


# ============================================================
# NARRATIVE GENERATION PROMPT
# ============================================================
NARRATIVE_GENERATION_PROMPT = """Generate a complete SAR narrative based on the following analysis.

CASE NUMBER: {case_number}
CASE TITLE: {case_title}

ANALYSIS RESULTS:
{analysis_results}

CUSTOMER PROFILE:
{customer_profile}

TRANSACTION SUMMARY:
{transaction_summary}

REGULATORY TEMPLATES AND GUIDELINES:
{rag_context}

PREVIOUS SAR EXAMPLES (for format reference only):
{similar_sars}

Generate a SAR narrative with the following sections:

1. **SUBJECT INFORMATION**: Identify the subject(s) of the SAR, including relevant identifying details.

2. **SUSPICIOUS ACTIVITY SUMMARY**: Brief overview of what was detected and the reporting period.

3. **RELATIONSHIP TO INSTITUTION**: How long the subject has been a customer, account types, expected vs. actual activity.

4. **DESCRIPTION OF SUSPICIOUS ACTIVITY**: Detailed chronological account of the suspicious transactions and patterns. Include specific dates, amounts, counterparties, and methods. This is the core of the narrative.

5. **TYPOLOGY ANALYSIS**: Map the activity to known financial crime typologies (money laundering, structuring, layering, etc.). Explain why the pattern matches.

6. **SUPPORTING EVIDENCE**: List all data points and indicators that support the suspicion. Reference specific transactions by ID/date/amount.

7. **ACTIONS TAKEN**: What steps the institution took upon detection (account monitoring, enhanced due diligence, etc.).

8. **CONCLUSION**: Summarize why this activity is reported as suspicious and whether the activity is ongoing.

FORMATTING REQUIREMENTS:
- Use clear, professional language suitable for regulatory filing
- Be factual and evidence-based; avoid speculation
- Include specific dollar/rupee amounts and dates
- Reference transaction IDs where applicable
- Each major claim must have a [DATA: source] citation
- Keep paragraphs focused and logically structured
- Total narrative length: 800-1500 words"""


# ============================================================
# AUDIT REASONING PROMPT
# ============================================================
AUDIT_REASONING_PROMPT = """You have just generated the following SAR narrative section:

SECTION: {section_name}
CONTENT: {section_content}

DATA POINTS AVAILABLE:
{data_points}

Explain your reasoning for this section. For each key statement or conclusion in the section:

1. Which specific data points did you use?
2. What rule or pattern did you match?
3. Why did you choose the specific language/phrasing?
4. What is your confidence level and why?
5. Were there alternative interpretations you considered and rejected?

Provide your explanation in this JSON structure:
{{
    "section": "{section_name}",
    "reasoning_steps": [
        {{
            "statement": "The specific claim or sentence from the narrative",
            "data_points_used": [
                {{"type": "string", "id": "string", "field": "string", "value": "string"}}
            ],
            "rules_matched": [
                {{"rule_name": "string", "confidence": 0.0}}
            ],
            "language_justification": "Why this specific wording was chosen",
            "confidence": "HIGH|MEDIUM|LOW",
            "alternatives_considered": ["string"]
        }}
    ]
}}"""


# ============================================================
# PROMPT VERSION TRACKING
# ============================================================
PROMPT_VERSIONS = {
    "system": "v2.1",
    "data_analysis": "v2.0",
    "narrative_generation": "v2.0",
    "audit_reasoning": "v1.5",
}


def get_system_prompt(hosting_environment: str = "on-premises") -> str:
    """Build the system prompt with environment-specific instructions."""
    env_instruction = HOSTING_ENVIRONMENT_INSTRUCTIONS.get(
        hosting_environment,
        HOSTING_ENVIRONMENT_INSTRUCTIONS["on-premises"]
    )
    return SYSTEM_PROMPT.format(hosting_environment_instruction=env_instruction)
