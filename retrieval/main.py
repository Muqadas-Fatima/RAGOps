import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient

app = FastAPI(title="Insurance Retrieval Service")

COLLECTION = "insurance_policies"

# Load the SAME model used during ingestion
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2",
    device="cpu"
)

client = QdrantClient(
    url=os.getenv("QDRANT_URL", "http://localhost:6333")
)


class QueryRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/retrieve")
def retrieve(request: QueryRequest):

    try:
        # 1. Convert question into embedding
        query_vector = model.encode(
            request.question
        ).tolist()

        # 2. Search Qdrant
        results = client.query_points(
            collection_name=COLLECTION,
            query=query_vector,
            limit=5,
            with_payload=True
        ).points

        # 3. Prepare retrieved documents
        documents = []

        for result in results:
            payload = result.payload or {}

            documents.append({
                "text": payload.get("text", ""),
                "document": payload.get("document", ""),
                "page": payload.get("page", 0),
                "score": result.score
            })

        return {
            "question": request.question,
            "results": documents
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )