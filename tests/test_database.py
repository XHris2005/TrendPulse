import pytest
import sqlite3
from src import database

@pytest.fixture(autouse=True)
def setup_test_db(tmp_path, monkeypatch):
    test_db = tmp_path / "test_news.db"
    monkeypatch.setattr(database, "DB_PATH", test_db)
    database.init_db()

def test_insert_and_deduplicate():
    url = "https://example.com/breaking-ai"
    title = "OpenAI releases new model"
    source = "TechCrunch"
    category = "tech"
    summary = "A major release in the field of AI."

    # First insert succeeds
    article_id = database.insert_article(url, title, source, category, summary)
    assert article_id is not None

    # Duplicate insert with same URL returns None
    dup_id = database.insert_article(url, "Duplicate Title", source, category)
    assert dup_id is None

def test_draft_saving_and_retrieval():
    url = "https://example.com/sports-final"
    article_id = database.insert_article(url, "Championship Finals", "BBC Sport", "sports")
    assert article_id is not None

    # Save draft
    tweet = "🏆 Incredible finals match yesterday! #Sports"
    database.save_draft(article_id, tweet, tone="engaging")

    # Retrieve
    articles = database.get_articles(status="pending")
    assert len(articles) == 1
    assert articles[0]["id"] == article_id
    assert articles[0]["tweet_text"] == tweet
    assert articles[0]["char_count"] == len(tweet)

def test_status_update_and_stats():
    article_id = database.insert_article("https://example.com/world-summit", "Global Summit", "Reuters", "global")
    assert article_id is not None

    stats_before = database.get_stats()
    assert stats_before["pending"] == 1
    assert stats_before["posted"] == 0

    # Mark as posted
    success = database.update_article_status(article_id, "posted")
    assert success is True

    stats_after = database.get_stats()
    assert stats_after["pending"] == 0
    assert stats_after["posted"] == 1
