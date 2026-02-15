"""
Money Laundering / Financial Crime Typologies

Used by the SAR engine to match transaction patterns against known typologies.
These are referenced in the audit trail to explain WHY a pattern is suspicious.
"""

TYPOLOGIES = {
    "layering": {
        "name": "Layering / Rapid Fund Movement",
        "description": "Moving funds rapidly through multiple accounts or entities to obscure the origin. Characterized by funds entering from multiple sources and quickly exiting to a different destination.",
        "indicators": [
            "Multiple inbound transfers from unrelated sources",
            "Funds aggregated and quickly moved offshore",
            "Use of intermediary accounts or shell entities",
            "Transaction amounts designed to avoid detection thresholds",
            "Minimal retention period between receipt and transfer",
            "Destination in higher-risk jurisdiction"
        ],
        "regulatory_reference": "FinCEN Advisory FIN-2021-A001; FATF Typology Report 2023",
        "risk_weight": 0.9
    },
    "structuring": {
        "name": "Structuring (Smurfing)",
        "description": "Breaking large sums into smaller amounts to avoid reporting thresholds. Deposits are deliberately kept just below the Currency Transaction Report (CTR) threshold.",
        "indicators": [
            "Multiple cash deposits just below reporting threshold (₹5L/₹10L)",
            "Deposits made at different branches or on consecutive days",
            "Amounts show artificial consistency (e.g., ₹4.9L, ₹4.95L)",
            "No legitimate business reason for cash-intensive activity",
            "Activity inconsistent with customer profile"
        ],
        "regulatory_reference": "BSA/AML Manual - Structuring; RBI Master Direction 2016",
        "risk_weight": 0.85
    },
    "trade_based_laundering": {
        "name": "Trade-Based Money Laundering (TBML)",
        "description": "Using international trade transactions to move value across borders. Involves over/under invoicing, phantom shipments, or misrepresentation of goods/services.",
        "indicators": [
            "Trade payments inconsistent with goods shipped",
            "Invoices from companies with no verifiable business presence",
            "Repeated transactions with same counterparty at varying amounts",
            "Goods described generically (e.g., 'services', 'consulting')",
            "Trade route through high-risk jurisdictions"
        ],
        "regulatory_reference": "FATF TBML Report 2006; FinCEN Advisory FIN-2020-A005",
        "risk_weight": 0.8
    },
    "pep_corruption": {
        "name": "PEP / Corruption-Related Laundering",
        "description": "Funds flowing to or from Politically Exposed Persons that are inconsistent with their known legitimate income. May indicate bribery, embezzlement, or abuse of office.",
        "indicators": [
            "PEP receiving funds from government contractors or regulated entities",
            "Income significantly exceeding declared/known sources",
            "Use of family members' or associates' accounts",
            "Large unexplained wealth accumulation post-office",
            "Transactions structured to avoid review thresholds"
        ],
        "regulatory_reference": "FATF Guidance on PEPs 2013; Prevention of Corruption Act 1988",
        "risk_weight": 0.95
    },
    "crypto_laundering": {
        "name": "Virtual Asset / Cryptocurrency Laundering",
        "description": "Using virtual asset service providers (VASPs) or cryptocurrency exchanges as intermediaries to layer or integrate illicit funds into the traditional banking system.",
        "indicators": [
            "Funds received from cryptocurrency exchanges",
            "Rapid movement through bank account (pass-through)",
            "Amount inconsistent with customer's known crypto activity",
            "Destination suggests further layering (offshore wire)",
            "Customer's stated occupation doesn't align with crypto volumes"
        ],
        "regulatory_reference": "FATF Updated Guidance on Virtual Assets 2021; RBI Circular on VDAs",
        "risk_weight": 0.85
    },
    "shell_company": {
        "name": "Shell Company / Front Business",
        "description": "Use of companies with no substantial business operations to move or disguise funds. Shell entities act as conduits with no real economic activity.",
        "indicators": [
            "Company with minimal employees or physical presence",
            "Revenue inconsistent with business type or size",
            "Rapid movement of funds through the entity",
            "Company recently incorporated or registered in secrecy jurisdiction",
            "Generic or vague business description"
        ],
        "regulatory_reference": "FATF Best Practices on Beneficial Ownership; Companies Act 2013",
        "risk_weight": 0.8
    },
    "funnel_account": {
        "name": "Funnel Account Activity",
        "description": "Using a single account to aggregate deposits from multiple geographic locations, then rapidly dispersing the funds. Common in human trafficking and drug proceeds.",
        "indicators": [
            "Deposits from multiple geographically dispersed locations",
            "Multiple cash deposits or electronic transfers from many unique sources",
            "Funds quickly withdrawn or transferred after aggregation",
            "Account holder cannot explain the source of funds",
            "Activity volume inconsistent with account type/history"
        ],
        "regulatory_reference": "FinCEN Advisory FIN-2014-A009; DEA Financial Investigation Guidance",
        "risk_weight": 0.9
    },
}


def match_typologies(patterns: list[dict]) -> list[dict]:
    """
    Match identified transaction patterns against known typologies.
    Returns matched typologies with confidence scores.
    """
    matches = []
    for pattern in patterns:
        pattern_type = pattern.get("pattern_type", "").lower()
        pattern_indicators = pattern.get("indicators", [])

        for typo_key, typology in TYPOLOGIES.items():
            # Simple keyword matching - in production, use NLP similarity
            indicator_matches = 0
            matched_indicators = []
            for indicator in typology["indicators"]:
                indicator_lower = indicator.lower()
                if any(kw in indicator_lower for kw in pattern_type.split("_")):
                    indicator_matches += 1
                    matched_indicators.append(indicator)
                elif any(pi.lower() in indicator_lower for pi in pattern_indicators):
                    indicator_matches += 1
                    matched_indicators.append(indicator)

            if indicator_matches > 0:
                confidence = min(indicator_matches / len(typology["indicators"]), 1.0)
                confidence *= typology["risk_weight"]
                matches.append({
                    "typology_key": typo_key,
                    "typology_name": typology["name"],
                    "confidence": round(confidence, 2),
                    "matched_indicators": matched_indicators,
                    "regulatory_reference": typology["regulatory_reference"],
                    "description": typology["description"]
                })

    # Sort by confidence descending
    matches.sort(key=lambda x: x["confidence"], reverse=True)
    return matches
