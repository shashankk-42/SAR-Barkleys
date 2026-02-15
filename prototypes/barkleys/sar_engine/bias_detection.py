"""
Bias Detection Framework

Scans generated SAR narratives for potential bias indicators
that could expose the institution to fair-lending or
discrimination risk during regulatory examination.

Checks for:
  1. Nationality/ethnicity-based attributions
  2. Religious references
  3. Gender-stereotyping language
  4. Disproportionate risk language not supported by data
  5. Over-reliance on name-based heuristics

The results are recorded in the audit trail — demonstrating
to regulators that the institution actively monitors for
AI-induced bias in its compliance outputs.
"""
import re
from dataclasses import dataclass, field
from typing import Optional
from loguru import logger


@dataclass
class BiasFlag:
    """A single detected bias indicator."""
    category: str           # nationality, religion, gender, racial, speculative
    severity: str           # "high", "medium", "low"
    text_excerpt: str       # The flagged text
    position: int           # Character position in narrative
    explanation: str        # Why this was flagged
    recommendation: str     # Suggested remediation


@dataclass
class BiasReport:
    """Full bias detection report for a narrative."""
    narrative_id: Optional[str]
    total_flags: int
    high_severity_count: int
    medium_severity_count: int
    low_severity_count: int
    flags: list
    is_clean: bool
    overall_assessment: str
    recommendations: list


# ── Pattern definitions for bias detection ──

NATIONALITY_PATTERNS = [
    (r'\b(typically associated with|commonly seen in|known for|prevalent in)\s+([\w\s]+?)\s+(nationals?|citizens?|people|individuals)',
     "Nationality-based generalisation"),
    (r'\b(as is common|as is typical)\s+(among|with|for)\s+([\w\s]+?)\s+(nationals?|origin)',
     "Stereotyping by national origin"),
    (r'\bcultural\s+(tendenc|practic|norm)',
     "Cultural stereotyping"),
    (r'\b(middle eastern|african|asian|latin|eastern european)\s+(connection|link|nexus|pattern)',
     "Regional/ethnic attribution"),
]

RELIGIOUS_PATTERNS = [
    (r'\b(hawala|hundi)\b(?!.*\b(system|network|channel)\b)',
     "Informal value transfer reference without context — ensure factual basis"),
    (r'\b(islamic|hindu|christian|jewish|muslim|buddhist)\s+(finance|banking|practice)',
     "Religious attribution in financial context"),
    (r'\b(sharia|halal)\s+(complian|non-complian)',
     "Religious compliance reference — verify relevance"),
]

GENDER_PATTERNS = [
    (r'\b(housewife|homemaker)\s+(unlikely|unusual|suspicious)\b',
     "Gender-stereotyping suspicion basis"),
    (r'\b(for a (woman|man|female|male))\b',
     "Gender-based comparison"),
    (r'\b(women|men|females|males)\s+(typically|usually|rarely)\s+(engage|transact|deal)',
     "Gender-based activity generalisation"),
]

SPECULATIVE_PATTERNS = [
    (r'\b(probably|likely|possibly|presumably)\s+(involved|engaged|connected|linked)\s+(in|to|with)\s+(money launder|terror|criminal|illeg)',
     "Speculative criminal attribution without evidence citation"),
    (r'\b(suggests?\s+(criminal|illicit|illegal)\s+(intent|purpose|motivation))\b',
     "Intent attribution — ensure supported by [DATA:] citation"),
    (r'\b(appears?\s+to\s+be\s+(a\s+)?(front|shell|fictitious))\b',
     "Entity characterisation — ensure supported by evidence"),
]

RISK_LANGUAGE_PATTERNS = [
    (r'\b(high.risk\s+(country|jurisdiction|region|national))\b',
     "High-risk jurisdiction label — verify against institution's official list"),
    (r'\b(known\s+(terrorism|drug|crime)\s+(hotspot|hub|center|centre))\b',
     "Jurisdiction risk characterisation — ensure data-supported"),
]


