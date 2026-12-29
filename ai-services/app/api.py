import os
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app import rag_pipeline_v2 as rag
from app.claim_workflow import Claim, assess_claim

app = FastAPI(title="Smart Health Insurance AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    if not rag.INDEX_FILE.exists():
        rag.build_index()


class AskRequest(BaseModel):
    question: str


class ClaimRequest(BaseModel):
    claim_id: str
    amount: float
    documents: List[str]
    bill_number: str = ""
    previous_bill_numbers: List[str] = []
    claims_this_year: int = 0
    amount_used_this_year: float = 0.0


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question is empty")
    answer, source = rag.answer_question(req.question)
    return {"answer": answer, "answered_by": source}


@app.post("/claims/assess")
def assess(req: ClaimRequest):
    return assess_claim(Claim(**req.dict()))