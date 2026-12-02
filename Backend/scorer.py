import os
import re
import time
import logging
from dotenv import load_dotenv
from groq import Groq, RateLimitError, APIStatusError
from scraper import fetch_articles

load_dotenv()
GROQ_API = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "openai/gpt-oss-20b"

logger = logging.getLogger("beacon.scorer")
_client: Groq | None = None


def _get_client() -> Groq | None:
    """Lazily initialize the Groq client so importing scorer doesn't require an API key."""
    global _client
    if _client is not None:
        return _client
    if not GROQ_API:
        logger.warning("GROQ_API_KEY is not set — scoring disabled")
        return None
    _client = Groq(api_key=GROQ_API)
    return _client


def parse_score(raw_content: str | None) -> int | None:
    if not raw_content:
        return None

    match = re.search(r'(?<!-)\b(10|[1-9])\b', raw_content.strip())
    if match:
        score = int(match.group(1))
        return max(1, min(score, 10))
    return None


def call_groq(prompt):
    client = _get_client()
    if client is None:
        return None
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=3000,
    )
    raw_output = response.choices[0].message.content
    logger.debug("Groq raw → finish=%s content=%r",
                 response.choices[0].finish_reason, raw_output)
    return parse_score(raw_output)
    
def score_article(title: str, summary: str | None) -> int | None:
    clean_summary = summary if (summary and summary.strip()) else "No summary provided."
    
    prompt = f"""Evaluate the article below and reply with a score from 1 to 10.

STEP 1 - Is it about AI?
- If the item is not about AI (consumer apps, hardware, general tech or business news), score it 1-2 and stop.

STEP 2 - Base score (AI items only):
- 8-10: A new AI tool, product or major feature update that people can use right now.
- Hard cap of 3: corporate adoption news, funding or business news, academic research, opinion or policy pieces, and announcements or waitlists with nothing usable today.

STEP 3 - Modifiers (cap the final score at 10):
- Apply a modifier ONLY if the title or summary clearly states it. Never assume.
- +2 if it states the tool is free (no card required)
- +1 if it states the project is open source
- -1 if it states it is paid-only with no free tier
- If price or source code is not mentioned, add or subtract nothing.

UNCERTAIN ITEMS:
- If the title and summary do not give enough information to tell whether this is about AI, reply UNKNOWN.

OUTPUT:
Reply with ONLY a single whole number from 1 to 10, or the word UNKNOWN. No other text.

Article Title: {title}
Summary: {clean_summary}"""
    try:
        return call_groq(prompt)

    except RateLimitError as e:
        logger.warning("Rate limit hit for '%s…'. Retrying in 3s.", title[:30])
        time.sleep(3.0)

        try:
            return call_groq(prompt)
        except Exception:
            logger.error("Retry also failed for '%s…'", title[:30])
            return None

    except APIStatusError as e:
        logger.error("Groq API %d for '%s…': %s", e.status_code, title[:30], e.message)
        return None
        
    except Exception as e:
        logger.error("Unexpected error scoring '%s…': %s", title[:30], e)
        return None


if __name__ == "__main__":
    print(f"🚀 Starting evaluation test utilizing model: {GROQ_MODEL}\n")
    
    test_articles = fetch_articles()

    for index, article in enumerate(test_articles, 1):
        print(f"Processing Article #{index}: '{article['title']}'")
        final_score = score_article(article['title'], article['summary'])
        print(f"📊 Extracted Final clamped Score: {final_score}")
        print("-" * 50)
