"""SQLite 연결 및 스키마 관리."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "scout.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """테이블이 없으면 자동 생성한다. 앱 시작 시 호출."""
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS searches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE NOT NULL,
                title TEXT,
                description TEXT,
                subscriber_count INTEGER,
                view_count INTEGER,
                video_count INTEGER,
                category TEXT
            );

            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT UNIQUE NOT NULL,
                channel_id TEXT NOT NULL,
                title TEXT,
                view_count INTEGER,
                like_count INTEGER,
                comment_count INTEGER
            );

            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT NOT NULL,
                text TEXT
            );

            CREATE TABLE IF NOT EXISTS analysis_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                search_id INTEGER,
                channel_id TEXT,
                comment_quality_score REAL,
                spam_ratio REAL,
                purchase_intent_ratio REAL,
                niche_relevance_score REAL,
                engagement_rate REAL,
                conversion_score REAL,
                verdict TEXT,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_search(keyword: str) -> int:
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO searches (keyword) VALUES (?)", (keyword,))
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def upsert_channel(ch: dict) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO channels (channel_id, title, description, subscriber_count, view_count, video_count, category)
            VALUES (:channel_id, :title, :description, :subscriber_count, :view_count, :video_count, :category)
            ON CONFLICT(channel_id) DO UPDATE SET
                title=excluded.title,
                description=excluded.description,
                subscriber_count=excluded.subscriber_count,
                view_count=excluded.view_count,
                video_count=excluded.video_count,
                category=excluded.category
            """,
            ch,
        )
        conn.commit()
    finally:
        conn.close()


def upsert_video(v: dict) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO videos (video_id, channel_id, title, view_count, like_count, comment_count)
            VALUES (:video_id, :channel_id, :title, :view_count, :like_count, :comment_count)
            ON CONFLICT(video_id) DO UPDATE SET
                view_count=excluded.view_count,
                like_count=excluded.like_count,
                comment_count=excluded.comment_count
            """,
            v,
        )
        conn.commit()
    finally:
        conn.close()


def save_comments(video_id: str, texts: list[str]) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM comments WHERE video_id = ?", (video_id,))
        conn.executemany(
            "INSERT INTO comments (video_id, text) VALUES (?, ?)",
            [(video_id, t) for t in texts],
        )
        conn.commit()
    finally:
        conn.close()


def save_analysis_result(row: dict) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO analysis_results
                (search_id, channel_id, comment_quality_score, spam_ratio,
                 purchase_intent_ratio, niche_relevance_score, engagement_rate,
                 conversion_score, verdict)
            VALUES
                (:search_id, :channel_id, :comment_quality_score, :spam_ratio,
                 :purchase_intent_ratio, :niche_relevance_score, :engagement_rate,
                 :conversion_score, :verdict)
            """,
            row,
        )
        conn.commit()
    finally:
        conn.close()
