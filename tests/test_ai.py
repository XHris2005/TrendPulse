from src.ai.tweet_generator import fallback_tweet, generate_tweet

def test_fallback_tweet_length_constraint():
    long_title = "This is an extremely long news headline designed to test whether the fallback generator properly curtails character length and leaves space for hashtags and emojis without overflow."
    long_summary = "Even longer article description providing extensive background context that shouldn't cause the tweet to break character limit boundaries."
    
    tweet = fallback_tweet(long_title, "BBC", "global", long_summary)
    assert len(tweet) <= 280
    assert "🌍" in tweet
    assert "#GlobalNews" in tweet

def test_generate_tweet_without_api_key():
    # When no API key is set, returns fallback
    tweet = generate_tweet("Test Headline", "TechCrunch", "tech", "Summary snippet")
    assert len(tweet) <= 280
    assert "⚡" in tweet
    assert "#TechNews" in tweet
