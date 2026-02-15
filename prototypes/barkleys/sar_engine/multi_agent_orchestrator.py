"""
Multi-Agent Orchestrator

Central coordinator that manages the full multi-agent SAR generation pipeline:

  ┌─────────────────────────────────────────────────────┐
  │                   ORCHESTRATOR                       │
  │                                                     │
  │  1. Create AgentConversation                        │
  │  2. Initialize agents with model configs            │
  │  3. Run Investigator (A1) → evidence package        │
  │  4. Run Narrator (A2) → narrative draft             │
  │  5. Run Grader (G1) → pre-edit grade                │
  │  6. Run Overseer → pipeline oversight               │
  │  7. Save narrative + results to database            │
  │  8. Return to analyst for review                    │
  │                                                     │
  │  [After analyst edits]                              │
  │  9. Run Grader (G2) → post-edit grade               │
  │ 10. Update credit system                            │
  │ 11. Finalize conversation                           │
  └─────────────────────────────────────────────────────┘

The orchestrator does NOT contain business logic — it delegates to agents.
It manages state, sequencing, error handling, and persistence.
"""
import uuid
import time
import difflib
from datetime import datetime, timezone
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session

from config.settings import get_settings
from database.models import (
    SARCase, SARNarrative, AgentConversation, InlineSuggestion,
    ConversationStatus, NarrativeStatus, CaseStatus,
    AgentRole, AuditAction
)
from sar_engine.agents.base_agent import AgentContext
from sar_engine.agents.investigator import InvestigatorAgent
from sar_engine.agents.narrator import NarratorAgent
from sar_engine.agents.grader import GraderAgent
from sar_engine.agents.overseer import OverseerAgent
from sar_engine.confidence import ConfidenceCalibrator
from sar_engine.hash_integrity import HashIntegrityEngine, IntegrityAction
from sar_engine.explainability import ExplainabilityEngine
from sar_engine.regulatory_filing import RegulatoryAutoFiler, FilingJurisdiction
from sar_engine.prompts import PROMPT_VERSIONS
from audit.trail import AuditTrailManager
from rag.vector_store import get_vector_store

settings = get_settings()


