from fastapi import FastAPI,HTTPException,Depends,Query
from sqlalchemy.orm import Session
from database import Base ,engine,get_db
from models import Article
from schemas import ArticleResponse
from scraper import fetch_articles
from scorer import score_article 

app = FastAPI()
Base.metadata.create_all(bind=engine)

