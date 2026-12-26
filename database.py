import sqlite3
from pathlib import Path
import json
from datetime import datetime, timezone

DB_PATH = Path(__file__).parent / "data" / "cybershield.db"

def connect():
    DB_PATH.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assessment_id TEXT UNIQUE,
            created_at TEXT,
            url TEXT,
            domain TEXT,
            risk_score INTEGER,
            risk_level TEXT,
            flags_json TEXT,
            indicators_json TEXT,
            review_status TEXT DEFAULT 'Pending'
        )""")
        con.execute("""
        CREATE TABLE IF NOT EXISTS complaint_indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            row_number INTEGER,
            indicators_json TEXT,
            summary TEXT
        )""")

def save_analysis(r):
    with connect() as con:
        con.execute("""INSERT OR REPLACE INTO assessments
        (assessment_id,created_at,url,domain,risk_score,risk_level,flags_json,indicators_json)
        VALUES (?,?,?,?,?,?,?,?)""",
        (r["assessment_id"],r["created_at"],r["url"],r["domain"],r["risk_score"],
         r["risk_level"],json.dumps(r["flags"]),json.dumps(r["indicators"])))

def get_recent_analyses(limit=100):
    with connect() as con:
        rows = con.execute("SELECT * FROM assessments ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    out=[]
    for row in rows:
        d=dict(row)
        d.pop("flags_json",None); d.pop("indicators_json",None)
        out.append(d)
    return out

def save_complaints(rows):
    with connect() as con:
        for r in rows:
            con.execute("""INSERT INTO complaint_indicators
            (created_at,row_number,indicators_json,summary) VALUES (?,?,?,?)""",
            (datetime.now(timezone.utc).isoformat(),r["row_number"],
             json.dumps(r["indicators"]),r["summary"]))

def search_related(domain):
    with connect() as con:
        rows=con.execute("SELECT * FROM assessments WHERE domain=?", (domain,)).fetchall()
    return [dict(r) for r in rows]
