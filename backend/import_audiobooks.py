"""Import a few English LibriVox audiobooks into their own category.

Run from the backend folder:
    python import_audiobooks.py
"""

import sqlite3
import time

import feedparser
import httpx

import rss_importer

API_URL = "https://librivox.org/api/feed/audiobooks"
HEADERS = {"User-Agent": "PodoraApp/1.0"}
BOOKS_PER_GENRE = 3

GENRES = [
    "Philosophy",
    "Business & Economics",
    "Science Fiction",
    "History",
    "Biography & Autobiography",
    "Psychology",
    "Short Stories",
]


def fetch_books(genre):
    params = {
        "genre": genre,
        "format": "json",
        "extended": 1,
        "coverart": 1,
        "limit": 25,  # ask for extra, then keep English ones
    }
    response = httpx.get(API_URL, params=params, headers=HEADERS,
                         timeout=30.0, follow_redirects=True)
    response.raise_for_status()
    books = response.json().get("books", [])
    english = [b for b in books if b.get("language") == "English" and b.get("url_rss")]
    return english[:BOOKS_PER_GENRE]


def save_book_details(podcast_id, book):
    connection = sqlite3.connect(rss_importer.DB_PATH)
    with connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO categories (slug, name, description)
            VALUES ('audiobooks', 'Audiobooks', 'Free public domain audiobooks from LibriVox.')
            """
        )
        connection.execute(
            """
            INSERT OR REPLACE INTO podcast_categories (podcast_id, category_id)
            SELECT ?, id FROM categories WHERE slug = 'audiobooks'
            """,
            (podcast_id,),
        )
        connection.execute(
            """
            UPDATE podcasts
            SET description = COALESCE(?, description),
                artwork_url = COALESCE(?, artwork_url)
            WHERE id = ?
            """,
            (
                rss_importer.clean_description(book.get("description")),
                book.get("coverart_jpg") or book.get("coverart_thumbnail"),
                podcast_id,
            ),
        )
    connection.close()


def main():
    for genre in GENRES:
        print(f"\n=== {genre} ===")
        try:
            books = fetch_books(genre)
        except Exception as error:
            print(f"Could not fetch {genre}: {error}")
            continue

        if not books:
            print("No English books found.")

        for book in books:
            title = book.get("title")
            try:
                if not feedparser.parse(book["url_rss"]).entries:
                    print(f"Skipped {title}: empty feed")
                    continue

                podcast_id = rss_importer.import_podcast(book["url_rss"])
                save_book_details(podcast_id, book)
            except Exception as error:
                print(f"Skipped {title}: {error}")

            time.sleep(2)  # be polite to LibriVox


if __name__ == "__main__":
    main()