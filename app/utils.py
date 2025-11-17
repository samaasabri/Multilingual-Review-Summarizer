# app/utils.py
import re
from langdetect import detect, DetectorFactory
DetectorFactory.seed = 0
from typing import List
import nltk
nltk.download('punkt')
from nltk.tokenize import sent_tokenize
import os

# Optional OpenAI client
def translate_texts_openai(texts: List[str], api_key: str) -> List[str]:
    import openai
    openai.api_key = api_key
    out = []
    for t in texts:
        prompt = f"Detect language and translate to English (preserve meaning). Return only the translated text.\n\nText:\n{t}"
        resp = openai.Completion.create(
            engine="text-davinci-003",
            prompt=prompt,
            max_tokens=1000,
            temperature=0
        )
        out.append(resp.choices[0].text.strip())
    return out

def summarize_openai(texts: List[str], api_key: str) -> str:
    import openai
    openai.api_key = api_key
    combined = "\n".join([t for t in texts if t.strip()])
    prompt = f"Read these customer reviews and produce a concise summary in at most two sentences capturing sentiment and key themes:\n\n{combined}"
    resp = openai.Completion.create(
        engine="text-davinci-003",
        prompt=prompt,
        max_tokens=120,
        temperature=0.3
    )
    return resp.choices[0].text.strip()

# Simple local summarizer (fallback)
def fallback_summarize(texts: List[str]) -> str:
    # extractive: pick top 2 sentences by length/coverage heuristic
    all_sents = []
    for t in texts:
        sents = sent_tokenize(t)
        all_sents.extend([s.strip() for s in sents if s.strip()])
    if not all_sents:
        return ""
    # Simple heuristic: choose two most frequent words coverage
    # Score sentences by length (as proxy for information)
    scored = sorted(all_sents, key=lambda s: len(s), reverse=True)
    top = scored[:2]
    return " ".join(top)[:500]

def preprocess_text(s: str) -> str:
    s = s.strip()
    # remove repeated whitespace
    s = re.sub(r"\s+", " ", s)
    # remove control chars
    s = re.sub(r"[\r\n\t]+", " ", s)
    # normalize punctuation spacing
    s = re.sub(r"\s+([?.!,;:])", r"\1", s)
    # Remove redundant separators
    s = re.sub(r"[-]{2,}", "-", s)
    # optional: remove emojis (simple)
    s = re.sub(r"[\U00010000-\U0010ffff]+", "", s)
    return s

def preprocess_texts(texts: List[str]) -> List[str]:
    return [preprocess_text(t) for t in texts]

def detect_languages(texts: List[str]) -> List[str]:
    out = []
    for t in texts:
        try:
            out.append(detect(t))
        except Exception:
            out.append("und")
    return out

# Semantic matching using sentence-transformers
def semantic_keyword_match(texts: List[str], keywords: List[str], threshold=0.2):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from nltk.tokenize import sent_tokenize

    # Extract sentences from all texts
    sentences = []
    sentence_to_review = []
    
    for idx, text in enumerate(texts):
        for s in sent_tokenize(text):
            s = s.strip()
            if s:
                sentences.append(s)
                sentence_to_review.append(idx)

    if not sentences:
        return {k: None for k in keywords}

    # TFIDF vectorizer
    vectorizer = TfidfVectorizer()
    sentence_vectors = vectorizer.fit_transform(sentences)

    results = {}

    for kw in keywords:
        keyword_vec = vectorizer.transform([kw])

        # Calculate cosine similarity between kw and all sentences
        sims = cosine_similarity(keyword_vec, sentence_vectors)[0]

        best_idx = sims.argmax()
        best_score = sims[best_idx]

        if best_score >= threshold:
            results[kw] = {
                "match_phrase": sentences[best_idx],
                "score": float(best_score),
                "review_index": sentence_to_review[best_idx]
            }
        else:
            results[kw] = None

    return results