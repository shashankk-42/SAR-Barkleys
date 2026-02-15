"""
Multi-Agent SAR Generation System (v2)

Agent Architecture:
  ┌────────────────────────────────────────────────────────┐
  │                    ORCHESTRATOR                         │
  │  Coordinates agent pipeline, manages conversation      │
  ├────────────────────────────────────────────────────────┤
  │                                                        │
  │  ┌──────────┐  ┌──────────┐  ┌────────┐  ┌──────────┐│
  │  │   A1:     │  │   A2:    │  │ GRADER │  │ OVERSEER ││
  │  │INVESTIGATOR│─▶│ NARRATOR │─▶│ (G1/G2)│─▶│ (Monitor)││
  │  │  (7B)    │  │  (13B)   │  │  (7B)  │  │  (11B)   ││
  │  └──────────┘  └──────────┘  └────────┘  └──────────┘│
  │                                                        │
  └────────────────────────────────────────────────────────┘

Flow:
  1. Orchestrator receives case → creates AgentConversation
  2. A1 (Investigator) collects data, analyzes with 5W framework, packages evidence
  3. A2 (Narrator) generates polished narrative from evidence package
  4. Grader scores narrative (G1), returns to analyst for review
  5. Analyst edits → Grader scores again (G2), measures delta
  6. Overseer monitors entire process, generates audit logs
"""

from sar_engine.agents.base_agent import BaseAgent, AgentContext
from sar_engine.agents.investigator import InvestigatorAgent
from sar_engine.agents.narrator import NarratorAgent
from sar_engine.agents.grader import GraderAgent
from sar_engine.agents.overseer import OverseerAgent

__all__ = [
    "BaseAgent",
    "AgentContext",
    "InvestigatorAgent",
    "NarratorAgent",
    "GraderAgent",
    "OverseerAgent",
]
