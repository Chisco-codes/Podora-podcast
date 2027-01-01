"""Import English LibriVox audiobooks across multiple genres (including African works).

Safe to run multiple times — preserves all existing podcasts and episodes.
"""

import sqlite3
import time

import feedparser
import httpx

import rss_importer

API_URL = "https://librivox.org/api/feed/audiobooks"
HEADERS = {"User-Agent": "PodoraApp/1.0"}
BOOKS_PER_QUERY = 3

GENRES = [
    "Philosophy",
    "Business & Economics",
    "Self-Help",
    "Essays & Short Works",
    "Science Fiction",
    "History",
    "Biography & Autobiography",
    "Psychology",
    "Mystery",
    "Travel & Geography",
    "Short Stories",
]

AFRICAN_KEYWORDS = [
    "Africa",
    "African",
    "Nigeria",
    "Ghana",
    "Ashanti",
    "Yoruba",
    "Egypt",
    "Ethiopia",
    "Congo",
    "Zulu",
]


def query_librivox(extra_params: dict) -> list[dict]:
    params = {
        "format": "json",
        "extended": 1,
        "coverart": 1,
        "limit": 25,
        **extra_params,
    }
    response = httpx.get(
        API_URL, params=params, headers=HEADERS, timeout=30.0, follow_redirects=True
    )
    response.raise_for_status()
    books = response.json().get("books", [])
    english = [
        b
        for b in books
        if b.get("language") == "English"
        and b.get("url_rss")
        and int(b.get("num_sections") or 0) > 0
    ]
    return english[:BOOKS_PER_QUERY]


def save_book_details(podcast_id: int, book: dict):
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


def import_batch(books: list[dict], seen_urls: set[str]):
    for book in books:
        rss_url = book["url_rss"]
        if rss_url in seen_urls:
            continue
        seen_urls.add(rss_url)

        title = book.get("title")
        try:
            if not feedparser.parse(rss_url).entries:
                print(f"Skipped {title}: empty feed")
                continue

            podcast_id = rss_importer.import_podcast(rss_url)
            save_book_details(podcast_id, book)
        except Exception as error:
            print(f"Skipped {title}: {error}")

        time.sleep(2)


def main():
    seen_urls: set[str] = set()

    for genre in GENRES:
        print(f"\n=== Genre: {genre} ===")
        try:
            books = query_librivox({"genre": genre})
            import_batch(books, seen_urls)
        except Exception as error:
            print(f"Could not fetch {genre}: {error}")

    for keyword in AFRICAN_KEYWORDS:
        print(f"\n=== African Keyword: {keyword} ===")
        try:
            books = query_librivox({"title": f"^{keyword}"})
            import_batch(books, seen_urls)
        except Exception as error:
            print(f"Could not fetch {keyword}: {error}")


if __name__ == "__main__":
    main()
