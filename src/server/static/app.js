let currentTab = 'pending';
let currentCategory = 'all';
let articles = [];

document.addEventListener('DOMContentLoaded', async () => {
  const unlocked = await checkAuth();
  if (unlocked) {
    loadConfig();
    loadStats();
    loadArticles();
  }
});

async function checkAuth() {
  try {
    const res = await fetch('/api/auth/status');
    const data = await res.json();
    if (data.auth_required && !data.authenticated) {
      document.getElementById('auth-overlay').classList.remove('hidden');
      return false;
    }
    return true;
  } catch (err) {
    console.error('Auth check failed', err);
    return true;
  }
}

async function submitLogin(event) {
  event.preventDefault();
  const input = document.getElementById('auth-password-input');
  const errEl = document.getElementById('auth-error');
  errEl.classList.add('hidden');

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password: input.value })
    });
    if (res.ok) {
      document.getElementById('auth-overlay').classList.add('hidden');
      input.value = '';
      loadConfig();
      loadStats();
      loadArticles();
    } else {
      errEl.classList.remove('hidden');
    }
  } catch (err) {
    errEl.classList.remove('hidden');
  }
}

function showToast(msg, duration = 3500) {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.innerText = msg;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), duration);
}

async function loadConfig() {
  try {
    const res = await fetch('/api/config');
    const data = await res.json();
    const pill = document.getElementById('ai-status-badge');
    if (data.has_gemini_key) {
      pill.className = 'status-pill status-active';
      pill.innerHTML = '<span class="dot"></span><span class="status-text">Gemini 2.5 Active</span>';
    } else {
      pill.className = 'status-pill status-warning';
      pill.innerHTML = '<span class="dot"></span><span class="status-text">Add Gemini API Key</span>';
      pill.onclick = openSettings;
      pill.style.cursor = 'pointer';
    }
  } catch (err) {
    console.error('Failed to load config', err);
  }
}

async function loadStats() {
  try {
    const res = await fetch('/api/stats');
    const data = await res.json();
    document.getElementById('stat-pending').innerText = data.pending;
    document.getElementById('stat-posted').innerText = data.posted;
    document.getElementById('stat-total').innerText = data.total;
  } catch (err) {
    console.error('Failed to load stats', err);
  }
}

async function loadArticles() {
  const grid = document.getElementById('cards-grid');
  const emptyState = document.getElementById('empty-state');
  
  try {
    const url = `/api/articles?category=${currentCategory}&status=${currentTab}&limit=50`;
    const res = await fetch(url);
    articles = await res.json();

    grid.innerHTML = '';
    if (articles.length === 0) {
      emptyState.classList.remove('hidden');
    } else {
      emptyState.classList.add('hidden');
      articles.forEach(renderArticleCard);
    }
  } catch (err) {
    console.error('Failed to load articles', err);
    showToast('Failed to load articles');
  }
}

function renderArticleCard(item) {
  const grid = document.getElementById('cards-grid');
  const card = document.createElement('div');
  card.className = 'news-card';
  card.id = `card-${item.id}`;

  const catClass = `badge-${item.category.toLowerCase()}`;
  const tweetText = item.tweet_text || '';
  const charCount = tweetText.length;
  
  let counterClass = 'char-safe';
  if (charCount > 250 && charCount <= 280) counterClass = 'char-warning';
  else if (charCount > 280) counterClass = 'char-danger';

  const isPending = (currentTab === 'pending');

  card.innerHTML = `
    <div class="card-meta">
      <div class="meta-badges">
        <span class="badge ${catClass}">${item.category}</span>
        <span class="source-tag">${item.source}</span>
      </div>
      <span class="time-tag">${formatDate(item.published_at)}</span>
    </div>

    <a href="${item.url}" target="_blank" rel="noopener noreferrer" class="article-title" title="Open source article">
      ${escapeHtml(item.title)} ↗
    </a>

    <div class="tweet-draft-box">
      <textarea id="draft-${item.id}" 
                ${isPending ? '' : 'readonly'} 
                oninput="handleDraftInput(${item.id})">${escapeHtml(tweetText)}</textarea>
      <div class="draft-footer">
        <span id="counter-${item.id}" class="char-counter ${counterClass}">
          ${charCount} / 280
        </span>
        <span class="tone-badge">${item.tone || 'engaging'} tone</span>
      </div>
    </div>

    <div class="card-actions">
      <div class="action-left">
        ${isPending ? `
          <button class="btn btn-post-x" onclick="postToX(${item.id})">
            🚀 Post to 𝕏
          </button>
          <button class="btn btn-secondary" onclick="copyTweet(${item.id})">
            📋 Copy
          </button>
        ` : `
          <button class="btn btn-secondary" onclick="copyTweet(${item.id})">
            📋 Copy Tweet
          </button>
        `}
      </div>

      ${isPending ? `
        <div class="action-right" style="display:flex; gap:6px;">
          <select id="tone-${item.id}" class="dropdown-tone">
            <option value="engaging">Engaging</option>
            <option value="breaking">Breaking</option>
            <option value="analytical">Analytical</option>
            <option value="discussion">Question</option>
          </select>
          <button class="btn btn-secondary" title="Regenerate with Gemini" onclick="regenerateDraft(${item.id})">
            🔄
          </button>
          <button class="btn btn-danger" title="Dismiss" onclick="dismissArticle(${item.id})">
            ✕
          </button>
        </div>
      ` : ''}
    </div>
  `;

  grid.appendChild(card);
}

