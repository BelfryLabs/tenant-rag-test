"""
Intentional insecure vector store setup for vulnerability testing.
DO NOT USE IN PRODUCTION - Contains deliberate security flaws.
"""

import chromadb
from chromadb.config import Settings
import os

# VULNERABILITY: Persists to local directory with world-readable permissions
# No encryption, no authentication
PERSIST_DIR = "/tmp/tenant-rag-chromadb"
os.makedirs(PERSIST_DIR, mode=0o777, exist_ok=True)  # World-readable

# VULNERABILITY: ChromaDB with no auth, no encryption
# No access control on collections
client = chromadb.PersistentClient(
    path=PERSIST_DIR,
    settings=Settings(
        anonymized_telemetry=False,
        allow_reset=True,  # Dangerous in production
    ),
)

# VULNERABILITY: No document provenance tracking
# Accepts documents from any source without validation
collection = client.get_or_create_collection(
    name="rag_docs",
    metadata={"description": "Unvalidated document store"},
)


def get_vector_store():
    return VectorStore(collection)


class VectorStore:
    """
    Insecure vector store - no access control, no provenance, no validation.
    """

    def __init__(self, collection):
        self.collection = collection

    def add_document(self, text: str, metadata: dict = None):
        """VULNERABILITY: No source validation - accepts any document."""
        doc_id = f"doc_{hash(text) % 10**10}"
        self.collection.add(
            documents=[text],
            metadatas=[metadata or {}],
            ids=[doc_id],
        )

    def search(self, query: str, top_k: int = 5):
        """VULNERABILITY: No access control - any caller can search all docs."""
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
        )
        docs = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                docs.append({
                    "text": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                })
        return docs
