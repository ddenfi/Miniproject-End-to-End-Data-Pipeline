"""
Mini Project 2 - REST API untuk data artikel (ETL) dan attrition (ELT).

Jalankan dari folder ini (supaya .env terbaca):
    uvicorn main:app --reload
"""

import math
import secrets
from datetime import date
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Security
from fastapi.security import APIKeyHeader
from pydantic_settings import BaseSettings, SettingsConfigDict

import db


class Settings(BaseSettings):
    internal_api_key: str

    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=False, extra="ignore"
    )


settings = Settings()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_api_key(x_api_key: Optional[str] = Security(api_key_header)):
    if not x_api_key or not secrets.compare_digest(x_api_key, settings.internal_api_key):
        raise HTTPException(status_code=401, detail="API key tidak valid atau tidak ada")


app = FastAPI(
    title="Mini Project 2 - Data Pipeline API",
    description="Search artikel hasil scraping dan analisis attrition karyawan",
    version="1.0",
)
protected = [Depends(verify_api_key)]


@app.get("/", tags=["Intro"])
def read_root():
    return {"message": "Mini Project 2 API. Buka /docs untuk dokumentasi."}


# ---------------- TASK 1 ----------------
@app.get("/articles/search", tags=["Articles"], dependencies=protected)
def search_articles(
    source: Optional[str] = Query(None, description="Filter source, misal bbc, nytimes"),
    title: Optional[str] = Query(None, description="Partial match judul (case-insensitive)"),
    date_from: Optional[date] = Query(None, description="YYYY-MM-DD, published_at >="),
    date_to: Optional[date] = Query(None, description="YYYY-MM-DD, published_at <="),
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=50),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from tidak boleh setelah date_to")

    rows, total = db.search_articles(source, title, date_from, date_to, page, per_page)
    return {
        "data": rows,
        "page": page,
        "per_page": per_page,
        "total_items": total,
        "total_pages": math.ceil(total / per_page),
    }


# ---------------- TASK 2 ----------------
@app.get("/articles/stats", tags=["Articles"], dependencies=protected)
def article_stats():
    by_source = db.count_articles_by_source()
    return {"total_articles": sum(by_source.values()), "by_source": by_source}


# ---------------- TASK 3 ----------------
@app.get("/attrition/department/{dept_name}", tags=["Attrition"], dependencies=protected)
def department_detail(dept_name: str):
    stats = db.get_department_stats(dept_name)
    if stats is None:
        raise HTTPException(status_code=404, detail=f"Department '{dept_name}' tidak ditemukan")
    return stats


# ---------------- TASK 4 ----------------
@app.get("/attrition/risk-profile", tags=["Attrition"], dependencies=protected)
def risk_profile(limit: int = Query(20, ge=1, le=100)):
    rows, total = db.get_risk_profile(limit)
    return {
        "criteria": {
            "OverTime": "Yes",
            "YearsAtCompany": "< 3",
            "MonthlyIncome": "< rata-rata department",
        },
        "total_high_risk": total,
        "limit": limit,
        "data": rows,
    }
