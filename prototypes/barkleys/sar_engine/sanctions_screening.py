"""
Sanctions Screening Module — Real-Time Entity Screening Against Global Watchlists

Screens customers, counterparties, and entities mentioned in SAR narratives against:
- OFAC SDN List (US Treasury)
- UN Security Council Consolidated List
- EU Consolidated Sanctions List
- UK HMT Sanctions List
- PEP databases (via OpenSanctions)

Uses OpenSanctions API (free, open-source) as primary provider with
local fuzzy matching fallback for air-gapped deployments.

Architecture:
    Entity Name → Normalizer → Fuzzy Matcher → Score + Match Details → Audit Entry

Scoring:
    100  = Exact match (auto-block)
    ≥85  = Strong match (escalate to compliance officer)
    ≥70  = Partial match (flag for analyst review)
    <70  = No match (clear)
"""

import re
import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from difflib import SequenceMatcher

import httpx
from loguru import logger


class SanctionsListSource(str, Enum):
    OFAC_SDN = "ofac_sdn"
    UN_CONSOLIDATED = "un_consolidated"
    EU_CONSOLIDATED = "eu_consolidated"
    UK_HMT = "uk_hmt"
    OPENSANCTIONS = "opensanctions"
    LOCAL_WATCHLIST = "local_watchlist"


class ScreeningResult(str, Enum):
    CLEAR = "clear"
    POTENTIAL_MATCH = "potential_match"
    STRONG_MATCH = "strong_match"
    EXACT_MATCH = "exact_match"
    ERROR = "error"


@dataclass
class SanctionsMatch:
    """A single match against a sanctions list."""
    entity_name: str
    matched_name: str
    score: float  # 0-100
    source: SanctionsListSource
    list_entry_id: str
    entity_type: str  # "person", "organization", "vessel", "aircraft"
    sanctions_programs: list[str] = field(default_factory=list)
    nationalities: list[str] = field(default_factory=list)
    birth_dates: list[str] = field(default_factory=list)
    aliases: list[str] = field(default_factory=list)
    remarks: str = ""
    last_updated: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ScreeningReport:
    """Full screening report for an entity."""
    entity_screened: str
    entity_type: str
    screening_timestamp: str
    result: ScreeningResult
    matches: list[SanctionsMatch] = field(default_factory=list)
    highest_score: float = 0.0
    sources_checked: list[str] = field(default_factory=list)
    screening_id: str = ""
    processing_time_ms: float = 0.0
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["matches"] = [m.to_dict() if isinstance(m, SanctionsMatch) else m for m in self.matches]
        return d


# ── Local Watchlist for Offline / Air-Gapped Mode ──
# Minimal built-in watchlist for demo and fallback scenarios
LOCAL_WATCHLIST = [
    {"name": "Viktor Bout", "aliases": ["Viktor Anatoliyevich Bout", "Victor Bout"],
     "entity_type": "person", "programs": ["OFAC SDN", "UN 1988"],
     "nationalities": ["Russian"], "id": "LOCAL-001"},
    {"name": "Dawood Ibrahim", "aliases": ["Dawood Ibrahim Kaskar", "Sheikh Dawood Hassan"],
     "entity_type": "person", "programs": ["OFAC SDN", "UN 1267"],
     "nationalities": ["Indian"], "id": "LOCAL-002"},
    {"name": "Al-Barakaat", "aliases": ["Barakaat Group of Companies"],
     "entity_type": "organization", "programs": ["OFAC SDN"],
     "nationalities": [], "id": "LOCAL-003"},
    {"name": "Islamic State", "aliases": ["ISIS", "ISIL", "Daesh", "IS"],
     "entity_type": "organization", "programs": ["OFAC SDN", "UN 1267", "EU Consolidated"],
     "nationalities": [], "id": "LOCAL-004"},
    {"name": "Hezbollah", "aliases": ["Hizballah", "Hizbullah", "Party of God"],
     "entity_type": "organization", "programs": ["OFAC SDN", "EU Consolidated", "UK HMT"],
     "nationalities": [], "id": "LOCAL-005"},
]


