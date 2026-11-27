from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from pathlib import Path
import hmac
import hashlib
import os

from src.database import (
    init_db, get_articles, get_article, insert_article,
    save_draft, update_article_status, get_stats
)
from src.config import load_config, has_gemini_key, set_env_variable, get_env_variable, get_app_password
from src.sources.rss_fetcher import fetch_all_categories
from src.ai.tweet_generator import generate_tweet
from src.publishers.twitter import get_web_intent_url, post_tweet_api

app = FastAPI(title="TrendPulse News Auto-Poster")

STATIC_DIR = Path(__file__).resolve().parent / "static"
SESSION_COOKIE_NAME = "trendpulse_session"

def _sign_session(password: str) -> str:
    secret = os.getenv("SESSION_SECRET", password).encode("utf-8")
    return hmac.new(secret, b"trendpulse-authenticated", hashlib.sha256).hexdigest()

def _is_authenticated(request: Request) -> bool:
    app_password = get_app_password()
    if not app_password:
        return True
    token = request.cookies.get(SESSION_COOKIE_NAME, "")
    expected = _sign_session(app_password)
    return hmac.compare_digest(token, expected)

def require_auth(request: Request):
    if not _is_authenticated(request):
        raise HTTPException(status_code=401, detail="Authentication required")

@app.on_event("startup")
def on_startup():
    init_db()

# Serve frontend
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/")
def serve_index():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "TrendPulse API is running. Static files missing."}

class LoginRequest(BaseModel):
    password: str

@app.get("/api/auth/status")
def api_auth_status(request: Request):
    app_password = get_app_password()
    return {
        "auth_required": bool(app_password),
        "authenticated": _is_authenticated(request),
    }

@app.post("/api/auth/login")
def api_auth_login(req: LoginRequest, response: Response):
    app_password = get_app_password()
    if not app_password:
        return {"success": True}
    if not hmac.compare_digest(req.password, app_password):
        raise HTTPException(status_code=401, detail="Incorrect passcode")
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=_sign_session(app_password),
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,  # 30 days
    )
    return {"success": True}

@app.post("/api/auth/logout")
def api_auth_logout(response: Response):
    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"success": True}

class UpdateDraftRequest(BaseModel):
    tweet_text: str

class RegenerateRequest(BaseModel):
    tone: Optional[str] = "engaging"

class ActionRequest(BaseModel):
    action: str  # "post" or "dismiss"
    direct_api: Optional[bool] = False

class ConfigUpdateRequest(BaseModel):
    gemini_api_key: Optional[str] = None
    twitter_api_key: Optional[str] = None
    twitter_api_secret: Optional[str] = None
    twitter_access_token: Optional[str] = None
    twitter_access_token_secret: Optional[str] = None

@app.get("/api/stats", dependencies=[Depends(require_auth)])
def api_stats():
    return get_stats()

@app.get("/api/articles", dependencies=[Depends(require_auth)])
def api_get_articles(category: Optional[str] = None, status: Optional[str] = "pending", limit: int = 50):
    return get_articles(category=category, status=status, limit=limit)

def run_fetch_pipeline() -> Dict[str, int]:
    config = load_config()
    items = fetch_all_categories(config)
    new_count = 0
    for item in items:
        article_id = insert_article(
            url=item["url"],
            title=item["title"],
            source=item["source"],
            category=item["category"],
            summary=item["summary"],
            published_at=item["published_at"]
        )
        if article_id:
            new_count += 1
            tweet = generate_tweet(
                title=item["title"],
                source=item["source"],
                category=item["category"],
                summary=item["summary"],
                url=item["url"],
                tone=config.get("settings", {}).get("default_tone", "engaging")
            )
            save_draft(article_id, tweet, tone="engaging")
    return {"fetched": len(items), "new_articles": new_count}

@app.post("/api/fetch", dependencies=[Depends(require_auth)])
def api_fetch():
    result = run_fetch_pipeline()
    return result

@app.post("/api/articles/{article_id}/draft", dependencies=[Depends(require_auth)])
def api_update_draft(article_id: int, req: UpdateDraftRequest):
    article = get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    save_draft(article_id, req.tweet_text, tone=article.get("tone") or "engaging")
    return {"success": True, "char_count": len(req.tweet_text)}

@app.post("/api/articles/{article_id}/regenerate", dependencies=[Depends(require_auth)])
def api_regenerate(article_id: int, req: RegenerateRequest):
    article = get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    new_tweet = generate_tweet(
        title=article["title"],
        source=article["source"],
        category=article["category"],
        summary=article.get("summary") or "",
        url=article.get("url") or "",
        tone=req.tone or "engaging"
    )
    save_draft(article_id, new_tweet, tone=req.tone or "engaging")
    return {"success": True, "tweet_text": new_tweet, "char_count": len(new_tweet), "tone": req.tone}

@app.post("/api/articles/{article_id}/action", dependencies=[Depends(require_auth)])
def api_article_action(article_id: int, req: ActionRequest):
    article = get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    tweet_text = article.get("tweet_text") or article["title"]
    
    if req.action == "dismiss":
        update_article_status(article_id, "dismissed")
        return {"success": True, "status": "dismissed"}

    elif req.action == "post":
        if req.direct_api:
            creds = {
                "api_key": get_env_variable("TWITTER_API_KEY"),
                "api_secret": get_env_variable("TWITTER_API_SECRET"),
                "access_token": get_env_variable("TWITTER_ACCESS_TOKEN"),
                "access_token_secret": get_env_variable("TWITTER_ACCESS_TOKEN_SECRET"),
            }
            res = post_tweet_api(tweet_text, creds)
            if res.get("success"):
                update_article_status(article_id, "posted")
                return {"success": True, "status": "posted", "mode": "direct_api", "url": res.get("url")}
            else:
                return {"success": False, "error": res.get("error")}
        else:
            # Smart Zero-Cost Web Intent Mode
            intent_url = get_web_intent_url(tweet_text)
            update_article_status(article_id, "posted")
            return {
                "success": True,
                "status": "posted",
                "mode": "web_intent",
                "intent_url": intent_url,
                "tweet_text": tweet_text
            }

    raise HTTPException(status_code=400, detail="Invalid action")

@app.get("/api/config", dependencies=[Depends(require_auth)])
def api_get_config():
    config = load_config()
    has_tw = bool(
        get_env_variable("TWITTER_API_KEY") and
        get_env_variable("TWITTER_ACCESS_TOKEN")
    )
    return {
        "has_gemini_key": has_gemini_key(),
        "has_twitter_keys": has_tw,
        "categories": list(config.get("categories", {}).keys()),
        "settings": config.get("settings", {})
    }

@app.post("/api/config", dependencies=[Depends(require_auth)])
def api_update_config(req: ConfigUpdateRequest):
    if req.gemini_api_key is not None:
        set_env_variable("GEMINI_API_KEY", req.gemini_api_key.strip())
    if req.twitter_api_key is not None:
        set_env_variable("TWITTER_API_KEY", req.twitter_api_key.strip())
    if req.twitter_api_secret is not None:
        set_env_variable("TWITTER_API_SECRET", req.twitter_api_secret.strip())
    if req.twitter_access_token is not None:
        set_env_variable("TWITTER_ACCESS_TOKEN", req.twitter_access_token.strip())
    if req.twitter_access_token_secret is not None:
        set_env_variable("TWITTER_ACCESS_TOKEN_SECRET", req.twitter_access_token_secret.strip())
    return {"success": True, "has_gemini_key": has_gemini_key()}
