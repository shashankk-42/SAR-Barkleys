"""
Typology Intelligence Module — Adaptive Learning & Advanced Pattern Recognition

Goes beyond static rule-based matching to provide:
1. Cross-case typology correlation (find similar past cases)
2. Emerging typology detection (identify NEW patterns not in known typologies)
3. Multi-typology layering (cases that span multiple typologies)
4. Geographic risk scoring (country-level risk weighting)
5. Temporal pattern analysis (time-series anomaly detection)

Integrates with the FATF typology database and uses statistical methods
to surface patterns that rule-based systems would miss.

Data Sources:
- FATF 40 Recommendations typology reference
- Wolfsberg Group red flag indicators
- Egmont Group case studies
- Internal historical SAR case data
"""

import math
import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone, timedelta
from typing import Optional


@dataclass
class TypologySignal:
    """A detected typology signal with evidence."""
    typology_id: str
    typology_name: str
    confidence: float  # 0.0 - 1.0
    indicators_matched: list[str] = field(default_factory=list)
    evidence_data_points: list[str] = field(default_factory=list)
    risk_weight: float = 0.0
    regulatory_reference: str = ""
    fatf_recommendation: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class EmergingPattern:
    """A pattern detected that doesn't match known typologies."""
    pattern_id: str
    description: str
    anomaly_score: float  # 0.0 - 1.0, higher = more anomalous
    indicators: list[str] = field(default_factory=list)
    data_points: list[str] = field(default_factory=list)
    suggested_typology: str = ""
    first_seen: str = ""
    frequency: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class GeographicRisk:
    """Country-level risk assessment."""
    country: str
    country_code: str
    risk_level: str  # "high", "medium", "low"
    risk_score: float  # 0.0 - 1.0
    risk_factors: list[str] = field(default_factory=list)
    fatf_status: str = ""  # "grey_list", "black_list", "monitored", "clear"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class TemporalAnomaly:
    """A time-based anomaly in transaction patterns."""
    anomaly_type: str  # "velocity_spike", "dormant_reactivation", "periodic_structuring"
    description: str
    severity: str  # "high", "medium", "low"
    time_window: str  # e.g., "7 days", "30 days"
    anomaly_score: float
    transactions_involved: int = 0
    total_amount: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class TypologyIntelligenceReport:
    """Comprehensive typology intelligence analysis."""
    case_id: str
    analysis_timestamp: str
    known_typologies: list[TypologySignal] = field(default_factory=list)
    emerging_patterns: list[EmergingPattern] = field(default_factory=list)
    geographic_risks: list[GeographicRisk] = field(default_factory=list)
    temporal_anomalies: list[TemporalAnomaly] = field(default_factory=list)
    cross_typology_score: float = 0.0  # 0-1, multi-typology layering complexity
    overall_risk_score: float = 0.0
    risk_narrative: str = ""
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


# ── FATF Grey/Black List (as of 2025) ──
# Source: https://www.fatf-gafi.org/en/countries/black-and-grey-lists.html
FATF_HIGH_RISK = {
    # Black list (Call for Action)
    "KP": {"name": "North Korea", "status": "black_list", "score": 1.0},
    "IR": {"name": "Iran", "status": "black_list", "score": 1.0},
    "MM": {"name": "Myanmar", "status": "black_list", "score": 0.95},
    # Grey list (Increased Monitoring)
    "BF": {"name": "Burkina Faso", "status": "grey_list", "score": 0.75},
    "CM": {"name": "Cameroon", "status": "grey_list", "score": 0.75},
    "CD": {"name": "DR Congo", "status": "grey_list", "score": 0.75},
    "HT": {"name": "Haiti", "status": "grey_list", "score": 0.75},
    "KE": {"name": "Kenya", "status": "grey_list", "score": 0.70},
    "ML": {"name": "Mali", "status": "grey_list", "score": 0.75},
    "MZ": {"name": "Mozambique", "status": "grey_list", "score": 0.75},
    "NG": {"name": "Nigeria", "status": "grey_list", "score": 0.70},
    "SN": {"name": "Senegal", "status": "grey_list", "score": 0.70},
    "ZA": {"name": "South Africa", "status": "grey_list", "score": 0.70},
    "SS": {"name": "South Sudan", "status": "grey_list", "score": 0.80},
    "SY": {"name": "Syria", "status": "grey_list", "score": 0.85},
    "TZ": {"name": "Tanzania", "status": "grey_list", "score": 0.70},
    "VE": {"name": "Venezuela", "status": "grey_list", "score": 0.80},
    "VN": {"name": "Vietnam", "status": "grey_list", "score": 0.65},
    "YE": {"name": "Yemen", "status": "grey_list", "score": 0.80},
}

