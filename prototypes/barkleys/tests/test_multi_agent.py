"""
Tests for v2 Multi-Agent SAR Pipeline

Covers:
  - Agent context flow
  - Grader scoring logic (rule-based)
  - Credit system calculations
  - Profile assignment matching
  - Orchestrator integration (mocked LLM)
"""
import pytest
import uuid
from unittest.mock import MagicMock, patch, PropertyMock
from datetime import datetime, timezone

from sar_engine.agents.base_agent import AgentContext
from sar_engine.agents.grader import GraderAgent
from sar_engine.credit_system import CreditSystem, CREDIT_RULES
from sar_engine.profile_assignment import ProfileAssignmentEngine, SPECIALIZATIONS


# ── Fixtures ──

def make_context(**overrides):
    """Create a test AgentContext with sensible defaults."""
    defaults = {
        "conversation_id": str(uuid.uuid4()),
        "case_id": str(uuid.uuid4()),
        "case_data": {
            "primary_subject": {
                "full_name": "Test Subject",
                "risk_score": 75,
                "customer_type": "individual",
            },
            "transaction_details": [
                {
                    "amount": 50000,
                    "type": "wire_transfer",
                    "date": "2024-01-15",
                    "description": "International wire to offshore entity",
                }
            ],
            "alert_details": [
                {"alert_type": "large_cash", "severity": "High"}
            ],
        },
        "investigation_report": {
            "five_w_analysis": {
                "who": "Test Subject, individual customer",
                "what": "Suspicious wire transfers",
                "when": "January 2024",
                "where": "International transfers to shell companies",
                "why": "Potential layering scheme",
            },
            "risk_assessment": {
                "overall_risk": "HIGH",
                "risk_score": 85,
            },
        },
        "evidence_package": {
            "typologies": [
                {"name": "Layering", "confidence": 0.8},
                {"name": "Structuring", "confidence": 0.6}
            ],
            "sanctions_results": {"status": "clear"},
            "network_analysis": {"centrality": 0.5},
            "risk_assessment": {"overall_risk": "HIGH"},
        },
        "narrative_text": (
            "## SUBJECT INFORMATION\nThe subject, Test Subject, is an individual customer.\n\n"
            "## SUSPICIOUS ACTIVITY SUMMARY\nSuspicious wire transfers totaling $50,000.\n\n"
            "## RELATIONSHIP TO INSTITUTION\nCustomer since 2020.\n\n"
            "## DESCRIPTION OF SUSPICIOUS ACTIVITY\nMultiple international wires. [DATA: amount=$50,000]\n\n"
            "## TYPOLOGY ANALYSIS\nLayering pattern detected.\n\n"
            "## SUPPORTING EVIDENCE\nTransaction records, account statements.\n\n"
            "## ACTIONS TAKEN\nAccount flagged for enhanced monitoring.\n\n"
            "## CONCLUSION\nFiling recommended based on evidence.\n"
        ),
        "narrative_sections": {
            "subject_information": "The subject, Test Subject...",
            "suspicious_activity_summary": "Suspicious wire transfers...",
            "description_of_suspicious_activity": "Multiple international wires...",
            "typology_analysis": "Layering pattern detected.",
            "supporting_evidence": "Transaction records...",
            "actions_taken": "Account flagged...",
            "conclusion": "Filing recommended...",
        },
        "citations": {
            "data_citations": [{"field": "amount", "value": "$50,000"}],
        },
    }
    defaults.update(overrides)
    ctx = AgentContext(
        conversation_id=defaults["conversation_id"],
        case_id=defaults["case_id"],
    )
    ctx.case_data = defaults["case_data"]
    ctx.investigation_report = defaults["investigation_report"]
    ctx.evidence_package = defaults["evidence_package"]
    ctx.narrative_text = defaults["narrative_text"]
    ctx.narrative_sections = defaults["narrative_sections"]
    ctx.citations = defaults["citations"]
    return ctx


# ── Agent Context Tests ──

class TestAgentContext:
    """Test AgentContext data flow."""

    def test_context_initialization(self):
        ctx = AgentContext(conversation_id="conv-1", case_id="case-1")
        assert ctx.conversation_id == "conv-1"
        assert ctx.case_id == "case-1"
        assert ctx.case_data == {}
        assert ctx.narrative_text == ""
        assert ctx.metadata == {}

    def test_context_data_flow(self):
        ctx = make_context()
        assert ctx.case_data["primary_subject"]["full_name"] == "Test Subject"
        assert "five_w_analysis" in ctx.investigation_report
        assert len(ctx.evidence_package["typologies"]) == 2
        assert "SUBJECT INFORMATION" in ctx.narrative_text

    def test_context_metadata(self):
        ctx = AgentContext(conversation_id="c1", case_id="c2")
        ctx.metadata["test_key"] = "test_value"
        assert ctx.metadata["test_key"] == "test_value"