class SanctionsScreener:
    """
    Multi-source sanctions screening with fuzzy matching.

    Primary: OpenSanctions API (free, comprehensive, 100K+ entities)
    Fallback: Local watchlist with fuzzy string matching
    """

    # OpenSanctions free API endpoint
    OPENSANCTIONS_API = "https://api.opensanctions.org/match/default"

    # Thresholds
    EXACT_MATCH_THRESHOLD = 95
    STRONG_MATCH_THRESHOLD = 85
    POTENTIAL_MATCH_THRESHOLD = 70

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key  # Optional OpenSanctions API key for higher rate limits
        self._client = httpx.Client(timeout=30)

    def screen_entity(self, name: str, entity_type: str = "person",
                      birth_date: str = None, nationality: str = None) -> ScreeningReport:
        """
        Screen a single entity against all available sanctions lists.

        Args:
            name: Entity name to screen
            entity_type: "person" or "organization"
            birth_date: Optional DOB for person matching (YYYY-MM-DD)
            nationality: Optional nationality for narrowing results

        Returns:
            ScreeningReport with matches, scores, and recommendations
        """
        start_time = datetime.now(timezone.utc)
        screening_id = hashlib.sha256(
            f"{name}:{entity_type}:{datetime.now(timezone.utc).isoformat()}".encode()
        ).hexdigest()[:16]

        report = ScreeningReport(
            entity_screened=name,
            entity_type=entity_type,
            screening_timestamp=datetime.now(timezone.utc).isoformat(),
            result=ScreeningResult.CLEAR,
            screening_id=screening_id,
        )

        # ── Step 1: Try OpenSanctions API ──
        try:
            api_matches = self._query_opensanctions(name, entity_type, birth_date, nationality)
            report.sources_checked.append(SanctionsListSource.OPENSANCTIONS.value)
            report.matches.extend(api_matches)
            logger.info(f"OpenSanctions returned {len(api_matches)} matches for '{name}'")
        except Exception as e:
            logger.warning(f"OpenSanctions API failed: {e}. Falling back to local watchlist.")

        # ── Step 2: Local Watchlist (always runs as supplementary) ──
        local_matches = self._check_local_watchlist(name, entity_type)
        report.sources_checked.append(SanctionsListSource.LOCAL_WATCHLIST.value)
        report.matches.extend(local_matches)

        # ── Deduplicate and score ──
        report.matches = self._deduplicate_matches(report.matches)

        if report.matches:
            report.highest_score = max(m.score for m in report.matches)
            report.result = self._classify_result(report.highest_score)

        # ── Generate recommendations ──
        report.recommendations = self._generate_recommendations(report)

        elapsed = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
        report.processing_time_ms = round(elapsed, 2)

        return report

    def screen_narrative_entities(self, narrative_text: str, case_data: dict) -> dict:
        """
        Extract and screen all entities mentioned in a SAR narrative + case data.

        Returns:
            Dict with:
              - entities_screened: list of names
              - results: list of ScreeningReports
              - overall_status: "clear" | "flagged" | "blocked"
              - flags_count: int
        """
        entities = self._extract_entities(narrative_text, case_data)
        results = []
        flags_count = 0

        for entity in entities:
            report = self.screen_entity(
                name=entity["name"],
                entity_type=entity.get("type", "person"),
                birth_date=entity.get("birth_date"),
                nationality=entity.get("nationality"),
            )
            results.append(report)
            if report.result != ScreeningResult.CLEAR:
                flags_count += 1

        # Overall status
        if any(r.result == ScreeningResult.EXACT_MATCH for r in results):
            overall = "blocked"
        elif any(r.result in (ScreeningResult.STRONG_MATCH, ScreeningResult.POTENTIAL_MATCH) for r in results):
            overall = "flagged"
        else:
            overall = "clear"

        return {
            "entities_screened": [e["name"] for e in entities],
            "results": [r.to_dict() for r in results],
            "overall_status": overall,
            "flags_count": flags_count,
            "total_screened": len(entities),
        }

    def _query_opensanctions(self, name: str, entity_type: str,
                              birth_date: str = None, nationality: str = None) -> list[SanctionsMatch]:
        """Query OpenSanctions API."""
        schema = "Person" if entity_type == "person" else "Organization"
        payload = {
            "schema": schema,
            "properties": {
                "name": [name],
            }
        }
        if birth_date:
            payload["properties"]["birthDate"] = [birth_date]
        if nationality:
            payload["properties"]["nationality"] = [nationality]

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"ApiKey {self.api_key}"

        response = self._client.post(
            self.OPENSANCTIONS_API,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()

        matches = []
        for result in data.get("responses", {}).get("results", data.get("results", [])):
            score = result.get("score", 0) * 100  # Normalize to 0-100
            if score >= self.POTENTIAL_MATCH_THRESHOLD:
                props = result.get("properties", {})
                match = SanctionsMatch(
                    entity_name=name,
                    matched_name=props.get("name", [name])[0] if isinstance(props.get("name"), list) else result.get("caption", name),
                    score=round(score, 1),
                    source=SanctionsListSource.OPENSANCTIONS,
                    list_entry_id=result.get("id", "unknown"),
                    entity_type=entity_type,
                    sanctions_programs=result.get("datasets", []),
                    nationalities=props.get("nationality", []),
                    birth_dates=props.get("birthDate", []),
                    aliases=props.get("alias", []),
                    remarks=result.get("caption", ""),
                    last_updated=result.get("last_change", ""),
                )
                matches.append(match)

        return matches

    def _check_local_watchlist(self, name: str, entity_type: str) -> list[SanctionsMatch]:
        """Check against built-in local watchlist using fuzzy matching."""
        normalized_name = self._normalize_name(name)
        matches = []

        for entry in LOCAL_WATCHLIST:
            if entity_type != entry["entity_type"]:
                continue

            # Check main name
            best_score = self._fuzzy_score(normalized_name, self._normalize_name(entry["name"]))

            # Check aliases
            for alias in entry.get("aliases", []):
                alias_score = self._fuzzy_score(normalized_name, self._normalize_name(alias))
                best_score = max(best_score, alias_score)

            if best_score >= self.POTENTIAL_MATCH_THRESHOLD:
                match = SanctionsMatch(
                    entity_name=name,
                    matched_name=entry["name"],
                    score=round(best_score, 1),
                    source=SanctionsListSource.LOCAL_WATCHLIST,
                    list_entry_id=entry["id"],
                    entity_type=entry["entity_type"],
                    sanctions_programs=entry.get("programs", []),
                    nationalities=entry.get("nationalities", []),
                    aliases=entry.get("aliases", []),
                )
                matches.append(match)

        return matches

    def _extract_entities(self, narrative_text: str, case_data: dict) -> list[dict]:
        """Extract entities to screen from narrative and case data."""
        entities = []
        seen = set()

        # 1. Primary subject from case data
        customer = case_data.get("customer", {})
        if customer.get("name"):
            key = customer["name"].lower().strip()
            if key not in seen:
                seen.add(key)
                entities.append({
                    "name": customer["name"],
                    "type": "person",
                    "birth_date": customer.get("date_of_birth"),
                    "nationality": customer.get("nationality"),
                })

        # 2. Counterparty names from transactions
        for txn in case_data.get("transactions", []):
            cp = txn.get("counterparty_name", "")
            if cp and cp.lower().strip() not in seen:
                seen.add(cp.lower().strip())
                entities.append({
                    "name": cp,
                    "type": "person",  # Conservative: treat as person first
                })

        # 3. Entity names extracted from narrative text
        #    Look for capitalized multi-word names (basic NER heuristic)
        name_pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b'
        text_names = re.findall(name_pattern, narrative_text)
        # Filter out common non-name phrases
        exclude_phrases = {
            "Suspicious Activity", "Activity Report", "Reserve Bank",
            "Central Bureau", "Financial Intelligence", "Bank Secrecy",
            "United States", "United Kingdom", "European Union",
            "Transaction Monitoring", "Source Of", "Due Diligence",
        }
        for n in text_names:
            if n not in exclude_phrases and n.lower().strip() not in seen:
                seen.add(n.lower().strip())
                entities.append({"name": n, "type": "person"})

        return entities

    @staticmethod
    def _normalize_name(name: str) -> str:
        """Normalize a name for comparison."""
        name = name.lower().strip()
        name = re.sub(r'[^\w\s]', '', name)  # Remove punctuation
        name = re.sub(r'\s+', ' ', name)  # Collapse whitespace
        return name

    @staticmethod
    def _fuzzy_score(name1: str, name2: str) -> float:
        """Fuzzy string match score (0-100)."""
        ratio = SequenceMatcher(None, name1, name2).ratio()
        return ratio * 100

    def _deduplicate_matches(self, matches: list[SanctionsMatch]) -> list[SanctionsMatch]:
        """Remove duplicate matches, keeping highest score per entity."""
        seen = {}
        for match in matches:
            key = f"{match.matched_name}:{match.list_entry_id}"
            if key not in seen or match.score > seen[key].score:
                seen[key] = match
        return sorted(seen.values(), key=lambda m: m.score, reverse=True)

    def _classify_result(self, score: float) -> ScreeningResult:
        if score >= self.EXACT_MATCH_THRESHOLD:
            return ScreeningResult.EXACT_MATCH
        elif score >= self.STRONG_MATCH_THRESHOLD:
            return ScreeningResult.STRONG_MATCH
        elif score >= self.POTENTIAL_MATCH_THRESHOLD:
            return ScreeningResult.POTENTIAL_MATCH
        return ScreeningResult.CLEAR

    def _generate_recommendations(self, report: ScreeningReport) -> list[str]:
        """Generate actionable recommendations based on screening results."""
        recs = []
        if report.result == ScreeningResult.EXACT_MATCH:
            recs.append("CRITICAL: Exact sanctions match found. Immediately escalate to Compliance Officer.")
            recs.append("DO NOT proceed with SAR filing until sanctions review is complete.")
            recs.append("File a separate sanctions alert via institution's blocking/rejecting procedures.")
        elif report.result == ScreeningResult.STRONG_MATCH:
            recs.append("HIGH PRIORITY: Strong sanctions match detected. Manual verification required.")
            recs.append("Compare identifying details (DOB, nationality, aliases) to confirm or dismiss match.")
            recs.append("Add sanctions screening outcome to SAR narrative if confirmed.")
        elif report.result == ScreeningResult.POTENTIAL_MATCH:
            recs.append("Potential sanctions match detected. Analyst should review match details.")
            recs.append("Consider requesting additional KYC documentation for verification.")
        else:
            recs.append("No sanctions matches found. Entity is cleared for this screening cycle.")
        return recs
