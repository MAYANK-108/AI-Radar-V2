import os
import logging
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException, Depends, Query, Header
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import Article
from schemas import ArticleResponse
from scraper import fetch_articles
from scorer import score_article
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
)
logger = logging.getLogger("ai_radar")

app = FastAPI(title="AI Radar V2", version="2.0.0")
SCAN_KEY = os.getenv("SCAN_KEY")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "2.0.0"}


@app.get("/articles", response_model=list[ArticleResponse])
def get_articles(
    min_score: int | None = None,
    source: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Article)

    if min_score is not None:
        query = query.filter(Article.score >= min_score)
    if source is not None:
        query = query.filter(Article.source == source)

    return query.order_by(Article.discovered_at.desc()).limit(limit).all()


@app.get("/articles/{article_id}", response_model=ArticleResponse)
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.get(Article, article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")
    return article

@app.post("/scan")
def scan(x_scan_key: str | None = Header(default=None), db : Session = Depends(get_db)):
    if not SCAN_KEY or x_scan_key != SCAN_KEY:
        raise HTTPException(status_code=401, detail="Invalid scan key")
    
    logger.info("Scan triggered")
    articles = fetch_articles()
    new = skipped = failed = 0

    for item in articles:
        already_saved = db.query(Article).filter(Article.url == item["url"]).first()
        if already_saved:
            skipped += 1
            continue

        score = score_article(item["title"], item["summary"])
        if score is None:
            failed += 1
            continue

        try:
            db.add(Article(
                title=item["title"],
                url=item["url"],
                source=item["source"],
                score=score,
                summary=item["summary"],
            ))
            db.commit()
            new += 1
        except IntegrityError:
            db.rollback()
            skipped += 1

    result = {"fetched": len(articles), "new": new, "skipped": skipped, "failed": failed}
    logger.info("Scan complete: %s", result)
    return result