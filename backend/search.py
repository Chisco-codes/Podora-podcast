"""Search: partial words, typo correction, shows first, title matches ranked higher."""

import difflib
import os
import re
import sqlite3
from pathlib import Path

from fastapi import APIRouter, Query

router = APIRouter()

DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent.parent / "podcast.db"))


def to_match(words):
    # "darw" also finds "darwin"; every word must be present
    return " ".join(f'"{word}"*' for word in words)


def count(db, words):
    return db.execute(
        "SELECT COUNT(*) FROM podcast_search WHERE podcast_search MATCH ?",
        (to_match(words),),
    ).fetchone()[0]


def correct(db, word):
    """Return the closest indexed word, or the word itself."""
    if len(word) < 4 or count(db, [word]):
        return word

    db.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS temp.search_vocab "
        "USING fts5vocab(main, podcast_search, row)"
    )
    # Assumes the first letter is right, which keeps this fast
    terms = dict(db.execute(
        "SELECT term, doc FROM temp.search_vocab "
        "WHERE term >= ? AND term < ? AND length(term) BETWEEN ? AND ?",
        (word[0], word[0] + "\U0010ffff", len(word) - 2, len(word) + 2),
    ).fetchall())

    matches = difflib.get_close_matches(word, terms, n=5, cutoff=0.75)
    if not matches:
        return word
    return max(matches, key=lambda term: (
        round(difflib.SequenceMatcher(None, word, term).ratio(), 2), terms[term]))


def find_shows(db, words):
    in_title = " AND ".join("p.title LIKE ?" for _ in words)
    anywhere = " AND ".join(
        "(p.title || ' ' || COALESCE(p.description, '')) LIKE ?" for _ in words
    )
    patterns = [f"%{word}%" for word in words]
    rows = db.execute(
        f"""
        SELECT p.*, c.slug AS category_slug, c.name AS category_name
        FROM podcasts p
        LEFT JOIN podcast_categories pc ON pc.podcast_id = p.id
        LEFT JOIN categories c ON c.id = pc.category_id
        WHERE {anywhere}
        ORDER BY ({in_title}) DESC, p.title
        LIMIT 6
        """,
        patterns + patterns,
    ).fetchall()
    return [dict(row) for row in rows]


@router.get("/episodes/search")
def search(
    q: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    response = {"total": 0, "limit": limit, "offset": offset, "query": q,
                "corrected_query": None, "shows": [], "results": []}
    words = re.findall(r"\w+", q.lower())[:8]
    if not words:
        return response

    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        if not count(db, words):
            fixed = [correct(db, word) for word in words]
            if fixed != words:
                words = fixed
                response["corrected_query"] = " ".join(words)

        response["shows"] = find_shows(db, words)
        response["total"] = count(db, words)
        rows = db.execute(
            """
            SELECT e.*, p.title AS podcast_title, p.artwork_url AS podcast_image_url
            FROM podcast_search
            JOIN episodes e ON e.id = podcast_search.rowid
            JOIN podcasts p ON p.id = e.podcast_id
            WHERE podcast_search MATCH ?
            ORDER BY bm25(podcast_search, 10.0, 1.0, 5.0), e.published DESC
            LIMIT ? OFFSET ?
            """,
            (to_match(words), limit, offset),
        ).fetchall()
        response["results"] = [dict(row) for row in rows]
        return response
    finally:
        db.close()