from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import requests
from bs4 import BeautifulSoup

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OLLAMA_URL = "http://localhost:11434"
MODEL = "qwen2.5:1.5b-instruct"


# ===== AI =====
def ask_ollama(prompt):
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=60
        )
        return response.json()["response"]
    except:
        return "تعذر إنشاء الملخص"


# ===== جلب محتوى الخبر =====
def get_news_content(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers, timeout=10)
        res.encoding = "utf-8"

        soup = BeautifulSoup(res.text, "html.parser")
        paragraphs = soup.find_all("p")

        text = " ".join([p.get_text() for p in paragraphs])

        return text[:1000] if text else "تحديثات تقنية حديثة."

    except:
        return "تحديثات تقنية حديثة."


# ===== HOME =====
@app.get("/")
def home():
    return {"message": "AI is working 🚀"}


# ===== SDAIA =====
@app.get("/news")
def news():
    url = "https://sdaia.gov.sa/en/MediaCenter/News/Pages/NewsDetails.aspx?NewsID=354"
    content = get_news_content(url)

    prompt = f"""
أنت محرر نشرة تقنية رسمية
- 3 أسطر فقط
- بدون مقدمة
- أسلوب رسمي

النص:
{content}
"""

    summary = ask_ollama(prompt)

    return {
        "title": "سدايا - SDAIA",
        "summary": summary,
        "link": url
    }


# ===== DGA =====
@app.get("/dga-news")
def dga_news():
    url = "https://dga.gov.sa/ar/news"
    content = get_news_content(url)

    prompt = f"""
أنت محرر نشرة تقنية رسمية
- 3 أسطر فقط
- بدون مقدمة
- أسلوب رسمي

النص:
{content}
"""

    summary = ask_ollama(prompt)

    return {
        "title": "هيئة الحكومة الرقمية - DGA",
        "summary": summary,
        "link": url
    }


# ===== OpenAI (مستقر 🔥) =====
@app.get("/openai-news")
def openai_news():

    url = "https://openai.com/news/"

    content = get_news_content(url)

    prompt = f"""
أنت محرر نشرة تقنية رسمية
- 3 أسطر فقط
- بدون مقدمة
- أسلوب رسمي

النص:
{content}
"""

    summary = ask_ollama(prompt)

    return {
        "title": "OpenAI",
        "summary": summary,
        "link": url
    }