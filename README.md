# Beacon

An AI news & tool aggregator that scrapes tech RSS feeds, scores each article from 1 to 10 using an LLM, and surfaces the most useful AI tools on a clean web dashboard.

## Live Demo

- **Web App (Vercel)**: https://beacon-gilt-mu.vercel.app/
- **API Docs (Render)**: https://beacon-1wji.onrender.com/docs

> *Note: Hosted on Render's free tier — the first request after inactivity may take ~30–50 seconds while the server wakes up.*

## Features

- **Multi-Source RSS Scraping**: Pulls recent entries from TechCrunch (AI), Hacker News, and Product Hunt (`Backend/scraper.py`).
- **LLM Relevance Scoring**: Uses Groq (`openai/gpt-oss-20b`) to rate articles 1–10—prioritizing usable AI tools, capping hype/funding news, and rewarding free or open-source releases (`Backend/scorer.py`).
- **PostgreSQL Storage**: Deduplicates articles by URL and persists scores and summaries with SQLAlchemy (`Backend/database.py`, `Backend/models.py`).
- **Scheduled Automated Scans**: A GitHub Actions cron workflow (`.github/workflows/scan.yml`) triggers `POST /scan` every 6 hours using `SCAN_KEY` stored in GitHub Secrets—keeping the public frontend read-only and protecting Groq API quota.
- **Minimal Web Frontend**: Vanilla HTML, CSS, and JavaScript UI with source/score filters, XSS-safe DOM rendering, and cold-start wake-up feedback (`Frontend/`).

## Design Decisions

- **Why PostgreSQL (Neon) instead of SQLite or JSON?** Render's free-tier filesystem is ephemeral (wiped on every redeploy/restart). Using managed PostgreSQL keeps scraped articles persistent across deployments and gives native `UNIQUE` constraints on URLs.
- **Why two-layer URL deduplication?** `POST /scan` checks if a URL already exists in the database *before* calling the Groq API (saving tokens and latency), while `url = Column(Text, unique=True)` plus `IntegrityError` handling protects against concurrent scan race conditions.
- **How LLM scoring stays reliable:** The prompt uses a strict rubric with `temperature=0.0` for consistent output, and `parse_score()` extracts and clamps `1–10` values with regex. Unexpected formats (like `"UNKNOWN"` or text) return `None` cleanly instead of crashing the scan, and `RateLimitError` triggers a single 3-second backoff retry.
- **Why scheduled server scans instead of a public "Scan Now" button?** Exposing scan triggers on a public site risks quota abuse, and storing `SCAN_KEY` in frontend JavaScript would leak it in DevTools. Keeping `POST /scan` header-protected and triggered by GitHub Actions keeps keys off the client while keeping articles fresh.
- **What I would improve next:**
  1. Add Telegram alerts for newly discovered high-scoring (`7+`) articles.
  2. Move scoring inside `POST /scan` to a background task / async queue so requests return immediately instead of waiting on sequential LLM calls.
  3. Add cursor/offset pagination on `GET /articles` as the database grows.

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, Pydantic, BeautifulSoup4, feedparser, Groq Python SDK
- **Database**: PostgreSQL (Neon)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Automation & Deployment**: GitHub Actions (scheduled scans), Vercel (Frontend), Render (Backend), Neon (Database)

## Project Structure

```
.
├── .github/
│   └── workflows/
│       └── scan.yml         # Scheduled scan every 6 hours via GitHub Actions
├── Backend/
│   ├── main.py              # FastAPI routes (/health, /articles, /scan)
│   ├── database.py          # PostgreSQL engine & session dependency
│   ├── models.py            # SQLAlchemy Article model
│   ├── schemas.py           # Pydantic response schema
│   ├── scraper.py           # RSS feed fetcher & HTML cleaner
│   ├── scorer.py            # Groq LLM scoring pipeline
│   ├── tests/
│   │   └── test_scorer.py   # Unit tests for score parsing & error handling
│   └── .env                 # Local environment variables (gitignored)
├── Frontend/
│   ├── index.html           # Dashboard markup
│   ├── style.css            # Midnight Navy, Royal Blue & Burgundy theme
│   └── app.js               # Fetch API integration, cold-start retry & rendering
├── requirements.txt
└── README.md
```

## API Endpoints

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| `GET` | `/health` | Health check | None |
| `GET` | `/articles` | List articles (`min_score`, `source`, `limit`) | None |
| `GET` | `/articles/{article_id}` | Fetch a single article by ID | None |
| `POST` | `/scan` | Scrape feeds, score new articles, save to DB | `X-Scan-Key` header |

## Local Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure `Backend/.env`
Create `Backend/.env` with your PostgreSQL credentials, Groq API key, and a scan key:
```env
DB_USER=postgres
password=your_postgres_password
host=localhost
port=5432
database_name=beacon
GROQ_API_KEY=your_groq_api_key
SCAN_KEY=your_secret_scan_key
```

### 3. Run Tests
```bash
python -m unittest discover -s Backend/tests
```

### 4. Run the Backend
```bash
cd Backend
python -m uvicorn main:app --reload
```
The API will be available at `http://127.0.0.1:8000` (Swagger docs at `/docs`).

### 5. Run the Frontend
In a second terminal:
```bash
cd Frontend
python -m http.server 5500
```
Open `http://127.0.0.1:5500` in your browser.

### 6. Enable Scheduled Scans on GitHub
In your GitHub repository, go to **Settings → Secrets and variables → Actions → New repository secret**, add `SCAN_KEY` matching your Render environment variable, and GitHub Actions will automatically scan every 6 hours (or on demand via **Actions → Scheduled Scan → Run workflow**).

---

*Successor to [AI Radar](https://github.com/MAYANK-108/AI-Radar) — upgraded from a single-file Telegram bot into a full-stack web dashboard with LLM scoring and PostgreSQL persistence.*
