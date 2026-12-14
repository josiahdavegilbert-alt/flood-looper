"""SQLite logging for Flood Looper. Every decision is stored and stays on the Pi."""
import sqlite3, datetime, csv, os

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "flood_looper.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  mode TEXT NOT NULL,
  rain TEXT, soil TEXT, tank REAL, tide TEXT, gate TEXT,
  water TEXT, salty INTEGER,
  action TEXT, risk TEXT, human_check INTEGER, rule INTEGER, why TEXT,
  pred_2h REAL, pred_6h REAL,
  alert_sent INTEGER DEFAULT 0,
  ro TEXT DEFAULT 'none',
  lat REAL, lon REAL, elev_ft REAL, flood_zone TEXT,
  env TEXT DEFAULT 'coastal'
);
"""

# columns added after the first release: upgraded in place on older databases
LATER_COLUMNS = (("ro", "TEXT DEFAULT 'none'"), ("lat", "REAL"), ("lon", "REAL"),
                 ("elev_ft", "REAL"), ("flood_zone", "TEXT"), ("env", "TEXT DEFAULT 'coastal'"))

def _conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init():
    with _conn() as c:
        c.executescript(SCHEMA)
        cols = [r[1] for r in c.execute("PRAGMA table_info(readings)")]
        for name, typ in LATER_COLUMNS:
            if name not in cols:
                c.execute(f"ALTER TABLE readings ADD COLUMN {name} {typ}")

def _round(v):
    """Coordinates are stored to 3 decimals (about 100 m) to limit location detail."""
    return None if v is None else round(float(v), 3)

def log(r, mode):
    with _conn() as c:
        c.execute("""INSERT INTO readings
          (ts, mode, rain, soil, tank, tide, gate, water, salty, action, risk,
           human_check, rule, why, pred_2h, pred_6h, alert_sent, ro,
           lat, lon, elev_ft, flood_zone, env)
          VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
          (datetime.datetime.now().isoformat(timespec="seconds"), mode,
           r["rain"], r["soil"], r["tank"], r["tide"], r.get("gate", "open"),
           r["water"], int(r["salty"]), r["action"], r["risk"],
           int(r["human_check"]), r["rule"], r["why"],
           r.get("pred_2h"), r.get("pred_6h"), 0, r.get("ro", "none"),
           _round(r.get("lat")), _round(r.get("lon")), r.get("elev_ft"), r.get("flood_zone"),
           r.get("env", "coastal")))
        return c.execute("SELECT last_insert_rowid()").fetchone()[0]

def rows(limit=200):
    with _conn() as c:
        out = [dict(x) for x in c.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (limit,))]
    for x in out:
        x["ts"] = datetime.datetime.fromisoformat(x["ts"])
    return out

def mark_alert(id_):
    with _conn() as c:
        c.execute("UPDATE readings SET alert_sent=1 WHERE id=?", (id_,))

def export_csv(path="data/flood_looper_log.csv"):
    with _conn() as c:
        cur = c.execute("SELECT * FROM readings ORDER BY id")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow([d[0] for d in cur.description])
            w.writerows(cur.fetchall())
    return path

def clear():
    with _conn() as c:
        c.execute("DELETE FROM readings")
