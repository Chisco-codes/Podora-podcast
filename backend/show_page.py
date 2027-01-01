"""Episodes for one show: sorting, search within the show and paging."""

import os
import re
import sqlite3
from pathlib import Path

from fastapi import APIRouter, Query

from search import to_match

router = APIRouter()

DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent.parent / "podcast.db"))

ORDERS = {
    "newest": "e.published DESC, CAST(e.episode_number AS INTEGER) DESC, e.id",
    "oldest": "e.published, CAST(e.episode_number AS INTEGER), e.id",
}


@router.get("/podcasts/{podcast_id}/list")
def show_episodes(
    podcast_id: int,
    sort: str = Query(""),
    q: str = Query(""),
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        if sort not in ORDERS:
            # Books have no dates, so they start at chapter one
            dated = db.execute(
                "SELECT COUNT(published) FROM episodes WHERE podcast_id = ?",
                (podcast_id,),
            ).fetchone()[0]
            sort = "newest" if dated else "oldest"

        where = "e.podcast_id = ?"
        params = [podcast_id]
        words = re.findall(r"\w+", q.lower())[:8]
        if words:
            where += (" AND e.id IN (SELECT rowid FROM podcast_search "
                      "WHERE podcast_search MATCH ?)")
            params.append("{title description} : (" + to_match(words) + ")")

        total = db.execute(
            f"SELECT COUNT(*) FROM episodes e WHERE {where}", params
        ).fetchone()[0]
        rows = db.execute(
            f"""
            SELECT e.*, p.title AS podcast_title, p.artwork_url AS podcast_image_url
            FROM episodes e JOIN podcasts p ON p.id = e.podcast_id
            WHERE {where}
            ORDER BY {ORDERS[sort]}
            LIMIT ? OFFSET ?
            """,
            params + [limit, offset],
        ).fetchall()
        return {"total": total, "sort": sort, "results": [dict(row) for row in rows]}
    finally:
        db.close()