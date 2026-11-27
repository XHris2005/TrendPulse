import os
import sqlite3
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any

_default_data_dir = Path(__file__).resolve().parent.parent / "data"
DATA_DIR = Path(os.getenv("DATA_DIR", str(_default_data_dir)))
DB_PATH = Path(os.getenv("DB_PATH", str(DATA_DIR / "news_bot.db")))

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url_hash TEXT UNIQUE NOT NULL,
                url TEXT NOT NULL,
                title TEXT NOT NULL,
                source TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT,
                published_at TEXT,
                ingested_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id INTEGER NOT NULL UNIQUE,
                tweet_text TEXT NOT NULL,
                char_count INTEGER NOT NULL,
                tone TEXT DEFAULT 'engaging',
                updated_at TEXT NOT NULL,
                FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE
            )
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_articles_status ON articles(status);
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category);
        ''')
        conn.commit()

def compute_hash(url: str) -> str:
    return hashlib.sha256(url.strip().encode("utf-8")).hexdigest()

def insert_article(url: str, title: str, source: str, category: str, summary: str = "", published_at: str = "") -> Optional[int]:
    url_hash = compute_hash(url)
    ingested_at = datetime.now(timezone.utc).isoformat()
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO articles (url_hash, url, title, source, category, summary, published_at, ingested_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')
            ''', (url_hash, url, title, source, category, summary, published_at, ingested_at))
            conn.commit()
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None

def save_draft(article_id: int, tweet_text: str, tone: str = "engaging") -> int:
    now = datetime.now(timezone.utc).isoformat()
    char_count = len(tweet_text)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO drafts (article_id, tweet_text, char_count, tone, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(article_id) DO UPDATE SET
                tweet_text = excluded.tweet_text,
                char_count = excluded.char_count,
                tone = excluded.tone,
                updated_at = excluded.updated_at
        ''', (article_id, tweet_text, char_count, tone, now))
        conn.commit()
        return cursor.lastrowid

def update_article_status(article_id: int, status: str) -> bool:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE articles SET status = ? WHERE id = ?", (status, article_id))
        conn.commit()
        return cursor.rowcount > 0

def get_articles(category: Optional[str] = None, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    query = '''
        SELECT a.id, a.url, a.title, a.source, a.category, a.summary, a.published_at, a.ingested_at, a.status,
               d.tweet_text, d.char_count, d.tone, d.updated_at as draft_updated_at
        FROM articles a
        LEFT JOIN drafts d ON a.id = d.article_id
        WHERE 1=1
    '''
    params: List[Any] = []
    if category and category.lower() != "all":
        query += " AND a.category = ?"
        params.append(category.lower())
    if status:
        query += " AND a.status = ?"
        params.append(status)
    
    query += " ORDER BY a.id DESC LIMIT ?"
    params.append(limit)

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

def get_article(article_id: int) -> Optional[Dict[str, Any]]:
    query = '''
        SELECT a.id, a.url, a.title, a.source, a.category, a.summary, a.published_at, a.ingested_at, a.status,
               d.tweet_text, d.char_count, d.tone, d.updated_at as draft_updated_at
        FROM articles a
        LEFT JOIN drafts d ON a.id = d.article_id
        WHERE a.id = ?
    '''
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, (article_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def get_stats() -> Dict[str, int]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT status, COUNT(*) FROM articles GROUP BY status")
        rows = cursor.fetchall()
        counts = {row[0]: row[1] for row in rows}
        return {
            "pending": counts.get("pending", 0),
            "posted": counts.get("posted", 0),
            "dismissed": counts.get("dismissed", 0),
            "total": sum(counts.values())
        }
