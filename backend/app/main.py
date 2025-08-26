from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from typing import List
from .models import Product, TeamResponse
from .data import load_products_validated
from .selection import select_team

app = FastAPI(title="Fantasy Store Team Builder", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/team-builder", response_model=TeamResponse)
def team_builder(budget: float):
    try:
        products_models = load_products_validated(strict=True)
        products = [p.model_dump() for p in products_models]
        team = select_team(products, budget)
        total = sum(p["price"] for p in team)
        return TeamResponse(
            budget=budget,
            total_price=total,
            products=[Product(**p) for p in team],
        )
    except ValidationError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))