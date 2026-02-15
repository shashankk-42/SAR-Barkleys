"""
SAR Narrative Generator - Core Engine

Orchestrates the complete SAR narrative generation pipeline:
  1. Data Collection & Consolidation
  2. Pattern Analysis
  3. Typology Matching
  4. RAG Context Retrieval
  5. Narrative Generation (section by section)
  6. Audit Trail Recording

Design Decisions:
  - Section-by-section generation for granular audit trails
  - Each step produces auditable input/output pairs
  - LLM provider is pluggable (Ollama, OpenAI, Bedrock)
  - Generation is synchronous by default (for audit determinism)
"""
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session

from config.settings import get_settings
from database.models import (
    SARCase, SARNarrative, AuditTrailEntry, Customer, CustomerKYC,
    Account, Transaction, TransactionAlert, SARCaseAlert,
    NarrativeStatus, CaseStatus, AuditAction
)
from sar_engine.prompts import (
    get_system_prompt, DATA_ANALYSIS_PROMPT, NARRATIVE_GENERATION_PROMPT,
    AUDIT_REASONING_PROMPT, PROMPT_VERSIONS
)
from sar_engine.typologies import TYPOLOGIES, match_typologies
from sar_engine.confidence import ConfidenceCalibrator
from sar_engine.bias_detection import BiasDetector
from sar_engine.sanctions_screening import SanctionsScreener
from sar_engine.typology_intelligence import TypologyIntelligenceEngine
from sar_engine.hash_integrity import HashIntegrityEngine, IntegrityAction
from sar_engine.network_analysis import NetworkAnalysisEngine
from sar_engine.regulatory_filing import RegulatoryAutoFiler, FilingJurisdiction
from sar_engine.explainability import ExplainabilityEngine
from audit.trail import AuditTrailManager

settings = get_settings()


