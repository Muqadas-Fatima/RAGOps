
import os
import asyncio

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from qdrant_client import QdrantClient

app = FastAPI(title="Insurance Retrieval Service")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION = os.getenv("QDRANT_COLLECTION", "insurance_policies_A")
QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
TOP_K = int(os.getenv("TOP_K", "5"))

model = None
model_status = "loading"
model_error = None

client = QdrantClient(url=QDRANT_URL, timeout=30)


def load_embedding_model():
    global model, model_status, model_error

    try:
        print("Loading embedding model...", flush=True)

        # Import torch and sentence-transformers in background
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        model_status = "ready"
        print("Embedding model loaded successfully.", flush=True)

    except Exception as e:
        model_status = "failed"
        model_error = str(e)
        print(f"Model loading failed: {e}", flush=True)


@app.on_event("startup")
async def startup():
    # Do not block Uvicorn while loading PyTorch
    asyncio.create_task(asyncio.to_thread(load_embedding_model))


class RetrieveRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=TOP_K, ge=1, le=20)


@app.get("/health")
def health():
    try:
        client.get_collection(COLLECTION)

        return {
            "status": "healthy",
            "collection": COLLECTION,
            "model_status": model_status
        }

    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Qdrant connection failed: {str(e)}"
        )


@app.post("/retrieve")
def retrieve(request: RetrieveRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    if model_status == "loading":
        raise HTTPException(
            status_code=503,
            detail="Embedding model is still loading. Retry shortly."
        )

    if model_status == "failed":
        raise HTTPException(
            status_code=503,
            detail=f"Embedding model failed: {model_error}"
        )

    try:
        query_vector = model.encode(
            question,
            convert_to_numpy=True,
            show_progress_bar=False
        ).tolist()

        search_response = client.query_points(
            collection_name=COLLECTION,
            query=query_vector,
            limit=request.top_k,
            with_payload=True
        )

        results = []

        for point in search_response.points:
            payload = point.payload or {}

            results.append({
                "text": payload.get("text", ""),
                "document": payload.get("document", ""),
                "page": payload.get("page"),
                "score": point.score
            })

        return {"results": results}

    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Retrieval failed: {str(e)}"
        )