class MultiAgentOrchestrator:
    """
    Orchestrates the multi-agent SAR generation pipeline.
    Creates and manages agent conversations, delegates to individual agents.
    """

    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditTrailManager(db)
        self.confidence = ConfidenceCalibrator()
        self.integrity = HashIntegrityEngine()
        self.explainability = ExplainabilityEngine()
        self.regulatory_filer = RegulatoryAutoFiler()

    def generate(
        self,
        case_id: str,
        user_id: str,
        investigator_model: Optional[str] = None,
        narrator_model: Optional[str] = None,
        grader_model: Optional[str] = None,
        overseer_model: Optional[str] = None,
    ) -> dict:
        """
        Full multi-agent generation pipeline.

        Returns a comprehensive result dict that includes:
          - Narrative text + sections
          - G1 grading report
          - Inline suggestions
          - Overseer report
          - All timing data
          - Conversation ID for tracking
        """
        total_start = time.time()

        # Validate case
        case = self.db.query(SARCase).filter(SARCase.id == case_id).first()
        if not case:
            raise ValueError(f"Case {case_id} not found")

        logger.info(f"[ORCHESTRATOR] Starting multi-agent pipeline for case {case.case_number}")

        # ── Step 1: Create Agent Conversation ──
        conversation = AgentConversation(
            id=str(uuid.uuid4()),
            case_id=case_id,
            status=ConversationStatus.STARTED,
            investigator_model=investigator_model or settings.ollama_model,
            narrator_model=narrator_model or settings.ollama_model,
            grader_model=grader_model or settings.ollama_model,
            overseer_model=overseer_model or settings.ollama_model,
            initiated_by=user_id,
        )
        self.db.add(conversation)
        self.db.flush()

        # ── Step 2: Initialize Context ──
        context = AgentContext(
            conversation_id=conversation.id,
            case_id=case_id,
        )

        # Retrieve RAG context
        try:
            vector_store = get_vector_store()
            rag_context = vector_store.retrieve_regulatory_context(
                query=case.title or case.summary or "SAR narrative regulatory guidelines"
            )
            similar_sars = vector_store.retrieve_similar_sars(
                query=case.title or case.summary or "money laundering suspicious activity"
            )
        except Exception as e:
            logger.warning(f"[ORCHESTRATOR] RAG retrieval failed: {e}")
            rag_context = ""
            similar_sars = ""

        context.metadata["rag_context"] = rag_context
        context.metadata["similar_sars"] = similar_sars
        context.metadata["hosting_environment"] = case.hosting_environment or "on-premises"

        # ── Step 3: Initialize Agents ──
        investigator = InvestigatorAgent(self.db, model_override=investigator_model)
        narrator = NarratorAgent(self.db, model_override=narrator_model)
        grader = GraderAgent(self.db, model_override=grader_model)
        overseer = OverseerAgent(self.db, model_override=overseer_model)

        try:
            # ── Step 4: Investigation (A1) ──
            conversation.status = ConversationStatus.INVESTIGATING
            self.db.flush()

            context = investigator.execute(context)
            conversation.investigation_report = {
                "risk": context.investigation_report.get("risk_assessment", {}),
                "typologies_count": len(context.evidence_package.get("typologies", [])),
            }
            conversation.investigation_time_seconds = context.metadata.get("investigation_time_seconds")

            # ── Step 5: Narration (A2) ──
            conversation.status = ConversationStatus.DRAFTING
            self.db.flush()

            context = narrator.execute(context)
            conversation.narration_time_seconds = context.metadata.get("narration_time_seconds")

            # ── Step 6: G1 Grading ──
            conversation.status = ConversationStatus.GRADING_G1
            self.db.flush()

            context = grader.grade_g1(context)
            conversation.g1_score = context.g1_report.get("overall_score", 0)
            conversation.g1_report = context.g1_report

            # ── Step 7: Oversight ──
            context = overseer.execute(context)
            conversation.overseer_report = context.overseer_report

            # ── Step 8: Confidence Calibration ──
            generation_method = "multi_agent_llm" if not investigator.llm.is_fallback else "multi_agent_fallback"
            confidence_result = self.confidence.calibrate(
                context.case_data,
                context.investigation_report,
                context.evidence_package.get("typologies", []),
                generation_method,
            )

            # ── Step 9: Hash Integrity ──
            try:
                self.integrity.create_genesis_block(case_id, user_id, context.case_data)
                self.integrity.record_narrative_generation(
                    case_id=case_id,
                    user_id=user_id,
                    narrative_text=context.narrative_text,
                    model_used=f"multi_agent:{narrator.llm.model_name}",
                    confidence_score=confidence_result.overall_score,
                )
            except Exception as e:
                logger.warning(f"[ORCHESTRATOR] Hash integrity failed: {e}")

            # ── Step 10: Regulatory Filing Prep ──
            filing = None
            try:
                filing = self.regulatory_filer.generate_filing(
                    case_data=context.case_data,
                    narrative={"narrative_text": context.narrative_text, "sections": context.narrative_sections},
                    jurisdiction=FilingJurisdiction.INDIA_FIU,
                )
            except Exception as e:
                logger.warning(f"[ORCHESTRATOR] Regulatory filing prep failed: {e}")

            # ── Step 11: Explainability ──
            explainability_report = None
            try:
                pipeline_result = {
                    "patterns": context.investigation_report,
                    "matched_typologies": context.evidence_package.get("typologies", []),
                    "narrative_text": context.narrative_text,
                    "sections": context.narrative_sections,
                    "confidence": {
                        "overall_score": confidence_result.overall_score,
                        "risk_level": confidence_result.risk_level,
                        "factors": confidence_result.breakdown,
                    },
                }
                explainability_report = self.explainability.generate_explanation(
                    context.case_data, pipeline_result, case_id=case_id
                )
            except Exception as e:
                logger.warning(f"[ORCHESTRATOR] Explainability failed: {e}")

            # ── Step 12: Save Narrative ──
            existing_count = self.db.query(SARNarrative).filter(
                SARNarrative.case_id == case_id
            ).count()

            narrative = SARNarrative(
                id=str(uuid.uuid4()),
                case_id=case_id,
                version=existing_count + 1,
                status=NarrativeStatus.DRAFT,
                narrative_text=context.narrative_text,
                sections=context.narrative_sections,
                model_used=f"multi_agent:{narrator.llm.model_name}",
                prompt_template_version=PROMPT_VERSIONS.get("narrative_generation", "v2.0"),
                generation_time_seconds=round(time.time() - total_start, 2),
                generated_by_agent=AgentRole.NARRATOR.value,
                conversation_id=conversation.id,
                generation_mode="v2_multi_agent",
                citations=context.citations,
            )
            self.db.add(narrative)
            self.db.flush()

            conversation.narrative_id = narrative.id
            conversation.pre_edit_narrative = context.narrative_text

            # Save inline suggestions
            for suggestion in context.inline_suggestions:
                inline = InlineSuggestion(
                    id=str(uuid.uuid4()),
                    narrative_id=narrative.id,
                    conversation_id=conversation.id,
                    section_name=suggestion.get("section", "unknown"),
                    target_text=suggestion.get("target_text", ""),
                    suggested_text=suggestion.get("suggested_text", ""),
                    suggestion_type=suggestion.get("suggestion_type", "improvement"),
                    reasoning=suggestion.get("reasoning", ""),
                    citations=suggestion.get("citations"),
                )
                self.db.add(inline)

            # Update case status
            case.status = CaseStatus.DRAFT_GENERATED
            case.updated_at = datetime.now(timezone.utc)

            # Mark conversation ready for analyst
            conversation.status = ConversationStatus.ANALYST_REVIEW
            conversation.total_time_seconds = round(time.time() - total_start, 2)

            # Audit log
            self.audit.log_action(
                user_id=user_id,
                action=AuditAction.NARRATIVE_GENERATED,
                resource_type="narrative",
                resource_id=narrative.id,
                description=f"Multi-agent SAR narrative v{narrative.version} generated for case {case.case_number}. "
                            f"G1: {conversation.g1_score:.1f}/10. "
                            f"Overseer: {context.overseer_report.get('oversight_status', 'N/A')}.",
                domain="case",
            )

            self.db.commit()

            total_time = time.time() - total_start
            logger.info(
                f"[ORCHESTRATOR] Pipeline complete for {case.case_number} "
                f"(v{narrative.version}, {total_time:.1f}s, G1={conversation.g1_score:.1f})"
            )

            return {
                "narrative_id": narrative.id,
                "conversation_id": conversation.id,
                "case_number": case.case_number,
                "version": narrative.version,
                "generation_mode": "v2_multi_agent",
                "narrative_text": context.narrative_text,
                "sections": context.narrative_sections,
                "citations": context.citations,
                "model_used": f"multi_agent:{narrator.llm.model_name}",
                "generation_time_seconds": round(total_time, 2),
                "pipeline_timing": {
                    "investigation": context.metadata.get("investigation_time_seconds", 0),
                    "narration": context.metadata.get("narration_time_seconds", 0),
                    "grading": context.metadata.get("grading_time_seconds", 0),
                    "total": round(total_time, 2),
                },
                "g1_report": context.g1_report,
                "inline_suggestions": context.inline_suggestions,
                "overseer_report": context.overseer_report,
                "confidence": {
                    "score": confidence_result.overall_score,
                    "risk_level": confidence_result.risk_level,
                    "requires_senior_review": confidence_result.requires_senior_review,
                    "recommendations": confidence_result.recommendations,
                },
                "investigation_summary": {
                    "five_w_analysis": context.investigation_report.get("five_w_analysis", {}),
                    "risk_assessment": context.evidence_package.get("risk_assessment", {}),
                    "typologies": context.evidence_package.get("typologies", []),
                    "false_positive_assessment": context.evidence_package.get("false_positive_assessment", []),
                },
                "regulatory_filing": filing.to_dict() if filing else None,
                "explainability": explainability_report.to_dict() if explainability_report else None,
            }

        except Exception as e:
            logger.error(f"[ORCHESTRATOR] Pipeline failed for case {case.case_number}: {e}")
            conversation.status = ConversationStatus.FAILED
            self.db.commit()
            raise

    def process_edit_and_grade_g2(
        self,
        conversation_id: str,
        edited_narrative: str,
        user_id: str,
        edit_summary: str = "",
    ) -> dict:
        """
        Process analyst edits and run G2 grading.

        Called after the analyst reviews and edits the narrative.
        Computes edit distance, runs G2 grading, and updates credits.
        """
        conversation = self.db.query(AgentConversation).filter(
            AgentConversation.id == conversation_id
        ).first()
        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")

        narrative = self.db.query(SARNarrative).filter(
            SARNarrative.id == conversation.narrative_id
        ).first()
        if not narrative:
            raise ValueError("Narrative not found for conversation")

        original = conversation.pre_edit_narrative or narrative.narrative_text

        # Compute edit distance
        edit_distance = self._compute_edit_distance(original, edited_narrative)

        # Find modified sections
        original_sections = self._parse_sections(original)
        edited_sections = self._parse_sections(edited_narrative)
        sections_modified = [
            s for s in edited_sections
            if s in original_sections and edited_sections[s] != original_sections[s]
        ]

        # Update narrative
        narrative.narrative_text = edited_narrative
        narrative.edited_by_id = user_id
        narrative.edited_at = datetime.now(timezone.utc)
        narrative.edit_summary = edit_summary
        narrative.status = NarrativeStatus.UNDER_REVIEW
        narrative.human_edits = {
            "edit_distance_ratio": edit_distance,
            "sections_modified": sections_modified,
            "original_length": len(original),
            "edited_length": len(edited_narrative),
        }

        # Update conversation
        conversation.post_edit_narrative = edited_narrative
        conversation.edit_distance_ratio = edit_distance
        conversation.status = ConversationStatus.GRADING_G2
        self.db.flush()

        # Rebuild context for G2
        context = AgentContext(
            conversation_id=conversation_id,
            case_id=conversation.case_id,
            narrative_text=original,
            narrative_sections=original_sections,
            citations=narrative.citations or {},
            g1_report=conversation.g1_report or {},
            evidence_package=conversation.investigation_report or {},
        )
        context.metadata["hosting_environment"] = "on-premises"

        # Run G2 grading
        grader = GraderAgent(self.db, model_override=conversation.grader_model)
        g2_report = grader.grade_g2(
            context=context,
            edited_narrative=edited_narrative,
            edit_distance_ratio=edit_distance,
            sections_modified=sections_modified,
        )

        # Update conversation with G2 results
        conversation.g2_score = g2_report.get("overall_score", 0)
        conversation.g2_report = g2_report
        conversation.status = ConversationStatus.COMPLETED
        conversation.completed_at = datetime.now(timezone.utc)

        # Audit log
        self.audit.log_action(
            user_id=user_id,
            action=AuditAction.NARRATIVE_EDITED,
            resource_type="narrative",
            resource_id=narrative.id,
            description=(
                f"Narrative edited (v2). Edit distance: {edit_distance:.1%}. "
                f"G2 score: {g2_report.get('overall_score', 0):.1f}/10. "
                f"Sections modified: {len(sections_modified)}."
            ),
            domain="case",
        )

        self.db.commit()

        return {
            "narrative_id": narrative.id,
            "conversation_id": conversation_id,
            "g2_report": g2_report,
            "edit_metrics": {
                "edit_distance_ratio": edit_distance,
                "sections_modified": sections_modified,
                "original_length": len(original),
                "edited_length": len(edited_narrative),
            },
            "g1_score": conversation.g1_score,
            "g2_score": conversation.g2_score,
            "score_delta": (conversation.g2_score or 0) - (conversation.g1_score or 0),
        }

    def _compute_edit_distance(self, original: str, edited: str) -> float:
        """Compute normalized edit distance ratio between two texts."""
        if not original and not edited:
            return 0.0
        if not original or not edited:
            return 1.0

        matcher = difflib.SequenceMatcher(None, original, edited)
        return round(1.0 - matcher.ratio(), 4)

    def _parse_sections(self, narrative: str) -> dict:
        """Quick section parser."""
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
