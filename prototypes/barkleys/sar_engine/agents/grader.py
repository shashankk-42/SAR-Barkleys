"""
Grader Agent

Evaluates SAR narrative quality at two stages:
  G1: Pre-human-edit grading — scores the AI-generated draft
  G2: Post-human-edit grading — scores after analyst review

Grading Criteria:
  1. Completeness — Are all 8 sections present and substantive?
  2. Evidence Quality — Are claims backed by citations?
  3. Regulatory Compliance — Does it follow FinCEN/FIU standards?
  4. Clarity & Readability — Is the language professional and clear?
  5. Typology Accuracy — Are typologies correctly matched?
  6. Risk Consistency — Is risk assessment consistent with evidence?
  7. Bias Check — Any discriminatory language?
  8. Actionability — Can the filing be submitted as-is?

G2 additionally measures:
  - Edit Distance — How much did the analyst change?
  - Edit Quality — Did changes improve or degrade the narrative?
  - Analyst Feedback Integration — Were suggestions accepted/rejected?

Uses a smaller model (7B) optimized for evaluation tasks.
"""
import json
import time
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session

from database.models import AgentRole, AgentMessageType
from sar_engine.agents.base_agent import BaseAgent, AgentContext
from sar_engine.bias_detection import BiasDetector


GRADER_SYSTEM_PROMPT = """You are an expert SAR quality assessment agent (Grader). You evaluate SAR narratives for regulatory compliance, evidence quality, and filing readiness.

GRADING CRITERIA (score each 0-10):
1. COMPLETENESS: All 8 required sections present with substantive content
2. EVIDENCE_QUALITY: Every claim backed by specific citations [CITE: ...] or [DATA: ...]
3. REGULATORY_COMPLIANCE: Follows FinCEN/FIU SAR filing standards, 5W+H structure
4. CLARITY: Professional, clear, unambiguous language suitable for filing
5. TYPOLOGY_ACCURACY: Correctly identified and mapped financial crime typologies
6. RISK_CONSISTENCY: Risk assessment aligns with presented evidence
7. BIAS_FREE: No discriminatory language or protected characteristic references
8. ACTIONABILITY: Can the narrative be filed as-is without further editing?

SCORING GUIDE:
- 9-10: Excellent — Filing ready, minimal or no edits needed
- 7-8: Good — Minor improvements would help but not required
- 5-6: Acceptable — Needs some editing before filing
- 3-4: Below Standard — Significant gaps, requires revision
- 1-2: Poor — Major rewrite needed

For each criterion, provide:
- Score (0-10)
- Specific feedback with line/section references
- Suggestions for improvement

{hosting_environment_instruction}

Output your grading as structured JSON."""


GRADE_PROMPT = """Grade the following SAR narrative on all 8 criteria.

CASE: {case_number}

NARRATIVE:
{narrative_text}

EVIDENCE PACKAGE SUMMARY:
- Typologies identified: {typology_count}
- Risk level: {risk_level}
- Citations found: {citation_count}
- Sections present: {sections}

{additional_context}

Produce your grading report as JSON:
{{
    "overall_score": 0.0,
    "overall_grade": "A/B/C/D/F",
    "filing_ready": true/false,
    "criteria": {{
        "completeness": {{"score": 0, "feedback": "string", "suggestions": ["string"]}},
        "evidence_quality": {{"score": 0, "feedback": "string", "suggestions": ["string"]}},
        "regulatory_compliance": {{"score": 0, "feedback": "string", "suggestions": ["string"]}},
        "clarity": {{"score": 0, "feedback": "string", "suggestions": ["string"]}},
        "typology_accuracy": {{"score": 0, "feedback": "string", "suggestions": ["string"]}},
        "risk_consistency": {{"score": 0, "feedback": "string", "suggestions": ["string"]}},
        "bias_free": {{"score": 0, "feedback": "string", "suggestions": ["string"]}},
        "actionability": {{"score": 0, "feedback": "string", "suggestions": ["string"]}}
    }},
    "inline_suggestions": [
        {{
            "section": "section_name",
            "target_text": "text to improve",
            "suggested_text": "improved version",
            "suggestion_type": "citation_needed|stronger_evidence|regulatory_language|clarity",
            "reasoning": "why this change"
        }}
    ],
    "strengths": ["list of narrative strengths"],
    "weaknesses": ["list of narrative weaknesses"],
    "summary": "1-2 sentence overall assessment"
}}"""