class LLMClient:
    """
    Abstraction layer for LLM providers.
    Supports Ollama (local), OpenAI, and AWS Bedrock.
    Falls back gracefully if a provider is unavailable.
    """

    def __init__(self):
        self.provider = settings.llm_provider
        self._client = None
        self._initialize()

    def _initialize(self):
        """Initialize the appropriate LLM client."""
        if self.provider == "ollama":
            try:
                import httpx
                # Test connectivity
                response = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=5)
                if response.status_code == 200:
                    logger.info(f"Ollama connected: {settings.ollama_base_url}")
                    self._client = "ollama"
                else:
                    logger.warning("Ollama not available, will use fallback generation")
                    self._client = "fallback"
            except Exception as e:
                logger.warning(f"Ollama connection failed: {e}. Using fallback generation.")
                self._client = "fallback"

        elif self.provider == "openai":
            try:
                from langchain_openai import ChatOpenAI
                self._client = ChatOpenAI(
                    model=settings.openai_model,
                    api_key=settings.openai_api_key,
                    temperature=0.2,  # Low temperature for consistent regulatory text
                    max_tokens=4000,
                )
                logger.info(f"OpenAI client initialized: {settings.openai_model}")
            except Exception as e:
                logger.warning(f"OpenAI init failed: {e}. Using fallback.")
                self._client = "fallback"

        elif self.provider == "bedrock":
            try:
                from langchain_community.chat_models import BedrockChat
                self._client = BedrockChat(
                    model_id=settings.bedrock_model_id,
                    region_name=settings.aws_region,
                    model_kwargs={"temperature": 0.2, "max_tokens": 4000},
                )
                logger.info(f"Bedrock client initialized: {settings.bedrock_model_id}")
            except Exception as e:
                logger.warning(f"Bedrock init failed: {e}. Using fallback.")
                self._client = "fallback"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate text using the configured LLM."""
        if self._client == "ollama":
            return self._generate_ollama(system_prompt, user_prompt)
        elif self._client == "fallback":
            return self._generate_fallback(system_prompt, user_prompt)
        else:
            return self._generate_langchain(system_prompt, user_prompt)

    def _generate_ollama(self, system_prompt: str, user_prompt: str) -> str:
        """Generate via Ollama REST API."""
        import httpx
        payload = {
            "model": settings.ollama_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {"temperature": 0.2, "num_predict": 4000}
        }
        try:
            response = httpx.post(
                f"{settings.ollama_base_url}/api/chat",
                json=payload,
                timeout=300  # 5 min for large models
            )
            result = response.json()
            return result.get("message", {}).get("content", "")
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            return self._generate_fallback(system_prompt, user_prompt)

    def _generate_langchain(self, system_prompt: str, user_prompt: str) -> str:
        """Generate via LangChain (OpenAI/Bedrock)."""
        from langchain_core.messages import SystemMessage, HumanMessage
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response = self._client.invoke(messages)
        return response.content

    def _generate_fallback(self, system_prompt: str, user_prompt: str) -> str:
        """
        Template-based fallback when no LLM is available.
        Produces a structured but less sophisticated narrative.
        This ensures the system NEVER fails to produce output.
        """
        logger.info("Using template-based fallback generation")
        return "[FALLBACK_MODE]"

    @property
    def model_name(self) -> str:
        if self.provider == "ollama":
            return f"ollama/{settings.ollama_model}"
        elif self.provider == "openai":
            return f"openai/{settings.openai_model}"
        elif self.provider == "bedrock":
            return f"bedrock/{settings.bedrock_model_id}"
        return "fallback/template"


class SARNarrativeGenerator:
    """
    Main orchestrator for SAR narrative generation.
    Each method corresponds to a step in the pipeline, and each step
    is recorded in the audit trail.
    """

    def __init__(self, db: Session):
        self.db = db
        self.llm = LLMClient()
        self.audit = AuditTrailManager(db)
        self.confidence = ConfidenceCalibrator()
        self.bias_detector = BiasDetector()
        self.sanctions_screener = SanctionsScreener()
        self.typology_intel = TypologyIntelligenceEngine()
        self.integrity = HashIntegrityEngine()
        self.network_engine = NetworkAnalysisEngine()
        self.regulatory_filer = RegulatoryAutoFiler()
        self.explainability = ExplainabilityEngine()

    def generate_narrative(
        self,
        case_id: str,
        user_id: str,
        rag_context: str = "",
        similar_sars: str = ""
    ) -> dict:
        """
        Full pipeline: data collection → analysis → generation → audit trail.
        Returns the generated narrative and audit trail.
        """
        start_time = time.time()
        step_counter = 0

        # Load case
        case = self.db.query(SARCase).filter(SARCase.id == case_id).first()
        if not case:
            raise ValueError(f"Case {case_id} not found")

        logger.info(f"Starting SAR narrative generation for case {case.case_number}")

        # ──── Step 1: Data Collection ────
        step_counter += 1
        case_data = self._collect_case_data(case, step_counter)

        # ──── Step 2: Pattern Analysis ────
        step_counter += 1
        analysis_results = self._analyze_patterns(case, case_data, rag_context, step_counter)

        # ──── Step 3: Typology Matching ────
        step_counter += 1
        typology_results = self._match_typologies(case, analysis_results, step_counter)

        # ──── Step 4: Generate Narrative ────
        step_counter += 1
        narrative_text, sections = self._generate_narrative_text(
            case, case_data, analysis_results, typology_results,
            rag_context, similar_sars, step_counter
        )

        # ──── Step 5: Record Audit Reasoning ────
        step_counter += 1
        audit_reasoning = self._generate_audit_reasoning(
            case, narrative_text, sections, case_data, step_counter
        )

        # ──── Step 6: Confidence Calibration ────
        step_counter += 1
        generation_method = "fallback" if self.llm._client == "fallback" else "llm"
        confidence_result = self.confidence.calibrate(
            case_data, analysis_results, typology_results, generation_method
        )

        self.audit.record_trail_entry(
            case_id=case.id,
            step_number=step_counter,
            step_name="confidence_calibration",
            description=(
                f"Confidence calibration scored {confidence_result.overall_score:.3f} "
                f"({confidence_result.risk_level}). "
                f"Senior review required: {confidence_result.requires_senior_review}."
            ),
            input_data=confidence_result.breakdown,
            output_data={
                "overall_score": confidence_result.overall_score,
                "risk_level": confidence_result.risk_level,
                "requires_senior_review": confidence_result.requires_senior_review,
                "requires_manual_narrative": confidence_result.requires_manual_narrative,
                "recommendations": confidence_result.recommendations,
            },
            confidence_score=confidence_result.overall_score,
        )

        # ──── Step 7: Bias Detection ────
        step_counter += 1
        bias_report = self.bias_detector.scan_narrative(narrative_text)

        self.audit.record_trail_entry(
            case_id=case.id,
            step_number=step_counter,
            step_name="bias_detection",
            description=(
                f"Bias scan completed: {bias_report.total_flags} flag(s) detected "
                f"({bias_report.high_severity_count} high, "
                f"{bias_report.medium_severity_count} medium, "
                f"{bias_report.low_severity_count} low). "
                f"Assessment: {bias_report.overall_assessment}"
            ),
            output_data={
                "total_flags": bias_report.total_flags,
                "high_severity": bias_report.high_severity_count,
                "medium_severity": bias_report.medium_severity_count,
                "low_severity": bias_report.low_severity_count,
                "is_clean": bias_report.is_clean,
                "flags": bias_report.flags[:10],  # Limit stored flags
                "recommendations": bias_report.recommendations,
            },
            confidence_score=1.0 if bias_report.is_clean else 0.7,
        )

        # ──── Step 8: Sanctions Screening ────
        step_counter += 1
        try:
            sanctions_result = self.sanctions_screener.screen_narrative_entities(
                narrative_text, case_data
            )
            self.audit.record_trail_entry(
                case_id=case.id,
                step_number=step_counter,
                step_name="sanctions_screening",
                description=(
                    f"Screened {sanctions_result.get('total_screened', 0)} entities. "
                    f"Status: {sanctions_result.get('overall_status', 'clear')}. "
                    f"Flags: {sanctions_result.get('flags_count', 0)}."
                ),
                output_data=sanctions_result,
                confidence_score=1.0 if sanctions_result.get("overall_status") == "clear" else 0.5,
            )
        except Exception as e:
            logger.warning(f"Sanctions screening failed: {e}")
            sanctions_result = {"overall_status": "error", "flags_count": 0, "total_screened": 0}

        # ──── Step 9: Typology Intelligence ────
        step_counter += 1
        try:
            typology_intel_report = self.typology_intel.analyze(
                case_data, case_id=case_id, patterns=analysis_results
            )
            self.audit.record_trail_entry(
                case_id=case.id,
                step_number=step_counter,
                step_name="typology_intelligence",
                description=(
                    f"Typology intelligence: {len(typology_intel_report.known_typologies)} typologies, "
                    f"{len(typology_intel_report.geographic_risks)} geo risks, "
                    f"{len(typology_intel_report.temporal_anomalies)} temporal anomalies, "
                    f"{len(typology_intel_report.emerging_patterns)} emerging patterns. "
                    f"Overall risk: {typology_intel_report.overall_risk_score:.2f}"
                ),
                output_data={
                    "overall_risk_score": typology_intel_report.overall_risk_score,
                    "cross_typology_score": typology_intel_report.cross_typology_score,
                    "risk_narrative": typology_intel_report.risk_narrative,
                    "recommendations": typology_intel_report.recommendations,
                },
                confidence_score=typology_intel_report.overall_risk_score,
            )
        except Exception as e:
            logger.warning(f"Typology intelligence failed: {e}")
            typology_intel_report = None

        # ──── Step 10: Network Analysis ────
        step_counter += 1
        try:
            network_report = self.network_engine.analyze(case_data, case_id=case_id)
            self.audit.record_trail_entry(
                case_id=case.id,
                step_number=step_counter,
                step_name="network_analysis",
                description=(
                    f"Network analysis: {network_report.total_nodes} nodes, "
                    f"{network_report.total_edges} edges, "
                    f"{network_report.clusters_found} clusters, "
                    f"{len(network_report.hubs)} hubs, "
                    f"{len(network_report.circular_flows)} circular flows."
                ),
                output_data={
                    "total_nodes": network_report.total_nodes,
                    "total_edges": network_report.total_edges,
                    "clusters": network_report.clusters_found,
                    "hubs": [h.to_dict() for h in network_report.hubs],
                    "circular_flows": [f.to_dict() for f in network_report.circular_flows],
                    "recommendations": network_report.recommendations,
                },
                confidence_score=min(network_report.network_density + 0.5, 1.0),
            )
        except Exception as e:
            logger.warning(f"Network analysis failed: {e}")
            network_report = None

        # ──── Step 11: Hash Integrity Chain ────
        step_counter += 1
        try:
            self.integrity.create_genesis_block(str(case.id), user_id, case_data)
            self.integrity.record_narrative_generation(
                case_id=str(case.id),
                user_id=user_id,
                narrative_text=narrative_text,
                model_used=self.llm.model_name,
                confidence_score=confidence_result.overall_score,
            )
            chain_summary = self.integrity.get_chain_summary(str(case.id))
            verification = self.integrity.verify_chain(str(case.id))
            self.audit.record_trail_entry(
                case_id=case.id,
                step_number=step_counter,
                step_name="hash_integrity",
                description=(
                    f"Integrity chain: {chain_summary.get('total_blocks', 0)} blocks, "
                    f"genesis={chain_summary.get('genesis_hash', 'N/A')}, "
                    f"verification={verification.status.value}"
                ),
                output_data={
                    "chain_summary": chain_summary,
                    "verification_status": verification.status.value,
                    "verified_blocks": verification.verified_blocks,
                },
                confidence_score=1.0 if verification.status.value == "valid" else 0.0,
            )
        except Exception as e:
            logger.warning(f"Hash integrity failed: {e}")
            chain_summary = {}
            verification = None

        # ──── Step 12: Regulatory Filing Prep ────
        step_counter += 1
        try:
            filing = self.regulatory_filer.generate_filing(
                case_data=case_data,
                narrative={"narrative_text": narrative_text, "sections": sections},
                jurisdiction=FilingJurisdiction.INDIA_FIU,
            )
            self.audit.record_trail_entry(
                case_id=case.id,
                step_number=step_counter,
                step_name="regulatory_filing",
                description=(
                    f"Filing prepared for {filing.jurisdiction.value}. "
                    f"Completeness: {filing.completeness_score:.0%}. "
                    f"Status: {filing.status.value}. "
                    f"Deadline: {filing.days_remaining} days remaining."
                ),
                output_data={
                    "filing_id": filing.filing_id,
                    "jurisdiction": filing.jurisdiction.value,
                    "completeness_score": filing.completeness_score,
                    "status": filing.status.value,
                    "days_remaining": filing.days_remaining,
                    "dual_filing_required": filing.dual_filing_required,
                    "dual_jurisdictions": filing.dual_filing_jurisdictions,
                },
                confidence_score=filing.completeness_score,
            )
        except Exception as e:
            logger.warning(f"Regulatory filing prep failed: {e}")
            filing = None

        # ──── Step 13: Explainability Report ────
        step_counter += 1
        try:
            pipeline_result_for_explainability = {
                "patterns": analysis_results,
                "matched_typologies": typology_results,
                "narrative_text": narrative_text,
                "sections": sections,
                "confidence": {
                    "overall_score": confidence_result.overall_score,
                    "risk_level": confidence_result.risk_level,
                    "factors": confidence_result.breakdown,
                },
                "bias_report": {
                    "is_clean": bias_report.is_clean,
                    "flags": bias_report.flags,
                },
            }
            explainability_report = self.explainability.generate_explanation(
                case_data, pipeline_result_for_explainability, case_id=case_id
            )
            self.audit.record_trail_entry(
                case_id=case.id,
                step_number=step_counter,
                step_name="explainability",
                description=(
                    f"Explainability report: {len(explainability_report.evidence_stack)} evidence items, "
                    f"{len(explainability_report.counterfactuals)} counterfactuals, "
                    f"{len(explainability_report.key_findings)} key findings."
                ),
                output_data={
                    "key_findings": explainability_report.key_findings,
                    "evidence_count": len(explainability_report.evidence_stack),
                    "counterfactual_count": len(explainability_report.counterfactuals),
                    "regulatory_mappings_count": len(explainability_report.regulatory_mappings),
                },
                confidence_score=0.95,
            )
        except Exception as e:
            logger.warning(f"Explainability report failed: {e}")
            explainability_report = None

        # ──── Step 14: Save Narrative ────
        generation_time = time.time() - start_time

        # Determine version number
        existing_count = self.db.query(SARNarrative).filter(
            SARNarrative.case_id == case_id
        ).count()

        narrative = SARNarrative(
            id=str(uuid.uuid4()),
            case_id=case_id,
            version=existing_count + 1,
            status=NarrativeStatus.DRAFT,
            narrative_text=narrative_text,
            sections=sections,
            model_used=self.llm.model_name,
            prompt_template_version=PROMPT_VERSIONS["narrative_generation"],
            generation_time_seconds=round(generation_time, 2),
        )
        self.db.add(narrative)

        # Update case status
        case.status = CaseStatus.DRAFT_GENERATED
        case.updated_at = datetime.now(timezone.utc)

        self.db.flush()

        # Log audit
        self.audit.log_action(
            user_id=user_id,
            action=AuditAction.NARRATIVE_GENERATED,
            resource_type="narrative",
            resource_id=narrative.id,
            description=f"Generated SAR narrative v{narrative.version} for case {case.case_number}",
            domain="case"
        )

        self.db.commit()

        logger.info(
            f"Narrative generated for {case.case_number} "
            f"(v{narrative.version}, {generation_time:.1f}s)"
        )

        return {
            "narrative_id": narrative.id,
            "case_number": case.case_number,
            "version": narrative.version,
            "narrative_text": narrative_text,
            "sections": sections,
            "model_used": self.llm.model_name,
            "generation_time_seconds": round(generation_time, 2),
            "audit_trail_steps": step_counter,
            "confidence": {
                "score": confidence_result.overall_score,
                "risk_level": confidence_result.risk_level,
                "requires_senior_review": confidence_result.requires_senior_review,
                "recommendations": confidence_result.recommendations,
            },
            "bias_report": {
                "is_clean": bias_report.is_clean,
                "total_flags": bias_report.total_flags,
                "assessment": bias_report.overall_assessment,
                "recommendations": bias_report.recommendations,
            },
            "sanctions_screening": sanctions_result,
            "typology_intelligence": typology_intel_report.to_dict() if typology_intel_report else None,
            "network_analysis": network_report.to_dict() if network_report else None,
            "hash_integrity": {
                "chain_summary": chain_summary,
                "verification": verification.to_dict() if verification else None,
            },
            "regulatory_filing": filing.to_dict() if filing else None,
            "explainability": explainability_report.to_dict() if explainability_report else None,
        }

    def _collect_case_data(self, case: SARCase, step: int) -> dict:
        """Step 1: Collect and consolidate all case-related data."""
        customer = self.db.query(Customer).filter(
            Customer.id == case.customer_id
        ).first()

        kyc = self.db.query(CustomerKYC).filter(
            CustomerKYC.customer_id == case.customer_id
        ).first() if customer else None

        accounts = self.db.query(Account).filter(
            Account.customer_id == case.customer_id
        ).all() if customer else []

        account_ids = [a.id for a in accounts]

        # Get transactions for these accounts
        transactions = self.db.query(Transaction).filter(
            (Transaction.sender_account_id.in_(account_ids)) |
            (Transaction.receiver_account_id.in_(account_ids))
        ).order_by(Transaction.transaction_date).all() if account_ids else []

        # Get linked alerts
        alert_links = self.db.query(SARCaseAlert).filter(
            SARCaseAlert.case_id == case.id
        ).all()
        alert_ids = [al.alert_id for al in alert_links]
        alerts = self.db.query(TransactionAlert).filter(
            TransactionAlert.id.in_(alert_ids)
        ).all() if alert_ids else []

        # Build consolidated data
        case_data = {
            "customer": {
                "id": customer.customer_id if customer else "N/A",
                "name": f"{customer.first_name} {customer.last_name}" if customer else "N/A",
                "dob": customer.date_of_birth if customer else None,
                "nationality": customer.nationality if customer else None,
                "occupation": customer.occupation if customer else None,
                "risk_rating": customer.risk_rating if customer else None,
                "is_pep": customer.is_pep if customer else False,
                "customer_since": str(customer.customer_since) if customer and customer.customer_since else None,
            },
            "kyc": {
                "id_type": kyc.id_type if kyc else None,
                "address": kyc.address if kyc else None,
                "source_of_funds": kyc.source_of_funds if kyc else None,
                "expected_activity": kyc.expected_activity if kyc else None,
                "kyc_status": kyc.kyc_status if kyc else None,
                "adverse_media_hits": kyc.adverse_media_hits if kyc else 0,
                "sanctions_match": kyc.sanctions_match if kyc else False,
                "notes": kyc.notes if kyc else None,
            },
            "accounts": [
                {
                    "number": a.account_number,
                    "type": a.account_type,
                    "currency": a.currency,
                    "balance": a.balance,
                    "branch": a.branch,
                }
                for a in accounts
            ],
            "transactions": [
                {
                    "ref": t.transaction_ref,
                    "amount": t.amount,
                    "currency": t.currency,
                    "type": t.transaction_type,
                    "date": str(t.transaction_date),
                    "description": t.description,
                    "counterparty_name": t.counterparty_name,
                    "counterparty_country": t.counterparty_country,
                    "is_international": t.is_international,
                    "risk_score": t.risk_score,
                }
                for t in transactions
            ],
            "alerts": [
                {
                    "id": a.alert_id,
                    "type": a.alert_type,
                    "severity": a.severity.value if a.severity else None,
                    "description": a.description,
                    "rule_name": a.rule_name,
                    "details": a.details,
                }
                for a in alerts
            ],
            "transaction_summary": {
                "total_count": len(transactions),
                "total_amount": sum(t.amount for t in transactions),
                "international_count": sum(1 for t in transactions if t.is_international),
                "date_range": {
                    "start": str(transactions[0].transaction_date) if transactions else None,
                    "end": str(transactions[-1].transaction_date) if transactions else None,
                },
                "unique_counterparties": len(set(
                    t.counterparty_name for t in transactions if t.counterparty_name
                )),
            }
        }

        # Record audit trail
        self.audit.record_trail_entry(
            case_id=case.id,
            step_number=step,
            step_name="data_collection",
            description="Collected and consolidated customer, KYC, account, transaction, and alert data for the case.",
            input_data={"case_id": case.id, "customer_id": case.customer_id},
            output_data={
                "accounts_found": len(accounts),
                "transactions_found": len(transactions),
                "alerts_found": len(alerts),
            },
            data_points_used=[
                {"type": "customer", "id": customer.customer_id if customer else "N/A", "field": "profile", "value": "collected"},
                {"type": "transactions", "id": "batch", "field": "count", "value": str(len(transactions))},
                {"type": "alerts", "id": "batch", "field": "count", "value": str(len(alerts))},
            ],
            confidence_score=1.0  # Data collection is deterministic
        )

        return case_data

    def _analyze_patterns(
        self, case: SARCase, case_data: dict, rag_context: str, step: int
    ) -> dict:
        """Step 2: Analyze transaction patterns using the LLM."""
        system_prompt = get_system_prompt(case.hosting_environment or "on-premises")

        user_prompt = DATA_ANALYSIS_PROMPT.format(
            case_summary=case.summary or case.title,
            customer_profile=json.dumps(case_data["customer"], indent=2),
            kyc_data=json.dumps(case_data["kyc"], indent=2),
            account_data=json.dumps(case_data["accounts"], indent=2),
            transaction_data=json.dumps(case_data["transactions"][:30], indent=2),  # Limit for context window
            alert_data=json.dumps(case_data["alerts"], indent=2),
            rag_context=f"REGULATORY CONTEXT:\n{rag_context}" if rag_context else ""
        )

        raw_response = self.llm.generate(system_prompt, user_prompt)

        # Parse the analysis - handle LLM output variations
        analysis = self._parse_analysis_response(raw_response, case_data)

        # Record audit trail
        self.audit.record_trail_entry(
            case_id=case.id,
            step_number=step,
            step_name="pattern_analysis",
            description="LLM analyzed transaction patterns and identified suspicious activity indicators.",
            input_data={
                "transaction_count": len(case_data["transactions"]),
                "alert_count": len(case_data["alerts"]),
                "model": self.llm.model_name,
            },
            output_data=analysis,
            data_points_used=[
                {"type": "transaction", "id": t["ref"], "field": "amount", "value": str(t["amount"])}
                for t in case_data["transactions"][:10]
            ],
            rules_matched=[
                {"rule": p.get("pattern_name", "unknown"), "confidence": 0.8}
                for p in analysis.get("patterns_identified", [])
            ],
            confidence_score=0.85,
            reasoning_trace=raw_response[:2000] if raw_response else None
        )

        return analysis

    def _parse_analysis_response(self, response: str, case_data: dict) -> dict:
        """Parse LLM analysis response, with fallback for malformed output."""
        if response == "[FALLBACK_MODE]" or not response:
            return self._build_fallback_analysis(case_data)

        try:
            # Try to extract JSON from response
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                return json.loads(response[json_start:json_end])
        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM analysis response as JSON, using fallback")

        return self._build_fallback_analysis(case_data)

    def _build_fallback_analysis(self, case_data: dict) -> dict:
        """Build analysis from rule-based heuristics when LLM is unavailable."""
        patterns = []
        alerts = case_data.get("alerts", [])
        txn_summary = case_data.get("transaction_summary", {})

        for alert in alerts:
            alert_type = alert.get("type", "unknown")
            patterns.append({
                "pattern_name": alert_type.replace("_", " ").title(),
                "description": alert.get("description", "Alert triggered by monitoring rules"),
                "supporting_data_points": [
                    f"Alert {alert.get('id')}: {alert.get('rule_name', 'N/A')}",
                    f"Severity: {alert.get('severity', 'N/A')}",
                ],
                "typology_match": self._infer_typology(alert_type),
                "confidence": "HIGH" if alert.get("severity") in ["critical", "high"] else "MEDIUM",
                "risk_level": alert.get("severity", "medium").upper()
            })

        # Add transaction-level patterns
        if txn_summary.get("unique_counterparties", 0) > 10:
            patterns.append({
                "pattern_name": "High Counterparty Diversity",
                "description": f"{txn_summary['unique_counterparties']} unique counterparties detected in the review period",
                "supporting_data_points": [f"Unique counterparties: {txn_summary['unique_counterparties']}"],
                "typology_match": "layering",
                "confidence": "MEDIUM",
                "risk_level": "HIGH"
            })

        if txn_summary.get("international_count", 0) > 0:
            patterns.append({
                "pattern_name": "International Transfer Activity",
                "description": f"{txn_summary['international_count']} international transactions detected",
                "supporting_data_points": [f"International transactions: {txn_summary['international_count']}"],
                "typology_match": "layering",
                "confidence": "MEDIUM",
                "risk_level": "HIGH"
            })

        return {
            "patterns_identified": patterns,
            "risk_assessment": {
                "overall_risk": "HIGH" if any(
                    a.get("severity") in ["critical", "high"] for a in alerts
                ) else "MEDIUM",
                "justification": "Based on triggered alerts, transaction patterns, and customer risk profile"
            },
            "data_gaps": [],
            "recommended_typologies": list(set(
                p["typology_match"] for p in patterns if p.get("typology_match")
            ))
        }

    def _infer_typology(self, alert_type: str) -> str:
        """Map alert types to typology keys."""
        mapping = {
            "rapid_fund_aggregation": "layering",
            "immediate_offshore_transfer": "layering",
            "structuring": "structuring",
            "layering": "layering",
            "pep_unusual_wealth": "pep_corruption",
            "crypto": "crypto_laundering",
            "trade": "trade_based_laundering",
        }
        for key, typology in mapping.items():
            if key in alert_type.lower():
                return typology
        return "layering"  # default

    def _match_typologies(self, case: SARCase, analysis: dict, step: int) -> list:
        """Step 3: Match patterns to known typologies."""
        patterns = analysis.get("patterns_identified", [])
        recommended = analysis.get("recommended_typologies", [])

        matched = []
        for typo_key in recommended:
            if typo_key in TYPOLOGIES:
                typology = TYPOLOGIES[typo_key]
                matched.append({
                    "typology_key": typo_key,
                    "typology_name": typology["name"],
                    "description": typology["description"],
                    "indicators": typology["indicators"],
                    "regulatory_reference": typology["regulatory_reference"],
                    "confidence": 0.85,
                })

        # If no matches from recommendations, try pattern-based matching
        if not matched:
            pattern_objects = [
                {"pattern_type": p.get("typology_match", p.get("pattern_name", "")),
                 "indicators": p.get("supporting_data_points", [])}
                for p in patterns
            ]
            matched = match_typologies(pattern_objects)

        # Record audit trail
        self.audit.record_trail_entry(
            case_id=case.id,
            step_number=step,
            step_name="typology_matching",
            description="Matched identified patterns against known financial crime typologies from regulatory databases.",
            input_data={
                "patterns_count": len(patterns),
                "recommended_typologies": recommended
            },
            output_data={"matched_typologies": [m["typology_name"] for m in matched]},
            rules_matched=[
                {"rule": m["typology_name"], "confidence": m.get("confidence", 0.8)}
                for m in matched
            ],
            confidence_score=0.9 if matched else 0.5
        )

        return matched

    def _generate_narrative_text(
        self, case: SARCase, case_data: dict, analysis: dict,
        typologies: list, rag_context: str, similar_sars: str, step: int
    ) -> tuple[str, dict]:
        """Step 4: Generate the actual SAR narrative text."""
        system_prompt = get_system_prompt(case.hosting_environment or "on-premises")

        # Build transaction summary for the prompt
        txn_summary = case_data.get("transaction_summary", {})
        txn_text = (
            f"Total transactions: {txn_summary.get('total_count', 0)}\n"
            f"Total amount: ₹{txn_summary.get('total_amount', 0):,.2f}\n"
            f"International transactions: {txn_summary.get('international_count', 0)}\n"
            f"Unique counterparties: {txn_summary.get('unique_counterparties', 0)}\n"
            f"Period: {txn_summary.get('date_range', {}).get('start', 'N/A')} to "
            f"{txn_summary.get('date_range', {}).get('end', 'N/A')}"
        )

        user_prompt = NARRATIVE_GENERATION_PROMPT.format(
            case_number=case.case_number,
            case_title=case.title,
            analysis_results=json.dumps(analysis, indent=2),
            customer_profile=json.dumps(case_data["customer"], indent=2),
            transaction_summary=txn_text,
            rag_context=rag_context or "No additional regulatory context available.",
            similar_sars=similar_sars or "No similar SARs available for reference."
        )

        raw_narrative = self.llm.generate(system_prompt, user_prompt)

        # Handle fallback mode
        if raw_narrative == "[FALLBACK_MODE]" or not raw_narrative:
            raw_narrative, sections = self._build_fallback_narrative(
                case, case_data, analysis, typologies
            )
        else:
            sections = self._parse_narrative_sections(raw_narrative)

        # Record audit trail
        self.audit.record_trail_entry(
            case_id=case.id,
            step_number=step,
            step_name="narrative_generation",
            description="Generated SAR narrative text using LLM with structured prompts and case data.",
            input_data={
                "model": self.llm.model_name,
                "prompt_version": PROMPT_VERSIONS["narrative_generation"],
                "analysis_patterns": len(analysis.get("patterns_identified", [])),
                "typologies_matched": len(typologies),
            },
            output_data={
                "narrative_length": len(raw_narrative),
                "sections_count": len(sections),
            },
            data_points_used=[
                {"type": "case", "id": case.case_number, "field": "all_data", "value": "used"},
            ],
            language_justification="Narrative language follows FinCEN SAR filing guidelines with Who/What/When/Where/Why/How structure.",
            confidence_score=0.8 if self.llm._client != "fallback" else 0.6,
            reasoning_trace=f"Model: {self.llm.model_name}, Temperature: 0.2, Prompt version: {PROMPT_VERSIONS['narrative_generation']}"
        )

        return raw_narrative, sections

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

    def _build_fallback_narrative(
        self, case: SARCase, case_data: dict, analysis: dict, typologies: list
    ) -> tuple[str, dict]:
        """Template-based narrative when LLM is unavailable."""
        customer = case_data["customer"]
        kyc = case_data["kyc"]
        txn_summary = case_data["transaction_summary"]
        alerts = case_data["alerts"]

        sections = {}

        # Section 1: Subject Information
        sections["subject_information"] = (
            f"This SAR concerns {customer['name']} (Customer ID: {customer['id']}), "
            f"a {customer.get('nationality', 'N/A')} national, date of birth {customer.get('dob', 'N/A')}. "
            f"The subject's stated occupation is {customer.get('occupation', 'N/A')}. "
            f"[DATA: customer_id={customer['id']}] [DATA: risk_rating={customer.get('risk_rating', 'N/A')}]"
            f"{' The subject is classified as a Politically Exposed Person (PEP).' if customer.get('is_pep') else ''}"
        )

        # Section 2: Suspicious Activity Summary
        alert_descs = "; ".join(a.get("description", "") for a in alerts)
        sections["suspicious_activity_summary"] = (
            f"This report covers suspicious activity identified in case {case.case_number}. "
            f"The activity was detected through {len(alerts)} transaction monitoring alert(s): {alert_descs}. "
            f"The review period encompasses {txn_summary.get('total_count', 0)} transactions totaling "
            f"₹{txn_summary.get('total_amount', 0):,.2f}. "
            f"[DATA: alert_count={len(alerts)}] [DATA: total_amount=₹{txn_summary.get('total_amount', 0):,.2f}]"
        )

        # Section 3: Relationship to Institution
        sections["relationship_to_institution"] = (
            f"{customer['name']} has been a customer of the institution since "
            f"{customer.get('customer_since', 'N/A')}. The customer maintains "
            f"{len(case_data['accounts'])} account(s) with the institution. "
            f"According to KYC records, the expected source of funds is "
            f"'{kyc.get('source_of_funds', 'N/A')}' with expected activity described as "
            f"'{kyc.get('expected_activity', 'N/A')}'. "
            f"The customer's current risk rating is {customer.get('risk_rating', 'N/A').upper()}. "
            f"{'Adverse media screening returned ' + str(kyc.get('adverse_media_hits', 0)) + ' hit(s). ' if kyc.get('adverse_media_hits', 0) > 0 else ''}"
            f"[DATA: customer_since={customer.get('customer_since', 'N/A')}] "
            f"[DATA: source_of_funds={kyc.get('source_of_funds', 'N/A')}]"
        )

        # Section 4: Description of Suspicious Activity
        txn_details = []
        for txn in case_data["transactions"][:15]:
            direction = "received" if txn.get("counterparty_name") else "sent"
            txn_details.append(
                f"  - {txn['date']}: {txn['type'].upper()} of ₹{txn['amount']:,.2f} "
                f"{'from' if direction == 'received' else 'to'} {txn.get('counterparty_name', 'N/A')} "
                f"({txn.get('counterparty_country', 'Domestic')}) [DATA: txn_ref={txn['ref']}]"
            )
        if len(case_data["transactions"]) > 15:
            txn_details.append(f"  ... and {len(case_data['transactions']) - 15} additional transactions")

        sections["description_of_suspicious_activity"] = (
            f"During the review period ({txn_summary.get('date_range', {}).get('start', 'N/A')} to "
            f"{txn_summary.get('date_range', {}).get('end', 'N/A')}), the following suspicious "
            f"transaction activity was identified:\n\n"
            + "\n".join(txn_details) + "\n\n"
            + f"The total volume of {txn_summary.get('total_count', 0)} transactions across "
            f"{txn_summary.get('unique_counterparties', 0)} unique counterparties, including "
            f"{txn_summary.get('international_count', 0)} international transfer(s), "
            f"is inconsistent with the customer's stated expected activity and risk profile. "
            f"[DATA: unique_counterparties={txn_summary.get('unique_counterparties', 0)}] "
            f"[DATA: international_count={txn_summary.get('international_count', 0)}]"
        )

        # Section 5: Typology Analysis
        if typologies:
            typo_text = "\n\n".join(
                f"**{t['typology_name']}** (Confidence: {t.get('confidence', 'N/A')}): "
                f"{t['description']}\n"
                f"Regulatory Reference: {t.get('regulatory_reference', 'N/A')}\n"
                f"Matched Indicators: {', '.join(t.get('indicators', [])[:3])}"
                for t in typologies
            )
        else:
            typo_text = "Pattern analysis is pending further review."

        sections["typology_analysis"] = (
            f"The identified activity patterns map to the following financial crime typologies:\n\n"
            + typo_text
        )

        # Section 6: Supporting Evidence
        evidence_items = []
        for alert in alerts:
            evidence_items.append(
                f"  - Alert {alert['id']} ({alert['severity'].upper()}): {alert['description']} "
                f"[Rule: {alert.get('rule_name', 'N/A')}]"
            )
        evidence_items.append(
            f"  - Customer risk rating: {customer.get('risk_rating', 'N/A').upper()}"
        )
        if customer.get("is_pep"):
            evidence_items.append("  - Subject is classified as a Politically Exposed Person (PEP)")
        if kyc.get("adverse_media_hits", 0) > 0:
            evidence_items.append(
                f"  - Adverse media hits: {kyc['adverse_media_hits']} "
                f"{'— ' + kyc.get('notes', '') if kyc.get('notes') else ''}"
            )

        sections["supporting_evidence"] = (
            "The following evidence supports the filing of this SAR:\n\n"
            + "\n".join(evidence_items)
        )

        # Section 7: Actions Taken
        sections["actions_taken"] = (
            "Upon detection of the suspicious activity, the following actions were taken:\n\n"
            "  1. Transaction monitoring alerts were escalated per institutional procedures.\n"
            "  2. Enhanced due diligence review was initiated for the subject.\n"
            "  3. Transaction activity was consolidated and analyzed for pattern identification.\n"
            "  4. Case was assigned to a compliance analyst for SAR narrative preparation.\n"
            "  5. Account monitoring has been enhanced with lowered alert thresholds.\n"
            f"  6. This SAR filing (Case {case.case_number}) was initiated."
        )

        # Section 8: Conclusion
        patterns = analysis.get("patterns_identified", [])
        pattern_names = [p.get("pattern_name", "Unknown") for p in patterns]
        sections["conclusion"] = (
            f"Based on the analysis of {txn_summary.get('total_count', 0)} transactions, "
            f"{len(alerts)} triggered alerts, and customer due diligence information, "
            f"the institution has determined that the activity of {customer['name']} is "
            f"suspicious and warrants filing of this SAR. "
            f"The identified patterns — {', '.join(pattern_names)} — are consistent with "
            f"{'the matched typologies (' + ', '.join(t['typology_name'] for t in typologies) + ')' if typologies else 'known financial crime indicators'}. "
            f"The activity remains under enhanced monitoring. "
            f"[DATA: risk_assessment={analysis.get('risk_assessment', {}).get('overall_risk', 'HIGH')}]"
        )

        # Combine into full narrative
        full_narrative = ""
        for section_name, content in sections.items():
            header = section_name.replace("_", " ").upper()
            full_narrative += f"\n{'='*60}\n{header}\n{'='*60}\n\n{content}\n"

        return full_narrative, sections

    def _generate_audit_reasoning(
        self, case: SARCase, narrative: str, sections: dict,
        case_data: dict, step: int
    ) -> dict:
        """Step 5: Generate detailed audit reasoning for each narrative section."""
        reasoning = {}

        for section_name, section_content in sections.items():
            if not section_content or len(section_content.strip()) < 10:
                continue

            # For LLM-based reasoning
            if self.llm._client != "fallback":
                system_prompt = get_system_prompt(case.hosting_environment or "on-premises")
                user_prompt = AUDIT_REASONING_PROMPT.format(
                    section_name=section_name,
                    section_content=section_content[:2000],
                    data_points=json.dumps({
                        "customer": case_data["customer"],
                        "alerts": case_data["alerts"],
                        "transaction_summary": case_data["transaction_summary"],
                    }, indent=2)
                )
                try:
                    raw = self.llm.generate(system_prompt, user_prompt)
                    json_start = raw.find("{")
                    json_end = raw.rfind("}") + 1
                    if json_start >= 0:
                        reasoning[section_name] = json.loads(raw[json_start:json_end])
                    else:
                        reasoning[section_name] = {"raw_reasoning": raw[:1000]}
                except Exception as e:
                    logger.warning(f"Audit reasoning generation failed for {section_name}: {e}")
                    reasoning[section_name] = {
                        "section": section_name,
                        "note": "Reasoning generated from template-based rules",
                        "data_sources": list(case_data.keys()),
                    }
            else:
                # Fallback: document data sources used
                reasoning[section_name] = {
                    "section": section_name,
                    "note": "Narrative generated from template-based rules using direct data mapping",
                    "data_sources_used": list(case_data.keys()),
                    "generation_method": "template_fallback",
                }

        # Record audit trail for the reasoning step itself
        self.audit.record_trail_entry(
            case_id=case.id,
            step_number=step,
            step_name="audit_reasoning",
            description="Generated detailed audit reasoning explaining why each narrative section was written as it was.",
            input_data={"sections_analyzed": list(sections.keys())},
            output_data={"reasoning_sections": list(reasoning.keys())},
            language_justification="Each section's language choices are documented with supporting data citations.",
            confidence_score=0.85,
            retrieved_context=reasoning
        )

        return reasoning
