# Beacon

An AI news & tool aggregator that scrapes tech RSS feeds, scores each article from 1 to 10 using an LLM, and surfaces the most useful AI tools on a clean web dashboard.

## Features

- **Multi-Source RSS Scraping**: Pulls recent entries from TechCrunch (AI), Hacker News, and Product Hunt (`Backend/scraper.py`).
- **LLM Relevance Scoring**: Uses Groq (`openai/gpt-oss-20b`) to rate articles 1–10—prioritizing usable AI tools, capping hype/funding news, and rewarding free or open-source releases (`Backend/scorer.py`).
- **PostgreSQL Storage**: Deduplicates articles by URL and persists scores and summaries with SQLAlchemy (`Backend/database.py`, `Backend/models.py`).
- **Protected Scan Endpoint**: Triggers scraping & scoring on demand via `POST /scan` using an `X-Scan-Key` header (`Backend/main.py`).
- **Minimal Web Frontend**: Vanilla HTML, CSS, and JavaScript UI with source/score filters and live scan feedback (`Frontend/`).

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, Pydantic, BeautifulSoup4, feedparser, Groq Python SDK
- **Database**: PostgreSQL
- **Frontend**: HTML5, CSS3, Vanilla JavaScript

## Project Structure

```
.
├── Backend/
│   ├── main.py          # FastAPI routes (/health, /articles, /scan)
│   ├── database.py      # PostgreSQL engine & session dependency
│   ├── models.py        # SQLAlchemy Article model
│   ├── schemas.py       # Pydantic response schema
│   ├── scraper.py       # RSS feed fetcher & HTML cleaner
│   ├── scorer.py        # Groq LLM scoring pipeline
│   └── .env             # Local environment variables (gitignored)
├── Frontend/
│   ├── index.html       # Dashboard markup
│   ├── style.css        # Midnight Navy, Royal Blue & Burgundy theme
│   └── app.js           # Fetch API integration & rendering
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

### 3. Run the Backend
```bash
cd Backend
python -m uvicorn main:app --reload
```
The API will be available at `http://127.0.0.1:8000` (Swagger docs at `/docs`).

### 4. Run the Frontend
In a second terminal:
```bash
cd Frontend
python -m http.server 5500
```
Open `http://127.0.0.1:5500` in your browser.

---

*Successor to [AI Radar](https://github.com/MAYANK-108/AI-Radar) — upgraded from a single-file Telegram bot into a full-stack web dashboard with LLM scoring and PostgreSQL persistence.*
