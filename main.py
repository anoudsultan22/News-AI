from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import requests
import feedparser
from bs4 import BeautifulSoup
from datetime import datetime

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

news_cache = {
    "date": None,
    "openai": None,
    "microsoft": None,
    "nvidia": None
}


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

        data = response.json()
        return data.get("response", "").strip()

    except:
        return "لا يوجد ملخص متاح"


def build_prompt(content):
    return f"""
أنت محرر نشرة تقنية.

إذا كان النص باللغة الإنجليزية قم بكتابته بالعربية بشكل مختصر.

القواعد:
- ثلاث جمل فقط

النص:
{content}
"""


def clean_text(text):
    soup = BeautifulSoup(text, "html.parser")
    text = soup.get_text()
    text = text.replace("\n", " ")
    return text[:600]


def get_rss_news(rss_url):

    headers = {"User-Agent": "Mozilla/5.0"}

    response = requests.get(rss_url, headers=headers)

    feed = feedparser.parse(response.text)

    if not feed.entries:
        return "لا يوجد خبر متاح", "لا يوجد وصف", ""

    news = feed.entries[0]

    title = news.get("title", "خبر تقني")
    link = news.get("link", "")
    description = news.get("summary", "")

    if description == "":
        description = title

    description = clean_text(description)

    return title, description, link


@app.get("/")
def home():
    return {"message": "AI Tech News API Running 🚀"}


# OpenAI News
@app.get("/openai-news")
def openai_news():

    today = datetime.now().date()

    if news_cache["date"] == today and news_cache["openai"]:
        return news_cache["openai"]

    rss = "https://openai.com/news/rss.xml"

    title, content, link = get_rss_news(rss)

    summary = ask_ollama(build_prompt(content))

    data = {
        "title": title,
        "summary": summary,
        "reference": link
    }

    news_cache["date"] = today
    news_cache["openai"] = data

    return data


# Microsoft News
@app.get("/microsoft-news")
def microsoft_news():

    today = datetime.now().date()

    if news_cache["date"] == today and news_cache["microsoft"]:
        return news_cache["microsoft"]

    rss = "https://blogs.microsoft.com/feed/"

    title, content, link = get_rss_news(rss)

    summary = ask_ollama(build_prompt(content))

    data = {
        "title": title,
        "summary": summary,
        "reference": link
    }

    news_cache["date"] = today
    news_cache["microsoft"] = data

    return data


# NVIDIA News
@app.get("/nvidia-news")
def nvidia_news():

    today = datetime.now().date()

    if news_cache["date"] == today and news_cache["nvidia"]:
        return news_cache["nvidia"]

    rss = "https://developer.nvidia.com/blog/feed/"

    title, content, link = get_rss_news(rss)

    summary = ask_ollama(build_prompt(content))

    data = {
        "title": title,
        "summary": summary,
        "reference": link
    }

    news_cache["date"] = today
    news_cache["nvidia"] = data

    return data