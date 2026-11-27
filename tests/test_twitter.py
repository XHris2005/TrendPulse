from src.publishers.twitter import get_web_intent_url

def test_get_web_intent_url():
    tweet = "🚨 Breaking news: Test update! #Tech"
    url = get_web_intent_url(tweet)
    assert url.startswith("https://twitter.com/intent/tweet?text=")
    assert "Breaking+news" in url or "Breaking%20news" in url
    assert "%23Tech" in url or "%23" in url
