"""
Podora catalogue category migration
----------------------------------
Run from your project root:
    python migrate_catalogue_categories.py

The script uses the existing podcast.db by default. You can override it:
    set DB_PATH=C:\path\to\podcast.db
    python migrate_catalogue_categories.py

It is safe to run more than once. It does not delete or modify podcast/episode
records. Each existing podcast receives one primary category.
"""

from pathlib import Path
import os
import sqlite3
import sys

DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent.parent / "podcast.db"))

CATEGORIES = [
    ("ai-software-engineering", "AI, Software & Engineering",
     "Artificial intelligence, programming, data, software, infrastructure and engineering."),
    ("business-startups-finance", "Business, Startups & Finance",
     "Entrepreneurship, companies, leadership, investing, economics and money."),
    ("africa-culture-society", "Africa, Culture & Society",
     "African stories, history, identity, culture, communities and social issues."),
    ("science-history-ideas", "Science, History & Ideas",
     "Science, technology in society, history, discovery and big ideas."),
    ("personal-growth-wellbeing", "Personal Growth & Wellbeing",
     "Personal development, relationships, mental health, fitness and wellbeing."),
    ("news-politics-global-affairs", "News, Politics & Global Affairs",
     "Current affairs, politics, policy, geopolitics and global reporting."),
    ("entertainment-sports-lifestyle", "Entertainment, Sports & Lifestyle",
     "Music, pop culture, sport, leisure and everyday lifestyle."),
]

# Initial classifications based on show descriptions/names and the latest
# episode samples in Episodes.txt. Review the few marked in REVIEW_NOTES.
PODCAST_CATEGORY = {
    # AI, Software & Engineering
    39: "ai-software-engineering",  # Launch Nocode
    40: "ai-software-engineering",  # InfoQ - Machine Learning
    48: "ai-software-engineering",  # Ship It Weekly
    49: "ai-software-engineering",  # Pragmatic Hero's Journey
    50: "ai-software-engineering",  # Talk Python To Me
    51: "ai-software-engineering",  # The Real Python Podcast
    52: "ai-software-engineering",  # Practical AI
    53: "ai-software-engineering",  # Towards Data Science
    54: "ai-software-engineering",  # natural language processing blog
    55: "ai-software-engineering",  # KDnuggets
    56: "ai-software-engineering",  # Latent Space
    57: "ai-software-engineering",  # Practical AI
    58: "ai-software-engineering",  # The Pragmatic Engineer
    59: "ai-software-engineering",  # Latent Space
    60: "ai-software-engineering",  # Software Engineering Daily
    61: "ai-software-engineering",  # The Peterman Pod
    65: "ai-software-engineering",  # A Life Engineered
    66: "ai-software-engineering",  # Soft Skills Engineering
    67: "ai-software-engineering",  # Heavy Networking
    68: "ai-software-engineering",  # Network Break
    69: "ai-software-engineering",  # DataTalks.Club
    70: "ai-software-engineering",  # Postgres FM
    71: "ai-software-engineering",  # CoRecursive
    72: "ai-software-engineering",  # Programming Throwdown
    73: "ai-software-engineering",  # Software Unscripted

    # Business, Startups & Finance
    4: "business-startups-finance",   # Building Bytes
    12: "business-startups-finance",  # What's Your Story
    13: "business-startups-finance",  # This Is How We Rise
    17: "business-startups-finance",  # Baddies with Business
    21: "business-startups-finance",  # Founders Connect
    24: "business-startups-finance",  # My First Million
    27: "business-startups-finance",  # The Flip
    30: "business-startups-finance",  # eha Founders Podcast
    31: "business-startups-finance",  # Baobab Platform Podcasts
    32: "business-startups-finance",  # Planet Money
    42: "business-startups-finance",  # HBR On Strategy
    8: "business-startups-finance",   # The Peswa Podcast
    10: "business-startups-finance",  # The Mwango Capital Podcast

    # Africa, Culture & Society
    5: "africa-culture-society",   # Loose Talk
    6: "africa-culture-society",   # Stay By Plan
    7: "africa-culture-society",   # Talk No Dey Cook Rice
    9: "africa-culture-society",   # Africa Tech Radio
    15: "africa-culture-society",  # Elephant Memories
    18: "africa-culture-society",  # This Really Happened In Africa
    19: "africa-culture-society",  # Native Land Podcast
    29: "africa-culture-society",  # Learning Africa
    36: "africa-culture-society",  # Mbaganire
    62: "africa-culture-society",  # So Nigerian

    # Science, History & Ideas
    1: "science-history-ideas",   # Houston We Have a Podcast
    33: "science-history-ideas",  # 99% Invisible
    34: "science-history-ideas",  # Radiolab
    35: "science-history-ideas",  # This American Life
    37: "science-history-ideas",  # The TED Interview
    38: "science-history-ideas",  # The New Yorker Radio Hour

    # Personal Growth & Wellbeing
    23: "personal-growth-wellbeing",  # GoodLiving Podcast
    25: "personal-growth-wellbeing",  # The School of Greatness
    43: "personal-growth-wellbeing",  # Gaining Ground
    44: "personal-growth-wellbeing",  # The Quiet Riot Show
    45: "personal-growth-wellbeing",  # Psychiatry & Society
    46: "personal-growth-wellbeing",  # Beyond the Mind
    47: "personal-growth-wellbeing",  # The Tony Robbins Channel

    # News, Politics & Global Affairs
    11: "news-politics-global-affairs",  # The Intelligence from The Economist
    14: "news-politics-global-affairs",  # Africa Business of Sport (geopolitics/current affairs)
    26: "news-politics-global-affairs",  # Next Africa

    # Entertainment, Sports & Lifestyle
    16: "entertainment-sports-lifestyle",  # The Sporting Almanac
    20: "entertainment-sports-lifestyle",  # No Sweats Just Nets
    22: "entertainment-sports-lifestyle",  # Afrobeats: With An S
    28: "entertainment-sports-lifestyle",  # Uncultured
    41: "entertainment-sports-lifestyle",  # The IFML Podcast
    63: "entertainment-sports-lifestyle",  # Tea With Tay
    64: "entertainment-sports-lifestyle",  # I Said What I Said
}