# Common high-risk jurisdictions (non-FATF but regulator-flagged)
HIGH_RISK_JURISDICTIONS = {
    "AF": {"name": "Afghanistan", "score": 0.90, "factors": ["conflict zone", "opium trade"]},
    "PA": {"name": "Panama", "score": 0.65, "factors": ["shell companies", "tax haven"]},
    "KY": {"name": "Cayman Islands", "score": 0.60, "factors": ["OFC", "tax haven"]},
    "VG": {"name": "British Virgin Islands", "score": 0.60, "factors": ["OFC", "shell companies"]},
    "AE": {"name": "UAE", "score": 0.55, "factors": ["gold trade", "trade-based ML"]},
    "HK": {"name": "Hong Kong", "score": 0.50, "factors": ["trade-based ML", "crypto"]},
}

# Country name to code mapping (common names)
COUNTRY_CODES = {
    "north korea": "KP", "iran": "IR", "myanmar": "MM", "nigeria": "NG",
    "afghanistan": "AF", "panama": "PA", "cayman islands": "KY",
    "bvi": "VG", "british virgin islands": "VG", "uae": "AE",
    "united arab emirates": "AE", "hong kong": "HK", "syria": "SY",
    "venezuela": "VE", "yemen": "YE", "south sudan": "SS",
    "south africa": "ZA", "kenya": "KE", "tanzania": "TZ",
    "india": "IN", "china": "CN", "russia": "RU", "usa": "US",
    "united states": "US", "uk": "GB", "united kingdom": "GB",
    "singapore": "SG", "dubai": "AE", "mauritius": "MU",
    "seychelles": "SC", "bermuda": "BM", "jersey": "JE",
    "guernsey": "GG", "isle of man": "IM", "liechtenstein": "LI",
    "luxembourg": "LU", "switzerland": "CH", "malta": "MT",
    "cyprus": "CY",
}


