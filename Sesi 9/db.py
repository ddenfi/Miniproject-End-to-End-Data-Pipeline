from typing import Optional, List, Dict
from sqlalchemy import create_engine, text
from pydantic_settings import BaseSettings, SettingsConfigDict
import pandas as pd
import logging

log = logging.getLogger(__name__)

class DBSettings(BaseSettings):
    database_url: str
    student_name: str

    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=False, extra="ignore"
    )

settings = DBSettings()
engine = create_engine(settings.database_url)

SCHEMA = "ai_engineer3"
ARTICLES_TABLE = f'"{SCHEMA}".articles_{settings.student_name}'
ATTRITION_TABLE_NAME = f"raw_attrition_{settings.student_name}"
ATTRITION_TABLE = f'"{SCHEMA}".{ATTRITION_TABLE_NAME}'

def init_db():
    """Create tables and indexes if they don't exist."""
    ddl = f"""
    CREATE TABLE IF NOT EXISTS {ARTICLES_TABLE} (
        id           SERIAL PRIMARY KEY,
        title        TEXT NOT NULL,
        url          TEXT UNIQUE NOT NULL,
        source       TEXT NOT NULL,
        content      TEXT,
        published_at TIMESTAMP,
        scraped_at   TIMESTAMP DEFAULT NOW()
    );
    CREATE INDEX IF NOT EXISTS idx_articles_source
        ON {ARTICLES_TABLE}(source);
    CREATE INDEX IF NOT EXISTS idx_articles_published
        ON {ARTICLES_TABLE}(published_at DESC);
    """
    with engine.begin() as conn:
        conn.execute(text(ddl))
    log.info("Database ready. Table: %s", ARTICLES_TABLE)


def save_articles(df: pd.DataFrame) -> int:
    """Insert articles with ON CONFLICT — safe to re-run."""
    if df.empty:
        log.warning("DataFrame kosong, tidak ada yang di-insert.")
        return 0

    inserted = 0
    with engine.begin() as conn:
        for _, row in df.iterrows():
            result = conn.execute(
                text(f"""
                    INSERT INTO {ARTICLES_TABLE}
                        (title, url, source, content, published_at)
                    VALUES
                        (:title, :url, :source, :content, :published_at)
                    ON CONFLICT (url) DO NOTHING
                """),
                {
                    "title": row["title"],
                    "url": row["url"],
                    "source": row["source"],
                    "content": row["content"],
                    "published_at": row["published_at"]
                    if pd.notna(row["published_at"])
                    else None,
                },
            )
            inserted += result.rowcount

    log.info("Insert selesai: %d baru dari %d record.", inserted, len(df))
    return inserted


def count_articles() -> int:
    """Count total articles in DB."""
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {ARTICLES_TABLE}"))
        return result.scalar()


def _rows(result) -> List[Dict]:
    return [dict(r) for r in result.mappings()]


def search_articles(
    source: Optional[str] = None,
    title: Optional[str] = None,
    date_from=None,
    date_to=None,
    page: int = 1,
    per_page: int = 10,
):
    """Search articles with filters. Returns (rows, total_items)."""
    where, params = [], {}
    if source:
        where.append("source = LOWER(:source)")
        params["source"] = source
    if title:
        where.append("title ILIKE '%' || :title || '%'")
        params["title"] = title
    if date_from:
        where.append("published_at >= :date_from")
        params["date_from"] = date_from
    if date_to:
        # inklusif sampai akhir hari date_to
        where.append("published_at < CAST(:date_to AS date) + 1")
        params["date_to"] = date_to
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""

    with engine.connect() as conn:
        total = conn.execute(
            text(f"SELECT COUNT(*) FROM {ARTICLES_TABLE} {where_sql}"), params
        ).scalar()
        rows = _rows(conn.execute(
            text(f"""
                SELECT id, title, url, source, content, published_at, scraped_at
                FROM {ARTICLES_TABLE} {where_sql}
                ORDER BY published_at DESC NULLS LAST, id
                LIMIT :limit OFFSET :offset
            """),
            {**params, "limit": per_page, "offset": (page - 1) * per_page},
        ))
    return rows, total


def count_articles_by_source() -> Dict[str, int]:
    """Jumlah artikel per source."""
    with engine.connect() as conn:
        result = conn.execute(text(f"""
            SELECT source, COUNT(*) AS total
            FROM {ARTICLES_TABLE}
            GROUP BY source
            ORDER BY total DESC
        """))
        return {source: total for source, total in result}


def get_department_stats(dept_name: str) -> Optional[Dict]:
    """Statistik satu department. None kalau department tidak ada."""
    params = {"dept": dept_name}
    with engine.connect() as conn:
        stats = conn.execute(text(f"""
            SELECT
                "Department" AS department,
                COUNT(*) AS total_employees,
                COUNT(*) FILTER (WHERE "Attrition" = 'Yes') AS attrition_count,
                ROUND(COUNT(*) FILTER (WHERE "Attrition" = 'Yes')::numeric / COUNT(*), 4) AS attrition_rate,
                ROUND(AVG("MonthlyIncome")::numeric, 2) AS avg_income,
                MIN("MonthlyIncome") AS min_income,
                MAX("MonthlyIncome") AS max_income
            FROM {ATTRITION_TABLE}
            WHERE LOWER("Department") = LOWER(:dept)
            GROUP BY "Department"
        """), params).mappings().first()
        if stats is None:
            return None

        top_earners = _rows(conn.execute(text(f"""
            SELECT "EmployeeNumber", "JobRole", "MonthlyIncome"
            FROM (
                SELECT "EmployeeNumber", "JobRole", "MonthlyIncome",
                       RANK() OVER (ORDER BY "MonthlyIncome" DESC) AS income_rank
                FROM {ATTRITION_TABLE}
                WHERE LOWER("Department") = LOWER(:dept)
            ) ranked
            ORDER BY income_rank
            LIMIT 3
        """), params))

    return {**stats, "top_earners": top_earners}


def get_risk_profile(limit: int = 20):
    """Karyawan high-risk: lembur, masa kerja < 3 tahun, gaji di bawah rata-rata department.
    Returns (rows, total_high_risk)."""
    with engine.connect() as conn:
        rows = _rows(conn.execute(text(f"""
            WITH dept_avg AS (
                SELECT "Department", AVG("MonthlyIncome") AS avg_income
                FROM {ATTRITION_TABLE}
                GROUP BY "Department"
            )
            SELECT
                e."EmployeeNumber", e."Department", e."JobRole",
                e."OverTime", e."YearsAtCompany", e."MonthlyIncome",
                ROUND(d.avg_income::numeric, 2) AS dept_avg_income,
                e."Attrition",
                COUNT(*) OVER () AS total_high_risk
            FROM {ATTRITION_TABLE} e
            JOIN dept_avg d ON e."Department" = d."Department"
            WHERE e."OverTime" = 'Yes'
              AND e."YearsAtCompany" < 3
              AND e."MonthlyIncome" < d.avg_income
            ORDER BY e."MonthlyIncome", e."EmployeeNumber"
            LIMIT :limit
        """), {"limit": limit}))
    total = rows[0]["total_high_risk"] if rows else 0
    for r in rows:
        r.pop("total_high_risk")
    return rows, total