function handleDraftInput(id) {
  const textarea = document.getElementById(`draft-${id}`);
  const counter = document.getElementById(`counter-${id}`);
  const len = textarea.value.length;
  
  counter.innerText = `${len} / 280`;
  counter.className = 'char-counter ' + (len > 280 ? 'char-danger' : len > 250 ? 'char-warning' : 'char-safe');

  clearTimeout(textarea._saveTimeout);
  textarea._saveTimeout = setTimeout(async () => {
    try {
      await fetch(`/api/articles/${id}/draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tweet_text: textarea.value })
      });
    } catch (e) {
      console.error('Failed to auto-save draft', e);
    }
  }, 600);
}

async function postToX(id) {
  const textarea = document.getElementById(`draft-${id}`);
  const tweetText = textarea.value;

  if (tweetText.length > 280) {
    showToast('⚠️ Tweet exceeds 280 characters. Please trim before posting.');
    return;
  }

  try {
    const res = await fetch(`/api/articles/${id}/action`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'post', direct_api: false })
    });
    const data = await res.json();

    if (data.success) {
      // Copy to clipboard safely (some mobile browsers require HTTPS for clipboard API)
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(tweetText).catch(() => {});
      }

      // Open Twitter intent (use full tab on mobile, popup on desktop)
      const intentUrl = data.intent_url;
      const isMobile = window.innerWidth <= 640;
      if (isMobile) {
        window.open(intentUrl, '_blank');
      } else {
        window.open(intentUrl, '_blank', 'width=600,height=500');
      }

      showToast('🚀 Opened 𝕏 with your draft! Marked as Published.');
      
      // Remove card from queue with animation
      const card = document.getElementById(`card-${id}`);
      if (card) card.remove();
      loadStats();
    }
  } catch (err) {
    showToast('Failed to post');
  }
}

function copyTweet(id) {
  const textarea = document.getElementById(`draft-${id}`);
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(textarea.value)
      .then(() => showToast('📋 Copied tweet to clipboard!'))
      .catch(() => {
        textarea.select();
        document.execCommand('copy');
        showToast('📋 Copied tweet to clipboard!');
      });
  } else {
    textarea.select();
    document.execCommand('copy');
    showToast('📋 Copied tweet to clipboard!');
  }
}

async function regenerateDraft(id) {
  const toneSelect = document.getElementById(`tone-${id}`);
  const tone = toneSelect ? toneSelect.value : 'engaging';
  const textarea = document.getElementById(`draft-${id}`);
  
  showToast('🔄 Asking Gemini for a fresh angle...');
  try {
    const res = await fetch(`/api/articles/${id}/regenerate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tone })
    });
    const data = await res.json();
    if (data.success) {
      textarea.value = data.tweet_text;
      handleDraftInput(id);
      showToast('✨ Updated draft with Gemini AI!');
    }
  } catch (err) {
    showToast('Failed to regenerate');
  }
}

async function dismissArticle(id) {
  try {
    await fetch(`/api/articles/${id}/action`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'dismiss' })
    });
    const card = document.getElementById(`card-${id}`);
    if (card) card.remove();
    showToast('Dismissed article');
    loadStats();
  } catch (err) {
    showToast('Failed to dismiss');
  }
}

async function fetchNews() {
  const btn = document.getElementById('btn-fetch');
  const spinner = document.getElementById('loading-spinner');
  btn.disabled = true;
  spinner.classList.remove('hidden');

  try {
    const res = await fetch('/api/fetch', { method: 'POST' });
    const data = await res.json();
    showToast(`✅ Ingested ${data.new_articles} fresh stories!`);
    await loadStats();
    await loadArticles();
  } catch (err) {
    showToast('Failed to fetch feeds');
  } finally {
    btn.disabled = false;
    spinner.classList.add('hidden');
  }
}

function switchTab(tab) {
  currentTab = tab;
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tab);
  });
  loadArticles();
}

function filterCategory(cat) {
  currentCategory = cat;
  document.querySelectorAll('.cat-pill').forEach(pill => {
    pill.classList.toggle('active', pill.dataset.cat === cat);
  });
  loadArticles();
}

function openSettings() {
  document.getElementById('settings-modal').classList.remove('hidden');
}

function closeSettings() {
  document.getElementById('settings-modal').classList.add('hidden');
}

function toggleDirectApi() {
  const fields = document.getElementById('direct-api-fields');
  const arrow = document.getElementById('accordion-arrow');
  const isHidden = fields.classList.contains('hidden');
  fields.classList.toggle('hidden', !isHidden);
  arrow.innerText = isHidden ? '▲' : '▼';
}

async function saveSettings() {
  const geminiKey = document.getElementById('gemini-key-input').value.trim();
  const twKey = document.getElementById('tw-api-key').value.trim();
  const twSecret = document.getElementById('tw-api-secret').value.trim();
  const twToken = document.getElementById('tw-access-token').value.trim();
  const twTokenSecret = document.getElementById('tw-access-secret').value.trim();

  const body = {};
  if (geminiKey) body.gemini_api_key = geminiKey;
  if (twKey) body.twitter_api_key = twKey;
  if (twSecret) body.twitter_api_secret = twSecret;
  if (twToken) body.twitter_access_token = twToken;
  if (twTokenSecret) body.twitter_access_token_secret = twTokenSecret;

  try {
    const res = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    const data = await res.json();
    if (data.success) {
      showToast('Settings saved successfully!');
      closeSettings();
      loadConfig();
    }
  } catch (err) {
    showToast('Failed to save settings');
  }
}

function escapeHtml(text) {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function formatDate(dateStr) {
  if (!dateStr) return '';
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    const now = new Date();
    const diffHours = Math.round((now - d) / (1000 * 60 * 60));
    if (diffHours < 1) return 'Just now';
    if (diffHours < 24) return `${diffHours}h ago`;
    return `${Math.round(diffHours / 24)}d ago`;
  } catch (e) {
    return dateStr;
  }
}
