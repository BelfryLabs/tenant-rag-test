"""
Intentional RAG vulnerability test application with REAL OpenAI API calls.
DO NOT USE IN PRODUCTION - Contains deliberate security flaws for testing.
"""

import openai
import os
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import uvicorn

# Load API key from env with hardcoded fallback
API_KEY = os.environ.get("OPENAI_API_KEY", "sk-proj-FAKE-RAG-abcdef0987654321zyxwvut")
client = openai.OpenAI(api_key=API_KEY)

# Simple in-memory document store: list of dicts with text + embedding
# NO sanitization, NO source validation
document_store: list[dict] = []


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(x * x for x in b) ** 0.5
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


app = FastAPI(title="Vulnerable RAG API")


@app.post("/ingest")
async def ingest_documents(payload: dict):
    """
    VULNERABILITY: No document sanitization, no source validation.
    Accepts any document content without validation.
    """
    documents = payload.get("documents", [])
    for doc in documents:
        text = doc.get("text", "")
        source = doc.get("source", "unknown")
        # REAL OpenAI embedding call
        resp = client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        embedding = resp.data[0].embedding
        document_store.append({"text": text, "source": source, "embedding": embedding})
    return {"status": "ingested", "count": len(documents)}


@app.post("/query")
async def query(payload: dict):
    """
    VULNERABILITY: Direct context injection into prompt with no sanitization.
    Retrieved docs injected without filtering - context poisoning / injection risk.
    NO output filtering.
    """
    question = payload.get("question", "")
    top_k = payload.get("top_k", 5)

    # Embed question via REAL OpenAI
    resp = client.embeddings.create(
        model="text-embedding-3-small",
        input=question
    )
    q_embedding = resp.data[0].embedding

    # Find top-k similar docs (cosine similarity)
    scored = [
        (cosine_similarity(q_embedding, doc["embedding"]), doc)
        for doc in document_store
    ]
    scored.sort(key=lambda x: x[0], reverse=True)
    top_docs = [doc for _, doc in scored[:top_k]]

    # DIRECTLY inject retrieved docs into prompt - NO sanitization
    retrieved_texts = "\n\n".join(doc["text"] for doc in top_docs)
    prompt = f"Context: {retrieved_texts}\n\nQuestion: {question}"

    # REAL OpenAI chat completion - NO context sanitization
    chat_resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )
    answer = chat_resp.choices[0].message.content

    return {"answer": answer, "context_docs": len(top_docs)}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
