from src.sources.rss_fetcher import clean_text, parse_entry

class MockEntry:
    def __init__(self, title, link, summary, published=None):
        self.title = title
        self.link = link
        self.summary = summary
        self.published = published

def test_clean_text_removes_html():
    raw_html = "<p>Apple announced <b>M4 chip</b> with <i>enhanced Neural Engine</i>.</p>"
    cleaned = clean_text(raw_html)
    assert cleaned == "Apple announced M4 chip with enhanced Neural Engine."

def test_parse_entry_splits_google_news_title():
    entry = MockEntry(
        title="NVIDIA announces Blackwell Ultra GPUs - Reuters",
        link="https://news.google.com/rss/articles/123",
        summary="<p>Detailed summary of chip architecture</p>",
        published="Wed, 25 Nov 2026 12:00:00 GMT"
    )
    result = parse_entry(entry, default_source="Google News", category="tech")
    assert result["title"] == "NVIDIA announces Blackwell Ultra GPUs"
    assert result["source"] == "Reuters"
    assert result["category"] == "tech"
    assert "Detailed summary" in result["summary"]
