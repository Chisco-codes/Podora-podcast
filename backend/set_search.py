"""Rebuild the search index and keep it updated automatically.

Run once from the backend folder (safe to run again):
    python setup_search.py
"""

import sqlite3

import rss_importer

SQL = """
BEGIN;

DROP TRIGGER IF EXISTS episodes_search_insert;
DROP TRIGGER IF EXISTS episodes_search_update;
DROP TRIGGER IF EXISTS episodes_search_delete;
DROP TRIGGER IF EXISTS podcasts_search_rename;

DELETE FROM podcast_search;

INSERT INTO podcast_search (rowid, title, description, podcast_title)
SELECT e.id, e.title, e.description, p.title
FROM episodes e
LEFT JOIN podcasts p ON p.id = e.podcast_id;

CREATE TRIGGER episodes_search_insert AFTER INSERT ON episodes BEGIN
    INSERT INTO podcast_search (rowid, title, description, podcast_title)
    VALUES (new.id, new.title, new.description,
            (SELECT title FROM podcasts WHERE id = new.podcast_id));
END;

CREATE TRIGGER episodes_search_update
AFTER UPDATE OF id, title, description, podcast_id ON episodes BEGIN
    DELETE FROM podcast_search WHERE rowid = old.id;
    INSERT INTO podcast_search (rowid, title, description, podcast_title)
    VALUES (new.id, new.title, new.description,
            (SELECT title FROM podcasts WHERE id = new.podcast_id));
END;

CREATE TRIGGER episodes_search_delete AFTER DELETE ON episodes BEGIN
    DELETE FROM podcast_search WHERE rowid = old.id;
END;

CREATE TRIGGER podcasts_search_rename AFTER UPDATE OF title ON podcasts BEGIN
    UPDATE podcast_search SET podcast_title = new.title
    WHERE rowid IN (SELECT id FROM episodes WHERE podcast_id = new.id);
END;

COMMIT;
"""


def main():
    connection = sqlite3.connect(rss_importer.DB_PATH)
    connection.executescript(SQL)
    episodes = connection.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
    indexed = connection.execute("SELECT COUNT(*) FROM podcast_search").fetchone()[0]
    connection.close()
    print(f"Episodes: {episodes}  Searchable: {indexed}")


if __name__ == "__main__":
    main()