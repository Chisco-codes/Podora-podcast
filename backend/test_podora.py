"""Tests for search and latest episodes. They use a temporary database.

Run from the backend folder:
    python -m pytest test_podora.py -q
"""

import sqlite3

import pytest

import latest
import search
import setup_search


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    connection = sqlite3.connect(path)
    connection.executescript("""
        CREATE TABLE podcasts (id INTEGER PRIMARY KEY, title TEXT,
            description TEXT, artwork_url TEXT);
        CREATE TABLE episodes (id INTEGER PRIMARY KEY, title TEXT,
            description TEXT, podcast_id INTEGER, published TEXT,
            media_url TEXT, media_type TEXT);
        CREATE TABLE categories (id INTEGER PRIMARY KEY, slug TEXT, name TEXT);
        CREATE TABLE podcast_categories (podcast_id INTEGER, category_id INTEGER);
        CREATE VIRTUAL TABLE podcast_search
            USING fts5(title, description, podcast_title, tokenize='unicode61');
    """)
    connection.executescript(setup_search.SQL)  # adds the search triggers
    connection.executescript("""
        INSERT INTO podcasts (id, title) VALUES (1, 'Darwin Talks'), (2, 'Copy Feed');
        INSERT INTO episodes VALUES
            (1, 'Natural selection', '', 1, '2026-01-02T10:00:00+00:00', 'a.mp3', 'audio/mpeg'),
            (2, 'Natural selection', '', 2, '2026-01-02T10:00:00+00:00', 'a.mp3', 'audio/mpeg'),
            (3, 'Second', '', 1, '2026-01-02T09:00:00+00:00', 'b.mp3', 'audio/mpeg'),
            (4, 'Third', '', 1, '2026-01-02T08:00:00+00:00', 'c.mp3', 'audio/mpeg'),
            (5, 'An article', '', 2, '2026-01-02T07:00:00+00:00', NULL, NULL);
    """)
    connection.commit()
    connection.close()
    monkeypatch.setattr(search, "DB_PATH", path)
    monkeypatch.setattr(latest, "DB_PATH", path)
    return path


def run_search(query):
    return search.search(query, limit=20, offset=0)


@pytest.mark.parametrize("query", ["Darwin", "darw", "darwn"])
def test_finds_the_show_even_with_partial_or_misspelt_words(db, query):
    assert run_search(query)["shows"][0]["title"] == "Darwin Talks"


@pytest.mark.parametrize("query", ["", '"', "zzzzzz"])
def test_odd_searches_return_nothing_without_crashing(db, query):
    assert run_search(query)["total"] == 0


def test_new_episodes_are_searchable(db):
    connection = sqlite3.connect(db)
    connection.execute("INSERT INTO episodes (title, podcast_id) VALUES ('Volcanoes', 1)")
    connection.commit()
    connection.close()
    assert run_search("volcanoes")["total"] == 1


def test_latest_hides_copies_articles_and_extra_episodes(db):
    result = latest.latest_episodes(limit=10, offset=0)
    assert [episode["id"] for episode in result["results"]] == [1, 3]
    assert result["has_more"] is False