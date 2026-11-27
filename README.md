# TrendPulse — Automated News to 𝕏 (Twitter)

A complete automated system designed to monitor trending news across **Global Headlines**, **Tech**, and **Sports**, use **Google Gemini AI** to draft high-engagement tweets, and provide a sleek **Web App Dashboard** to review, edit, and publish with one click to 𝕏 (Twitter).

---

## Features

- **Multi-Category Ingestion**: Gathers live trending stories from **Global Headlines** (Google News World, BBC World), **Tech** (Google News Tech, TechCrunch, The Verge), and **Sports** (Google News Sports, BBC Sport, ESPN).
- **Gemini AI Tweet Generator**: Transforms news articles into viral tweet drafts with punchy hooks, emojis, bullet insights, and hashtags—strictly constrained under 280 characters.
- **Smart Zero-Cost Publishing (Path B)**: One-click "Post to 𝕏" copies the tweet to your clipboard and opens the pre-filled compose window on `x.com`. Post as much as you want for **$0 API cost** and without entering any credit cards.
- **Optional Direct API Mode**: If you have Twitter API v2 credentials, you can enter them in Settings for direct programmatic publishing.
- **Interactive Review Queue**:
  - Live in-place tweet editor.
  - Real-time character counter (green $\le 250$, yellow $251-280$, red $> 280$).
  - One-click tone regeneration (*Engaging*, *Breaking*, *Analytical*, *Question*).
  - Dismiss unwanted stories.
- **Deduplication Engine**: Uses SQLite and URL hashing so you never see or post duplicate stories.

---

## Quick Start

### 1. Launch the Application
In your terminal, run:
```bash
.venv\Scripts\python run.py
```
This starts the local dashboard at `http://localhost:8000` and automatically opens your web browser.

### 2. Add your Gemini API Key
Click **Settings (⚙️)** in the top right of the dashboard and paste your Gemini API key (from [Google AI Studio](https://aistudio.google.com/)).

### 3. Fetch & Review
1. Click **"⚡ Fetch Latest News"**.
2. Filter by category (**Global**, **Tech**, **Sports**).
3. Review or tweak any tweet draft in the editor.
4. Click **"🚀 Post to 𝕏"** to publish with zero API cost!
