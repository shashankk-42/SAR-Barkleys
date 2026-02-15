"""
Database Models - Complete Schema for SAR Narrative Generator

Domain Boundaries (for data isolation):
  - Customer Domain: Customer, CustomerKYC
  - Transaction Domain: Account, Transaction, TransactionAlert
  - Case/SAR Domain: SARCase, SARNarrative, SARNarrativeVersion
  - Audit Domain: AuditLog, AuditTrailEntry
  - Auth Domain: User, Role
  - Alert Domain: Alert

Design Decisions:
  - UUIDs as primary keys for horizontal scaling & merge safety
  - Soft deletes via is_active flags (regulatory data must not be destroyed)
  - All timestamps in UTC
  - Domain isolation enforced at query layer via middleware
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Float, Boolean, Integer, DateTime,
    ForeignKey, Enum, JSON, Index, UniqueConstraint
)
from sqlalchemy.orm import DeclarativeBase, relationship
import enum


class Base(DeclarativeBase):
    pass


# ============================================================
# ENUMS
# ============================================================

class UserRole(str, enum.Enum):
    ANALYST = "analyst"
    SENIOR_ANALYST = "senior_analyst"
    COMPLIANCE_OFFICER = "compliance_officer"
    ADMIN = "admin"
    AUDITOR = "auditor"


class CaseStatus(str, enum.Enum):
    NEW = "new"
    IN_REVIEW = "in_review"
    DRAFT_GENERATED = "draft_generated"
    ANALYST_REVIEW = "analyst_review"
    APPROVED = "approved"
    FILED = "filed"
    CLOSED = "closed"


class AlertSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, enum.Enum):
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    INVESTIGATING = "investigating"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class NarrativeStatus(str, enum.Enum):
    DRAFT = "draft"
    UNDER_REVIEW = "under_review"
    REVISION_REQUESTED = "revision_requested"
    APPROVED = "approved"
    FILED = "filed"


class AuditAction(str, enum.Enum):
    NARRATIVE_GENERATED = "narrative_generated"
    NARRATIVE_EDITED = "narrative_edited"
    NARRATIVE_APPROVED = "narrative_approved"
    NARRATIVE_REJECTED = "narrative_rejected"
    CASE_CREATED = "case_created"
    CASE_STATUS_CHANGED = "case_status_changed"
    ALERT_CREATED = "alert_created"
    ALERT_ESCALATED = "alert_escalated"
    DATA_ACCESSED = "data_accessed"
    USER_LOGIN = "user_login"
    USER_ACTION = "user_action"


# ============================================================
# AUTH DOMAIN
# ============================================================

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.ANALYST)
    department = Column(String(100), default="Compliance")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = Column(DateTime, nullable=True)

    # Domain access control - JSON list of allowed domains
    # e.g., ["customer", "transaction", "case"]
    allowed_domains = Column(JSON, default=lambda: ["case"])

    # Relationships
    audit_logs = relationship("AuditLog", back_populates="user")
    assigned_cases = relationship("SARCase", back_populates="assigned_analyst",
                                  foreign_keys="SARCase.assigned_analyst_id")


# ============================================================
# CUSTOMER DOMAIN
# ============================================================

class Customer(Base):
    __tablename__ = "customers"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(50), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    date_of_birth = Column(String(10), nullable=True)  # YYYY-MM-DD
    nationality = Column(String(100), nullable=True)
    occupation = Column(String(200), nullable=True)
    risk_rating = Column(String(20), default="medium")  # low, medium, high
    customer_since = Column(DateTime, nullable=True)
    is_pep = Column(Boolean, default=False)  # Politically Exposed Person
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    kyc = relationship("CustomerKYC", back_populates="customer", uselist=False)
    accounts = relationship("Account", back_populates="customer")

    __table_args__ = (
        Index("idx_customer_risk", "risk_rating"),
    )


class CustomerKYC(Base):
    __tablename__ = "customer_kyc"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String(36), ForeignKey("customers.id"), nullable=False)
    id_type = Column(String(50), nullable=True)  # passport, national_id, etc.
    id_number = Column(String(100), nullable=True)
    id_expiry = Column(String(10), nullable=True)
    address = Column(Text, nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    source_of_funds = Column(String(200), nullable=True)
    expected_activity = Column(Text, nullable=True)
    kyc_status = Column(String(20), default="verified")  # pending, verified, expired
    last_review_date = Column(DateTime, nullable=True)
    next_review_date = Column(DateTime, nullable=True)
    adverse_media_hits = Column(Integer, default=0)
    sanctions_match = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    customer = relationship("Customer", back_populates="kyc")


# ============================================================
# TRANSACTION DOMAIN
# ============================================================

class Account(Base):
    __tablename__ = "accounts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_number = Column(String(50), unique=True, nullable=False, index=True)
    customer_id = Column(String(36), ForeignKey("customers.id"), nullable=False)
    account_type = Column(String(50), nullable=False)  # savings, current, etc.
    currency = Column(String(3), default="INR")
    balance = Column(Float, default=0.0)
    opened_date = Column(DateTime, nullable=True)
    status = Column(String(20), default="active")
    branch = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    customer = relationship("Customer", back_populates="accounts")
    transactions_sent = relationship(
        "Transaction", back_populates="sender_account",
        foreign_keys="Transaction.sender_account_id"
    )
    transactions_received = relationship(
        "Transaction", back_populates="receiver_account",
        foreign_keys="Transaction.receiver_account_id"
    )


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_ref = Column(String(50), unique=True, nullable=False, index=True)
    sender_account_id = Column(String(36), ForeignKey("accounts.id"), nullable=True)
    receiver_account_id = Column(String(36), ForeignKey("accounts.id"), nullable=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="INR")
    transaction_type = Column(String(50), nullable=False)  # wire, cash, ach, etc.
    transaction_date = Column(DateTime, nullable=False)
    description = Column(Text, nullable=True)
    counterparty_name = Column(String(200), nullable=True)
    counterparty_account = Column(String(100), nullable=True)
    counterparty_bank = Column(String(200), nullable=True)
    counterparty_country = Column(String(100), nullable=True)
    is_international = Column(Boolean, default=False)
    risk_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    sender_account = relationship("Account", back_populates="transactions_sent",
                                   foreign_keys=[sender_account_id])
    receiver_account = relationship("Account", back_populates="transactions_received",
                                     foreign_keys=[receiver_account_id])
    alerts = relationship("TransactionAlert", back_populates="transaction")

    __table_args__ = (
        Index("idx_txn_date", "transaction_date"),
        Index("idx_txn_amount", "amount"),
    )


class TransactionAlert(Base):
    """Alerts generated by transaction monitoring systems."""
    __tablename__ = "transaction_alerts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    alert_id = Column(String(50), unique=True, nullable=False, index=True)
    transaction_id = Column(String(36), ForeignKey("transactions.id"), nullable=True)
    customer_id = Column(String(36), ForeignKey("customers.id"), nullable=True)
    alert_type = Column(String(100), nullable=False)
    # e.g., "structuring", "rapid_movement", "high_risk_jurisdiction"
    rule_name = Column(String(200), nullable=True)
    rule_id = Column(String(50), nullable=True)
    severity = Column(Enum(AlertSeverity), default=AlertSeverity.MEDIUM)
    status = Column(Enum(AlertStatus), default=AlertStatus.NEW)
    description = Column(Text, nullable=True)
    triggered_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    details = Column(JSON, nullable=True)  # Flexible alert payload
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    transaction = relationship("Transaction", back_populates="alerts")
    case_links = relationship("SARCaseAlert", back_populates="alert")

    __table_args__ = (
        Index("idx_alert_severity", "severity"),
        Index("idx_alert_status", "status"),
    )


# ============================================================
# CASE / SAR DOMAIN
# ============================================================

class SARCase(Base):
    """A SAR investigation case linking alerts, customer data, and narratives."""
    __tablename__ = "sar_cases"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_number = Column(String(50), unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    status = Column(Enum(CaseStatus), default=CaseStatus.NEW)
    priority = Column(Enum(AlertSeverity), default=AlertSeverity.MEDIUM)
    customer_id = Column(String(36), ForeignKey("customers.id"), nullable=True)
    assigned_analyst_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    summary = Column(Text, nullable=True)
    filing_deadline = Column(DateTime, nullable=True)

    # Aggregated data snapshot used for narrative generation
    case_data_snapshot = Column(JSON, nullable=True)

    # Multi-agent assignment metadata
    assignment_method = Column(String(50), nullable=True)  # "manual", "profile_based", "round_robin"
    case_complexity_score = Column(Float, nullable=True)   # 0-1 difficulty rating
    required_specializations = Column(JSON, nullable=True) # e.g., ["layering", "pep"]

    # Hosting environment context
    hosting_environment = Column(String(50), default="on-premises")
    # e.g., "on-premises", "aws", "azure", "multi-cloud"

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    assigned_analyst = relationship("User", back_populates="assigned_cases",
                                     foreign_keys=[assigned_analyst_id])
    narratives = relationship("SARNarrative", back_populates="case",
                               order_by="SARNarrative.created_at.desc()")
    alert_links = relationship("SARCaseAlert", back_populates="case")
    audit_entries = relationship("AuditTrailEntry", back_populates="case",
                                  order_by="AuditTrailEntry.created_at")

    __table_args__ = (
        Index("idx_case_status", "status"),
    )


class SARCaseAlert(Base):
    """Many-to-many: links alerts to cases."""
    __tablename__ = "sar_case_alerts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id = Column(String(36), ForeignKey("sar_cases.id"), nullable=False)
    alert_id = Column(String(36), ForeignKey("transaction_alerts.id"), nullable=False)
    added_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    case = relationship("SARCase", back_populates="alert_links")
    alert = relationship("TransactionAlert", back_populates="case_links")

    __table_args__ = (
        UniqueConstraint("case_id", "alert_id", name="uq_case_alert"),
    )


class SARNarrative(Base):
    """Generated SAR narrative document."""
    __tablename__ = "sar_narratives"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id = Column(String(36), ForeignKey("sar_cases.id"), nullable=False)
    version = Column(Integer, default=1)
    status = Column(Enum(NarrativeStatus), default=NarrativeStatus.DRAFT)

    # The actual narrative text
    narrative_text = Column(Text, nullable=False)

    # Structured sections (JSON of section_name -> text)
    sections = Column(JSON, nullable=True)

    # Generation metadata
    model_used = Column(String(100), nullable=True)
    prompt_template_version = Column(String(20), nullable=True)
    generation_time_seconds = Column(Float, nullable=True)
    token_count = Column(Integer, nullable=True)

    # Multi-agent generation metadata (v2)
    generated_by_agent = Column(String(50), nullable=True)        # AgentRole value
    conversation_id = Column(String(36), nullable=True)           # Link to AgentConversation
    generation_mode = Column(String(20), default="v1")            # "v1" or "v2_multi_agent"
    citations = Column(JSON, nullable=True)                       # Inline citation mappings
    # e.g., {"sentence_hash": {"data_type": "transaction", "ref": "TXN-001", "field": "amount"}}

    # Human editing tracking
    edited_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    edited_at = Column(DateTime, nullable=True)
    edit_summary = Column(Text, nullable=True)
    human_edits = Column(JSON, nullable=True)  # diff of changes

    # Approval
    approved_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    case = relationship("SARCase", back_populates="narratives")

    __table_args__ = (
        UniqueConstraint("case_id", "version", name="uq_case_version"),
        Index("idx_narrative_status", "status"),
    )


# ============================================================
# AUDIT DOMAIN
# ============================================================

class AuditLog(Base):
    """
    System-wide audit log for all user actions.
    This is the regulatory-grade immutable record.
    """
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    action = Column(Enum(AuditAction), nullable=False)
    resource_type = Column(String(50), nullable=True)  # case, narrative, alert, etc.
    resource_id = Column(String(36), nullable=True)
    description = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)

    # Domain boundary tracking
    domain = Column(String(50), nullable=True)  # customer, transaction, case, etc.

    # Before/after state for change tracking
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_action", "action"),
        Index("idx_audit_resource", "resource_type", "resource_id"),
        Index("idx_audit_created", "created_at"),
        Index("idx_audit_domain", "domain"),
    )


class AuditTrailEntry(Base):
    """
    SAR-specific audit trail: explains WHY the AI wrote what it wrote.
    Each entry is a reasoning step in the narrative generation process.

    This is the core of the explainability system. Regulators review these
    entries to understand the AI's decision-making process.
    """
    __tablename__ = "audit_trail_entries"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id = Column(String(36), ForeignKey("sar_cases.id"), nullable=False)
    narrative_id = Column(String(36), ForeignKey("sar_narratives.id"), nullable=True)

    # Step tracking
    step_number = Column(Integer, nullable=False)
    step_name = Column(String(200), nullable=False)
    # e.g., "data_collection", "pattern_analysis", "typology_matching",
    #        "narrative_section_generation", "risk_assessment"

    # What happened
    description = Column(Text, nullable=False)

    # Input to this step
    input_data = Column(JSON, nullable=True)

    # Output / decision made
    output_data = Column(JSON, nullable=True)

    # Which data points influenced this decision
    data_points_used = Column(JSON, nullable=True)
    # e.g., [{"type": "transaction", "id": "TXN-001", "field": "amount", "value": 5000000}]

    # Rules/patterns matched
    rules_matched = Column(JSON, nullable=True)
    # e.g., [{"rule": "rapid_fund_movement", "confidence": 0.92}]

    # Why specific language was chosen
    language_justification = Column(Text, nullable=True)

    # RAG context retrieved (which templates/guidelines influenced output)
    retrieved_context = Column(JSON, nullable=True)

    # Confidence score for this step
    confidence_score = Column(Float, nullable=True)

    # LLM reasoning trace
    reasoning_trace = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    case = relationship("SARCase", back_populates="audit_entries")

    __table_args__ = (
        Index("idx_trail_case", "case_id"),
        Index("idx_trail_step", "step_number"),
    )


# ============================================================
# ALERT DOMAIN (System Alerts - not transaction alerts)
# ============================================================

class SystemAlert(Base):
    """System-level alerts for compliance officers and admins."""
    __tablename__ = "system_alerts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    alert_type = Column(String(100), nullable=False)
    # e.g., "deadline_approaching", "high_risk_case", "model_confidence_low"
    severity = Column(Enum(AlertSeverity), default=AlertSeverity.MEDIUM)
    title = Column(String(500), nullable=False)
    message = Column(Text, nullable=False)
    related_case_id = Column(String(36), ForeignKey("sar_cases.id"), nullable=True)
    target_user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    target_role = Column(Enum(UserRole), nullable=True)
    is_read = Column(Boolean, default=False)
    is_dismissed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_sysalert_type", "alert_type"),
        Index("idx_sysalert_user", "target_user_id"),
    )


# ============================================================
# MULTI-AGENT DOMAIN (v2)
# ============================================================

class AgentRole(str, enum.Enum):
    """Roles for AI agents in the multi-agent pipeline."""
    INVESTIGATOR = "investigator"       # A1: Data collection + investigation + 5W analysis
    NARRATOR = "narrator"               # A2: Narrative generation from consolidated evidence
    GRADER = "grader"                   # Grades narrative quality (G1 & G2)
    OVERSEER = "overseer"               # Monitors all agents + audit logs


class AgentMessageType(str, enum.Enum):
    """Types of messages exchanged between agents."""
    CASE_DATA = "case_data"
    INVESTIGATION_REPORT = "investigation_report"
    EVIDENCE_PACKAGE = "evidence_package"
    NARRATIVE_DRAFT = "narrative_draft"
    GRADE_REPORT = "grade_report"
    REVISION_REQUEST = "revision_request"
    OVERSIGHT_REPORT = "oversight_report"
    INLINE_SUGGESTION = "inline_suggestion"
    FINAL_APPROVAL = "final_approval"


class ConversationStatus(str, enum.Enum):
    """Status of a multi-agent conversation/session."""
    STARTED = "started"
    INVESTIGATING = "investigating"
    DRAFTING = "drafting"
    GRADING_G1 = "grading_g1"
    ANALYST_REVIEW = "analyst_review"
    GRADING_G2 = "grading_g2"
    COMPLETED = "completed"
    FAILED = "failed"


class CreditActionType(str, enum.Enum):
    """Types of credit-affecting actions."""
    CASE_COMPLETED = "case_completed"
    QUALITY_BONUS = "quality_bonus"
    SPEED_BONUS = "speed_bonus"
    G1_SCORE = "g1_score"
    G2_SCORE = "g2_score"
    MINIMAL_EDITS_BONUS = "minimal_edits_bonus"
    EXCESSIVE_EDITS_PENALTY = "excessive_edits_penalty"
    REGULATORY_FEEDBACK = "regulatory_feedback"


class AnalystProfile(Base):
    """
    Analyst skill profile for intelligent case assignment.
    Tracks expertise, workload, performance, and credit balance.
    """
    __tablename__ = "analyst_profiles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)

    # Skill & expertise
    skill_level = Column(Integer, default=1)  # 1-5 scale
    specializations = Column(JSON, default=lambda: [])
    # e.g., ["layering", "structuring", "trade_based", "pep_corruption"]
    certifications = Column(JSON, default=lambda: [])
    # e.g., ["CAMS", "CFE", "ACAMS"]

    # Workload
    max_concurrent_cases = Column(Integer, default=5)
    current_active_cases = Column(Integer, default=0)

    # Performance metrics
    total_cases_completed = Column(Integer, default=0)
    avg_g1_score = Column(Float, default=0.0)   # Average AI grading score (pre-edit)
    avg_g2_score = Column(Float, default=0.0)   # Average AI grading score (post-edit)
    avg_edit_ratio = Column(Float, default=0.0)  # How much analysts change AI drafts (0-1)
    avg_turnaround_hours = Column(Float, default=0.0)
    regulatory_feedback_score = Column(Float, default=0.0)  # Feedback from filed SARs

    # Credit system
    credit_balance = Column(Float, default=100.0)
    total_credits_earned = Column(Float, default=0.0)
    total_credits_spent = Column(Float, default=0.0)

    # Availability
    is_available = Column(Boolean, default=True)
    last_case_assigned_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", backref="analyst_profile", uselist=False)

    __table_args__ = (
        Index("idx_profile_skill", "skill_level"),
        Index("idx_profile_available", "is_available"),
    )


class AgentConversation(Base):
    """
    A multi-agent session for generating a SAR narrative.
    Tracks the full conversation between A1, A2, Grader, and Overseer.
    """
    __tablename__ = "agent_conversations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id = Column(String(36), ForeignKey("sar_cases.id"), nullable=False)
    narrative_id = Column(String(36), ForeignKey("sar_narratives.id"), nullable=True)
    status = Column(Enum(ConversationStatus), default=ConversationStatus.STARTED)

    # Agent configuration used in this conversation
    investigator_model = Column(String(100), nullable=True)  # e.g., "llama3.1:7b"
    narrator_model = Column(String(100), nullable=True)      # e.g., "llama3.1:13b"
    grader_model = Column(String(100), nullable=True)        # e.g., "llama3.1:7b"
    overseer_model = Column(String(100), nullable=True)      # e.g., "llama3.1:11b"

    # Results
    investigation_report = Column(JSON, nullable=True)
    evidence_package = Column(JSON, nullable=True)
    g1_score = Column(Float, nullable=True)     # Pre-human-edit grade
    g1_report = Column(JSON, nullable=True)
    g2_score = Column(Float, nullable=True)     # Post-human-edit grade
    g2_report = Column(JSON, nullable=True)
    overseer_report = Column(JSON, nullable=True)

    # Timing
    investigation_time_seconds = Column(Float, nullable=True)
    narration_time_seconds = Column(Float, nullable=True)
    grading_time_seconds = Column(Float, nullable=True)
    total_time_seconds = Column(Float, nullable=True)

    # Human edit tracking (for G2 scoring)
    pre_edit_narrative = Column(Text, nullable=True)
    post_edit_narrative = Column(Text, nullable=True)
    edit_distance_ratio = Column(Float, nullable=True)  # 0 = no edits, 1 = complete rewrite

    initiated_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)

    case = relationship("SARCase", backref="agent_conversations")
    messages = relationship("AgentMessage", back_populates="conversation",
                            order_by="AgentMessage.created_at")

    __table_args__ = (
        Index("idx_conv_case", "case_id"),
        Index("idx_conv_status", "status"),
    )


class AgentMessage(Base):
    """
    Individual message in an agent conversation.
    Forms the communication log between agents.
    """
    __tablename__ = "agent_messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(String(36), ForeignKey("agent_conversations.id"), nullable=False)

    # Who sent & who receives
    from_agent = Column(Enum(AgentRole), nullable=False)
    to_agent = Column(Enum(AgentRole), nullable=True)  # None = broadcast

    message_type = Column(Enum(AgentMessageType), nullable=False)
    content = Column(JSON, nullable=False)   # Structured message payload
    summary = Column(Text, nullable=True)    # Human-readable summary

    # For tracing
    step_number = Column(Integer, nullable=True)
    confidence_score = Column(Float, nullable=True)
    processing_time_seconds = Column(Float, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    conversation = relationship("AgentConversation", back_populates="messages")

    __table_args__ = (
        Index("idx_msg_conv", "conversation_id"),
        Index("idx_msg_type", "message_type"),
    )


class CreditTransaction(Base):
    """
    Credit ledger for analyst performance tracking.
    Every credit change is recorded as an immutable transaction.
    """
    __tablename__ = "credit_transactions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    case_id = Column(String(36), ForeignKey("sar_cases.id"), nullable=True)
    conversation_id = Column(String(36), ForeignKey("agent_conversations.id"), nullable=True)

    action_type = Column(Enum(CreditActionType), nullable=False)
    credits = Column(Float, nullable=False)      # Positive = earned, negative = spent
    balance_after = Column(Float, nullable=False)
    description = Column(Text, nullable=True)

    # Score context
    g1_score = Column(Float, nullable=True)
    g2_score = Column(Float, nullable=True)
    edit_distance = Column(Float, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_credit_user", "user_id"),
        Index("idx_credit_action", "action_type"),
    )


class InlineSuggestion(Base):
    """
    AI-generated inline suggestions for narrative editing.
    When an analyst is reviewing/editing, the system suggests improvements
    with citations and evidence links.
    """
    __tablename__ = "inline_suggestions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    narrative_id = Column(String(36), ForeignKey("sar_narratives.id"), nullable=False)
    conversation_id = Column(String(36), ForeignKey("agent_conversations.id"), nullable=True)

    # What section & position
    section_name = Column(String(100), nullable=False)
    target_text = Column(Text, nullable=True)      # The text being targeted
    suggested_text = Column(Text, nullable=False)   # Replacement suggestion
    suggestion_type = Column(String(50), nullable=False)
    # e.g., "citation_needed", "stronger_evidence", "regulatory_language", "clarity"

    # Evidence & citations
    citations = Column(JSON, nullable=True)
    # e.g., [{"type": "transaction", "ref": "TXN-001", "field": "amount", "value": 50000}]
    evidence_references = Column(JSON, nullable=True)
    reasoning = Column(Text, nullable=True)

    # Status
    is_accepted = Column(Boolean, nullable=True)  # None = pending, True = accepted, False = rejected
    accepted_at = Column(DateTime, nullable=True)
    accepted_by_id = Column(String(36), ForeignKey("users.id"), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_suggestion_narrative", "narrative_id"),
        Index("idx_suggestion_section", "section_name"),
    )
