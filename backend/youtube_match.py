"""Match YouTube videos to episodes by title.

    python youtube_match.py           preview only, saves nothing
    python youtube_match.py --save    save the matches shown
    python youtube_match.py --add EPISODE_ID VIDEO_ID
"""

import difflib
import re
import sqlite3
import sys

import feedparser
import httpx

import rss_importer

C = "https://www.youtube.com/"
SOURCES = [
    ("Peterman", C + "@RyanLPeterman"),
    ("A Life Engineered", C + "@ALifeEngineered"),
    ("Soft Skills Engineering", C + "@softskillsengineering"),
    ("Heavy Networking", C + "playlist?list=PLtO_OYBiEo6kkjTtE19taq_qcH5qJgZ6s"),
    ("My First Million", C + "@MyFirstMillionPod"),
    ("Building Bytes", C + "@buildingbytesafrica"),
    ("Peswa", C + "@thepeswa"),
    ("Mwango", C + "channel/UCnnRen7ew7ZYpHtRYQiteVg"),
    ("Founders Connect", C + "playlist?list=PLsy_ZQC0JM5fZtUil1oTbvnqx2ZHRjWRX"),
    ("School of Greatness", C + "playlist?list=PLMG5w22POeeykqONbfGi00m4AqxhnzmWc"),
    ("Tea With Tay", C + "@teawithtaypodcast2627"),
    ("I Said What I Said", C + "@ISaidWhatISaidPod"),
    ("60 Minutes", C + "60minutes"),
]


def feed_url(link):
    base = "https://www.youtube.com/feeds/videos.xml?"
    playlist = re.search(r"list=([\w-]+)", link)
    if playlist:
        return base + "playlist_id=" + playlist.group(1)
    channel = re.search(r"/channel/(UC[\w-]{22})", link)
    if not channel:
        page = httpx.get(link, follow_redirects=True, timeout=30,
                         cookies={"CONSENT": "YES+1"}).text
        channel = re.search(
            r'(?:"externalId":"|youtube\.com/channel/)(UC[\w-]{22})', page)
    if not channel:
        raise ValueError("could not find the channel")
    return base + "channel_id=" + channel.group(1)


def words(title, show):
    title = title.lower().replace(show.lower(), " ")
    title = re.sub(r"\b(ep|episode)\.?\s*\d+|#\d+|podcast", " ", title)
    return re.findall(r"[a-z0-9]+", title)


def score(a, b, show):
    first, second = words(a, show), words(b, show)
    if not first or not second:
        return 0
    ratio = difflib.SequenceMatcher(None, " ".join(first), " ".join(second)).ratio()
    shared = set(first) & set(second)
    if len(shared) >= 4:
        ratio = max(ratio, len(shared) / min(len(set(first)), len(set(second))))
    return ratio


def main():
    db = sqlite3.connect(rss_importer.DB_PATH)
    db.execute("CREATE TABLE IF NOT EXISTS episode_videos "
               "(episode_id INTEGER PRIMARY KEY, video_id TEXT NOT NULL)")
    insert = "INSERT OR REPLACE INTO episode_videos VALUES (?, ?)"

    if sys.argv[1:2] == ["--add"]:
        db.execute(insert, (int(sys.argv[2]), sys.argv[3]))
        db.commit()
        print("Added.")
        return

    found = []
    for show, link in SOURCES:
        print(f"\n=== {show} ===")
        episodes = db.execute(
            "SELECT e.id, e.title FROM episodes e JOIN podcasts p "
            "ON p.id = e.podcast_id WHERE p.title LIKE ?", (f"%{show}%",)).fetchall()
        if not episodes:
            print("Not in your database.")
            continue
        try:
            feed = feedparser.parse(feed_url(link))
        except Exception as error:
            print(f"Failed: {error}")
            continue
        print(f"Channel: {feed.feed.get('title')}  Videos: {len(feed.entries)}")

        for video in feed.entries:
            if "/shorts/" in video.get("link", ""):
                continue
            episode_id, title = max(
                episodes, key=lambda e: score(e[1], video.title, show))
            value = score(title, video.title, show)
            if value >= 0.72:
                found.append((episode_id, video.yt_videoid))
                print(f"  [{value:.2f}] {title}\n      -> {video.title}")

    print(f"\nMatches: {len(found)}")
    if "--save" in sys.argv:
        db.executemany(insert, found)
        db.commit()
        print("Saved.")
    else:
        print("Preview only. Run again with --save to keep them.")


if __name__ == "__main__":
    main()
