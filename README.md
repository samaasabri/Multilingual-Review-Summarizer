# 📘 Multilingual Review Summarizer

A FastAPI-based microservice that processes product/service reviews in multiple languages.  
The API provides:

- 🔤 **Language Detection**  
- 🌎 **Translation to English** (OpenAI API)  
- 🧹 **Preprocessing & Cleaning**  
- ✍️ **Two-sentence Summary** (OpenAI or local fallback)  
- 🔍 **Semantic Keyword Matching** (TF-IDF, no torch required)  
- 🔑 **API Key Registration & Authorization**  
- ⚡ Supports both **JSON input** and **Excel/CSV upload**

This project is designed to meet AI assignment requirements while following production-grade patterns.

---

## 🚀 Features

### 🔐 API Key Authentication
- `/register` generates a new API key  
- All protected endpoints require header:  
  ```
  x-api-key: YOUR_KEY
  ```

### 🗂 Review Processing
Endpoint `/process` accepts:
- A list of reviews *(JSON)*  
- OR an uploaded `.xlsx` / `.csv` file

Processing includes:
- Cleaning & normalization  
- Language detection  
- Translation (via OpenAI if `OPENAI_API_KEY` is defined)  
- Two-sentence summary  
- TF-IDF semantic keyword matching

### 🌐 Multilingual Support
Reviews can be in **any language**.  
Translated results always return English versions.

---

## 📁 Project Structure

```
project/
│
├── app/
│   ├── main.py        # FastAPI endpoints
│   ├── utils.py       # Processing logic (cleaning, TF-IDF, OpenAI)
│   └── __init__.py
│
├── .env               # Environment variables (ignored in Git)
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation

### 1️⃣ Clone repo
```bash
git clone https://github.com/samaasabri/Multilingual-Review-Summarizer.git
cd Multilingual-Review-Summarizer
```

### 2️⃣ Install dependencies
```bash
pip install -r requirements.txt
```

### 3️⃣ Create `.env` file
Add:

```
OPENAI_API_KEY=your_openai_key_here
API_DB=apikeys.db
```

If `OPENAI_API_KEY` is missing, the app will run using a fallback summarizer.

---

## ▶️ Running the Server

```bash
uvicorn app.main:app --reload --port 8000
```

API docs available at:

📄 **Swagger UI** → http://localhost:8000/docs  
📑 **OpenAPI JSON** → http://localhost:8000/openapi.json

---

# 🛠 API Endpoints

---

## 🔐 `POST /register`
Generate an API key.

### Request
```json
{
  "client_name": "test_client"
}
```

### Response
```json
{
  "client_id": "xxxx",
  "api_key": "yyyy"
}
```

---

## 🧠 `POST /process`

### Authorization Header
```
x-api-key: YOUR_KEY
```

### Option A — JSON Input
```json
{
  "keywords": ["price", "delivery"],
  "reviews": [
    "El producto llegó tarde pero es bueno.",
    "The price was great and shipping was fast."
  ]
}
```

### Option B — File Upload  
`multipart/form-data`  
Upload an Excel or CSV under field name `file`.

Provide keywords in JSON field (no "reviews"):

```json
{
  "keywords": ["quality", "service"]
}
```

---

## 🧾 Example Response

```json
{
  "summary": "Most users appreciate the product's quality and price. Some reported slow delivery.",
  "items": [
    {
      "index": 0,
      "original": "El producto llegó tarde pero es bueno.",
      "cleaned": "El producto llegó tarde pero es bueno.",
      "detected_language": "es",
      "translated": "The product arrived late but is good."
    },
    ...
  ],
  "keyword_map": {
    "price": {
      "match_phrase": "The price was great",
      "score": 0.44,
      "review_index": 1
    },
    "delivery": {
      "match_phrase": "The product arrived late",
      "score": 0.33,
      "review_index": 0
    }
  }
}
```

---

# 🔧 Technology Stack

- **FastAPI** – API backend  
- **OpenAI API** – Translation + summarization (optional)  
- **scikit-learn (TF-IDF)** – Semantic keyword matching  
- **langdetect** – Language identification  
- **NLTK** – Sentence tokenization  
- **Uvicorn** – ASGI server  
- **SQLite** – API key storage  

---

# 🛡 Security Notes

- `.env` is ignored by Git (API keys stay secret)  
- API keys are required for all sensitive endpoints  
- Do **NOT upload your `.env` to GitHub**  
- Regenerate your key if it was exposed