G2_ADDITIONAL_CONTEXT = """
--- G2 (POST-EDIT) GRADING ---
This is a G2 grading of the EDITED narrative. Compare with the original:

ORIGINAL NARRATIVE (pre-edit):
{original_narrative}

EDIT METRICS:
- Edit distance ratio: {edit_distance:.2%} (0% = no changes, 100% = complete rewrite)
- Sections modified: {sections_modified}

Additionally evaluate:
- Did the human edits IMPROVE the narrative quality?
- Were the AI's inline suggestions accepted or rejected?
- Is the edited version filing-ready?

Add these fields to your JSON output:
"edit_assessment": {{
    "edits_improved_quality": true/false,
    "improvement_score": 0.0,
    "analyst_judgment_quality": "excellent/good/adequate/poor",
    "suggestions_accepted": 0,
    "suggestions_rejected": 0,
    "unnecessary_changes": ["list of unhelpful edits if any"]
}}
"""


class GraderAgent(BaseAgent):
    """
    Grader Agent: Evaluates SAR narrative quality.
    Performs G1 (pre-edit) and G2 (post-edit) grading.
    """

    REQUIRED_SECTIONS = [
        "subject_information", "suspicious_activity_summary",
        "relationship_to_institution", "description_of_suspicious_activity",
        "typology_analysis", "supporting_evidence",
        "actions_taken", "conclusion"
    ]

    def __init__(self, db: Session, model_override: Optional[str] = None):
        super().__init__(
            db=db,
            role=AgentRole.GRADER,
            model_override=model_override or "llama3.1:8b",
        )
        self.bias_detector = BiasDetector()

    def get_system_prompt(self, hosting_environment: str = "on-premises") -> str:
        from sar_engine.prompts import HOSTING_ENVIRONMENT_INSTRUCTIONS
        env_instruction = HOSTING_ENVIRONMENT_INSTRUCTIONS.get(
            hosting_environment, HOSTING_ENVIRONMENT_INSTRUCTIONS["on-premises"]
        )
        return GRADER_SYSTEM_PROMPT.format(
            hosting_environment_instruction=env_instruction
        )

    def execute(self, context: AgentContext) -> AgentContext:
        """
        G1 Grading: Score the AI-generated narrative before human review.
        """
        return self.grade_g1(context)

    def grade_g1(self, context: AgentContext) -> AgentContext:
        """Grade the AI-generated narrative (pre-human-edit)."""
        start_time = time.time()

        if not context.narrative_text:
            raise ValueError("No narrative text to grade.")

        logger.info(f"[GRADER] Running G1 grading for conversation {context.conversation_id}")

        # Run bias detection first
        bias_report = self.bias_detector.scan_narrative(context.narrative_text)

        # Rule-based grading (always runs)
        rule_based_scores = self._rule_based_grading(
            context.narrative_text, context.narrative_sections, context.citations, bias_report
        )

        # LLM-based grading
        system_prompt = self.get_system_prompt(
            context.metadata.get("hosting_environment", "on-premises")
        )
        user_prompt = GRADE_PROMPT.format(
            case_number=context.evidence_package.get("case_number", "N/A"),
            narrative_text=context.narrative_text[:6000],
            typology_count=len(context.evidence_package.get("typologies", [])),
            risk_level=context.evidence_package.get("risk_assessment", {}).get("overall_risk", "N/A"),
            citation_count=len(context.citations),
            sections=", ".join(context.narrative_sections.keys()),
            additional_context="",
        )

        raw_response = self.generate_with_llm(system_prompt, user_prompt)
        llm_grade = self.parse_json_response(raw_response, fallback={})

        # Merge rule-based and LLM grades
        g1_report = self._merge_grades(rule_based_scores, llm_grade)
        g1_report["grade_type"] = "G1"
        g1_report["bias_report"] = {
            "is_clean": bias_report.is_clean,
            "total_flags": bias_report.total_flags,
            "assessment": bias_report.overall_assessment,
        }

        context.g1_report = g1_report
        context.inline_suggestions = g1_report.get("inline_suggestions", [])

        elapsed = time.time() - start_time

        self.record_audit_step(
            case_id=context.case_id,
            step_name="g1_grading",
            description=f"G1 grade: {g1_report.get('overall_score', 0):.1f}/10 "
                        f"({g1_report.get('overall_grade', 'N/A')}). "
                        f"Filing ready: {g1_report.get('filing_ready', False)}. "
                        f"Bias clean: {bias_report.is_clean}.",
            output_data=g1_report,
            confidence_score=g1_report.get("overall_score", 0) / 10.0,
        )

        self.send_message(
            conversation_id=context.conversation_id,
            to_agent=AgentRole.OVERSEER,
            message_type=AgentMessageType.GRADE_REPORT,
            content={
                "grade_type": "G1",
                "overall_score": g1_report.get("overall_score", 0),
                "grade": g1_report.get("overall_grade", "N/A"),
                "filing_ready": g1_report.get("filing_ready", False),
                "suggestions_count": len(g1_report.get("inline_suggestions", [])),
            },
            summary=f"G1 Score: {g1_report.get('overall_score', 0):.1f}/10 ({g1_report.get('overall_grade', 'N/A')})",
            confidence_score=g1_report.get("overall_score", 0) / 10.0,
            processing_time=elapsed,
        )

        context.metadata["grading_time_seconds"] = round(elapsed, 2)
        return context

    def grade_g2(
        self,
        context: AgentContext,
        edited_narrative: str,
        edit_distance_ratio: float,
        sections_modified: list,
    ) -> dict:
        """
        G2 Grading: Score the analyst-edited narrative.
        Compares with original to measure analyst contribution.
        """
        start_time = time.time()
        logger.info(f"[GRADER] Running G2 grading for conversation {context.conversation_id}")

        # Bias detection on edited version
        bias_report = self.bias_detector.scan_narrative(edited_narrative)

        # Parse edited sections
        edited_sections = self._parse_sections(edited_narrative)
        edited_citations = self._count_citations(edited_narrative)

        # Rule-based grading of edited version
        rule_based_scores = self._rule_based_grading(
            edited_narrative, edited_sections, edited_citations, bias_report
        )

        # LLM-based grading with G2 context
        system_prompt = self.get_system_prompt(
            context.metadata.get("hosting_environment", "on-premises")
        )

        additional_ctx = G2_ADDITIONAL_CONTEXT.format(
            original_narrative=context.narrative_text[:3000],
            edit_distance=edit_distance_ratio,
            sections_modified=", ".join(sections_modified) if sections_modified else "None",
        )

        user_prompt = GRADE_PROMPT.format(
            case_number=context.evidence_package.get("case_number", "N/A"),
            narrative_text=edited_narrative[:6000],
            typology_count=len(context.evidence_package.get("typologies", [])),
            risk_level=context.evidence_package.get("risk_assessment", {}).get("overall_risk", "N/A"),
            citation_count=edited_citations,
            sections=", ".join(edited_sections.keys()),
            additional_context=additional_ctx,
        )

        raw_response = self.generate_with_llm(system_prompt, user_prompt)
        llm_grade = self.parse_json_response(raw_response, fallback={})

        g2_report = self._merge_grades(rule_based_scores, llm_grade)
        g2_report["grade_type"] = "G2"
        g2_report["edit_metrics"] = {
            "edit_distance_ratio": edit_distance_ratio,
            "sections_modified": sections_modified,
            "original_length": len(context.narrative_text),
            "edited_length": len(edited_narrative),
        }
        g2_report["bias_report"] = {
            "is_clean": bias_report.is_clean,
            "total_flags": bias_report.total_flags,
        }

        elapsed = time.time() - start_time

        self.record_audit_step(
            case_id=context.case_id,
            step_name="g2_grading",
            description=f"G2 grade: {g2_report.get('overall_score', 0):.1f}/10. "
                        f"Edit distance: {edit_distance_ratio:.1%}. "
                        f"Sections modified: {len(sections_modified)}.",
            output_data=g2_report,
            confidence_score=g2_report.get("overall_score", 0) / 10.0,
        )

        self.send_message(
            conversation_id=context.conversation_id,
            to_agent=AgentRole.OVERSEER,
            message_type=AgentMessageType.GRADE_REPORT,
            content={
                "grade_type": "G2",
                "overall_score": g2_report.get("overall_score", 0),
                "grade": g2_report.get("overall_grade", "N/A"),
                "edit_distance": edit_distance_ratio,
                "g1_score": context.g1_report.get("overall_score", 0) if context.g1_report else None,
                "score_delta": g2_report.get("overall_score", 0) - (context.g1_report.get("overall_score", 0) if context.g1_report else 0),
            },
            summary=f"G2 Score: {g2_report.get('overall_score', 0):.1f}/10. "
                    f"Delta from G1: {g2_report.get('overall_score', 0) - (context.g1_report.get('overall_score', 0) if context.g1_report else 0):+.1f}",
            processing_time=elapsed,
        )

        return g2_report

    def _rule_based_grading(self, narrative: str, sections: dict, citations, bias_report) -> dict:
        """Deterministic rule-based grading — always runs regardless of LLM."""
        scores = {}

        # 1. Completeness
        present_sections = set(sections.keys()) - {"preamble"}
        required = set(self.REQUIRED_SECTIONS)
        completeness = len(present_sections & required) / max(len(required), 1) * 10
        scores["completeness"] = {
            "score": round(min(completeness, 10), 1),
            "feedback": f"{len(present_sections & required)}/{len(required)} required sections present.",
            "suggestions": [f"Missing: {s}" for s in required - present_sections],
        }

        # 2. Evidence Quality (citation density)
        citation_count = len(citations) if isinstance(citations, dict) else citations
        words = len(narrative.split())
        citations_per_100_words = (citation_count / max(words, 1)) * 100
        evidence_score = min(citations_per_100_words * 5, 10)
        scores["evidence_quality"] = {
            "score": round(evidence_score, 1),
            "feedback": f"{citation_count} citations in {words} words ({citations_per_100_words:.1f} per 100 words).",
            "suggestions": ["Add more inline citations"] if evidence_score < 7 else [],
        }

        # 3. Regulatory Compliance (check for 5W keywords)
        fivew_keywords = ["who", "what", "when", "where", "why", "how"]
        fivew_present = sum(1 for kw in fivew_keywords if kw in narrative.lower())
        reg_score = (fivew_present / len(fivew_keywords)) * 10
        scores["regulatory_compliance"] = {
            "score": round(min(reg_score, 10), 1),
            "feedback": f"{fivew_present}/{len(fivew_keywords)} 5W+H elements addressed.",
            "suggestions": [],
        }

        # 4. Clarity (sentence length, word variety)
        sentences = [s.strip() for s in narrative.split(".") if s.strip()]
        avg_sentence_len = sum(len(s.split()) for s in sentences) / max(len(sentences), 1)
        clarity_score = 8.0  # default good
        if avg_sentence_len > 35:
            clarity_score -= 2  # too verbose
        if avg_sentence_len < 8:
            clarity_score -= 1  # too terse
        if words < 500:
            clarity_score -= 2  # too short
        if words > 2000:
            clarity_score -= 1  # too long
        scores["clarity"] = {
            "score": round(max(min(clarity_score, 10), 1), 1),
            "feedback": f"Avg sentence length: {avg_sentence_len:.0f} words. Total: {words} words.",
            "suggestions": [],
        }

        # 5-6. Placeholders (LLM evaluates better)
        scores["typology_accuracy"] = {"score": 7.0, "feedback": "Pending LLM evaluation.", "suggestions": []}
        scores["risk_consistency"] = {"score": 7.0, "feedback": "Pending LLM evaluation.", "suggestions": []}

        # 7. Bias
        bias_score = 10.0 if bias_report.is_clean else max(10.0 - bias_report.total_flags * 2, 1.0)
        scores["bias_free"] = {
            "score": round(bias_score, 1),
            "feedback": bias_report.overall_assessment,
            "suggestions": bias_report.recommendations if not bias_report.is_clean else [],
        }

        # 8. Actionability
        actionability = min(
            scores["completeness"]["score"],
            scores["evidence_quality"]["score"],
            scores["bias_free"]["score"],
        )
        scores["actionability"] = {
            "score": round(actionability, 1),
            "feedback": "Limited by lowest individual criterion score.",
            "suggestions": [],
        }

        # Overall
        all_scores = [v["score"] for v in scores.values()]
        overall = sum(all_scores) / len(all_scores) if all_scores else 0

        return {
            "overall_score": round(overall, 1),
            "overall_grade": self._score_to_grade(overall),
            "filing_ready": overall >= 7.0 and bias_report.is_clean,
            "criteria": scores,
            "inline_suggestions": [],
            "strengths": [],
            "weaknesses": [],
            "summary": f"Rule-based score: {overall:.1f}/10",
        }

    def _merge_grades(self, rule_based: dict, llm_grade: dict) -> dict:
        """Merge rule-based and LLM-based grades with weighted average."""
        if not llm_grade or not llm_grade.get("criteria"):
            return rule_based

        merged = dict(rule_based)
        llm_criteria = llm_grade.get("criteria", {})

        for criterion_name, rule_score in rule_based.get("criteria", {}).items():
            if criterion_name in llm_criteria:
                llm_score = llm_criteria[criterion_name]
                # Weight: 40% rule-based, 60% LLM for most; flip for bias
                if criterion_name == "bias_free":
                    weight_rule = 0.7  # Trust rule-based more for bias
                else:
                    weight_rule = 0.4
                weight_llm = 1.0 - weight_rule

                merged_score = (
                    rule_score.get("score", 0) * weight_rule +
                    llm_score.get("score", 0) * weight_llm
                )
                merged["criteria"][criterion_name] = {
                    "score": round(merged_score, 1),
                    "feedback": llm_score.get("feedback", rule_score.get("feedback", "")),
                    "suggestions": list(set(
                        rule_score.get("suggestions", []) + llm_score.get("suggestions", [])
                    )),
                }

        # Recalculate overall
        all_scores = [v["score"] for v in merged["criteria"].values()]
        overall = sum(all_scores) / len(all_scores) if all_scores else 0
        merged["overall_score"] = round(overall, 1)
        merged["overall_grade"] = self._score_to_grade(overall)
        merged["filing_ready"] = overall >= 7.0

        # Take inline suggestions from LLM
        merged["inline_suggestions"] = llm_grade.get("inline_suggestions", [])
        merged["strengths"] = llm_grade.get("strengths", rule_based.get("strengths", []))
        merged["weaknesses"] = llm_grade.get("weaknesses", rule_based.get("weaknesses", []))
        merged["summary"] = llm_grade.get("summary", rule_based.get("summary", ""))

        return merged

    def _parse_sections(self, narrative: str) -> dict:
        """Quick section parser for grading."""
        sections = {}
        current = "preamble"
        content = []
        markers = [
            "SUBJECT INFORMATION", "SUSPICIOUS ACTIVITY SUMMARY",
            "RELATIONSHIP TO INSTITUTION", "DESCRIPTION OF SUSPICIOUS ACTIVITY",
            "TYPOLOGY ANALYSIS", "SUPPORTING EVIDENCE", "ACTIONS TAKEN", "CONCLUSION"
        ]
        for line in narrative.split("\n"):
            stripped = line.strip().strip("*#").strip()
            matched = False
            for m in markers:
                if m.lower() in stripped.lower():
                    if content:
                        sections[current] = "\n".join(content).strip()
                    current = m.lower().replace(" ", "_")
                    content = []
                    matched = True
                    break
            if not matched:
                content.append(line)
        if content:
            sections[current] = "\n".join(content).strip()
        return sections

    def _count_citations(self, narrative: str) -> int:
        """Count citations in narrative text."""
        import re
        cite_count = len(re.findall(r'\[CITE:', narrative))
        data_count = len(re.findall(r'\[DATA:', narrative))
        return cite_count + data_count

    @staticmethod
    def _score_to_grade(score: float) -> str:
        if score >= 9.0:
            return "A+"
        elif score >= 8.0:
            return "A"
        elif score >= 7.0:
            return "B"
        elif score >= 6.0:
            return "C"
        elif score >= 5.0:
            return "D"
        return "F"
