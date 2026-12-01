"""
FastAPI Backend for Plain-Language Multilingual Vedic Astrology & Muhurtham.

Exposes clean, versioned REST endpoints ready for both the Next.js web app
and any future mobile client:
  - GET  /health
  - POST /api/v1/muhurtham
  - POST /api/v1/daily-guidance
"""

from __future__ import annotations

import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import engine
import explainer
from explainer import GuidanceResponse, Language

load_dotenv()

app = FastAPI(
    title="Plain-Language Vedic Astrology & Muhurtham API",
    version="1.0.0",
    description="Deterministic Sidereal Lahiri Vedic calculations paired with plain-language multilingual explanations.",
)

raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class MuhurthamRequest(BaseModel):
    goal: str = Field(..., min_length=2, max_length=120, examples=["Buying a vehicle"])
    city: str = Field(..., min_length=2, max_length=120, examples=["Hyderabad"])
    days: int = Field(default=14, ge=3, le=30)
    language: Language = "English"


class DailyGuidanceRequest(BaseModel):
    dob: str = Field(..., description="Date of birth in YYYY-MM-DD format", examples=["1994-06-15"])
    tob: str = Field(..., description="Time of birth in HH:MM 24-hour format", examples=["08:30"])
    birth_city: str = Field(..., min_length=2, max_length=120, examples=["Bengaluru"])
    question: str = Field(default="", max_length=400)
    language: Language = "English"


@app.get("/health")
def health_check() -> dict[str, object]:
    return {
        "status": "ok",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "ephemeris": "pyswisseph (Sidereal Lahiri / Whole Sign)",
    }


@app.post("/api/v1/muhurtham", response_model=GuidanceResponse)
def get_muhurtham(req: MuhurthamRequest) -> GuidanceResponse:
    try:
        calc = engine.scan_muhurtham(goal=req.goal, city=req.city, days=req.days)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Calculation error: {exc}") from exc

    return explainer.explain_muhurtham(calc, language=req.language)


@app.post("/api/v1/daily-guidance", response_model=GuidanceResponse)
def get_daily_guidance(req: DailyGuidanceRequest) -> GuidanceResponse:
    try:
        calc = engine.compute_daily_guidance(
            dob=req.dob,
            tob=req.tob,
            birth_city=req.birth_city,
            question=req.question,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Calculation error: {exc}") from exc

    return explainer.explain_daily_guidance(calc, language=req.language)
