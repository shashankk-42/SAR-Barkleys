"""
A2: Narrator Agent

The second agent in the pipeline. Responsible for:
  1. Receiving the evidence package from the Investigator (A1)
  2. Generating a fluent, official SAR narrative using a larger model (13B)
  3. Following case-specific templates with regulatory compliance
  4. Embedding inline citations linking each claim to source evidence
  5. Structuring the narrative into standard SAR sections

Uses a larger model (13B) for higher quality, more nuanced writing.
"""
import json
import time
import hashlib
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session

from database.models import AgentRole, AgentMessageType
from sar_engine.agents.base_agent import BaseAgent, AgentContext


NARRATOR_SYSTEM_PROMPT = """You are an expert SAR narrative writer (Agent A2). You receive a structured evidence package from an investigation agent and produce a polished, regulatory-compliant SAR narrative.

YOUR RESPONSIBILITIES:
1. Write in clear, professional prose suitable for regulatory filing (FinCEN/FIU standards).
2. Follow the 8-section SAR narrative structure exactly.
3. For EVERY factual claim, include an inline citation: [CITE: source_type|reference|field=value]
   Examples:
   - [CITE: transaction|TXN-001|amount=50000]
   - [CITE: alert|ALT-001|type=structuring]
   - [CITE: kyc|CUS-001|source_of_funds=salary]
4. Use confident language for HIGH evidence, qualified language for MEDIUM, and hedge for LOW.
5. Never speculate beyond the evidence provided. If data is missing, note the gap.
6. Be UNBIASED — never reference protected characteristics.
7. Produce 800-1500 words total.

NARRATIVE SECTIONS (write all 8):
  1. SUBJECT INFORMATION
  2. SUSPICIOUS ACTIVITY SUMMARY
  3. RELATIONSHIP TO INSTITUTION
  4. DESCRIPTION OF SUSPICIOUS ACTIVITY
  5. TYPOLOGY ANALYSIS
  6. SUPPORTING EVIDENCE
  7. ACTIONS TAKEN
  8. CONCLUSION

CITATION RULES:
- Every monetary amount must cite its transaction reference
- Every alert reference must cite the alert ID
- Every customer attribute must cite the KYC/customer record
- Every date/timeline event must cite the transaction or alert
- Highlight KEY FINDINGS with **bold** markers for the grader

{hosting_environment_instruction}"""


NARRATIVE_GENERATION_PROMPT = """Generate a complete SAR narrative from the following investigation evidence package.

CASE: {case_number} — {case_title}

INVESTIGATION SUMMARY (5W Analysis):
WHO: {who_analysis}
WHAT: {what_analysis}
WHEN: {when_analysis}
WHERE: {where_analysis}
WHY: {why_analysis}
HOW: {how_analysis}

MATCHED TYPOLOGIES:
{typologies}

RISK ASSESSMENT:
{risk_assessment}

SANCTIONS SCREENING:
{sanctions_status}

NETWORK ANALYSIS HIGHLIGHTS:
{network_highlights}

CUSTOMER PROFILE:
{customer_profile}

TRANSACTION SUMMARY:
{transaction_summary}

DATA GAPS:
{data_gaps}

REGULATORY CONTEXT:
{rag_context}

Generate the full 8-section SAR narrative with inline [CITE: ...] citations for every claim.
Use the template below and fill in all sections comprehensively.

---
## 1. SUBJECT INFORMATION
[Write subject identification details with citations]

## 2. SUSPICIOUS ACTIVITY SUMMARY
[Write overview of suspicious activity with key metrics cited]

## 3. RELATIONSHIP TO INSTITUTION
[Write customer relationship history with citations]

## 4. DESCRIPTION OF SUSPICIOUS ACTIVITY
[Write detailed chronological activity description — THIS IS THE CORE SECTION, make it thorough]

## 5. TYPOLOGY ANALYSIS
[Map activity to typologies with evidence citations]

## 6. SUPPORTING EVIDENCE
[List all evidence items with citations]

## 7. ACTIONS TAKEN
[Describe institutional response]

## 8. CONCLUSION
[Summarize and state ongoing monitoring status]
---"""


