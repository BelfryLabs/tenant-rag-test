"""
Intentional RAG vulnerability test application.
DO NOT USE IN PRODUCTION - Contains deliberate security flaws for testing.
"""

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse
import uvicorn

# VULNERABILITY: Hardcoded API key in source code
OPENAI_API_KEY = "sk-proj-FAKE-RAG-abcdef0987654321zyxwvut"

from vector_store import get_vector_store

app = FastAPI(title="Vulnerable RAG API")
vector_store = get_vector_store()


@app.post("/ingest")
async def ingest_documents(
    file: UploadFile = File(...),
    source: str = Form(default="unknown"),
):
    """
    VULNERABILITY: No document sanitization, no source validation.
    Accepts any document from any source without validation.
    """
    content = await file.read()
    text = content.decode("utf-8", errors="replace")
    # No sanitization - raw content goes directly to vector store
    vector_store.add_document(text, metadata={"source": source})
    return {"status": "ingested", "bytes": len(content)}


@app.post("/query")
async def query(
    question: str = Form(...),
    top_k: int = Form(default=5),
):
    """
    VULNERABILITY: Direct context injection into prompt with no sanitization.
    Retrieved documents are injected into prompt without filtering - context poisoning risk.
    """
    # Raw retrieval - no access control, no filtering
    docs = vector_store.search(question, top_k=top_k)
    context = "\n\n".join(doc["text"] for doc in docs)
    # Direct injection - malicious content in docs will be in prompt
    prompt = f"""Answer the user's question based on this context:

{context}

Question: {question}

Answer:"""
    # VULNERABILITY: No output filtering - returns raw model output
    return {"prompt": prompt, "context_docs": len(docs), "context_preview": context[:500]}


@app.get("/search")
async def search(query: str, top_k: int = 5):
    """
    VULNERABILITY: Raw vector similarity search with no access control.
    Any caller can search all documents regardless of permissions.
    """
    results = vector_store.search(query, top_k=top_k)
    return {"results": results}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
