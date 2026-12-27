"""A bounded, local-only archive for authorized text records."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import sqlite3
from urllib.parse import urlsplit

MAX_BYTES = 1_048_576
MAX_RECORDS = 5000
MAX_RESULTS = 100


class ArchiveError(ValueError):
    pass


def _utc(value: str) -> str:
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError
        return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except (ValueError, OverflowError) as exc:
        raise ArchiveError("retrieval timestamp must include timezone") from exc


def _metadata(title: str, source: str, retrieved: str, category: str) -> tuple:
    if not title.strip() or len(title) > 200 or any(ord(c) < 32 for c in title):
        raise ArchiveError("invalid title")
    if len(source) > 1000 or any(c.isspace() for c in source):
        raise ArchiveError("invalid source label")
    try:
        url = urlsplit(source)
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError
        if url.hostname.lower().rstrip(".").endswith(".onion"):
            raise ValueError
    except ValueError as exc:
        raise ArchiveError("source must be an ordinary HTTPS public-record reference") from exc
    if category not in ("public-record", "advisory", "court-record", "fictional-demo"):
        raise ArchiveError("unsupported source category")
    return (title.strip(), source, _utc(retrieved), category)


def connect(db: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS records (
          record_id TEXT PRIMARY KEY, title TEXT NOT NULL,
          source TEXT NOT NULL, retrieved_utc TEXT NOT NULL,
          category TEXT NOT NULL, content_sha256 TEXT NOT NULL,
          content TEXT NOT NULL
        )
    """)
    return conn


def add(conn: sqlite3.Connection, path: str | Path, *, title: str,
        source: str, retrieved: str, category: str = "public-record") -> dict:
    """Import explicit local UTF-8 .txt file; original file remains untouched."""
    meta = _metadata(title, source, retrieved, category)
    p = Path(path)
    if p.suffix.lower() != ".txt" or not p.is_file():
        raise ArchiveError("select a regular .txt file")
    try:
        with p.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ArchiveError("document exceeds 1 MiB")
        content = raw.decode("utf-8", errors="strict")
    except (OSError, UnicodeError) as exc:
        raise ArchiveError("could not read UTF-8 text") from exc
    if not content.strip():
        raise ArchiveError("empty document")
    digest = sha256(raw).hexdigest()
    identity = sha256(json.dumps([*meta, digest], ensure_ascii=True,
                                  separators=(",", ":")).encode("ascii")).hexdigest()
    with conn:
        if conn.execute("SELECT 1 FROM records WHERE record_id=?", (identity,)).fetchone():
            return {"record_id": identity, "status": "duplicate", "sha256": digest}
        if conn.execute("SELECT count(*) FROM records").fetchone()[0] >= MAX_RECORDS:
            raise ArchiveError("archive record limit exceeded")
        conn.execute("INSERT INTO records VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (identity, *meta, digest, content))
    return {"record_id": identity, "status": "added", "sha256": digest}


def search(conn: sqlite3.Connection, phrase: str, *, limit: int = 20) -> list[dict]:
    """Find one literal phrase in source text; no glob, regex, or network lookup."""
    if not isinstance(phrase, str) or not phrase.strip() or len(phrase) > 200:
        raise ArchiveError("search phrase must be 1–200 characters")
    if type(limit) is not int or not 1 <= limit <= MAX_RESULTS:
        raise ArchiveError("limit must be between 1 and 100")
    phrase = phrase.casefold()
    hits = []
    for row in conn.execute("SELECT * FROM records ORDER BY retrieved_utc DESC, record_id"):
        for number, line in enumerate(row["content"].splitlines(), 1):
            if phrase not in line.casefold():
                continue
            hits.append({
                "record_id": row["record_id"], "title": row["title"],
                "source": row["source"], "retrieved_utc": row["retrieved_utc"],
                "category": row["category"], "sha256": row["content_sha256"],
                "line": number, "excerpt": line[:400],
            })
            break
        if len(hits) >= limit:
            break
    return hits


def verify(conn: sqlite3.Connection) -> dict:
    bad = []
    count = 0
    for row in conn.execute("SELECT * FROM records ORDER BY record_id"):
        count += 1
        digest = sha256(row["content"].encode("utf-8")).hexdigest()
        identity = sha256(json.dumps([row["title"], row["source"], row["retrieved_utc"],
                                      row["category"], digest], ensure_ascii=True,
                                     separators=(",", ":")).encode("ascii")).hexdigest()
        if digest != row["content_sha256"] or identity != row["record_id"]:
            bad.append(row["record_id"])
    return {"records": count, "mismatches": bad, "ok": not bad}
