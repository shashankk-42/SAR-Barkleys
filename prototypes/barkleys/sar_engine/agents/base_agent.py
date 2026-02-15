"""
Base Agent - Abstract foundation for all multi-agent participants.

Each agent:
  - Has a defined role (AgentRole)
  - Communicates via structured AgentMessage records
  - Has access to its own LLM client (potentially different models)
  - Records every action in the audit trail
  - Can read/write to the agent conversation
"""
import uuid
import time
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Any
from loguru import logger
from sqlalchemy.orm import Session

from config.settings import get_settings
from database.models import (
    AgentRole, AgentMessageType, AgentConversation, AgentMessage,
    AuditTrailEntry, SARCase
)
from audit.trail import AuditTrailManager

settings = get_settings()


@dataclass
class AgentContext:
    """
    Shared context passed between agents during a conversation.
    This is the message envelope — agents communicate through this.
    """
    conversation_id: str
    case_id: str
    case_data: dict = field(default_factory=dict)
    investigation_report: dict = field(default_factory=dict)
    evidence_package: dict = field(default_factory=dict)
    narrative_text: str = ""
    narrative_sections: dict = field(default_factory=dict)
    citations: dict = field(default_factory=dict)
    g1_report: dict = field(default_factory=dict)
    g2_report: dict = field(default_factory=dict)
    overseer_report: dict = field(default_factory=dict)
    inline_suggestions: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


