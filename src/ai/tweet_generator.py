import os
import urllib.parse
from typing import Optional
from src.config import get_gemini_api_key, has_gemini_key

EMOJIS = {
    "global": "🌍",
    "tech": "⚡",
    "sports": "🏆",
    "default": "📌"
}

TAGS = {
    "global": "#GlobalNews #WorldNews",
    "tech": "#TechNews #Innovation",
    "sports": "#SportsNews #Trending"
}

def fallback_tweet(title: str, source: str, category: str, summary: str = "") -> str:
    cat = category.lower()
    emoji = EMOJIS.get(cat, EMOJIS["default"])
    tags = TAGS.get(cat, "#News #Updates")
    
    # Clean headline
    clean_title = title.strip()
    if clean_title.endswith("."):
        clean_title = clean_title[:-1]

    # Build draft
    base = f"{emoji} {clean_title}"
    if source:
        base += f" ({source})"
    
    # Try adding a brief summary fragment if length permits
    budget = 270 - len(base) - len(tags) - 4
    if summary and budget > 30:
        snippet = summary.strip().split(".")[0]
        if len(snippet) > budget:
            snippet = snippet[:budget - 3] + "..."
        tweet = f"{base}\n\n{snippet}\n\n{tags}"
    else:
        tweet = f"{base}\n\n{tags}"

    return tweet[:280]

def generate_tweet(title: str, source: str, category: str, summary: str = "", url: str = "", tone: str = "engaging") -> str:
    api_key = get_gemini_api_key()
    
    if not has_gemini_key():
        return fallback_tweet(title, source, category, summary)

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        
        prompt = f'''You are an expert social media journalist crafting a high-engagement post for X (Twitter).

Story Info:
- Headline: {title}
- Source: {source}
- Category: {category}
- Context/Summary: {summary}
- Link: {url}

Tone requested: {tone} (e.g. engaging, breaking, analytical, discussion)

Rules:
1. Write an punchy tweet capturing the essence of this story.
2. Structure:
   - Line 1: Strong hook with an emoji (e.g., 🚨, 💡, ⚡, 🏆).
   - Line 2: 1-2 key takeaway points or brief insight.
   - Line 3: 2 relevant, concise hashtags.
3. HARD CONSTRAINT: Must be 250 characters or fewer so it fits safely under the 280-character limit.
4. Output ONLY the tweet text. Do not wrap in quotes or add extra commentary.
'''

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        tweet = response.text.strip()
        # Remove any surrounding markdown backticks or quotes if generated
        if tweet.startswith("```") and tweet.endswith("```"):
            tweet = tweet.strip("`").strip()
            if tweet.startswith("tweet"):
                tweet = tweet[5:].strip()
        if tweet.startswith('"') and tweet.endswith('"'):
            tweet = tweet[1:-1].strip()

        # Enforce max 280 chars
        if len(tweet) > 280:
            tweet = tweet[:277] + "..."

        return tweet if tweet else fallback_tweet(title, source, category, summary)

    except Exception as e:
        print(f"Gemini API generation error: {e}. Falling back to template.")
        return fallback_tweet(title, source, category, summary)
