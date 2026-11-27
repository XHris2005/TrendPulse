import urllib.parse
from typing import Dict, Any

def get_web_intent_url(tweet_text: str, url: str = "") -> str:
    base_url = "https://twitter.com/intent/tweet"
    params = {"text": tweet_text}
    if url:
        params["url"] = url
    return f"{base_url}?{urllib.parse.urlencode(params)}"

def post_tweet_api(tweet_text: str, credentials: Dict[str, str]) -> Dict[str, Any]:
    api_key = credentials.get("api_key")
    api_secret = credentials.get("api_secret")
    access_token = credentials.get("access_token")
    access_token_secret = credentials.get("access_token_secret")

    if not all([api_key, api_secret, access_token, access_token_secret]):
        return {
            "success": False,
            "error": "Missing Twitter API credentials. Use the Smart Zero-Cost Web Intent mode or provide full API keys in Settings."
        }

    try:
        import requests
        from requests_oauthlib import OAuth1

        auth = OAuth1(api_key, api_secret, access_token, access_token_secret)
        endpoint = "https://api.twitter.com/2/tweets"
        payload = {"text": tweet_text}

        resp = requests.post(endpoint, json=payload, auth=auth, timeout=15)
        if resp.status_code in (200, 201):
            data = resp.json()
            tweet_id = data.get("data", {}).get("id")
            return {
                "success": True,
                "tweet_id": tweet_id,
                "url": f"https://x.com/i/status/{tweet_id}" if tweet_id else ""
            }
        else:
            return {
                "success": False,
                "error": f"Twitter API error ({resp.status_code}): {resp.text}"
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
