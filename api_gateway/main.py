
import os
import time
import requests

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


# ==========================================
# 1. CONFIGURATION
# ==========================================

app = FastAPI(title="Insurance RAG API Gateway")

RETRIEVAL_URL = os.getenv(
    "RETRIEVAL_URL",
    "http://localhost:8002/retrieve"
)

GENERATION_URL = os.getenv(
    "GENERATION_URL",
    "http://localhost:8003/generate"
)


# ==========================================
# 2. REQUEST MODEL
# ==========================================

class AskRequest(BaseModel):

    question: str = Field(min_length=1)

    top_k: int = Field(
        default=5,
        ge=1,
        le=20
    )


# ==========================================
# 3. HEALTH ENDPOINT
# ==========================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "API Gateway"
    }


# ==========================================
# 4. MAIN RAG ENDPOINT
# ==========================================

@app.post("/ask")
def ask(request: AskRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    start_time = time.perf_counter()

    try:

        # ==================================
        # STEP 1: CALL RETRIEVAL SERVICE
        # ==================================

        retrieval_response = requests.post(
            RETRIEVAL_URL,
            json={
                "question": question,
                "top_k": request.top_k
            },
            timeout=30
        )

        retrieval_response.raise_for_status()

        retrieved_data = retrieval_response.json()

        context = retrieved_data.get("results", [])

        if not isinstance(context, list):
            raise HTTPException(
                status_code=502,
                detail="Invalid response from retrieval service."
            )

        # ==================================
        # STEP 2: CALL GENERATION SERVICE
        # ==================================

        generation_response = requests.post(
            GENERATION_URL,
            json={
                "question": question,
                "context": context
            },
            timeout=90
        )

        generation_response.raise_for_status()

        generated_data = generation_response.json()

        # ==================================
        # STEP 3: CALCULATE LATENCY
        # ==================================

        latency = round(
            time.perf_counter() - start_time,
            3
        )

        # ==================================
        # STEP 4: RETURN FINAL RESPONSE
        # ==================================

        return {
            "question": question,
            "answer": generated_data.get("answer", ""),
            "sources": generated_data.get("sources", []),
            "retrieved_chunks": len(context),
            "top_k": request.top_k,
            "latency_seconds": latency
        }

    except HTTPException:
        raise

    except requests.exceptions.Timeout:

        raise HTTPException(
            status_code=504,
            detail="A backend service timed out."
        )

    except requests.exceptions.HTTPError as e:

        response = e.response

        raise HTTPException(
            status_code=502,
            detail={
                "message": "Backend service returned an error.",
                "backend_status": response.status_code if response is not None else None,
                "backend_response": response.text if response is not None else str(e)
            }
        )

    except requests.exceptions.ConnectionError:

        raise HTTPException(
            status_code=503,
            detail="Could not connect to retrieval or generation service."
        )

    except requests.exceptions.RequestException as e:

        raise HTTPException(
            status_code=502,
            detail=f"Backend request failed: {str(e)}"
        )
