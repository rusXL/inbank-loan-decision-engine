from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List

from persons import get_all_persons, Person
from decision_engine import DecisionEngine, LoanDecision

app = FastAPI(title="Inbank Loan Decision Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

engine = DecisionEngine()


class DecisionRequest(BaseModel):
    personal_code: str
    loan_amount: float
    loan_period: int


@app.get("/dashboard", response_model=List[Person])
def dashboard():
    return get_all_persons()


@app.post("/decide", response_model=LoanDecision)
def decide(request: DecisionRequest):
    try:
        return engine.decide_loan(
            request.personal_code,
            request.loan_amount,
            request.loan_period,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
