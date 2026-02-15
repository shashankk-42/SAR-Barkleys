"""
Overseer Agent

The monitoring and oversight agent. Responsible for:
  1. Monitoring the entire multi-agent conversation for anomalies
  2. Analyzing audit logs for cross-case patterns
  3. Detecting compliance drift (quality degrading over time)
  4. Generating oversight reports
  5. Flagging regulatory risks

Runs after G1 grading and produces a final oversight report.
Uses a medium model (7B-11B) for monitoring tasks.
"""
import json
import time
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    AgentRole, AgentMessageType, AgentConversation, AgentMessage,
    ConversationStatus, AuditTrailEntry, SARNarrative, NarrativeStatus
)
from sar_engine.agents.base_agent import BaseAgent, AgentContext


OVERSEER_SYSTEM_PROMPT = """You are a compliance oversight AI agent (Overseer). You monitor the SAR generation pipeline for quality, consistency, and regulatory compliance.

YOUR RESPONSIBILITIES:
1. QUALITY MONITORING: Verify that the investigation was thorough and narrative is accurate.
2. CONSISTENCY CHECK: Ensure agent outputs are logically consistent with each other.
3. COMPLIANCE VERIFICATION: Confirm regulatory standards are met.
4. ANOMALY DETECTION: Flag unusual patterns in the agent conversation.
5. RISK ASSESSMENT: Provide an independent risk assessment.
6. AUDIT SUMMARY: Generate human-readable audit log for compliance officers.

RED FLAGS TO DETECT:
- Investigation agent missed obvious patterns
- Narrator agent contradicted investigation findings
- Grader score seems inconsistent with narrative quality
- Citations don't match actual data
- Bias detected but not flagged
- Risk level seems too low/high for the evidence
- Missing required regulatory elements

{hosting_environment_instruction}

Output your oversight report as structured JSON."""


OVERSIGHT_PROMPT = """Review the following multi-agent SAR generation session and produce an oversight report.

CASE: {case_number}

AGENT CONVERSATION SUMMARY:
{conversation_summary}

INVESTIGATION REPORT (A1):
{investigation_summary}

NARRATIVE (A2) — {narrative_length} chars, {citation_count} citations:
{narrative_excerpt}

GRADING REPORT (G1):
  Overall Score: {g1_score}/10 ({g1_grade})
  Filing Ready: {filing_ready}
  Strengths: {strengths}
  Weaknesses: {weaknesses}

BIAS CHECK:
  Clean: {bias_clean}
  Flags: {bias_flags}

TIMING:
  Investigation: {investigation_time}s
  Narration: {narration_time}s
  Grading: {grading_time}s

Produce your oversight report as JSON:
{{
    "oversight_status": "approved|flagged|requires_review",
    "confidence_in_pipeline": 0.0,
    "quality_assessment": {{
        "investigation_thoroughness": {{"score": 0, "notes": "string"}},
        "narrative_accuracy": {{"score": 0, "notes": "string"}},
        "grading_consistency": {{"score": 0, "notes": "string"}},
        "regulatory_readiness": {{"score": 0, "notes": "string"}}
    }},
    "red_flags": [
        {{"flag": "description", "severity": "high|medium|low", "recommendation": "action"}}
    ],
    "cross_agent_consistency": {{
        "investigation_to_narrative": "consistent|inconsistent|partial",
        "evidence_to_citations": "complete|partial|insufficient",
        "risk_to_typology": "aligned|misaligned"
    }},
    "compliance_checklist": {{
        "five_w_addressed": true/false,
        "citations_verified": true/false,
        "bias_free": true/false,
        "all_sections_present": true/false,
        "typologies_documented": true/false,
        "risk_assessment_justified": true/false
    }},
    "recommendations": ["list of recommendations for improvement"],
    "audit_summary": "2-3 sentence human-readable summary for compliance officers"
}}"""


