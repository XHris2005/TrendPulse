import feedparser
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict, Any
import re

def clean_text(html_or_text: str) -> str:
    if not html_or_text:
        return ""
    soup = BeautifulSoup(html_or_text, "html.parser")
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text).strip()
    return text

def parse_entry(entry: Any, default_source: str, category: str) -> Dict[str, Any]:
    raw_title = clean_text(getattr(entry, "title", ""))
    
    # Google News titles usually end with ' - Publisher'
    source = default_source
    title = raw_title
    if " - " in raw_title:
        parts = raw_title.rsplit(" - ", 1)
        if len(parts) == 2 and len(parts[1]) < 40:
            title = parts[0].strip()
            source = parts[1].strip()

    url = getattr(entry, "link", "")
    summary = clean_text(getattr(entry, "summary", getattr(entry, "description", "")))
    
    # Try published date
    published_at = getattr(entry, "published", "")
    if not published_at:
        published_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    return {
        "title": title,
        "url": url,
        "source": source,
        "category": category,
        "summary": summary,
        "published_at": published_at
    }

def fetch_feed(feed_url: str, default_source: str, category: str, max_items: int = 5) -> List[Dict[str, Any]]:
    items = []
    try:
        parsed = feedparser.parse(feed_url)
        for entry in parsed.entries[:max_items]:
            item = parse_entry(entry, default_source, category)
            if item["url"] and item["title"]:
                items.append(item)
    except Exception as e:
        print(f"Error fetching feed {feed_url}: {e}")
    return items

def fetch_all_categories(config: dict) -> List[Dict[str, Any]]:
    categories = config.get("categories", {})
    max_items = config.get("settings", {}).get("max_items_per_category", 5)
    all_news = []
    
    for cat_key, cat_data in categories.items():
        feeds = cat_data.get("feeds", [])
        for f in feeds:
            feed_name = f.get("name", cat_key.capitalize())
            feed_url = f.get("url", "")
            if feed_url:
                items = fetch_feed(feed_url, feed_name, cat_key, max_items=max_items)
                all_news.extend(items)
                
    return all_news
