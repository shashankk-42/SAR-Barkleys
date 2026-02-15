"""
A1: Investigator Agent

The first agent in the pipeline. Responsible for:
  1. Collecting and consolidating all case data
  2. Analyzing patterns using the 5W framework (Who, What, When, Where, Why + How)
  3. Removing false positives with evidence-based reasoning
  4. Retrieving relevant regulatory context via RAG
  5. Packaging everything into a structured evidence package for the Narrator

Uses a smaller model (7B) for fast, thorough investigation.
"""
import json
import time
from typing import Optional
from loguru import logger
from sqlalchemy.orm import Session

from database.models import (
    AgentRole, AgentMessageType, SARCase, Customer, CustomerKYC,
    Account, Transaction, TransactionAlert, SARCaseAlert
)
from sar_engine.agents.base_agent import BaseAgent, AgentContext
from sar_engine.typologies import TYPOLOGIES, match_typologies
from sar_engine.sanctions_screening import SanctionsScreener
from sar_engine.network_analysis import NetworkAnalysisEngine
from sar_engine.typology_intelligence import TypologyIntelligenceEngine


INVESTIGATOR_SYSTEM_PROMPT = """You are an expert AML/BSA investigation agent (Agent A1). Your role is to conduct thorough investigations of suspicious activity cases.

INVESTIGATION FRAMEWORK (5W+H):
You MUST structure your investigation around these questions:
1. WHO — Who is conducting the suspicious activity? Identify all subjects, counterparties, and beneficial owners.
2. WHAT — What instruments, mechanisms, or methods are being used? (wire transfers, cash, crypto, trade, etc.)
3. WHEN — When did the activity occur? Establish a precise timeline of events.
4. WHERE — Where did the activity take place? Identify geographic locations, jurisdictions, and institutions.
5. WHY — Why is this activity suspicious? What makes it inconsistent with expected behavior?
6. HOW — How was the activity conducted? Describe the mechanics and flow of funds.

CRITICAL RULES:
- Base all findings on DATA ONLY. Never speculate beyond evidence.
- Flag false positives explicitly with reasoning for why an alert may not be suspicious.
- For each finding, assign a confidence level: HIGH / MEDIUM / LOW.
- Cite specific transaction IDs, dates, amounts for every claim.
- Consider all possible typologies: layering, structuring, PEP corruption, trade-based ML, etc.
- Be UNBIASED — do not use protected characteristics in analysis.

{hosting_environment_instruction}

Output your investigation as structured JSON."""


INVESTIGATION_PROMPT = """Investigate the following case data and produce a comprehensive investigation report.

CASE: {case_number} — {case_title}

CUSTOMER PROFILE:
{customer_profile}

KYC INFORMATION:
{kyc_data}

ACCOUNTS:
{account_data}

TRANSACTIONS ({txn_count} total):
{transaction_data}

ALERTS ({alert_count} total):
{alert_data}

REGULATORY CONTEXT:
{rag_context}

SIMILAR PAST CASES:
{similar_sars}

Produce your investigation report in this JSON structure:
{{
    "five_w_analysis": {{
        "who": {{
            "subjects": ["list of subjects with identifying details"],
            "counterparties": ["list of counterparties"],
            "relationships": ["described relationships"]
        }},
        "what": {{
            "instruments": ["wire", "cash", etc.],
            "mechanisms": ["description of methods used"],
            "total_suspicious_amount": 0.0
        }},
        "when": {{
            "timeline": [
                {{"date": "YYYY-MM-DD", "event": "description", "transaction_ref": "TXN-XXX"}}
            ],
            "activity_period_start": "YYYY-MM-DD",
            "activity_period_end": "YYYY-MM-DD",
            "pattern_frequency": "daily/weekly/monthly"
        }},
        "where": {{
            "domestic_locations": ["locations"],
            "international_jurisdictions": ["countries"],
            "high_risk_jurisdictions": ["countries that are high-risk"],
            "institutions": ["banks/entities involved"]
        }},
        "why": {{
            "suspicious_indicators": [
                {{"indicator": "description", "evidence": "specific data", "confidence": "HIGH/MEDIUM/LOW"}}
            ],
            "deviations_from_expected": ["how activity differs from KYC profile"],
            "false_positive_assessment": [
                {{"alert_id": "ID", "is_false_positive": true/false, "reasoning": "why"}}
            ]
        }},
        "how": {{
            "fund_flow_description": "narrative of how funds moved",
            "layering_steps": ["step 1", "step 2"],
            "complexity_rating": "simple/moderate/complex/highly_complex"
        }}
    }},
    "matched_typologies": [
        {{"typology": "name", "confidence": 0.0, "evidence": ["supporting data"]}}
    ],
    "risk_assessment": {{
        "overall_risk": "HIGH/MEDIUM/LOW",
        "risk_score": 0.0,
        "justification": "string"
    }},
    "data_gaps": ["missing information that would strengthen the case"],
    "recommendations": ["actions recommended for the narrator agent"]
}}"""


