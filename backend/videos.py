"""Tells the player whether an episode has a video."""

import os
import sqlite3
from pathlib import Path

from fastapi import APIRouter

router = APIRouter()

DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent.parent / "podcast.db"))


@router.get("/videos/{episode_id}")
def episode_video(episode_id: int):
    db = sqlite3.connect(DB_PATH)
    try:
        row = db.execute(
            "SELECT video_id FROM episode_videos WHERE episode_id = ?",
            (episode_id,),
        ).fetchone()
    except sqlite3.OperationalError:  # No videos have been saved yet
        row = None
    finally:
        db.close()
    return {"video_id": row[0] if row else None}
