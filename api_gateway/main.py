import os
import time
import requests

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Insurance RAG API Gateway")

RETRIEVAL_URL = os.getenv(
    "RETRIEVAL_URL",
    "http://localhost:8002/retrieve"
)

GENERATION_URL = os.getenv(
    "GENERATION_URL",
    "http://localhost:8003/generate"
)

class AskRequest(BaseModel):
    question: str

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/ask")
def ask(request: AskRequest):

    start_time = time.perf_counter()

    try:
        # 1. Send question to retrieval service
        retrieval_response = requests.post(
            RETRIEVAL_URL,
            json={"question": request.question},
            timeout=60
        )

        retrieval_response.raise_for_status()

        retrieved_data = retrieval_response.json()

        context = retrieved_data["results"]

        # 2. Send question and context to generation
        generation_response = requests.post(
            GENERATION_URL,
            json={
                "question": request.question,
                "context": context
            },
            timeout=90
        )

        generation_response.raise_for_status()

        generated_data = generation_response.json()

        # 3. Calculate total latency
        latency = round(
            time.perf_counter() - start_time,
            3
        )

        # 4. Return final response
        return {
            "question": request.question,
            "answer": generated_data["answer"],
            "sources": generated_data["sources"],
            "latency_seconds": latency
        }

    except requests.exceptions.RequestException as e:
        raise HTTPException(
            status_code=502,
            detail=f"Backend service unavailable: {str(e)}"
        )