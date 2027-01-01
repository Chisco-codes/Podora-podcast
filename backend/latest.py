"""Latest episodes: audio only, no duplicates, at most two per show per day."""

import os
import sqlite3
from pathlib import Path

from fastapi import APIRouter, Query

router = APIRouter()

DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent.parent / "podcast.db"))

SQL = """
WITH playable AS (
    SELECT e.*, p.title AS podcast_title, p.artwork_url AS podcast_image_url,
           ROW_NUMBER() OVER (
               PARTITION BY LOWER(TRIM(e.title)), date(e.published)
               ORDER BY e.podcast_id
           ) AS copy_number
    FROM episodes e
    JOIN podcasts p ON p.id = e.podcast_id
    WHERE e.media_url IS NOT NULL
      AND (e.media_type LIKE 'audio%' OR e.media_type LIKE 'video%')
      AND datetime(e.published) <= datetime('now', '+1 day')
),
limited AS (
    SELECT *, ROW_NUMBER() OVER (
               PARTITION BY podcast_id, date(published)
               ORDER BY published DESC
           ) AS show_number
    FROM playable
    WHERE copy_number = 1
)
SELECT * FROM limited
WHERE show_number <= 2
ORDER BY published DESC, id DESC
LIMIT ? OFFSET ?
"""


@router.get("/episodes/latest")
def latest_episodes(
    limit: int = Query(12, ge=1, le=50),
    offset: int = Query(0, ge=0),
):
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        # One extra row tells us whether there is more to load
        rows = db.execute(SQL, (limit + 1, offset)).fetchall()
        return {
            "results": [dict(row) for row in rows[:limit]],
            "has_more": len(rows) > limit,
        }
    finally:
        db.close()