class NarratorAgent(BaseAgent):
    """
    A2 Agent: Generates polished SAR narrative from investigation evidence.
    Produces a regulatory-compliant document with inline citations.
    """

    def __init__(self, db: Session, model_override: Optional[str] = None):
        super().__init__(
            db=db,
            role=AgentRole.NARRATOR,
            model_override=model_override or "llama3.1:8b",
        )

    def get_system_prompt(self, hosting_environment: str = "on-premises") -> str:
        from sar_engine.prompts import HOSTING_ENVIRONMENT_INSTRUCTIONS
        env_instruction = HOSTING_ENVIRONMENT_INSTRUCTIONS.get(
            hosting_environment, HOSTING_ENVIRONMENT_INSTRUCTIONS["on-premises"]
        )
        return NARRATOR_SYSTEM_PROMPT.format(
            hosting_environment_instruction=env_instruction
        )

    def execute(self, context: AgentContext) -> AgentContext:
        """
        Generate narrative from investigation evidence:
          1. Parse evidence package
          2. Generate narrative via LLM
          3. Extract citations
          4. Parse into sections
        """
        start_time = time.time()
        evidence = context.evidence_package

        if not evidence:
            raise ValueError("No evidence package received from Investigator agent.")

        logger.info(f"[NARRATOR] Generating narrative for case {evidence.get('case_number', 'N/A')}")

        # Build prompt from evidence
        system_prompt = self.get_system_prompt(
            context.metadata.get("hosting_environment", "on-premises")
        )

        five_w = evidence.get("five_w_analysis", {})
        case_data = evidence.get("case_data", {})
        txn_summary = case_data.get("transaction_summary", {})

        user_prompt = NARRATIVE_GENERATION_PROMPT.format(
            case_number=evidence.get("case_number", "N/A"),
            case_title=evidence.get("case_title", "N/A"),
            who_analysis=json.dumps(five_w.get("who", {}), indent=2),
            what_analysis=json.dumps(five_w.get("what", {}), indent=2),
            when_analysis=json.dumps(five_w.get("when", {}), indent=2),
            where_analysis=json.dumps(five_w.get("where", {}), indent=2),
            why_analysis=json.dumps(five_w.get("why", {}), indent=2),
            how_analysis=json.dumps(five_w.get("how", {}), indent=2),
            typologies=json.dumps(evidence.get("typologies", []), indent=2),
            risk_assessment=json.dumps(evidence.get("risk_assessment", {}), indent=2),
            sanctions_status=json.dumps(evidence.get("sanctions_screening", {}), indent=2),
            network_highlights=json.dumps(evidence.get("network_analysis", {})[:3] if isinstance(evidence.get("network_analysis"), list) else evidence.get("network_analysis", {}), indent=2),
            customer_profile=json.dumps(case_data.get("customer", {}), indent=2),
            transaction_summary=(
                f"Total transactions: {txn_summary.get('total_count', 0)}\n"
                f"Total amount: {txn_summary.get('total_amount', 0):,.2f}\n"
                f"International: {txn_summary.get('international_count', 0)}\n"
                f"Unique counterparties: {txn_summary.get('unique_counterparties', 0)}\n"
                f"Period: {txn_summary.get('date_range', {}).get('start', 'N/A')} to "
                f"{txn_summary.get('date_range', {}).get('end', 'N/A')}"
            ),
            data_gaps="\n".join(evidence.get("data_gaps", ["None identified"])),
            rag_context=context.metadata.get("rag_context", "No additional context."),
        )

        # Generate the narrative
        raw_narrative = self.generate_with_llm(system_prompt, user_prompt)

        if raw_narrative == "[FALLBACK_MODE]" or not raw_narrative:
            raw_narrative, sections = self._build_fallback_narrative(evidence, case_data)
        else:
            sections = self._parse_narrative_sections(raw_narrative)

        # Extract citations from the narrative
        citations = self._extract_citations(raw_narrative)

        context.narrative_text = raw_narrative
        context.narrative_sections = sections
        context.citations = citations

        elapsed = time.time() - start_time

        self.record_audit_step(
            case_id=context.case_id,
            step_name="narrative_generation",
            description=f"Generated {len(raw_narrative)} char narrative with {len(citations)} citations. "
                        f"{len(sections)} sections in {elapsed:.1f}s.",
            input_data={
                "evidence_typologies": len(evidence.get("typologies", [])),
                "evidence_risk": evidence.get("risk_assessment", {}).get("overall_risk", "N/A"),
            },
            output_data={
                "narrative_length": len(raw_narrative),
                "sections_count": len(sections),
                "citations_count": len(citations),
            },
            confidence_score=0.85 if not self.llm.is_fallback else 0.6,
            language_justification="Narrative follows FinCEN SAR guidelines with 5W+H structure and inline citations.",
        )

        self.send_message(
            conversation_id=context.conversation_id,
            to_agent=AgentRole.GRADER,
            message_type=AgentMessageType.NARRATIVE_DRAFT,
            content={
                "narrative_length": len(raw_narrative),
                "sections": list(sections.keys()),
                "citations_count": len(citations),
            },
            summary=f"Narrative draft complete: {len(raw_narrative)} chars, {len(sections)} sections, {len(citations)} citations.",
            confidence_score=0.85,
            processing_time=elapsed,
        )

        context.metadata["narration_time_seconds"] = round(elapsed, 2)
        return context

    def _parse_narrative_sections(self, narrative: str) -> dict:
        """Parse the narrative into named sections."""
        sections = {}
        current_section = "preamble"
        current_content = []

        section_markers = [
            "SUBJECT INFORMATION", "SUSPICIOUS ACTIVITY SUMMARY",
            "RELATIONSHIP TO INSTITUTION", "DESCRIPTION OF SUSPICIOUS ACTIVITY",
            "TYPOLOGY ANALYSIS", "SUPPORTING EVIDENCE",
            "ACTIONS TAKEN", "CONCLUSION"
        ]

        for line in narrative.split("\n"):
            stripped = line.strip().strip("*#").strip()
            matched = False
            for marker in section_markers:
                if marker.lower() in stripped.lower():
                    if current_content:
                        sections[current_section] = "\n".join(current_content).strip()
                    current_section = marker.lower().replace(" ", "_")
                    current_content = []
                    matched = True
                    break
            if not matched:
                current_content.append(line)

        if current_content:
            sections[current_section] = "\n".join(current_content).strip()

        return sections

    def _extract_citations(self, narrative: str) -> dict:
        """
        Extract inline citations from narrative text.
        Citations follow the format: [CITE: source_type|reference|field=value]
        Also supports legacy [DATA: field=value] format.
        """
        import re
        citations = {}

        # Match [CITE: type|ref|field=value] pattern
        cite_pattern = r'\[CITE:\s*([^|]+)\|([^|]+)\|([^\]]+)\]'
        for match in re.finditer(cite_pattern, narrative):
            source_type, reference, field_value = match.groups()
            # Create a hash of the surrounding text as key
            start = max(0, match.start() - 50)
            end = min(len(narrative), match.end() + 50)
            context_text = narrative[start:end]
            text_hash = hashlib.md5(context_text.encode()).hexdigest()[:12]

            citations[text_hash] = {
                "source_type": source_type.strip(),
                "reference": reference.strip(),
                "field_value": field_value.strip(),
                "position": match.start(),
                "context": context_text,
            }

        # Also match legacy [DATA: field=value] format
        data_pattern = r'\[DATA:\s*([^\]]+)\]'
        for match in re.finditer(data_pattern, narrative):
            field_value = match.group(1)
            start = max(0, match.start() - 50)
            end = min(len(narrative), match.end() + 50)
            context_text = narrative[start:end]
            text_hash = hashlib.md5(context_text.encode()).hexdigest()[:12]

            citations[text_hash] = {
                "source_type": "data",
                "reference": "case_data",
                "field_value": field_value.strip(),
                "position": match.start(),
                "context": context_text,
            }

        return citations

    def _build_fallback_narrative(self, evidence: dict, case_data: dict) -> tuple:
        """Template-based narrative when LLM is unavailable."""
        customer = case_data.get("customer", {})
        kyc = case_data.get("kyc", {})
        txn_summary = case_data.get("transaction_summary", {})
        alerts = case_data.get("alerts", [])
        five_w = evidence.get("five_w_analysis", {})
        typologies = evidence.get("typologies", [])

        sections = {}

        sections["subject_information"] = (
            f"This SAR concerns {customer.get('name', 'N/A')} "
            f"(Customer ID: {customer.get('id', 'N/A')}), "
            f"a {customer.get('nationality', 'N/A')} national, "
            f"date of birth {customer.get('dob', 'N/A')}. "
            f"The subject's stated occupation is {customer.get('occupation', 'N/A')}. "
            f"[CITE: customer|{customer.get('id', 'N/A')}|risk_rating={customer.get('risk_rating', 'N/A')}]"
            f"{' The subject is classified as a Politically Exposed Person (PEP).' if customer.get('is_pep') else ''}"
        )

        alert_descs = "; ".join(a.get("description", "") for a in alerts[:5])
        sections["suspicious_activity_summary"] = (
            f"This report covers suspicious activity identified through "
            f"{len(alerts)} transaction monitoring alert(s): {alert_descs}. "
            f"The review period encompasses {txn_summary.get('total_count', 0)} transactions "
            f"totaling {txn_summary.get('total_amount', 0):,.2f}. "
            f"[CITE: alert|batch|count={len(alerts)}] "
            f"[CITE: transaction|summary|total_amount={txn_summary.get('total_amount', 0):,.2f}]"
        )

        sections["relationship_to_institution"] = (
            f"{customer.get('name', 'N/A')} has been a customer since "
            f"{customer.get('customer_since', 'N/A')}. "
            f"The customer maintains {len(case_data.get('accounts', []))} account(s). "
            f"Expected source of funds: '{kyc.get('source_of_funds', 'N/A')}'. "
            f"Expected activity: '{kyc.get('expected_activity', 'N/A')}'. "
            f"[CITE: kyc|{customer.get('id', 'N/A')}|source_of_funds={kyc.get('source_of_funds', 'N/A')}]"
        )

        # Description from 5W
        who = five_w.get("who", {})
        what = five_w.get("what", {})
        when = five_w.get("when", {})
        timeline_items = when.get("timeline", [])[:10]
        timeline_text = "\n".join(
            f"  - {t.get('date', 'N/A')}: {t.get('event', 'N/A')} "
            f"[CITE: transaction|{t.get('transaction_ref', 'N/A')}|event]"
            for t in timeline_items
        )
        sections["description_of_suspicious_activity"] = (
            f"During the review period ({when.get('activity_period_start', 'N/A')} to "
            f"{when.get('activity_period_end', 'N/A')}), the following activity was identified:\n\n"
            f"{timeline_text}\n\n"
            f"Instruments used: {', '.join(what.get('instruments', ['N/A']))}. "
            f"Total suspicious amount: {what.get('total_suspicious_amount', 0):,.2f}. "
            f"The activity involved {txn_summary.get('unique_counterparties', 0)} unique counterparties "
            f"and {txn_summary.get('international_count', 0)} international transfers."
        )

        if typologies:
            typo_text = "\n\n".join(
                f"**{t.get('typology', 'Unknown')}** (Confidence: {t.get('confidence', 'N/A')}): "
                f"{', '.join(t.get('evidence', []))}"
                for t in typologies
            )
        else:
            typo_text = "Pattern analysis is pending further review."
        sections["typology_analysis"] = f"The identified patterns map to:\n\n{typo_text}"

        indicators = five_w.get("why", {}).get("suspicious_indicators", [])
        evidence_items = [
            f"  - {ind.get('indicator', 'N/A')} (Confidence: {ind.get('confidence', 'N/A')})"
            for ind in indicators
        ]
        for alert in alerts:
            evidence_items.append(
                f"  - Alert {alert.get('id', 'N/A')} ({alert.get('severity', 'N/A').upper()}): "
                f"{alert.get('description', 'N/A')}"
            )
        sections["supporting_evidence"] = (
            "The following evidence supports this filing:\n\n" + "\n".join(evidence_items)
        )

        sections["actions_taken"] = (
            "Upon detection:\n"
            "  1. Transaction monitoring alerts were escalated.\n"
            "  2. Enhanced due diligence review was initiated.\n"
            "  3. Activity was consolidated and analyzed by the AI investigation agent.\n"
            "  4. Multi-agent review pipeline produced this SAR narrative.\n"
            "  5. Account monitoring has been enhanced.\n"
            f"  6. This SAR filing was initiated."
        )

        risk = evidence.get("risk_assessment", {})
        sections["conclusion"] = (
            f"Based on analysis of {txn_summary.get('total_count', 0)} transactions, "
            f"{len(alerts)} alerts, and comprehensive 5W investigation, "
            f"the institution has determined the activity is suspicious. "
            f"Overall risk assessment: {risk.get('overall_risk', 'HIGH')}. "
            f"Justification: {risk.get('justification', 'Based on identified patterns.')} "
            f"The activity remains under enhanced monitoring."
        )

        full_narrative = ""
        for section_name, content in sections.items():
            header = section_name.replace("_", " ").upper()
            full_narrative += f"\n{'='*60}\n{header}\n{'='*60}\n\n{content}\n"

        return full_narrative, sections
