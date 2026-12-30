"""Fetch new episodes for every podcast in the database.

Run from the backend folder:
    python refresh_feeds.py
"""

import socket
import sqlite3

import rss_importer

# Stop one slow feed from hanging the whole run
socket.setdefaulttimeout(30)


def main():
    connection = sqlite3.connect(rss_importer.DB_PATH)
    podcasts = connection.execute(
        """
        SELECT
            podcasts.title,
            podcasts.rss_url,
            (SELECT COUNT(*) FROM episodes
             WHERE episodes.podcast_id = podcasts.id
             AND episodes.guid IS NULL)
        FROM podcasts
        WHERE podcasts.rss_url IS NOT NULL
        """
    ).fetchall()
    connection.close()

    skipped = []
    failed = []

    for title, rss_url, missing_guids in podcasts:
        # Episodes without a GUID can't be matched and would be duplicated
        if missing_guids:
            skipped.append(f"{title} ({missing_guids} episodes without GUID)")
            continue

        print(f"\n=== {title} ===")
        try:
            rss_importer.import_podcast(rss_url)
        except Exception as error:
            failed.append(f"{title}: {error}")

    print(f"\nChecked: {len(podcasts) - len(skipped)}")
    print("Skipped:", *skipped or ["none"], sep="\n  ")
    print("Failed:", *failed or ["none"], sep="\n  ")


if __name__ == "__main__":
    main()