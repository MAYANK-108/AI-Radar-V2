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
const scanForm = document.getElementById("scan-form");
const scanKeyInput = document.getElementById("scan-key");
const scanBtn = document.getElementById("scan-btn");
const statusMsg = document.getElementById("status-msg");
const articlesList = document.getElementById("articles-list");

// 1. Check if the FastAPI backend is reachable
async function checkHealth() {
  try {
    const res = await fetch(`${API_URL}/health`);
    if (!res.ok) throw new Error();
    apiStatus.textContent = "API Online";
    apiStatus.className = "status-pill online";
  } catch {
    apiStatus.textContent = "API Offline";
    apiStatus.className = "status-pill offline";
  }
}

// 2. Fetch articles from GET /articles using active filters
async function loadArticles() {
  statusMsg.textContent = "Loading articles...";

  const params = new URLSearchParams();
  if (sourceFilter.value) params.set("source", sourceFilter.value);
  if (scoreFilter.value) params.set("min_score", scoreFilter.value);

  try {
    const res = await fetch(`${API_URL}/articles?${params}`);
    if (!res.ok) throw new Error(`Server error: ${res.status}`);

    const articles = await res.json();
    renderArticles(articles);
    statusMsg.textContent =
      articles.length === 0
        ? "No articles match these filters."
        : `Showing ${articles.length} article(s)`;
  } catch (err) {
    articlesList.innerHTML = "";
    statusMsg.textContent = "Could not load articles. Is the backend running?";
    console.error(err);
  }
}

// 3. Build and display article cards safely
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

// 4. Trigger POST /scan with the user's scan key
async function handleScan(event) {
  event.preventDefault();
  const key = scanKeyInput.value.trim();

  if (!key) {
    statusMsg.textContent = "Please enter your Scan Key first.";
    return;
  }

  scanBtn.disabled = true;
  scanBtn.textContent = "Scanning...";
  statusMsg.textContent = "Scraping RSS feeds and scoring with AI...";

  try {
    const res = await fetch(`${API_URL}/scan`, {
      method: "POST",
      headers: { "X-Scan-Key": key },
    });

    if (res.status === 401) {
      statusMsg.textContent = "Invalid Scan Key.";
      return;
    }
    if (!res.ok) throw new Error(`Scan failed: ${res.status}`);

    const data = await res.json();
    await loadArticles();
    statusMsg.textContent = `Scan done — Fetched: ${data.fetched}, New: ${data.new}, Skipped: ${data.skipped}`;
  } catch (err) {
    statusMsg.textContent = "Scan failed. Check backend console for details.";
    console.error(err);
  } finally {
    scanBtn.disabled = false;
    scanBtn.textContent = "Scan Now";
  }
}

// Event listeners
sourceFilter.addEventListener("change", loadArticles);
scoreFilter.addEventListener("change", loadArticles);
scanForm.addEventListener("submit", handleScan);

// Initial load when the page opens
checkHealth();
loadArticles();