# ── Grader Rule-Based Tests ──

class TestGraderRuleBased:
    """Test grader's deterministic rule-based scoring."""

    def setup_method(self):
        self.db = MagicMock()
        self.grader = GraderAgent(self.db)

    def _make_clean_bias_report(self):
        report = MagicMock()
        report.is_clean = True
        report.total_flags = 0
        report.overall_assessment = "No bias detected"
        report.recommendations = []
        return report

    def _make_biased_report(self):
        report = MagicMock()
        report.is_clean = False
        report.total_flags = 2
        report.overall_assessment = "Bias flags detected"
        report.recommendations = ["Revise language"]
        return report

    def test_rule_based_grading_complete_narrative(self):
        ctx = make_context()
        bias_report = self._make_clean_bias_report()
        scores = self.grader._rule_based_grading(
            ctx.narrative_text, ctx.narrative_sections,
            ctx.citations, bias_report
        )
        assert "criteria" in scores
        assert "completeness" in scores["criteria"]
        assert "evidence_quality" in scores["criteria"]
        assert "clarity" in scores["criteria"]
        assert "bias_free" in scores["criteria"]
        # Complete narrative should score well on completeness
        assert scores["criteria"]["completeness"]["score"] >= 6.0

    def test_rule_based_grading_empty_narrative(self):
        bias_report = self._make_clean_bias_report()
        scores = self.grader._rule_based_grading("", {}, {}, bias_report)
        assert scores["criteria"]["completeness"]["score"] <= 3.0

    def test_rule_based_bias_detection(self):
        biased = "The Middle Eastern subject engaged in suspicious activity"
        bias_report = self._make_biased_report()
        scores = self.grader._rule_based_grading(
            biased, {"preamble": biased}, {}, bias_report
        )
        assert scores["criteria"]["bias_free"]["score"] < 10.0

    def test_grade_letter_mapping(self):
        assert self.grader._score_to_grade(9.5) == "A+"
        assert self.grader._score_to_grade(8.5) == "A"
        assert self.grader._score_to_grade(7.5) == "B"
        assert self.grader._score_to_grade(6.5) == "C"
        assert self.grader._score_to_grade(5.5) == "D"
        assert self.grader._score_to_grade(3.0) == "F"


# ── Credit System Tests ──

class TestCreditSystem:
    """Test credit calculation logic."""

    def setup_method(self):
        self.db = MagicMock()
        # Mock query chaining
        self.db.query.return_value.filter.return_value.first.return_value = None
        self.db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = []

    def test_credit_rules_consistency(self):
        """All credit rules should have required fields."""
        for key, rule in CREDIT_RULES.items():
            assert "credits" in rule, f"Rule {key} missing 'credits'"
            assert "label" in rule, f"Rule {key} missing 'label'"

    def test_g1_brackets(self):
        """Verify G1 score brackets are non-overlapping and ordered."""
        brackets = [
            CREDIT_RULES["g1_excellent"]["min_score"],
            CREDIT_RULES["g1_good"]["min_score"],
            CREDIT_RULES["g1_acceptable"]["min_score"],
            CREDIT_RULES["g1_poor"]["min_score"],
        ]
        assert brackets == sorted(brackets, reverse=True)

    def test_g2_brackets(self):
        """Verify G2 score brackets are non-overlapping and ordered."""
        brackets = [
            CREDIT_RULES["g2_excellent"]["min_score"],
            CREDIT_RULES["g2_good"]["min_score"],
            CREDIT_RULES["g2_acceptable"]["min_score"],
            CREDIT_RULES["g2_poor"]["min_score"],
        ]
        assert brackets == sorted(brackets, reverse=True)

    def test_heavy_edit_penalty_is_negative(self):
        assert CREDIT_RULES["heavy_edit_penalty"]["credits"] < 0

    def test_rework_penalty_is_negative(self):
        assert CREDIT_RULES["rework_penalty"]["credits"] < 0

    def test_get_analyst_balance_empty(self):
        from database.models import AnalystProfile as AP, CreditTransaction as CT
        db = MagicMock()

        # db.query(AnalystProfile).filter(...).first() -> None
        # db.query(CreditTransaction).filter(...).order_by(...).limit(...).all() -> []
        def side_effect(model):
            mock_q = MagicMock()
            if model is AP:
                mock_q.filter.return_value.first.return_value = None
            elif model is CT:
                mock_q.filter.return_value.order_by.return_value.limit.return_value.all.return_value = []
            return mock_q

        db.query.side_effect = side_effect

        cs = CreditSystem(db)
        result = cs.get_analyst_balance("nonexistent")
        assert result["current_balance"] == 0
        assert result["transaction_count"] == 0


