const isLocal =
  window.location.hostname === "127.0.0.1" ||
  window.location.hostname === "localhost";

const API_URL = isLocal
  ? "http://127.0.0.1:8000"
  : "https://beacon-1wji.onrender.com";

// Grab HTML elements we need to update or listen to
const apiStatus = document.getElementById("api-status");
const sourceFilter = document.getElementById("source-filter");
const scoreFilter = document.getElementById("score-filter");
const refreshBtn = document.getElementById("refresh-btn");
const statusMsg = document.getElementById("status-msg");
const articlesList = document.getElementById("articles-list");

// 1. Fetch with retry to survive free-tier cold starts (transient 502/503 or boot delay)
async function fetchWithRetry(url, retries = 2, delayMs = 3000) {
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const res = await fetch(url);
      if (res.ok) return res;
      if (res.status < 500 || attempt === retries) {
        throw new Error(`Server error: ${res.status}`);
      }
    } catch (err) {
      if (attempt === retries) throw err;
    }
    await new Promise((resolve) => setTimeout(resolve, delayMs));
  }
}

// 2. Fetch articles from GET /articles using active filters
async function loadArticles() {
  refreshBtn.disabled = true;
  statusMsg.textContent = "Loading articles...";

  // If the backend takes >3s, assume a Render free-tier cold start and tell the visitor
  const coldStartTimer = setTimeout(() => {
    apiStatus.textContent = "Waking API...";
    apiStatus.className = "status-pill waking";
    statusMsg.textContent =
      "Waking up the backend server (free tier cold start, ~30–50s)... Please wait.";
  }, 3000);

  const params = new URLSearchParams();
  if (sourceFilter.value) params.set("source", sourceFilter.value);
  if (scoreFilter.value) params.set("min_score", scoreFilter.value);

  try {
    const res = await fetchWithRetry(`${API_URL}/articles?${params}`);
    const articles = await res.json();

    apiStatus.textContent = "API Online";
    apiStatus.className = "status-pill online";

    renderArticles(articles);
    statusMsg.textContent =
      articles.length === 0
        ? "No articles match these filters."
        : `Showing ${articles.length} article(s)`;
  } catch (err) {
    apiStatus.textContent = "API Offline";
    apiStatus.className = "status-pill offline";
    articlesList.innerHTML = "";
    statusMsg.textContent =
      "Could not reach the backend. Click Refresh to try again.";
    console.error(err);
  } finally {
    clearTimeout(coldStartTimer);
    refreshBtn.disabled = false;
  }
}

// 3. Build and display article cards safely (uses textContent to prevent XSS)
function renderArticles(articles) {
  articlesList.innerHTML = "";

  if (articles.length === 0) {
    return;
  }

  articles.forEach((article) => {
    const card = document.createElement("article");
    card.className = "card";

    // Top row: source + score badge
    const top = document.createElement("div");
    top.className = "card-top";

    const source = document.createElement("span");
    source.textContent = article.source || "Unknown";

    const score = document.createElement("span");
    const numScore = article.score ?? 0;
    const tier = numScore >= 8 ? "high" : numScore >= 4 ? "mid" : "low";
    score.className = `score ${tier}`;
    score.textContent = `${article.score ?? "?"}/10`;

    top.append(source, score);

    // Clickable article title
    const link = document.createElement("a");
    link.className = "card-title";
    link.textContent = article.title;
    if (/^https?:\/\//i.test(article.url)) {
      link.href = article.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }

    // Article summary
    const summary = document.createElement("p");
    summary.className = "card-summary";
    summary.textContent = article.summary || "No summary available.";

    card.append(top, link, summary);
    articlesList.appendChild(card);
  });
}

// Event listeners
sourceFilter.addEventListener("change", loadArticles);
scoreFilter.addEventListener("change", loadArticles);
refreshBtn.addEventListener("click", loadArticles);

// Initial load when the page opens
loadArticles();