class InvestigatorAgent(BaseAgent):
    """
    A1 Agent: Conducts end-to-end investigation of a case.
    Produces a structured evidence package for the Narrator agent.
    """

    def __init__(self, db: Session, model_override: Optional[str] = None):
        super().__init__(
            db=db,
            role=AgentRole.INVESTIGATOR,
            model_override=model_override or "llama3.1:8b",
        )
        self.sanctions_screener = SanctionsScreener()
        self.network_engine = NetworkAnalysisEngine()
        self.typology_intel = TypologyIntelligenceEngine()

    def get_system_prompt(self, hosting_environment: str = "on-premises") -> str:
        from sar_engine.prompts import HOSTING_ENVIRONMENT_INSTRUCTIONS
        env_instruction = HOSTING_ENVIRONMENT_INSTRUCTIONS.get(
            hosting_environment, HOSTING_ENVIRONMENT_INSTRUCTIONS["on-premises"]
        )
        return INVESTIGATOR_SYSTEM_PROMPT.format(
            hosting_environment_instruction=env_instruction
        )

    def execute(self, context: AgentContext) -> AgentContext:
        """
        Full investigation pipeline:
          1. Collect case data
          2. Run 5W analysis via LLM
          3. Sanctions screening
          4. Network analysis
          5. Typology intelligence
          6. Package evidence
        """
        start_time = time.time()
        case = self.db.query(SARCase).filter(SARCase.id == context.case_id).first()
        if not case:
            raise ValueError(f"Case {context.case_id} not found")

        logger.info(f"[INVESTIGATOR] Starting investigation for case {case.case_number}")

        # ── Step 1: Collect Case Data ──
        case_data = self._collect_case_data(case)
        context.case_data = case_data

        self.record_audit_step(
            case_id=case.id,
            step_name="data_collection",
            description=f"Collected {len(case_data.get('transactions', []))} transactions, "
                        f"{len(case_data.get('alerts', []))} alerts for investigation.",
            output_data={
                "accounts": len(case_data.get("accounts", [])),
                "transactions": len(case_data.get("transactions", [])),
                "alerts": len(case_data.get("alerts", [])),
            },
            confidence_score=1.0,
        )

        self.send_message(
            conversation_id=context.conversation_id,
            to_agent=AgentRole.NARRATOR,
            message_type=AgentMessageType.CASE_DATA,
            content={"case_data_summary": {
                "customer": case_data.get("customer", {}).get("name", "N/A"),
                "transactions": len(case_data.get("transactions", [])),
                "alerts": len(case_data.get("alerts", [])),
            }},
            summary="Case data collected and consolidated.",
        )

        # ── Step 2: 5W Investigation via LLM ──
        investigation_report = self._run_investigation(case, case_data, context)
        context.investigation_report = investigation_report

        # ── Step 3: Sanctions screening ──
        sanctions_result = self._run_sanctions_screening(case, case_data)

        # ── Step 4: Network analysis ──
        network_report = self._run_network_analysis(case, case_data)

        # ── Step 5: Typology intelligence ──
        typology_report = self._run_typology_intelligence(case, case_data, investigation_report)

        # ── Step 6: Package evidence ──
        evidence_package = self._build_evidence_package(
            case, case_data, investigation_report,
            sanctions_result, network_report, typology_report
        )
        context.evidence_package = evidence_package

        elapsed = time.time() - start_time

        self.send_message(
            conversation_id=context.conversation_id,
            to_agent=AgentRole.NARRATOR,
            message_type=AgentMessageType.EVIDENCE_PACKAGE,
            content={"evidence_summary": {
                "findings_count": len(investigation_report.get("five_w_analysis", {}).get("why", {}).get("suspicious_indicators", [])),
                "typologies_matched": len(evidence_package.get("typologies", [])),
                "risk_level": evidence_package.get("risk_assessment", {}).get("overall_risk", "UNKNOWN"),
                "sanctions_status": sanctions_result.get("overall_status", "unknown"),
            }},
            summary=f"Investigation complete. Risk: {evidence_package.get('risk_assessment', {}).get('overall_risk', 'N/A')}. "
                    f"Time: {elapsed:.1f}s.",
            confidence_score=evidence_package.get("risk_assessment", {}).get("risk_score", 0.5),
            processing_time=elapsed,
        )

        self.record_audit_step(
            case_id=case.id,
            step_name="investigation_complete",
            description=f"Investigation completed in {elapsed:.1f}s. "
                        f"Evidence package with {len(evidence_package.get('typologies', []))} typologies.",
            output_data=evidence_package,
            confidence_score=evidence_package.get("risk_assessment", {}).get("risk_score", 0.5),
        )

        context.metadata["investigation_time_seconds"] = round(elapsed, 2)
        return context

    def _collect_case_data(self, case: SARCase) -> dict:
        """Collect and consolidate all case-related data from the database."""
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
        transactions = self.db.query(Transaction).filter(
            (Transaction.sender_account_id.in_(account_ids)) |
            (Transaction.receiver_account_id.in_(account_ids))
        ).order_by(Transaction.transaction_date).all() if account_ids else []

        alert_links = self.db.query(SARCaseAlert).filter(
            SARCaseAlert.case_id == case.id
        ).all()
        alert_ids = [al.alert_id for al in alert_links]
        alerts = self.db.query(TransactionAlert).filter(
            TransactionAlert.id.in_(alert_ids)
        ).all() if alert_ids else []

        return {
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

    def _run_investigation(self, case: SARCase, case_data: dict, context: AgentContext) -> dict:
        """Run the 5W investigation analysis via LLM."""
        rag_context = context.metadata.get("rag_context", "No regulatory context available.")
        similar_sars = context.metadata.get("similar_sars", "No similar SARs available.")

        system_prompt = self.get_system_prompt(case.hosting_environment or "on-premises")
        user_prompt = INVESTIGATION_PROMPT.format(
            case_number=case.case_number,
            case_title=case.title,
            customer_profile=json.dumps(case_data["customer"], indent=2),
            kyc_data=json.dumps(case_data["kyc"], indent=2),
            account_data=json.dumps(case_data["accounts"], indent=2),
            txn_count=len(case_data["transactions"]),
            transaction_data=json.dumps(case_data["transactions"][:30], indent=2),
            alert_count=len(case_data["alerts"]),
            alert_data=json.dumps(case_data["alerts"], indent=2),
            rag_context=rag_context,
            similar_sars=similar_sars,
        )

        raw_response = self.generate_with_llm(system_prompt, user_prompt)
        report = self.parse_json_response(raw_response, fallback=self._build_fallback_investigation(case_data))

        self.record_audit_step(
            case_id=case.id,
            step_name="five_w_analysis",
            description="Completed 5W+H investigation analysis of case data.",
            input_data={"transactions": len(case_data["transactions"]), "alerts": len(case_data["alerts"])},
            output_data={
                "typologies_found": len(report.get("matched_typologies", [])),
                "risk_level": report.get("risk_assessment", {}).get("overall_risk", "UNKNOWN"),
                "indicators": len(report.get("five_w_analysis", {}).get("why", {}).get("suspicious_indicators", [])),
            },
            confidence_score=0.85 if not self.llm.is_fallback else 0.6,
            reasoning_trace=raw_response[:2000] if raw_response else None,
        )

        self.send_message(
            conversation_id=context.conversation_id,
            to_agent=AgentRole.NARRATOR,
            message_type=AgentMessageType.INVESTIGATION_REPORT,
            content={"report_summary": {
                "risk": report.get("risk_assessment", {}).get("overall_risk", "UNKNOWN"),
                "typologies": [t.get("typology", "") for t in report.get("matched_typologies", [])],
                "indicators_count": len(report.get("five_w_analysis", {}).get("why", {}).get("suspicious_indicators", [])),
            }},
            summary="5W investigation report ready.",
            confidence_score=0.85,
        )

        return report

    def _build_fallback_investigation(self, case_data: dict) -> dict:
        """Rule-based fallback when LLM is unavailable."""
        alerts = case_data.get("alerts", [])
        txn_summary = case_data.get("transaction_summary", {})
        customer = case_data.get("customer", {})
        transactions = case_data.get("transactions", [])

        # Build timeline from transactions
        timeline = [
            {"date": t["date"], "event": f"{t['type']} of {t['currency']} {t['amount']:,.2f}", "transaction_ref": t["ref"]}
            for t in transactions[:20]
        ]

        # Identify counterparty countries
        international_countries = list(set(
            t.get("counterparty_country", "") for t in transactions
            if t.get("is_international") and t.get("counterparty_country")
        ))

        # False positive assessment
        fp_assessment = []
        for alert in alerts:
            is_fp = alert.get("severity") in ["low"] and txn_summary.get("total_amount", 0) < 100000
            fp_assessment.append({
                "alert_id": alert.get("id"),
                "is_false_positive": is_fp,
                "reasoning": "Low severity with minimal transaction volume" if is_fp else "Warrants further investigation"
            })

        # Match typologies
        typologies = []
        for alert in alerts:
            alert_type = alert.get("type", "")
            for key, typo in TYPOLOGIES.items():
                if any(indicator.lower() in alert_type.lower() for indicator in [key, typo.get("name", "").lower()]):
                    typologies.append({
                        "typology": typo["name"],
                        "confidence": 0.7,
                        "evidence": [f"Alert: {alert.get('description', '')}"],
                    })

        return {
            "five_w_analysis": {
                "who": {
                    "subjects": [customer.get("name", "N/A")],
                    "counterparties": list(set(t.get("counterparty_name", "N/A") for t in transactions if t.get("counterparty_name"))),
                    "relationships": [],
                },
                "what": {
                    "instruments": list(set(t.get("type", "") for t in transactions)),
                    "mechanisms": [a.get("description", "") for a in alerts],
                    "total_suspicious_amount": txn_summary.get("total_amount", 0),
                },
                "when": {
                    "timeline": timeline,
                    "activity_period_start": txn_summary.get("date_range", {}).get("start"),
                    "activity_period_end": txn_summary.get("date_range", {}).get("end"),
                    "pattern_frequency": "irregular",
                },
                "where": {
                    "domestic_locations": [],
                    "international_jurisdictions": international_countries,
                    "high_risk_jurisdictions": [],
                    "institutions": [],
                },
                "why": {
                    "suspicious_indicators": [
                        {
                            "indicator": a.get("description", "Alert triggered"),
                            "evidence": f"Alert {a.get('id')}: {a.get('rule_name', 'N/A')}",
                            "confidence": "HIGH" if a.get("severity") in ["critical", "high"] else "MEDIUM",
                        }
                        for a in alerts
                    ],
                    "deviations_from_expected": [],
                    "false_positive_assessment": fp_assessment,
                },
                "how": {
                    "fund_flow_description": "Fund movement analysis pending detailed review.",
                    "layering_steps": [],
                    "complexity_rating": "moderate",
                },
            },
            "matched_typologies": typologies,
            "risk_assessment": {
                "overall_risk": "HIGH" if any(a.get("severity") in ["critical", "high"] for a in alerts) else "MEDIUM",
                "risk_score": 0.7,
                "justification": "Based on alerts and transaction patterns.",
            },
            "data_gaps": [],
            "recommendations": ["Generate comprehensive narrative with all identified patterns."],
        }

    def _run_sanctions_screening(self, case: SARCase, case_data: dict) -> dict:
        """Run sanctions screening on entities in the case."""
        try:
            result = self.sanctions_screener.screen_narrative_entities("", case_data)
            self.record_audit_step(
                case_id=case.id,
                step_name="sanctions_screening",
                description=f"Screened {result.get('total_screened', 0)} entities. Status: {result.get('overall_status', 'clear')}.",
                output_data=result,
                confidence_score=1.0 if result.get("overall_status") == "clear" else 0.5,
            )
            return result
        except Exception as e:
            logger.warning(f"[INVESTIGATOR] Sanctions screening failed: {e}")
            return {"overall_status": "error", "flags_count": 0}

    def _run_network_analysis(self, case: SARCase, case_data: dict) -> dict:
        """Run transaction network analysis."""
        try:
            report = self.network_engine.analyze(case_data, case_id=case.id)
            self.record_audit_step(
                case_id=case.id,
                step_name="network_analysis",
                description=f"Network: {report.total_nodes} nodes, {report.total_edges} edges, {report.clusters_found} clusters.",
                output_data={
                    "total_nodes": report.total_nodes,
                    "total_edges": report.total_edges,
                    "clusters": report.clusters_found,
                },
                confidence_score=min(report.network_density + 0.5, 1.0),
            )
            return report.to_dict()
        except Exception as e:
            logger.warning(f"[INVESTIGATOR] Network analysis failed: {e}")
            return {}

    def _run_typology_intelligence(self, case: SARCase, case_data: dict, investigation: dict) -> dict:
        """Run advanced typology intelligence analysis."""
        try:
            report = self.typology_intel.analyze(case_data, case_id=case.id, patterns=investigation)
            self.record_audit_step(
                case_id=case.id,
                step_name="typology_intelligence",
                description=f"Typology intel: {len(report.known_typologies)} known, "
                            f"{len(report.emerging_patterns)} emerging. Risk: {report.overall_risk_score:.2f}.",
                output_data={
                    "risk_score": report.overall_risk_score,
                    "known_typologies": len(report.known_typologies),
                    "emerging_patterns": len(report.emerging_patterns),
                },
                confidence_score=report.overall_risk_score,
            )
            return report.to_dict()
        except Exception as e:
            logger.warning(f"[INVESTIGATOR] Typology intelligence failed: {e}")
            return {}

    def _build_evidence_package(
        self, case, case_data, investigation, sanctions, network, typology_intel
    ) -> dict:
        """
        Build the consolidated evidence package that the Narrator receives.
        This is the 'consolidation file' from the notes.
        """
        five_w = investigation.get("five_w_analysis", {})

        # Deduplicate and rank typologies from multiple sources
        typology_map = {}
        for t in investigation.get("matched_typologies", []):
            key = t.get("typology", "unknown")
            if key not in typology_map or t.get("confidence", 0) > typology_map[key].get("confidence", 0):
                typology_map[key] = t

        return {
            "case_number": case.case_number,
            "case_title": case.title,
            "five_w_analysis": five_w,
            "typologies": list(typology_map.values()),
            "risk_assessment": investigation.get("risk_assessment", {}),
            "sanctions_screening": sanctions,
            "network_analysis": network,
            "typology_intelligence": typology_intel,
            "case_data": case_data,
            "data_gaps": investigation.get("data_gaps", []),
            "recommendations": investigation.get("recommendations", []),
            "false_positive_assessment": five_w.get("why", {}).get("false_positive_assessment", []),
        }