# ── Profile Assignment Tests ──

class TestProfileAssignment:
    """Test profile-based assignment logic."""

    def test_specialization_taxonomy_complete(self):
        """All specializations should have keywords and min_role."""
        for name, spec in SPECIALIZATIONS.items():
            assert "keywords" in spec, f"Spec {name} missing keywords"
            assert "min_role" in spec, f"Spec {name} missing min_role"
            assert len(spec["keywords"]) >= 2, f"Spec {name} has too few keywords"

    def test_detect_specializations_trade(self):
        db = MagicMock()
        engine = ProfileAssignmentEngine(db)
        case = MagicMock()
        case.title = "Trade-based money laundering via invoice manipulation"
        case.summary = "Import/export fraud with over-invoicing"
        case.case_data = {}
        specs = engine._detect_specializations(case)
        assert "trade_based_ml" in specs

    def test_detect_specializations_cyber(self):
        db = MagicMock()
        engine = ProfileAssignmentEngine(db)
        case = MagicMock()
        case.title = "Cyber fraud and phishing attack with crypto laundering"
        case.summary = "Online digital schemes"
        case.case_data = {}
        specs = engine._detect_specializations(case)
        assert "cyber_fraud" in specs

    def test_detect_specializations_default(self):
        db = MagicMock()
        engine = ProfileAssignmentEngine(db)
        case = MagicMock()
        case.title = "Generic case"
        case.summary = "Some activity"
        case.case_data = {}
        specs = engine._detect_specializations(case)
        assert "general_aml" in specs

    def test_complexity_estimation(self):
        db = MagicMock()
        engine = ProfileAssignmentEngine(db)
        case = MagicMock()
        case.case_data = {
            "primary_subject": {"risk_score": 90},
            "transaction_details": [{"amount": i * 1000} for i in range(25)],
            "associated_entities": [{"name": f"entity_{i}"} for i in range(6)],
        }
        complexity = engine._estimate_complexity(case)
        assert complexity >= 7.0  # High risk, many txns, many entities

    def test_complexity_low(self):
        db = MagicMock()
        engine = ProfileAssignmentEngine(db)
        case = MagicMock()
        case.case_data = {
            "primary_subject": {"risk_score": 20},
            "transaction_details": [{"amount": 100}],
            "associated_entities": [],
        }
        complexity = engine._estimate_complexity(case)
        assert complexity <= 5.0

    def test_candidate_scoring(self):
        db = MagicMock()
        engine = ProfileAssignmentEngine(db)
        profile = MagicMock()
        profile.specializations = ["trade_based_ml", "general_aml"]
        profile.active_case_count = 2
        profile.max_active_cases = 10
        profile.avg_g2_score = 8.0
        profile.credit_balance = 50

        case = MagicMock()
        score = engine._score_candidate(
            profile, case,
            required_specs=["trade_based_ml"],
            complexity=6.0,
        )
        assert score > 0
        assert score <= 100


# ── Orchestrator Edit Distance Tests ──

class TestOrchestratorUtils:
    """Test orchestrator utility methods."""

    def test_edit_distance_identical(self):
        from sar_engine.multi_agent_orchestrator import MultiAgentOrchestrator
        db = MagicMock()
        orch = MultiAgentOrchestrator(db)
        assert orch._compute_edit_distance("hello world", "hello world") == 0.0

    def test_edit_distance_completely_different(self):
        from sar_engine.multi_agent_orchestrator import MultiAgentOrchestrator
        db = MagicMock()
        orch = MultiAgentOrchestrator(db)
        dist = orch._compute_edit_distance("aaa", "zzz")
        assert dist > 0.5

    def test_edit_distance_empty(self):
        from sar_engine.multi_agent_orchestrator import MultiAgentOrchestrator
        db = MagicMock()
        orch = MultiAgentOrchestrator(db)
        assert orch._compute_edit_distance("", "") == 0.0
        assert orch._compute_edit_distance("something", "") == 1.0

    def test_section_parsing(self):
        from sar_engine.multi_agent_orchestrator import MultiAgentOrchestrator
        db = MagicMock()
        orch = MultiAgentOrchestrator(db)

        text = (
            "## SUBJECT INFORMATION\nJohn Doe\n\n"
            "## SUSPICIOUS ACTIVITY SUMMARY\nWire transfers\n\n"
            "## CONCLUSION\nFiling recommended\n"
        )
        sections = orch._parse_sections(text)
        assert "subject_information" in sections
        assert "suspicious_activity_summary" in sections
        assert "conclusion" in sections