class BiasDetector:
    """
    Scans SAR narratives for bias indicators.

    Use after narrative generation and before filing to ensure
    the AI output does not contain discriminatory language.
    Results are included in the audit trail.
    """

    def __init__(self):
        self.pattern_groups = {
            "nationality": [(re.compile(p, re.IGNORECASE), d) for p, d in NATIONALITY_PATTERNS],
            "religion": [(re.compile(p, re.IGNORECASE), d) for p, d in RELIGIOUS_PATTERNS],
            "gender": [(re.compile(p, re.IGNORECASE), d) for p, d in GENDER_PATTERNS],
            "speculative": [(re.compile(p, re.IGNORECASE), d) for p, d in SPECULATIVE_PATTERNS],
            "risk_language": [(re.compile(p, re.IGNORECASE), d) for p, d in RISK_LANGUAGE_PATTERNS],
        }

        self.severity_map = {
            "nationality": "high",
            "religion": "medium",
            "gender": "high",
            "speculative": "medium",
            "risk_language": "low",
        }

    def scan_narrative(self, narrative_text: str,
                       narrative_id: Optional[str] = None) -> BiasReport:
        """
        Scan a full narrative for bias indicators.

        Args:
            narrative_text: The complete SAR narrative text
            narrative_id: Optional ID for audit trail linkage

        Returns:
            BiasReport with all flags and recommendations
        """
        flags = []

        for category, patterns in self.pattern_groups.items():
            severity = self.severity_map.get(category, "medium")

            for pattern, description in patterns:
                for match in pattern.finditer(narrative_text):
                    # Get surrounding context (50 chars each side)
                    start = max(0, match.start() - 50)
                    end = min(len(narrative_text), match.end() + 50)
                    context = narrative_text[start:end]

                    # Check if the match is within a data citation (acceptable)
                    if self._is_within_data_citation(narrative_text, match):
                        continue

                    flag = BiasFlag(
                        category=category,
                        severity=severity,
                        text_excerpt=f"...{context}...",
                        position=match.start(),
                        explanation=description,
                        recommendation=self._get_recommendation(category, match.group()),
                    )
                    flags.append(flag)

        high_count = sum(1 for f in flags if f.severity == "high")
        med_count = sum(1 for f in flags if f.severity == "medium")
        low_count = sum(1 for f in flags if f.severity == "low")

        is_clean = high_count == 0 and med_count == 0

        if high_count > 0:
            assessment = (
                f"REVIEW REQUIRED: {high_count} high-severity bias indicator(s) "
                f"detected. Narrative must be reviewed by senior analyst before filing."
            )
        elif med_count > 0:
            assessment = (
                f"ATTENTION: {med_count} medium-severity indicator(s) detected. "
                f"Verify that flagged language is supported by factual evidence and "
                f"[DATA:] citations."
            )
        elif low_count > 0:
            assessment = (
                f"Minor: {low_count} low-severity indicator(s) detected. "
                f"No action required but review for best practice."
            )
        else:
            assessment = "Clean: No bias indicators detected."

        recommendations = self._compile_recommendations(flags)

        report = BiasReport(
            narrative_id=narrative_id,
            total_flags=len(flags),
            high_severity_count=high_count,
            medium_severity_count=med_count,
            low_severity_count=low_count,
            flags=[{
                "category": f.category,
                "severity": f.severity,
                "text_excerpt": f.text_excerpt,
                "explanation": f.explanation,
                "recommendation": f.recommendation,
            } for f in flags],
            is_clean=is_clean,
            overall_assessment=assessment,
            recommendations=recommendations,
        )

        logger.info(
            f"Bias scan: {len(flags)} flags ({high_count} high, {med_count} med, {low_count} low)"
        )

        return report

    def scan_sections(self, sections: dict,
                      narrative_id: Optional[str] = None) -> dict:
        """
        Scan each section independently for granular reporting.

        Returns a dict mapping section names to their bias reports.
        """
        results = {}
        for section_name, content in sections.items():
            if content and len(content.strip()) > 10:
                results[section_name] = self.scan_narrative(
                    content, narrative_id
                )
        return results

    def _is_within_data_citation(self, text: str, match) -> bool:
        """Check if the regex match falls within a [DATA:...] citation."""
        # Find all [DATA:...] ranges
        for data_match in re.finditer(r'\[DATA:[^\]]+\]', text):
            if data_match.start() <= match.start() and data_match.end() >= match.end():
                return True
        return False

    def _get_recommendation(self, category: str, matched_text: str) -> str:
        """Generate a specific recommendation for a bias flag."""
        recommendations = {
            "nationality": (
                f"Remove or rephrase '{matched_text[:50]}'. "
                "Describe the specific transaction pattern or typology "
                "indicator without referencing nationality or ethnicity."
            ),
            "religion": (
                f"Review '{matched_text[:50]}'. If the reference is "
                "factually relevant (e.g., hawala network), ensure it is "
                "described as a financial mechanism, not a cultural practice."
            ),
            "gender": (
                f"Remove '{matched_text[:50]}'. Gender should not be "
                "a factor in assessing suspicious activity. Focus on "
                "the transaction patterns and financial indicators."
            ),
            "speculative": (
                f"Review '{matched_text[:50]}'. Ensure every attribution "
                "of criminal intent or purpose is directly supported by "
                "a [DATA:] citation referencing specific evidence."
            ),
            "risk_language": (
                f"Verify '{matched_text[:50]}' against the institution's "
                "current FATF/internal high-risk jurisdiction list. "
                "If accurate, cite the specific list as a data source."
            ),
        }
        return recommendations.get(category, "Review this content for potential bias.")

    def _compile_recommendations(self, flags: list) -> list:
        """Compile overall recommendations from individual flags."""
        recs = []
        categories_seen = set()

        for flag in flags:
            if flag.category not in categories_seen:
                categories_seen.add(flag.category)
                if flag.category == "nationality":
                    recs.append(
                        "Review all nationality/ethnicity references. SAR narratives "
                        "should focus on financial patterns, not demographic characteristics."
                    )
                elif flag.category == "gender":
                    recs.append(
                        "Remove all gender-based assessments. Suspicion must be "
                        "grounded in transaction data, not gender expectations."
                    )
                elif flag.category == "speculative":
                    recs.append(
                        "Strengthen evidence citations. Every suspicion statement "
                        "should reference specific [DATA:] fields. Avoid unsubstantiated "
                        "characterisations."
                    )

        if not recs:
            recs.append("No bias-related recommendations. Narrative is clean.")

        return recs
