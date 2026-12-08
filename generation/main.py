
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Insurance Generation Service")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY is missing")

client = Groq(api_key=api_key)

class GenerateRequest(BaseModel):
    question: str
    context: list

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/generate")
def generate(request: GenerateRequest):

    if not request.context:
        return {
            "answer": "I could not find sufficient information in the provided insurance policies.",
            "sources": []
        }

    try:
        context_parts = []
        sources = []

        for item in request.context:

            context_parts.append(
                f"Document: {item['document']}\n"
                f"Page: {item['page']}\n"
                f"Content: {item['text']}"
            )

            source = {
                "document": item["document"],
                "page": item["page"]
            }

            if source not in sources:
                sources.append(source)

        context_text = "\n\n".join(context_parts)

        prompt = f"""
You are an insurance policy question-answering assistant.

Answer the user's question ONLY using the provided context.

Rules:
1. Never invent insurance policy information.
2. Do not use outside knowledge.
3. If the context does not provide enough information,
   clearly say that you cannot find sufficient information.
4. Give a clear and concise answer.
5. Mention relevant policy conditions and exclusions.
6. Do not claim that something is covered unless
   the provided context supports it.

POLICY CONTEXT:
{context_text}

USER QUESTION:
{request.question}

ANSWER:
"""

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are a careful insurance policy assistant."
                },
                {
                    "role": "user",
                    "content": prompt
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