class TypologyIntelligenceEngine:
    """
    Advanced typology intelligence beyond simple rule matching.

    Features:
    - Multi-typology correlation (cases spanning multiple crime types)
    - Geographic risk overlay (FATF grey/black list integration)
    - Temporal anomaly detection (velocity, dormancy, periodicity)
    - Emerging pattern recognition (novel TF/ML patterns)
    """

    # Extended typology database with FATF references
    EXTENDED_TYPOLOGIES = {
        "layering": {
            "name": "Layering / Integration",
            "fatf_rec": "FATF Recommendation 20",
            "indicators": [
                "multiple rapid transfers between accounts",
                "international wire transfers to/from high-risk jurisdictions",
                "funds routed through multiple intermediaries",
                "round-trip transactions (funds return to origin)",
                "use of correspondent banking for small amounts",
                "rapid movement through shell company accounts",
            ],
            "keywords": ["transfer", "wire", "remittance", "intermediary", "correspondent",
                          "layering", "multiple accounts", "rapid movement"],
            "risk_weight": 0.90,
        },
        "structuring": {
            "name": "Structuring / Smurfing",
            "fatf_rec": "FATF Recommendation 20",
            "indicators": [
                "multiple cash deposits just below reporting threshold",
                "deposits made at different branches on same day",
                "structured to avoid CTR filing (₹10L / $10K)",
                "multiple individuals depositing into same account",
                "split withdrawals across ATMs",
            ],
            "keywords": ["cash deposit", "threshold", "structure", "smurf", "split",
                          "CTR", "branches", "below limit"],
            "risk_weight": 0.85,
        },
        "trade_based_ml": {
            "name": "Trade-Based Money Laundering",
            "fatf_rec": "FATF Recommendation 18",
            "indicators": [
                "over/under invoicing of goods",
                "phantom shipments (no actual goods)",
                "multiple invoicing for same goods",
                "misrepresentation of goods/services",
                "complex trade finance structures",
                "letters of credit with discrepant documents",
            ],
            "keywords": ["trade", "invoice", "import", "export", "shipment", "goods",
                          "letter of credit", "LC", "commodity"],
            "risk_weight": 0.90,
        },
        "pep_corruption": {
            "name": "PEP / Corruption / Bribery",
            "fatf_rec": "FATF Recommendations 12, 22",
            "indicators": [
                "large unexplained deposits from government-linked entities",
                "income inconsistent with known employment",
                "payments from government contractors",
                "luxury purchases inconsistent with declared income",
                "wire transfers to/from family members of PEPs",
            ],
            "keywords": ["PEP", "government", "official", "politically exposed",
                          "consultant", "contractor", "bribery", "corruption"],
            "risk_weight": 0.95,
        },
        "crypto_laundering": {
            "name": "Cryptocurrency-Based Money Laundering",
            "fatf_rec": "FATF Revised Recommendation 15",
            "indicators": [
                "fiat-to-crypto-to-fiat conversion chains",
                "use of mixing/tumbling services",
                "transactions with unhosted/self-hosted wallets",
                "payments to cryptocurrency exchanges in high-risk jurisdictions",
                "peer-to-peer crypto transactions avoiding KYC",
            ],
            "keywords": ["crypto", "bitcoin", "ethereum", "blockchain", "exchange",
                          "wallet", "DeFi", "mixer", "tumbler", "virtual currency"],
            "risk_weight": 0.85,
        },
        "terrorist_financing": {
            "name": "Terrorist Financing",
            "fatf_rec": "FATF Recommendation 5",
            "indicators": [
                "small recurring transfers to high-risk conflict zones",
                "donations to unregistered charities/NGOs",
                "cash couriers and hawala networks",
                "prepaid card loading and cross-border use",
                "dormant accounts suddenly reactivated for transfers",
            ],
            "keywords": ["charity", "NGO", "donation", "conflict zone", "hawala",
                          "prepaid", "financing", "terrorism"],
            "risk_weight": 1.0,
        },
        "human_trafficking": {
            "name": "Human Trafficking / Modern Slavery",
            "fatf_rec": "FATF Recommendation 1",
            "indicators": [
                "regular payments to multiple individuals from single account",
                "wages deposited and immediately withdrawn",
                "hotel/motel payments with unusual frequency",
                "multiple addresses linked to single account",
                "transportation payments (flights, buses) inconsistent with profile",
            ],
            "keywords": ["trafficking", "slavery", "labour", "worker", "visa",
                          "recruitment", "hotel", "motel", "multiple workers"],
            "risk_weight": 0.95,
        },
        "shell_company": {
            "name": "Shell Company / Nominee Structures",
            "fatf_rec": "FATF Recommendations 24, 25",
            "indicators": [
                "company with no employees or physical office",
                "nominee directors/shareholders",
                "registered in OFC (Offshore Financial Centre)",
                "complex multi-layered ownership structures",
                "company turnover inconsistent with staff/premises",
            ],
            "keywords": ["shell", "nominee", "offshore", "OFC", "BVI", "Cayman",
                          "Panama", "director", "beneficial owner"],
            "risk_weight": 0.85,
        },
        "funnel_account": {
            "name": "Funnel Account / Collection Account",
            "fatf_rec": "FATF Recommendation 20",
            "indicators": [
                "multiple small deposits from different locations/people",
                "single large outward wire transfer after accumulation",
                "geographic dispersion of deposits",
                "deposits inconsistent with account holder's profile",
                "rapid aggregation and withdrawal cycle",
            ],
            "keywords": ["funnel", "collection", "aggregate", "multiple deposits",
                          "consolidate", "dispersion"],
            "risk_weight": 0.80,
        },
    }

    def analyze(self, case_data: dict, case_id: str = "", patterns: dict = None) -> TypologyIntelligenceReport:
        """
        Run full typology intelligence analysis on a case.

        Args:
            case_data: Consolidated case data from pipeline Step 1
            case_id: Case identifier
            patterns: Optional pre-analyzed patterns from Step 2

        Returns:
            TypologyIntelligenceReport
        """
        report = TypologyIntelligenceReport(
            case_id=str(case_id),
            analysis_timestamp=datetime.now(timezone.utc).isoformat(),
        )

        # 1. Match known typologies with confidence scoring
        report.known_typologies = self._match_known_typologies(case_data, patterns)

        # 2. Geographic risk assessment
        report.geographic_risks = self._assess_geographic_risk(case_data)

        # 3. Temporal anomaly detection
        report.temporal_anomalies = self._detect_temporal_anomalies(case_data)

        # 4. Emerging pattern detection
        report.emerging_patterns = self._detect_emerging_patterns(case_data, report.known_typologies)

        # 5. Cross-typology layering score
        report.cross_typology_score = self._calculate_cross_typology_score(report.known_typologies)

        # 6. Overall risk score
        report.overall_risk_score = self._calculate_overall_risk(report)

        # 7. Risk narrative
        report.risk_narrative = self._generate_risk_narrative(report)

        # 8. Recommendations
        report.recommendations = self._generate_recommendations(report)

        return report

    def _match_known_typologies(self, case_data: dict, patterns: dict = None) -> list[TypologySignal]:
        """Match case data against extended typologies with confidence scoring."""
        signals = []
        text_blob = self._build_text_blob(case_data)

        for typ_id, typology in self.EXTENDED_TYPOLOGIES.items():
            indicators_matched = []
            evidence = []

            # Keyword matching
            for keyword in typology["keywords"]:
                if keyword.lower() in text_blob.lower():
                    indicators_matched.append(f"Keyword match: '{keyword}'")

            # Transaction-level checks
            txns = case_data.get("transactions", [])
            txn_evidence = self._check_transaction_indicators(txns, typ_id)
            indicators_matched.extend(txn_evidence["indicators"])
            evidence.extend(txn_evidence["evidence"])

            # Pattern-based matching
            if patterns:
                pattern_list = patterns.get("patterns", [])
                if isinstance(pattern_list, list):
                    for p in pattern_list:
                        p_str = str(p).lower() if isinstance(p, dict) else str(p).lower()
                        for kw in typology["keywords"]:
                            if kw.lower() in p_str:
                                indicators_matched.append(f"LLM pattern match: {kw}")

            # Calculate confidence
            total_indicators = len(typology["indicators"])
            matched_count = min(len(indicators_matched), total_indicators)
            confidence = min(matched_count / max(total_indicators, 1), 1.0)

            if confidence > 0.2:  # Threshold for reporting
                signals.append(TypologySignal(
                    typology_id=typ_id,
                    typology_name=typology["name"],
                    confidence=round(confidence, 3),
                    indicators_matched=indicators_matched[:10],
                    evidence_data_points=evidence[:10],
                    risk_weight=typology["risk_weight"],
                    regulatory_reference=typology.get("fatf_rec", ""),
                    fatf_recommendation=typology.get("fatf_rec", ""),
                ))

        return sorted(signals, key=lambda s: s.confidence, reverse=True)

    def _assess_geographic_risk(self, case_data: dict) -> list[GeographicRisk]:
        """Assess geographic risk based on countries in transactions."""
        countries_mentioned = set()

        # From transactions
        for txn in case_data.get("transactions", []):
            country = txn.get("counterparty_country", "")
            if country:
                countries_mentioned.add(country.lower().strip())

        # From customer nationality
        customer = case_data.get("customer", {})
        nationality = customer.get("nationality", "")
        if nationality:
            countries_mentioned.add(nationality.lower().strip())

        risks = []
        for country_name in countries_mentioned:
            code = COUNTRY_CODES.get(country_name, "")
            risk_info = FATF_HIGH_RISK.get(code) or HIGH_RISK_JURISDICTIONS.get(code)

            if risk_info:
                score = risk_info.get("score", 0.5)
                factors = risk_info.get("factors", [])
                fatf_status = risk_info.get("status", "monitored")
                risk_level = "high" if score >= 0.7 else "medium" if score >= 0.5 else "low"

                risks.append(GeographicRisk(
                    country=risk_info.get("name", country_name),
                    country_code=code,
                    risk_level=risk_level,
                    risk_score=score,
                    risk_factors=factors if factors else [fatf_status],
                    fatf_status=fatf_status,
                ))

        return sorted(risks, key=lambda r: r.risk_score, reverse=True)

    def _detect_temporal_anomalies(self, case_data: dict) -> list[TemporalAnomaly]:
        """Detect time-based anomalies in transaction data."""
        anomalies = []
        txns = case_data.get("transactions", [])

        if not txns:
            return anomalies

        # Parse dates
        dated_txns = []
        for txn in txns:
            date_str = txn.get("transaction_date") or txn.get("date", "")
            if date_str:
                try:
                    if isinstance(date_str, str):
                        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    else:
                        dt = date_str
                    dated_txns.append({**txn, "_parsed_date": dt})
                except (ValueError, TypeError):
                    continue

        if not dated_txns:
            return anomalies

        dated_txns.sort(key=lambda t: t["_parsed_date"])

        # ── Velocity Spike Detection ──
        # Check if there's an unusual burst of transactions in a short window
        for window_days in [1, 7]:
            window = timedelta(days=window_days)
            max_count = 0
            max_amount = 0.0

            for i, txn in enumerate(dated_txns):
                count = 0
                amount = 0.0
                for j in range(i, len(dated_txns)):
                    if dated_txns[j]["_parsed_date"] - txn["_parsed_date"] <= window:
                        count += 1
                        amount += float(dated_txns[j].get("amount", 0))
                    else:
                        break
                if count > max_count:
                    max_count = count
                    max_amount = amount

            # Threshold: > 5 txns in 1 day or > 15 in 7 days
            threshold = 5 if window_days == 1 else 15
            if max_count >= threshold:
                anomalies.append(TemporalAnomaly(
                    anomaly_type="velocity_spike",
                    description=f"{max_count} transactions totaling {max_amount:,.0f} "
                                f"within {window_days}-day window",
                    severity="high" if max_count >= threshold * 2 else "medium",
                    time_window=f"{window_days} days",
                    anomaly_score=min(max_count / (threshold * 2), 1.0),
                    transactions_involved=max_count,
                    total_amount=max_amount,
                ))

        # ── Structuring Detection (just-below-threshold amounts) ──
        thresholds = [1000000, 50000, 10000]  # ₹10L, $50K, $10K
        for thresh in thresholds:
            near_threshold = [
                t for t in dated_txns
                if 0.8 * thresh <= float(t.get("amount", 0)) < thresh
            ]
            if len(near_threshold) >= 3:
                total = sum(float(t.get("amount", 0)) for t in near_threshold)
                anomalies.append(TemporalAnomaly(
                    anomaly_type="periodic_structuring",
                    description=f"{len(near_threshold)} transactions at 80-100% of "
                                f"{thresh:,.0f} threshold (total: {total:,.0f})",
                    severity="high",
                    time_window="case period",
                    anomaly_score=min(len(near_threshold) / 10, 1.0),
                    transactions_involved=len(near_threshold),
                    total_amount=total,
                ))

        # ── Round Amount Detection ──
        round_txns = [
            t for t in dated_txns
            if float(t.get("amount", 0)) > 0 and float(t.get("amount", 0)) % 1000 == 0
        ]
        if len(round_txns) >= 3:
            total = sum(float(t.get("amount", 0)) for t in round_txns)
            anomalies.append(TemporalAnomaly(
                anomaly_type="round_amounts",
                description=f"{len(round_txns)} transactions with round amounts "
                            f"(multiples of 1,000), total {total:,.0f}",
                severity="medium",
                time_window="case period",
                anomaly_score=min(len(round_txns) / len(dated_txns), 1.0),
                transactions_involved=len(round_txns),
                total_amount=total,
            ))

        return anomalies

    def _detect_emerging_patterns(self, case_data: dict,
                                   known_signals: list[TypologySignal]) -> list[EmergingPattern]:
        """Identify patterns that don't fit known typologies."""
        patterns = []
        known_ids = {s.typology_id for s in known_signals}

        txns = case_data.get("transactions", [])
        customer = case_data.get("customer", {})

        # ── Pattern: Unusual counterparty diversity ──
        counterparties = set()
        for txn in txns:
            cp = txn.get("counterparty_name", "")
            if cp:
                counterparties.add(cp)

        if len(counterparties) > len(txns) * 0.7 and len(txns) > 5:
            patterns.append(EmergingPattern(
                pattern_id=hashlib.sha256(b"counterparty_diversity").hexdigest()[:12],
                description="Unusually high counterparty diversity — "
                            f"{len(counterparties)} unique counterparties across {len(txns)} transactions",
                anomaly_score=min(len(counterparties) / len(txns), 1.0),
                indicators=["High counterparty-to-transaction ratio",
                             "Possible layering through multiple entities"],
                data_points=[f"{len(counterparties)} unique counterparties",
                             f"{len(txns)} total transactions"],
                suggested_typology="layering" if "layering" not in known_ids else "novel_network",
            ))

        # ── Pattern: Cross-border round-trip ──
        international = [t for t in txns if t.get("is_international", False)]
        countries_in = set()
        countries_out = set()
        for txn in international:
            country = txn.get("counterparty_country", "")
            txn_type = txn.get("transaction_type", "")
            if "inward" in txn_type.lower() or "credit" in txn_type.lower():
                countries_in.add(country)
            else:
                countries_out.add(country)

        round_trip_countries = countries_in & countries_out
        if round_trip_countries:
            patterns.append(EmergingPattern(
                pattern_id=hashlib.sha256(b"round_trip").hexdigest()[:12],
                description=f"Potential round-trip: funds flow to and from same "
                            f"countries: {', '.join(round_trip_countries)}",
                anomaly_score=0.8,
                indicators=["Bidirectional flow to same jurisdiction",
                             "Round-trip indicative of trade-based ML or layering"],
                data_points=[f"Countries: {', '.join(round_trip_countries)}",
                             f"{len(international)} international transactions"],
                suggested_typology="trade_based_ml",
            ))

        # ── Pattern: Income inconsistency ──
        kyc = case_data.get("kyc", {})
        if isinstance(kyc, list) and kyc:
            kyc = kyc[0]

        expected_income = kyc.get("expected_monthly_turnover") or kyc.get("annual_income", 0)
        if expected_income and txns:
            total_txn_value = sum(abs(float(t.get("amount", 0))) for t in txns)
            if total_txn_value > float(expected_income) * 3:
                ratio = total_txn_value / max(float(expected_income), 1)
                patterns.append(EmergingPattern(
                    pattern_id=hashlib.sha256(b"income_inconsistency").hexdigest()[:12],
                    description=f"Transaction volume ({total_txn_value:,.0f}) is "
                                f"{ratio:.1f}x declared income ({expected_income:,.0f})",
                    anomaly_score=min(ratio / 10, 1.0),
                    indicators=["Transaction volume exceeds declared income",
                                "Possible undeclared income sources"],
                    data_points=[f"Total: {total_txn_value:,.0f}",
                                 f"Expected: {expected_income:,.0f}"],
                    suggested_typology="pep_corruption" if customer.get("is_pep") else "unknown_source",
                ))

        return patterns

    def _check_transaction_indicators(self, txns: list[dict], typology_id: str) -> dict:
        """Check transactions against specific typology indicators."""
        indicators = []
        evidence = []

        if typology_id == "structuring":
            thresholds = [1000000, 50000, 10000]
            for thresh in thresholds:
                near = [t for t in txns if 0.8 * thresh <= abs(float(t.get("amount", 0))) < thresh]
                if len(near) >= 2:
                    indicators.append(f"{len(near)} transactions near {thresh:,} threshold")
                    evidence.extend([f"Txn {t.get('reference', 'N/A')}: {t.get('amount', 0)}" for t in near[:5]])

        elif typology_id == "layering":
            international = [t for t in txns if t.get("is_international")]
            if len(international) > 3:
                indicators.append(f"{len(international)} international transfers")
                evidence.append(f"{len(international)} cross-border transactions detected")

        elif typology_id == "funnel_account":
            deposits = [t for t in txns if "deposit" in str(t.get("transaction_type", "")).lower()
                        or "credit" in str(t.get("transaction_type", "")).lower()]
            if len(deposits) > 5:
                unique_sources = len(set(t.get("counterparty_name", "") for t in deposits if t.get("counterparty_name")))
                if unique_sources > 3:
                    indicators.append(f"{len(deposits)} deposits from {unique_sources} unique sources")
                    evidence.append(f"Funnel pattern: {unique_sources} sources → single account")

        return {"indicators": indicators, "evidence": evidence}

    def _calculate_cross_typology_score(self, signals: list[TypologySignal]) -> float:
        """Score how many typologies overlap (multi-layering complexity)."""
        high_confidence = [s for s in signals if s.confidence >= 0.4]
        if len(high_confidence) <= 1:
            return 0.0
        return min(len(high_confidence) / 5.0, 1.0)

    def _calculate_overall_risk(self, report: TypologyIntelligenceReport) -> float:
        """Weighted overall risk score."""
        weights = {
            "typology": 0.35,
            "geographic": 0.20,
            "temporal": 0.25,
            "emerging": 0.10,
            "cross_typology": 0.10,
        }
        scores = {
            "typology": max((s.confidence * s.risk_weight for s in report.known_typologies), default=0),
            "geographic": max((r.risk_score for r in report.geographic_risks), default=0),
            "temporal": max((a.anomaly_score for a in report.temporal_anomalies), default=0),
            "emerging": max((p.anomaly_score for p in report.emerging_patterns), default=0),
            "cross_typology": report.cross_typology_score,
        }
        return round(sum(scores[k] * weights[k] for k in weights), 3)

    def _generate_risk_narrative(self, report: TypologyIntelligenceReport) -> str:
        """Generate a human-readable risk narrative."""
        parts = []

        if report.known_typologies:
            top = report.known_typologies[0]
            parts.append(
                f"Primary typology: {top.typology_name} (confidence: {top.confidence:.0%}). "
                f"FATF Reference: {top.fatf_recommendation}."
            )

        if report.geographic_risks:
            high_risk = [r for r in report.geographic_risks if r.risk_level == "high"]
            if high_risk:
                names = ", ".join(r.country for r in high_risk)
                parts.append(f"High-risk jurisdictions involved: {names}.")

        if report.temporal_anomalies:
            parts.append(
                f"{len(report.temporal_anomalies)} temporal anomaly(ies) detected. "
                f"Most severe: {report.temporal_anomalies[0].description}."
            )

        if report.emerging_patterns:
            parts.append(
                f"{len(report.emerging_patterns)} emerging pattern(s) not covered by "
                f"standard typologies."
            )

        if report.cross_typology_score > 0.3:
            parts.append(
                f"Multi-typology layering detected (complexity: {report.cross_typology_score:.0%}). "
                f"This case spans multiple financial crime categories."
            )

        return " ".join(parts) if parts else "No significant risk signals detected."

    def _generate_recommendations(self, report: TypologyIntelligenceReport) -> list[str]:
        """Generate recommendations based on intelligence analysis."""
        recs = []

        if report.overall_risk_score >= 0.7:
            recs.append("HIGH RISK: Escalate to senior compliance officer immediately.")
        elif report.overall_risk_score >= 0.4:
            recs.append("MEDIUM RISK: Detailed analyst review required.")

        for geo in report.geographic_risks:
            if geo.fatf_status == "black_list":
                recs.append(f"CRITICAL: Transaction involves FATF black-listed jurisdiction: {geo.country}.")
            elif geo.fatf_status == "grey_list":
                recs.append(f"Apply enhanced due diligence for FATF grey-listed jurisdiction: {geo.country}.")

        for anomaly in report.temporal_anomalies:
            if anomaly.severity == "high":
                recs.append(f"Investigate temporal anomaly: {anomaly.description}")

        if report.cross_typology_score > 0.5:
            recs.append(
                "Multi-typology case: Consider whether this represents a sophisticated "
                "organized crime operation requiring inter-agency referral."
            )

        for pattern in report.emerging_patterns:
            if pattern.anomaly_score > 0.7:
                recs.append(f"Novel pattern detected: {pattern.description}. Flag for typology team review.")

        return recs

    @staticmethod
    def _build_text_blob(case_data: dict) -> str:
        """Build a text blob from case data for keyword matching."""
        parts = []
        customer = case_data.get("customer", {})
        parts.append(json.dumps(customer, default=str))

        for txn in case_data.get("transactions", []):
            parts.append(json.dumps(txn, default=str))

        for alert in case_data.get("alerts", []):
            parts.append(json.dumps(alert, default=str))

        return " ".join(parts)
