# app/main.py
from fastapi import FastAPI, HTTPException, Header, UploadFile, File
from pydantic import BaseModel
import sqlite3, uuid, os, io, pandas as pd, json
from typing import List, Optional
from .utils import preprocess_texts, detect_languages, translate_texts_openai, summarize_openai, semantic_keyword_match, fallback_summarize

DATABASE = os.getenv("API_DB", "apikeys.db")

# Initialize DB
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS api_keys (
        id TEXT PRIMARY KEY,
        name TEXT,
        key TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

init_db()

app = FastAPI(title="Multilingual Review Summarizer API")

class RegisterReq(BaseModel):
    client_name: str

class ProcessReq(BaseModel):
    keywords: List[str]
    reviews: Optional[List[str]] = None

def check_api_key(x_api_key: str):
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT id FROM api_keys WHERE key = ?", (x_api_key,))
    ok = c.fetchone() is not None
    conn.close()
    if not ok:
        raise HTTPException(status_code=401, detail="Invalid API key")

@app.post("/register")
def register(req: RegisterReq):
    client_id = str(uuid.uuid4())
    api_key = str(uuid.uuid4())
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("INSERT INTO api_keys (id, name, key) VALUES (?, ?, ?)", (client_id, req.client_name, api_key))
    conn.commit()
    conn.close()
    return {"client_id": client_id, "api_key": api_key}

@app.post("/process")
async def process(req: ProcessReq = None, x_api_key: Optional[str] = Header(None), file: UploadFile = File(None)):
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="Missing API key header 'x-api-key'")
    check_api_key(x_api_key)

    # load reviews: priority - JSON body reviews, then uploaded file (excel or csv)
    reviews = []
    if req and req.reviews:
        reviews = req.reviews
    elif file:
        contents = await file.read()
        # try reading as Excel or CSV
        try:
            df = pd.read_excel(io.BytesIO(contents))
        except Exception:
            df = pd.read_csv(io.BytesIO(contents))
        if "review" in df.columns:
            reviews = df["review"].astype(str).tolist()
        else:
            # if single column
            reviews = df.iloc[:,0].astype(str).tolist()
    else:
        raise HTTPException(status_code=400, detail="No reviews provided")

    keywords = req.keywords if req else []

    # 1) Preprocess
    cleaned = preprocess_texts(reviews)

    # 2) Detect language
    langs = detect_languages(cleaned)

    # 3) Translate (via OpenAI if configured, otherwise we include original text as 'translated')
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    if OPENAI_API_KEY:
        translated = translate_texts_openai(cleaned, OPENAI_API_KEY)
    else:
        # no openai key: keep original as 'translated' (or you can wire local translator)
        translated = cleaned

    # 4) Summarize
    if OPENAI_API_KEY:
        summary = summarize_openai(translated, OPENAI_API_KEY)
    else:
        summary = fallback_summarize(translated)

    # 5) Keyword semantic detection
    keyword_map = semantic_keyword_match(translated, keywords)

    # build response
    items = []
    for i, original in enumerate(reviews):
        items.append({
            "index": i,
            "original": original,
            "cleaned": cleaned[i],
            "detected_language": langs[i],
            "translated": translated[i]
        })

    return {
        "summary": summary,
        "items": items,
        "keyword_map": keyword_map
    }
