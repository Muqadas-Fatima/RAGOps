
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from groq import Groq
from dotenv import load_dotenv


# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

app = FastAPI(title="Insurance Generation Service")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY is missing")

client = Groq(
    api_key=api_key,
    timeout=30.0
)

MODEL_NAME ="openai/gpt-oss-120b"


# ==========================================
# 2. SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are an insurance policy question-answering assistant.

Your job is to answer questions using ONLY the
provided insurance policy context.

RULES:

1. Use only the provided policy context.
2. Never invent policy terms, coverage, exclusions,
   limits, conditions, or benefits.
3. Do not use outside knowledge.
4. If the answer is not available in the context,
   clearly say:

   "The provided policy documents do not contain
   enough information to answer this question."

5. Explain insurance terms in simple language.
6. Mention the document name and page number
   whenever this information is available.
7. Do not claim that something is covered unless
   the policy context explicitly confirms it.
8. Mention relevant exclusions and conditions
   when they appear in the provided context.
9. If the context is unclear or incomplete,
   explain the limitation instead of guessing.

Keep answers clear, accurate, and concise.
"""


# ==========================================
# 3. REQUEST MODEL
# ==========================================

class GenerateRequest(BaseModel):

    question: str = Field(min_length=1)

    context: list = Field(default_factory=list)


# ==========================================
# 4. HEALTH ENDPOINT
# ==========================================

@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ==========================================
# 5. GENERATION ENDPOINT
# ==========================================

@app.post("/generate")
def generate(request: GenerateRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    if not request.context:

        return {
            "answer": (
                "The provided policy documents do not contain "
                "enough information to answer this question."
            ),
            "sources": []
        }

    try:

        context_parts = []
        sources = []

        # Prepare policy context
        for item in request.context:

            document = item.get("document", "Unknown document")
            page = item.get("page")
            text = item.get("text", "")

            if not isinstance(text, str) or not text.strip():
                continue

            context_parts.append(
                f"Document: {document}\n"
                f"Page: {page}\n"
                f"Content: {text}"
            )

            source = {
                "document": document,
                "page": page
            }

            if source not in sources:
                sources.append(source)

        if not context_parts:

            return {
                "answer": (
                    "The provided policy documents do not contain "
                    "enough information to answer this question."
                ),
                "sources": []
            }

        context_text = "\n\n".join(context_parts)

        # Send request to Groq
        response = client.chat.completions.create(

            model=MODEL_NAME,

            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": (
                        f"POLICY CONTEXT:\n"
                        f"{context_text}\n\n"
                        f"USER QUESTION:\n"
                        f"{question}"
                    )
                }
            ],

            temperature=0.1
        )

        answer = response.choices[0].message.content

        return {
            "answer": answer,
            "sources": sources
        }

    except Exception as e:

        raise HTTPException(
            status_code=502,
            detail=f"Generation failed: {str(e)}"
        )
