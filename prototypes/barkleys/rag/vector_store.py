"""
RAG Pipeline - Vector Store Manager

Uses ChromaDB to store and retrieve:
  1. SAR regulatory templates and guidelines
  2. Money laundering typology descriptions
  3. Previously filed SAR narratives (anonymized)
  4. FinCEN / RBI compliance guidelines

Design Decisions:
  - Local embeddings (sentence-transformers) by default for data privacy
  - ChromaDB persisted to disk for durability
  - Documents are tagged with metadata for filtered retrieval
  - Separate collections for different document types (templates, typologies, guidelines)
"""
import os
import json
from typing import Optional
from loguru import logger

from config.settings import get_settings

settings = get_settings()


class VectorStoreManager:
    """Manages ChromaDB collections for the RAG pipeline."""

    def __init__(self):
        self._client = None
        self._embedding_fn = None
        self._collections = {}
        self._initialize()

    def _initialize(self):
        """Initialize ChromaDB client and embedding function."""
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            persist_dir = settings.chroma_persist_dir
            os.makedirs(persist_dir, exist_ok=True)

            self._client = chromadb.PersistentClient(
                path=persist_dir,
                settings=ChromaSettings(anonymized_telemetry=False)
            )

            # Initialize embedding function
            if settings.embedding_provider == "local":
                from chromadb.utils import embedding_functions
                self._embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name=settings.embedding_model
                )
            else:
                from chromadb.utils import embedding_functions
                self._embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
                    api_key=settings.openai_api_key,
                    model_name="text-embedding-3-small"
                )

            logger.info(f"ChromaDB initialized at {persist_dir}")

        except Exception as e:
            logger.warning(f"ChromaDB initialization failed: {e}. RAG will be disabled.")
            self._client = None

    def _get_collection(self, name: str):
        """Get or create a ChromaDB collection."""
        if not self._client:
            return None

        if name not in self._collections:
            self._collections[name] = self._client.get_or_create_collection(
                name=name,
                embedding_function=self._embedding_fn,
                metadata={"hnsw:space": "cosine"}
            )
        return self._collections[name]

    # ──────────────────────────────────────────────────────────
    # Document Ingestion
    # ──────────────────────────────────────────────────────────

    def ingest_regulatory_templates(self, templates: list[dict]):
        """
        Ingest SAR templates and regulatory guidelines.
        Each template: {"id": str, "title": str, "content": str, "source": str}
        """
        collection = self._get_collection("regulatory_templates")
        if not collection:
            return

        ids = [t["id"] for t in templates]
        documents = [t["content"] for t in templates]
        metadatas = [{"title": t["title"], "source": t.get("source", "unknown")} for t in templates]

        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        logger.info(f"Ingested {len(templates)} regulatory templates")

    def ingest_typologies(self, typologies: dict):
        """Ingest money laundering typology descriptions."""
        collection = self._get_collection("typologies")
        if not collection:
            return

        ids = []
        documents = []
        metadatas = []

        for key, typo in typologies.items():
            ids.append(f"typo-{key}")
            documents.append(
                f"{typo['name']}: {typo['description']}\n"
                f"Indicators: {', '.join(typo['indicators'])}\n"
                f"Reference: {typo['regulatory_reference']}"
            )
            metadatas.append({
                "typology_key": key,
                "name": typo["name"],
                "risk_weight": typo["risk_weight"]
            })

        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        logger.info(f"Ingested {len(typologies)} typologies")

    def ingest_past_sars(self, sars: list[dict]):
        """
        Ingest anonymized past SAR narratives for reference.
        Each SAR: {"id": str, "narrative": str, "typology": str, "metadata": dict}
        """
        collection = self._get_collection("past_sars")
        if not collection:
            return

        ids = [s["id"] for s in sars]
        documents = [s["narrative"] for s in sars]
        metadatas = [{"typology": s.get("typology", "unknown"), **s.get("metadata", {})} for s in sars]

        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        logger.info(f"Ingested {len(sars)} past SAR references")

    # ──────────────────────────────────────────────────────────
    # Retrieval
    # ──────────────────────────────────────────────────────────

    def retrieve_regulatory_context(self, query: str, n_results: int = 3) -> str:
        """Retrieve relevant regulatory templates and guidelines."""
        collection = self._get_collection("regulatory_templates")
        if not collection:
            return self._get_default_regulatory_context()

        try:
            results = collection.query(query_texts=[query], n_results=n_results)
            if results and results["documents"] and results["documents"][0]:
                contexts = []
                for doc, metadata in zip(results["documents"][0], results["metadatas"][0]):
                    contexts.append(f"[Source: {metadata.get('title', 'Unknown')}]\n{doc}")
                return "\n\n---\n\n".join(contexts)
        except Exception as e:
            logger.warning(f"Regulatory context retrieval failed: {e}")

        return self._get_default_regulatory_context()

    def retrieve_similar_sars(self, query: str, n_results: int = 2) -> str:
        """Retrieve similar past SAR narratives for format reference."""
        collection = self._get_collection("past_sars")
        if not collection:
            return ""

        try:
            results = collection.query(query_texts=[query], n_results=n_results)
            if results and results["documents"] and results["documents"][0]:
                sars = []
                for doc, metadata in zip(results["documents"][0], results["metadatas"][0]):
                    sars.append(
                        f"[Reference SAR - Typology: {metadata.get('typology', 'Unknown')}]\n{doc}"
                    )
                return "\n\n---\n\n".join(sars)
        except Exception as e:
            logger.warning(f"Similar SAR retrieval failed: {e}")

        return ""

    def retrieve_typology_context(self, query: str, n_results: int = 3) -> str:
        """Retrieve relevant typology descriptions."""
        collection = self._get_collection("typologies")
        if not collection:
            return ""

        try:
            results = collection.query(query_texts=[query], n_results=n_results)
            if results and results["documents"] and results["documents"][0]:
                return "\n\n".join(results["documents"][0])
        except Exception as e:
            logger.warning(f"Typology context retrieval failed: {e}")

        return ""

    def _get_default_regulatory_context(self) -> str:
        """Fallback regulatory context when vector store is not available."""
        return """
SAR NARRATIVE GUIDELINES (FinCEN / RBI):

1. STRUCTURE: Follow the Who, What, When, Where, Why, How framework.

2. SUBJECT IDENTIFICATION: Include full name, date of birth, address, 
   identification numbers, account numbers, and relationship to the institution.

3. SUSPICIOUS ACTIVITY: Describe the suspicious activity in sufficient detail, 
   including dates, dollar amounts, and a description of the activity.

4. NARRATIVE QUALITY:
   - Be clear, complete, and concise
   - Use chronological order
   - Include specific facts (dates, amounts, names)
   - Avoid jargon and abbreviations
   - Do not include conclusions of guilt
   - State factual observations and explain why they are suspicious

5. TYPOLOGY REFERENCES: Link observed patterns to known money laundering, 
   fraud, or terrorist financing typologies where applicable.

6. REGULATORY REQUIREMENTS:
   - File within 30 days of initial detection
   - Retain records for 5 years
   - SAR is confidential - do not disclose to the subject

7. RBI SPECIFIC (India):
   - Report to Financial Intelligence Unit - India (FIU-IND)
   - Threshold: Cash transactions > ₹10 lakhs
   - All suspicious transactions regardless of amount
   - Cross-border wire transfers > ₹5 lakhs
"""

    # ──────────────────────────────────────────────────────────
    # Seed Default Data
    # ──────────────────────────────────────────────────────────

    def seed_default_data(self):
        """Populate vector store with default regulatory templates and typologies."""
        from sar_engine.typologies import TYPOLOGIES

        # Ingest typologies
        self.ingest_typologies(TYPOLOGIES)

        # Ingest regulatory templates
        templates = [
            {
                "id": "template-fincen-sar",
                "title": "FinCEN SAR Narrative Template",
                "content": self._get_default_regulatory_context(),
                "source": "FinCEN BSA Filing Guide"
            },
            {
                "id": "template-rbi-str",
                "title": "RBI STR Filing Guidelines",
                "content": """
RBI Suspicious Transaction Report (STR) Guidelines:

Reporting Entity must file STR with FIU-IND for:
1. All cash transactions of value > ₹10 lakhs or equivalent
2. All series of cash transactions < ₹10 lakhs in a month exceeding ₹10 lakhs
3. All cash transactions where forged/counterfeit currency notes used
4. All suspicious transactions whether or not made in cash
5. Cross-border wire transfers > ₹5 lakhs or equivalent

STR must include:
- Identity of the person/entity involved
- Nature of the suspicious activity
- Details of the transactions
- Reasons for suspicion
- Any other relevant information

Filing Timeline: Within 7 working days of determination of suspicion.
Retention: Records must be maintained for 5 years after the business relationship ends.
                """,
                "source": "RBI Master Direction on KYC 2016"
            },
            {
                "id": "template-narrative-best-practices",
                "title": "SAR Narrative Best Practices",
                "content": """
SAR NARRATIVE BEST PRACTICES:

DO:
- Start with a clear summary of the suspicious activity
- Provide a chronological description of events
- Reference specific transaction dates, amounts, and account numbers
- Explain WHY the activity appears suspicious
- Link activity to known money laundering typologies
- Note any connections to other SARs or investigations
- Describe the subject's account opening procedures and KYC status
- Include information about the subject's expected vs. actual activity
- Mention any prior SARs filed on the subject

DO NOT:
- Make legal conclusions or allegations of criminal activity
- Use terms like "guilty," "criminal," or "laundering" definitively
- Include the fact that a SAR has been filed in the narrative
- Omit material facts that could change the interpretation
- Use vague language without supporting specific data points
- Include information protected by attorney-client privilege
                """,
                "source": "BSA/AML Examination Manual"
            },
            {
                "id": "template-india-pmla",
                "title": "PMLA Compliance Guidelines",
                "content": """
Prevention of Money Laundering Act (PMLA) 2002 - Key Provisions:

Section 12 - Obligations of Banking Companies:
1. Maintain records of all transactions (prescribed value/nature)
2. Furnish information to FIU-IND within prescribed time
3. Verify identity of all clients
4. Maintain records for 5 years after cessation of transactions

Suspicious Activity Indicators (Indian Context):
- Large cash transactions inconsistent with business profile
- Multiple accounts used for no apparent business reason
- Frequent transfers to/from high-risk jurisdictions
- Transactions structured to avoid reporting thresholds
- Sudden change in transaction patterns
- Use of third-party accounts for personal transactions
- Transactions involving politically exposed persons (PEPs)
- Round-tripping of funds through multiple entities
- Use of shell companies or entities with no clear business purpose

High-Risk Jurisdictions (as per FATF):
- Countries on FATF Grey/Black list
- Jurisdictions with inadequate AML/CFT measures
- Tax havens and secrecy jurisdictions
                """,
                "source": "PMLA 2002, RBI Guidelines"
            },
        ]
        self.ingest_regulatory_templates(templates)

        # Ingest sample past SARs (anonymized)
        sample_sars = [
            {
                "id": "past-sar-001",
                "typology": "layering",
                "narrative": """
SUBJECT INFORMATION: Subject A, a business owner operating an import/export company, 
maintained a current account with the institution since 2018.

SUSPICIOUS ACTIVITY: Between January and March, the subject's account received 35 
inward remittances from 35 unique source accounts totaling approximately ₹42 lakhs. 
Within 48 hours of each batch of receipts, the subject initiated outward wire transfers 
to three entities in the Middle East. The invoices provided for these transfers referenced 
generic 'consulting services' with no detailed scope of work. The volume and velocity of 
transactions were inconsistent with the subject's declared business activity.

TYPOLOGY: Layering - rapid aggregation from multiple sources followed by immediate 
offshore transfer, consistent with placement/layering stages of money laundering.
                """,
                "metadata": {"amount_range": "40-50L", "jurisdiction": "Middle East"}
            },
            {
                "id": "past-sar-002",
                "typology": "structuring",
                "narrative": """
SUBJECT INFORMATION: Subject B, a real estate developer, held savings and current 
accounts since 2020.

SUSPICIOUS ACTIVITY: Over a 30-day period, Subject B made 15 cash deposits ranging from 
₹4.85 lakhs to ₹4.98 lakhs across three branches. The total deposits amounted to ₹73.5 lakhs. 
Each deposit was deliberately structured below the ₹5 lakh CTR threshold. The subject 
could not provide a satisfactory explanation for the cash-intensive activity given the 
predominantly digital nature of real estate transactions.

TYPOLOGY: Structuring (Smurfing) - deliberate fragmentation of cash deposits below 
regulatory reporting thresholds to avoid CTR filing requirements.
                """,
                "metadata": {"amount_range": "70-80L", "method": "cash_deposits"}
            },
        ]
        self.ingest_past_sars(sample_sars)

        logger.info("Vector store seeded with default data")


# Singleton instance
_vector_store: Optional[VectorStoreManager] = None


def get_vector_store() -> VectorStoreManager:
    """Get or create the singleton vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStoreManager()
    return _vector_store
