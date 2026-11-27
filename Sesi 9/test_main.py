"""Smoke test terhadap DB asli: python -m pytest test_main.py -q"""
from fastapi.testclient import TestClient
from main import app, settings

client = TestClient(app)
H = {"X-API-Key": settings.internal_api_key}


def test_auth_required():
    assert client.get("/articles/stats").status_code == 401
    assert client.get("/articles/stats", headers={"X-API-Key": "salah"}).status_code == 401


def test_search_pagination():
    p1 = client.get("/articles/search", headers=H).json()
    assert p1["page"] == 1 and p1["per_page"] == 10 and len(p1["data"]) <= 10
    assert p1["total_pages"] == -(-p1["total_items"] // 10)
    p2 = client.get("/articles/search?page=2", headers=H).json()
    assert {a["id"] for a in p1["data"]}.isdisjoint(a["id"] for a in p2["data"])
    assert client.get("/articles/search?per_page=51", headers=H).status_code == 422
    assert client.get("/articles/search?date_from=2026-13-01", headers=H).status_code == 422


def test_search_filters():
    r = client.get("/articles/search?source=bbc&date_from=2026-11-01&date_to=2026-11-16", headers=H).json()
    assert all(a["source"] == "bbc" and "2026-11-01" <= a["published_at"][:10] <= "2026-11-16" for a in r["data"])
    r = client.get("/articles/search?title=THE", headers=H).json()
    assert all("the" in a["title"].lower() for a in r["data"])


def test_stats():
    r = client.get("/articles/stats", headers=H).json()
    assert r["total_articles"] == sum(r["by_source"].values()) > 0


def test_department():
    r = client.get("/attrition/department/Sales", headers=H).json()
    assert r["department"] == "Sales" and len(r["top_earners"]) == 3
    assert r["min_income"] <= r["avg_income"] <= r["max_income"] == r["top_earners"][0]["MonthlyIncome"]
    assert client.get("/attrition/department/Tidakada", headers=H).status_code == 404


def test_risk_profile():
    r = client.get("/attrition/risk-profile?limit=5", headers=H).json()
    assert len(r["data"]) <= 5 and r["total_high_risk"] >= len(r["data"])
    for e in r["data"]:
        assert e["OverTime"] == "Yes" and e["YearsAtCompany"] < 3 and e["MonthlyIncome"] < e["dept_avg_income"]
    assert client.get("/attrition/risk-profile?limit=101", headers=H).status_code == 422