class OverseerAgent(BaseAgent):
    """
    Overseer Agent: Monitors the entire pipeline and generates oversight reports.
    Also provides cross-case analytics and compliance drift detection.
    """

    def __init__(self, db: Session, model_override: Optional[str] = None):
        super().__init__(
            db=db,
            role=AgentRole.OVERSEER,
            model_override=model_override or "llama3.1:8b",
        )

    def get_system_prompt(self, hosting_environment: str = "on-premises") -> str:
        from sar_engine.prompts import HOSTING_ENVIRONMENT_INSTRUCTIONS
        env_instruction = HOSTING_ENVIRONMENT_INSTRUCTIONS.get(
            hosting_environment, HOSTING_ENVIRONMENT_INSTRUCTIONS["on-premises"]
        )
        return OVERSEER_SYSTEM_PROMPT.format(
            hosting_environment_instruction=env_instruction
        )

    def execute(self, context: AgentContext) -> AgentContext:
        """
        Generate oversight report for the full pipeline execution.
        """
        start_time = time.time()

        logger.info(f"[OVERSEER] Generating oversight report for conversation {context.conversation_id}")

        # Gather conversation messages
        messages = self.db.query(AgentMessage).filter(
            AgentMessage.conversation_id == context.conversation_id
        ).order_by(AgentMessage.created_at).all()

        conversation_summary = "\n".join(
            f"[{m.from_agent.value}→{m.to_agent.value if m.to_agent else 'ALL'}] "
            f"{m.message_type.value}: {m.summary or 'No summary'}"
            for m in messages
        )

        g1_report = context.g1_report or {}
        evidence = context.evidence_package or {}

        system_prompt = self.get_system_prompt(
            context.metadata.get("hosting_environment", "on-premises")
        )

        user_prompt = OVERSIGHT_PROMPT.format(
            case_number=evidence.get("case_number", "N/A"),
            conversation_summary=conversation_summary or "No messages recorded.",
            investigation_summary=json.dumps({
                "risk": evidence.get("risk_assessment", {}),
                "typologies_count": len(evidence.get("typologies", [])),
                "false_positives": len(evidence.get("false_positive_assessment", [])),
            }, indent=2),
            narrative_length=len(context.narrative_text),
            citation_count=len(context.citations),
            narrative_excerpt=context.narrative_text[:2000],
            g1_score=g1_report.get("overall_score", 0),
            g1_grade=g1_report.get("overall_grade", "N/A"),
            filing_ready=g1_report.get("filing_ready", False),
            strengths=", ".join(g1_report.get("strengths", ["N/A"])),
            weaknesses=", ".join(g1_report.get("weaknesses", ["N/A"])),
            bias_clean=g1_report.get("bias_report", {}).get("is_clean", "N/A"),
            bias_flags=g1_report.get("bias_report", {}).get("total_flags", 0),
            investigation_time=context.metadata.get("investigation_time_seconds", 0),
            narration_time=context.metadata.get("narration_time_seconds", 0),
            grading_time=context.metadata.get("grading_time_seconds", 0),
        )

        raw_response = self.generate_with_llm(system_prompt, user_prompt)
        llm_report = self.parse_json_response(raw_response, fallback={})

        # Build rule-based oversight checks
        rule_based = self._rule_based_oversight(context, messages)

        # Merge
        oversight_report = self._merge_oversight(rule_based, llm_report)
        context.overseer_report = oversight_report

        elapsed = time.time() - start_time

        self.record_audit_step(
            case_id=context.case_id,
            step_name="oversight_report",
            description=f"Oversight status: {oversight_report.get('oversight_status', 'N/A')}. "
                        f"Pipeline confidence: {oversight_report.get('confidence_in_pipeline', 0):.2f}. "
                        f"Red flags: {len(oversight_report.get('red_flags', []))}.",
            output_data=oversight_report,
            confidence_score=oversight_report.get("confidence_in_pipeline", 0.5),
        )

        self.send_message(
            conversation_id=context.conversation_id,
            to_agent=None,  # broadcast
            message_type=AgentMessageType.OVERSIGHT_REPORT,
            content={
                "status": oversight_report.get("oversight_status", "requires_review"),
                "confidence": oversight_report.get("confidence_in_pipeline", 0),
                "red_flags_count": len(oversight_report.get("red_flags", [])),
                "audit_summary": oversight_report.get("audit_summary", ""),
            },
            summary=f"Oversight: {oversight_report.get('oversight_status', 'N/A')} | "
                    f"Confidence: {oversight_report.get('confidence_in_pipeline', 0):.0%}",
            confidence_score=oversight_report.get("confidence_in_pipeline", 0.5),
            processing_time=elapsed,
        )

        return context

    def _rule_based_oversight(self, context: AgentContext, messages: list) -> dict:
        """Deterministic oversight checks."""
        red_flags = []
        checklist = {}

        # Check investigation thoroughness
        evidence = context.evidence_package or {}
        five_w = evidence.get("five_w_analysis", {})
        five_w_sections = ["who", "what", "when", "where", "why", "how"]
        five_w_present = sum(1 for k in five_w_sections if five_w.get(k))
        checklist["five_w_addressed"] = five_w_present >= 5

        if five_w_present < 4:
            red_flags.append({
                "flag": f"Investigation incomplete: only {five_w_present}/6 5W sections addressed.",
                "severity": "high",
                "recommendation": "Re-run investigation with more thorough analysis."
            })

        # Check citation density
        narrative_words = len(context.narrative_text.split()) if context.narrative_text else 0
        citation_count = len(context.citations)
        citations_per_100 = (citation_count / max(narrative_words, 1)) * 100
        checklist["citations_verified"] = citations_per_100 >= 1.0

        if citations_per_100 < 0.5:
            red_flags.append({
                "flag": f"Low citation density: {citations_per_100:.2f} per 100 words.",
                "severity": "medium",
                "recommendation": "Narrator should add more inline citations."
            })

        # Check bias
        g1 = context.g1_report or {}
        bias_clean = g1.get("bias_report", {}).get("is_clean", True)
        checklist["bias_free"] = bias_clean

        if not bias_clean:
            red_flags.append({
                "flag": "Bias flags detected in narrative.",
                "severity": "high",
                "recommendation": "Review and remove biased language before filing."
            })

        # Check sections
        sections = context.narrative_sections or {}
        required = {"subject_information", "suspicious_activity_summary",
                     "description_of_suspicious_activity", "conclusion"}
        present = set(sections.keys()) - {"preamble"}
        checklist["all_sections_present"] = required.issubset(present)

        if not required.issubset(present):
            missing = required - present
            red_flags.append({
                "flag": f"Missing critical sections: {', '.join(missing)}",
                "severity": "high",
                "recommendation": "Re-generate narrative with all required sections."
            })

        # Check typologies documented
        typologies = evidence.get("typologies", [])
        checklist["typologies_documented"] = len(typologies) > 0
        checklist["risk_assessment_justified"] = bool(evidence.get("risk_assessment", {}).get("justification"))

        # Check G1 score consistency
        g1_score = g1.get("overall_score", 0)
        if g1_score < 5.0:
            red_flags.append({
                "flag": f"G1 score below threshold: {g1_score}/10.",
                "severity": "high",
                "recommendation": "Narrative may need re-generation before analyst review."
            })

        # Check timing anomalies
        investigation_time = context.metadata.get("investigation_time_seconds", 0)
        if investigation_time < 1.0 and not context.evidence_package:
            red_flags.append({
                "flag": "Investigation completed unusually fast — may be incomplete.",
                "severity": "medium",
                "recommendation": "Verify investigation thoroughness."
            })

        # Cross-agent consistency
        risk_level = evidence.get("risk_assessment", {}).get("overall_risk", "")
        has_high_risk = risk_level.upper() == "HIGH"
        filing_ready = g1.get("filing_ready", False)

        cross_consistency = {
            "investigation_to_narrative": "consistent" if context.narrative_text else "inconsistent",
            "evidence_to_citations": (
                "complete" if citations_per_100 >= 2.0
                else "partial" if citations_per_100 >= 0.5
                else "insufficient"
            ),
            "risk_to_typology": "aligned" if (has_high_risk and len(typologies) > 0) or not has_high_risk else "misaligned",
        }

        # Overall status
        high_flags = sum(1 for f in red_flags if f["severity"] == "high")
        if high_flags >= 2:
            status = "flagged"
        elif high_flags == 1 or len(red_flags) >= 3:
            status = "requires_review"
        else:
            status = "approved"

        confidence = max(0.0, 1.0 - (high_flags * 0.2) - (len(red_flags) * 0.05))

        return {
            "oversight_status": status,
            "confidence_in_pipeline": round(confidence, 2),
            "quality_assessment": {
                "investigation_thoroughness": {
                    "score": round(five_w_present / 6 * 10, 1),
                    "notes": f"{five_w_present}/6 5W sections present."
                },
                "narrative_accuracy": {
                    "score": round(min(citations_per_100 * 3, 10), 1),
                    "notes": f"{citation_count} citations, {citations_per_100:.1f} per 100 words."
                },
                "grading_consistency": {
                    "score": round(g1_score, 1),
                    "notes": f"G1 score: {g1_score}/10."
                },
                "regulatory_readiness": {
                    "score": round(sum(1 for v in checklist.values() if v) / max(len(checklist), 1) * 10, 1),
                    "notes": f"{sum(1 for v in checklist.values() if v)}/{len(checklist)} compliance checks passed."
                },
            },
            "red_flags": red_flags,
            "cross_agent_consistency": cross_consistency,
            "compliance_checklist": checklist,
            "recommendations": [f["recommendation"] for f in red_flags],
            "audit_summary": (
                f"Pipeline {'approved' if status == 'approved' else 'flagged for review'}. "
                f"G1 score: {g1_score}/10. "
                f"{len(red_flags)} issue(s) detected. "
                f"Confidence: {confidence:.0%}."
            ),
        }

    def _merge_oversight(self, rule_based: dict, llm_report: dict) -> dict:
        """Merge rule-based and LLM oversight reports."""
        if not llm_report:
            return rule_based

        merged = dict(rule_based)

        # Prefer LLM's qualitative assessments, rule-based numeric checks
        if llm_report.get("red_flags"):
            # Combine, deduplicate
            existing_flags = {f["flag"][:50] for f in merged.get("red_flags", [])}
            for flag in llm_report["red_flags"]:
                if flag.get("flag", "")[:50] not in existing_flags:
                    merged.setdefault("red_flags", []).append(flag)

        if llm_report.get("recommendations"):
            existing_recs = set(merged.get("recommendations", []))
            for rec in llm_report["recommendations"]:
                if rec not in existing_recs:
                    merged.setdefault("recommendations", []).append(rec)

        if llm_report.get("audit_summary"):
            merged["audit_summary"] = llm_report["audit_summary"]

        # Recompute status with merged flags
        high_flags = sum(1 for f in merged.get("red_flags", []) if f.get("severity") == "high")
        if high_flags >= 2:
            merged["oversight_status"] = "flagged"
        elif high_flags == 1 or len(merged.get("red_flags", [])) >= 3:
            merged["oversight_status"] = "requires_review"

        merged["confidence_in_pipeline"] = max(
            0.0, 1.0 - (high_flags * 0.2) - (len(merged.get("red_flags", [])) * 0.05)
        )

        return merged

    def analyze_cross_case_patterns(self, limit: int = 20) -> dict:
        """
        Analyze patterns across recent conversations for drift detection.
        Called periodically by the system, not per-conversation.
        """
        recent_conversations = (
            self.db.query(AgentConversation)
            .filter(AgentConversation.status == ConversationStatus.COMPLETED)
            .order_by(AgentConversation.created_at.desc())
            .limit(limit)
            .all()
        )

        if not recent_conversations:
            return {"status": "no_data", "message": "No completed conversations to analyze."}

        g1_scores = [c.g1_score for c in recent_conversations if c.g1_score is not None]
        g2_scores = [c.g2_score for c in recent_conversations if c.g2_score is not None]
        edit_ratios = [c.edit_distance_ratio for c in recent_conversations if c.edit_distance_ratio is not None]

        avg_g1 = sum(g1_scores) / len(g1_scores) if g1_scores else 0
        avg_g2 = sum(g2_scores) / len(g2_scores) if g2_scores else 0
        avg_edit = sum(edit_ratios) / len(edit_ratios) if edit_ratios else 0

        # Detect trends
        drift_warnings = []
        if len(g1_scores) >= 5:
            recent_5_avg = sum(g1_scores[:5]) / 5
            older_avg = sum(g1_scores[5:]) / max(len(g1_scores[5:]), 1)
            if recent_5_avg < older_avg - 1.0:
                drift_warnings.append(
                    f"G1 scores declining: recent avg {recent_5_avg:.1f} vs. older avg {older_avg:.1f}"
                )

        if avg_edit > 0.4:
            drift_warnings.append(
                f"High avg edit ratio ({avg_edit:.1%}) suggests AI drafts need significant human correction."
            )

        return {
            "conversations_analyzed": len(recent_conversations),
            "avg_g1_score": round(avg_g1, 2),
            "avg_g2_score": round(avg_g2, 2),
            "avg_edit_distance": round(avg_edit, 3),
            "g1_g2_delta": round(avg_g2 - avg_g1, 2),
            "drift_warnings": drift_warnings,
            "status": "healthy" if not drift_warnings else "drift_detected",
        }