class LLMClientForAgent:
    """
    LLM client tailored for a specific agent.
    Each agent can use a different model (e.g., 7B for investigation, 13B for narration).
    """

    def __init__(self, model_override: Optional[str] = None):
        self.provider = settings.llm_provider
        self.model = model_override or settings.ollama_model
        self._client = None
        self._initialize()

    def _initialize(self):
        """Initialize the appropriate LLM client."""
        if self.provider == "ollama":
            try:
                import httpx
                response = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=5)
                if response.status_code == 200:
                    logger.info(f"Agent LLM connected: ollama/{self.model}")
                    self._client = "ollama"
                else:
                    self._client = "fallback"
            except Exception:
                self._client = "fallback"
        elif self.provider == "openai":
            try:
                from langchain_openai import ChatOpenAI
                self._client = ChatOpenAI(
                    model=self.model if self.model != settings.ollama_model else settings.openai_model,
                    api_key=settings.openai_api_key,
                    temperature=0.2,
                    max_tokens=4000,
                )
            except Exception:
                self._client = "fallback"
        elif self.provider == "bedrock":
            try:
                from langchain_community.chat_models import BedrockChat
                self._client = BedrockChat(
                    model_id=settings.bedrock_model_id,
                    region_name=settings.aws_region,
                    model_kwargs={"temperature": 0.2, "max_tokens": 4000},
                )
            except Exception:
                self._client = "fallback"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate text using the configured LLM."""
        if self._client == "ollama":
            return self._generate_ollama(system_prompt, user_prompt)
        elif self._client == "fallback":
            return "[FALLBACK_MODE]"
        else:
            return self._generate_langchain(system_prompt, user_prompt)

    def _generate_ollama(self, system_prompt: str, user_prompt: str) -> str:
        import httpx
        payload = {
            "model": self.model,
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
                timeout=300,
            )
            result = response.json()
            return result.get("message", {}).get("content", "")
        except Exception as e:
            logger.error(f"Ollama generation failed for model {self.model}: {e}")
            return "[FALLBACK_MODE]"

    def _generate_langchain(self, system_prompt: str, user_prompt: str) -> str:
        from langchain_core.messages import SystemMessage, HumanMessage
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response = self._client.invoke(messages)
        return response.content

    @property
    def model_name(self) -> str:
        return f"{self.provider}/{self.model}"

    @property
    def is_fallback(self) -> bool:
        return self._client == "fallback"


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the multi-agent pipeline.

    Each agent must implement:
      - execute(): The main action the agent performs
      - get_system_prompt(): The system prompt defining agent behavior

    Each agent automatically:
      - Records messages to the AgentConversation
      - Logs steps to the audit trail
      - Tracks execution time
    """

    def __init__(
        self,
        db: Session,
        role: AgentRole,
        model_override: Optional[str] = None,
    ):
        self.db = db
        self.role = role
        self.llm = LLMClientForAgent(model_override=model_override)
        self.audit = AuditTrailManager(db)
        self._step_counter = 0

    @abstractmethod
    def execute(self, context: AgentContext) -> AgentContext:
        """
        Execute the agent's primary task.
        Takes context from previous agent(s) and returns enriched context.
        """
        pass

    @abstractmethod
    def get_system_prompt(self, hosting_environment: str = "on-premises") -> str:
        """Return the system prompt that defines this agent's behavior."""
        pass

    def send_message(
        self,
        conversation_id: str,
        to_agent: Optional[AgentRole],
        message_type: AgentMessageType,
        content: dict,
        summary: Optional[str] = None,
        confidence_score: Optional[float] = None,
        processing_time: Optional[float] = None,
    ) -> AgentMessage:
        """
        Record a message in the agent conversation.
        This creates an immutable record of agent-to-agent communication.
        """
        self._step_counter += 1
        msg = AgentMessage(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            from_agent=self.role,
            to_agent=to_agent,
            message_type=message_type,
            content=content,
            summary=summary,
            step_number=self._step_counter,
            confidence_score=confidence_score,
            processing_time_seconds=processing_time,
        )
        self.db.add(msg)
        self.db.flush()

        logger.info(
            f"[{self.role.value}] → [{to_agent.value if to_agent else 'ALL'}] "
            f"| {message_type.value} | step={self._step_counter}"
        )
        return msg

    def record_audit_step(
        self,
        case_id: str,
        step_name: str,
        description: str,
        input_data: Optional[dict] = None,
        output_data: Optional[dict] = None,
        confidence_score: Optional[float] = None,
        narrative_id: Optional[str] = None,
        **kwargs,
    ) -> AuditTrailEntry:
        """Record an audit trail entry for this agent's action."""
        self._step_counter += 1
        return self.audit.record_trail_entry(
            case_id=case_id,
            step_number=self._step_counter,
            step_name=f"{self.role.value}:{step_name}",
            description=f"[{self.role.value.upper()}] {description}",
            input_data=input_data,
            output_data=output_data,
            confidence_score=confidence_score,
            narrative_id=narrative_id,
            **kwargs,
        )

    def generate_with_llm(self, system_prompt: str, user_prompt: str) -> str:
        """Generate text using this agent's LLM, with timing."""
        start = time.time()
        result = self.llm.generate(system_prompt, user_prompt)
        elapsed = time.time() - start
        logger.debug(
            f"[{self.role.value}] LLM generation: {elapsed:.1f}s, "
            f"{len(result)} chars, model={self.llm.model_name}"
        )
        return result

    def parse_json_response(self, response: str, fallback: dict = None) -> dict:
        """Safely parse JSON from LLM response."""
        if response == "[FALLBACK_MODE]" or not response:
            return fallback or {}
        try:
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                return json.loads(response[json_start:json_end])
        except json.JSONDecodeError:
            logger.warning(f"[{self.role.value}] Failed to parse JSON response")
        return fallback or {}

    def parse_json_array_response(self, response: str, fallback: list = None) -> list:
        """Safely parse JSON array from LLM response."""
        if response == "[FALLBACK_MODE]" or not response:
            return fallback or []
        try:
            arr_start = response.find("[")
            arr_end = response.rfind("]") + 1
            if arr_start >= 0 and arr_end > arr_start:
                return json.loads(response[arr_start:arr_end])
        except json.JSONDecodeError:
            logger.warning(f"[{self.role.value}] Failed to parse JSON array response")
        return fallback or []
