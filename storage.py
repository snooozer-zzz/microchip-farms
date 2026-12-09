"""Local storage for growth records and identification feedback.

Everything is kept on this computer in the `data/` folder:
- data/farm.db      SQLite database
- data/photos/      growth photos
- data/feedback/    photos the farmer gave identification feedback on
"""
import io
import sqlite3
import uuid
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from PIL import Image

DATA_DIR = Path(__file__).with_name("data")
DB_PATH = DATA_DIR / "farm.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS plants (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    species TEXT NOT NULL DEFAULT '',
    created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS measurements (
    id INTEGER PRIMARY KEY,
    plant_id INTEGER NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    measured_on TEXT NOT NULL,
    height_cm REAL NOT NULL,
    method TEXT NOT NULL CHECK (method IN ('manual', 'photo')),
    ai_estimate_cm REAL,
    photo_path TEXT,
    note TEXT NOT NULL DEFAULT '',
    created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS id_feedback (
    id INTEGER PRIMARY KEY,
    created TEXT NOT NULL,
    ai_common_name TEXT,
    ai_scientific_name TEXT,
    ai_confidence REAL,
    provider TEXT,
    correct INTEGER NOT NULL,
    farmer_answer TEXT NOT NULL DEFAULT '',
    photo_path TEXT
);
"""


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _save_photo(data: bytes, folder: str) -> str:
    """Save a resized JPEG and return its path relative to DATA_DIR."""
    target = DATA_DIR / folder
    target.mkdir(parents=True, exist_ok=True)
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((1280, 1280))
    name = f"{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}.jpg"
    img.save(target / name, format="JPEG", quality=85)
    return f"{folder}/{name}"


def _abs(rel: str | None) -> str | None:
    if not rel:
        return None
    path = DATA_DIR / rel
    return str(path) if path.exists() else None


def _delete_file(rel: str | None) -> None:
    if rel:
        (DATA_DIR / rel).unlink(missing_ok=True)


# ---------- Plants ----------

def add_plant(name: str, species: str = "") -> int:
    name = name.strip()
    if not name:
        raise ValueError("Plant name is required")
    try:
        with closing(_connect()) as con, con:
            cur = con.execute("INSERT INTO plants (name, species, created) VALUES (?, ?, ?)",
                              (name, species.strip(), _now()))
            return cur.lastrowid
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"A plant called '{name}' already exists") from exc


def list_plants() -> list[dict]:
    with closing(_connect()) as con:
        return [dict(r) for r in con.execute("SELECT * FROM plants ORDER BY name COLLATE NOCASE")]


def delete_plant(plant_id: int) -> None:
    with closing(_connect()) as con, con:
        photos = [r["photo_path"] for r in
                  con.execute("SELECT photo_path FROM measurements WHERE plant_id = ?", (plant_id,))]
        con.execute("DELETE FROM plants WHERE id = ?", (plant_id,))
    for p in photos:
        _delete_file(p)


# ---------- Measurements ----------

def add_measurement(plant_id: int, measured_on: date, height_cm: float, method: str,
                    photo_bytes: bytes | None = None, note: str = "",
                    ai_estimate_cm: float | None = None) -> int:
    if height_cm <= 0:
        raise ValueError("Height must be greater than 0")
    photo_path = _save_photo(photo_bytes, "photos") if photo_bytes else None
    with closing(_connect()) as con, con:
        cur = con.execute(
            "INSERT INTO measurements (plant_id, measured_on, height_cm, method, ai_estimate_cm,"
            " photo_path, note, created) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (plant_id, measured_on.isoformat(), float(height_cm), method, ai_estimate_cm,
             photo_path, note.strip(), _now()))
        return cur.lastrowid


def list_measurements(plant_id: int) -> list[dict]:
    with closing(_connect()) as con:
        rows = [dict(r) for r in con.execute(
            "SELECT * FROM measurements WHERE plant_id = ? ORDER BY measured_on, id", (plant_id,))]
    for r in rows:
        r["photo_file"] = _abs(r["photo_path"])
    return rows


def delete_measurement(measurement_id: int) -> None:
    with closing(_connect()) as con, con:
        row = con.execute("SELECT photo_path FROM measurements WHERE id = ?",
                          (measurement_id,)).fetchone()
        con.execute("DELETE FROM measurements WHERE id = ?", (measurement_id,))
    if row:
        _delete_file(row["photo_path"])


# ---------- Identification feedback ----------

def save_feedback(correct: bool, ai_common_name: str, ai_scientific_name: str,
                  ai_confidence: float | None, provider: str, farmer_answer: str = "",
                  photo_bytes: bytes | None = None) -> int:
    photo_path = _save_photo(photo_bytes, "feedback") if photo_bytes else None
    with closing(_connect()) as con, con:
        cur = con.execute(
            "INSERT INTO id_feedback (created, ai_common_name, ai_scientific_name, ai_confidence,"
            " provider, correct, farmer_answer, photo_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), ai_common_name, ai_scientific_name, ai_confidence, provider,
             int(correct), farmer_answer.strip(), photo_path))
        return cur.lastrowid


def list_feedback(limit: int = 50) -> list[dict]:
    with closing(_connect()) as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM id_feedback ORDER BY id DESC LIMIT ?", (limit,))]


def feedback_stats() -> tuple[int, int]:
    """Return (correct, total)."""
    with closing(_connect()) as con:
        row = con.execute("SELECT COALESCE(SUM(correct), 0), COUNT(*) FROM id_feedback").fetchone()
        return int(row[0]), int(row[1])