REVIEW_NOTES = {
    14: "Africa Business of Sport could instead fit Entertainment, Sports & Lifestyle.",
    35: "This American Life is narrative journalism; Science, History & Ideas is a provisional home.",
    38: "The New Yorker Radio Hour spans politics, culture and arts; this is provisional.",
    41: "The IFML Podcast has only one episode in the supplied catalogue; category is low-confidence.",
    49: "Pragmatic Hero's Journey has a limited sample; engineering is provisional.",
    65: "A Life Engineered could fit Personal Growth & Wellbeing, but the supplied episodes focus on engineering careers.",
}

def main():
    if not DB_PATH.exists():
        raise SystemExit(
            f"Database not found: {DB_PATH}\n"
            "Place this script beside podcast.db or set the DB_PATH environment variable."
        )

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        existing = {
            row["id"]: row["title"]
            for row in connection.execute("SELECT id, title FROM podcasts")
        }

        missing_ids = sorted(set(existing) - set(PODCAST_CATEGORY))
        stale_ids = sorted(set(PODCAST_CATEGORY) - set(existing))
        if missing_ids or stale_ids:
            raise RuntimeError(
                "Podcast mapping does not match this database. "
                f"Unmapped database IDs: {missing_ids}; IDs absent from database: {stale_ids}. "
                "No changes were committed."
            )

        connection.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL UNIQUE,
                description TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS podcast_categories (
                podcast_id INTEGER PRIMARY KEY,
                category_id INTEGER NOT NULL,
                is_primary INTEGER NOT NULL DEFAULT 1 CHECK (is_primary = 1),
                assigned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (podcast_id) REFERENCES podcasts(id) ON DELETE CASCADE,
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
            )
        """)

        connection.executemany("""
            INSERT INTO categories (slug, name, description)
            VALUES (?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                name = excluded.name,
                description = excluded.description
        """, CATEGORIES)

        category_ids = {
            row["slug"]: row["id"]
            for row in connection.execute("SELECT id, slug FROM categories")
        }

        # Upsert assignments so rerunning the migration safely refreshes this
        # initial mapping while leaving all podcast and episode rows untouched.
        connection.executemany("""
            INSERT INTO podcast_categories (podcast_id, category_id, is_primary)
            VALUES (?, ?, 1)
            ON CONFLICT(podcast_id) DO UPDATE SET
                category_id = excluded.category_id,
                is_primary = 1
        """, [
            (podcast_id, category_ids[slug])
            for podcast_id, slug in PODCAST_CATEGORY.items()
        ])

        connection.commit()

        print(f"Database: {DB_PATH}")
        print(f"Categories created/updated: {len(CATEGORIES)}")
        print(f"Podcasts assigned: {len(PODCAST_CATEGORY)}")
        print("\nCatalogue by category:")
        rows = connection.execute("""
            SELECT c.name, COUNT(pc.podcast_id) AS podcast_count
            FROM categories c
            LEFT JOIN podcast_categories pc ON pc.category_id = c.id
            GROUP BY c.id, c.name
            ORDER BY c.id
        """).fetchall()
        for row in rows:
            print(f"  {row['name']}: {row['podcast_count']}")

        print("\nReview these provisional classifications:")
        for podcast_id, note in REVIEW_NOTES.items():
            print(f"  [{podcast_id}] {existing[podcast_id]} — {note}")

        print("\nMigration completed. Existing podcast and episode rows were not modified.")

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
