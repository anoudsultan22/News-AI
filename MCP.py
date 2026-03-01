import os
import asyncio
import feedparser
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

# MCP
from mcp import Client
from mcp.transport.http import HttpTransport

# ======================
# Config
# ======================

KEYWORDS = [
    "ذكاء اصطناعي", "AI", "Artificial Intelligence",
    "الأمن السيبراني", "Cybersecurity",
    "Cloud", "سحابة", "تحول رقمي"
]

MAJOR_COMPANIES = [
    "OpenAI", "Microsoft", "Google",
    "NVIDIA", "Amazon", "Meta", "Apple", "IBM"
]

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b-instruct")

DEFAULT_SOURCES = {
    "سدايا - SDAIA": "https://news.google.com/rss/search?q=site:sdaia.gov.sa&hl=ar&gl=SA&ceid=SA:ar",
    "الأمن السيبراني - NCA": "https://news.google.com/rss/search?q=site:nca.gov.sa&hl=ar&gl=SA&ceid=SA:ar",
    "OpenAI": "https://openai.com/news/rss.xml",
    "Google AI": "https://blog.google/rss/",
}

# ======================
# MCP Client Setup
# ======================

transport = HttpTransport(
    url=f"{OLLAMA_URL}/v1"
)

mcp_client = Client(transport=transport)

# ======================
# FastAPI App
# ======================

app = FastAPI(
    title="Weekly Tech Report API (MCP + Ollama)",
    version="2.0.0",
)

# ======================
# Schemas
# ======================

class SummarizeRequest(BaseModel):
    text: str = Field(..., min_length=1)

class NewsItem(BaseModel):
    title: str
    link: str
    summary: str
    score: int

class WeeklyReportResponse(BaseModel):
    date: str
    model: str
    sources: Dict[str, str]
    results: Dict[str, List[NewsItem]]
    html: str

class WeeklyReportRequest(BaseModel):
    sources: Optional[Dict[str, str]] = None
    top_k: int = Field(default=3, ge=1, le=10)
    min_score: int = Field(default=3, ge=0, le=50)
    max_summary_chars: int = Field(default=2000, ge=200, le=12000)

# ======================
# Helpers
# ======================

def score_news(entry: Any) -> int:
    score = 0
    text = (getattr(entry, "title", "") + " " + (getattr(entry, "summary", "") or "")).lower()

    for keyword in KEYWORDS:
        if keyword.lower() in text:
            score += 2

    score += text.count("ai")
    score += text.count("cyber")

    for company in MAJOR_COMPANIES:
        if company.lower() in text:
            score += 3

    if hasattr(entry, "published_parsed") and entry.published_parsed:
        published_date = datetime(*entry.published_parsed[:6])
        if datetime.now() - published_date < timedelta(days=7):
            score += 3

    return score


def summarize_with_ai(text: str) -> str:
    if not text.strip():
        return "لا يوجد نص كافٍ للتلخيص."

    system_msg = (
        "أنت محرر نشرة تقنية رسمية باللغة العربية. "
        "اكتب ملخصًا احترافيًا من 4 أسطر فقط. "
        "ابدأ مباشرة بالمحتوى دون مقدمات."
    )

    async def run():
        response = await mcp_client.chat.completions.create(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": f"لخص الخبر التالي:\n\n{text}"}
            ],
            temperature=0.5,
        )

        return response.choices[0].message.content.strip()

    return asyncio.run(run())


def fetch_rss_news(source_name: str, rss_url: str, top_k: int, min_score: int, max_summary_chars: int) -> List[dict]:
    feed = feedparser.parse(rss_url)

    ranked = []
    for entry in getattr(feed, "entries", []):
        s = score_news(entry)
        if s >= min_score:
            ranked.append((s, entry))

    ranked.sort(key=lambda x: x[0], reverse=True)
    top = ranked[:top_k]

    news_list = []
    for s, entry in top:
        summary_text = getattr(entry, "summary", "") or ""
        ai_summary = summarize_with_ai(summary_text[:max_summary_chars])

        news_list.append({
            "title": getattr(entry, "title", "بدون عنوان"),
            "link": getattr(entry, "link", ""),
            "summary": ai_summary,
            "score": s
        })

    return news_list


def create_html_page(all_news: Dict[str, List[dict]]) -> str:
    today = datetime.now().strftime("%Y-%m-%d")

    html_content = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <title>النشرة التقنية الأسبوعية</title>
        <style>
            body {{
                font-family: 'Segoe UI', sans-serif;
                background-color: #f5f7fa;
                margin: 40px;
                color: #333;
            }}
            h1 {{ text-align: center; color: #0b3d2e; }}
            .source {{
                background-color: #eaeaea;
                padding: 10px;
                font-size: 20px;
                margin-top: 40px;
                border-right: 5px solid #0b3d2e;
            }}
            .news-item {{
                margin: 20px 0;
                padding: 15px;
                background: white;
                border-radius: 8px;
            }}
            .title {{
                font-weight: bold;
                color: #0b3d2e;
            }}
            .summary {{
                margin: 10px 0;
                line-height: 1.6;
                white-space: pre-line;
            }}
        </style>
    </head>
    <body>
        <h1>النشرة التقنية الأسبوعية</h1>
        <div>إدارة تقنية المعلومات | {today}</div>
    """

    for source, items in all_news.items():
        if not items:
            continue

        html_content += f'<div class="source">{source}</div>'

        for item in items:
            html_content += f"""
            <div class="news-item">
                <div class="title">▪ {item['title']}</div>
                <div class="summary">{item['summary']}</div>
                <a href="{item['link']}" target="_blank">قراءة الخبر الكامل</a>
            </div>
            """

    html_content += "</body></html>"
    return html_content

# ======================
# Routes
# ======================

@app.get("/health")
def health():
    return {
        "status": "ok",
        "model": OLLAMA_MODEL,
        "mcp_enabled": True
    }

@app.post("/summarize")
def summarize(req: SummarizeRequest):
    summary = summarize_with_ai(req.text)
    return {"model": OLLAMA_MODEL, "summary": summary}

@app.post("/weekly-report", response_model=WeeklyReportResponse)
def weekly_report(req: WeeklyReportRequest):
    sources = req.sources or DEFAULT_SOURCES

    all_data: Dict[str, List[dict]] = {}
    for name, rss in sources.items():
        all_data[name] = fetch_rss_news(
            name,
            rss,
            req.top_k,
            req.min_score,
            req.max_summary_chars
        )

    html = create_html_page(all_data)
    date_str = datetime.now().strftime("%Y-%m-%d")

    results_typed: Dict[str, List[NewsItem]] = {
        src: [NewsItem(**item) for item in items]
        for src, items in all_data.items()
    }

    return WeeklyReportResponse(
        date=date_str,
        model=OLLAMA_MODEL,
        sources=sources,
        results=results_typed,
        html=html
    )

@app.get("/weekly-report/html", response_class=HTMLResponse)
def weekly_report_html():
    all_data: Dict[str, List[dict]] = {}
    for name, rss in DEFAULT_SOURCES.items():
        all_data[name] = fetch_rss_news(name, rss, 3, 3, 2000)

    html = create_html_page(all_data)
    return HTMLResponse(content=html)