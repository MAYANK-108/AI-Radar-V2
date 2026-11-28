from fastapi import FastAPI,HTTPException,Depends,Query
from sqlalchemy.orm import Session
from database import Base ,engine,get_db
from models import Article
from schemas import ArticleResponse
from scraper import fetch_articles
from scorer import score_article 

app = FastAPI()
Base.metadata.create_all(bind=engine)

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
def scan(db: Session = Depends(get_db)):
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

        db.add(Article(
            title=item["title"],
            url=item["url"],
            source=item["source"],
            score=score,
            summary=item["summary"],
        ))
        db.commit()
        new += 1

    return {"fetched": len(articles), "new": new, "skipped": skipped, "failed": failed}