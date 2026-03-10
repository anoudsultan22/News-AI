import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# ======================
# إعدادات
# ======================

OLLAMA_URL = "http://localhost:11434"
MODEL = "qwen2.5:1.5b-instruct"

SENDER_EMAIL = "anoudsultan39@gmail.com"
RECEIVER_EMAIL = "anoudsultan39@gmail.com"
APP_PASSWORD = "aacl kvkw vvnw tpyr"

# ======================
# AI
# ======================

def summarize_with_ai(text):
    prompt = f"""
أنت محرر نشرة تقنية رسمية

- 3 أسطر فقط
- بدون مقدمة
- أسلوب رسمي

النص:
{text}
"""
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

# ======================
# جلب محتوى الخبر
# ======================

def get_news_content(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers)

        soup = BeautifulSoup(res.text, "html.parser")
        paragraphs = soup.find_all("p")

        text = " ".join([p.get_text() for p in paragraphs])

        return text[:1000]

    except:
        return ""

# ======================
# 🔥 جلب أحدث خبر من سدايا (جديد)
# ======================

def get_latest_sdaia_news():
    try:
        url = "https://sdaia.gov.sa/en/MediaCenter/News/Pages/default.aspx"
        headers = {"User-Agent": "Mozilla/5.0"}

        res = requests.get(url, headers=headers)
        soup = BeautifulSoup(res.text, "html.parser")

        links = soup.find_all("a", href=True)

        for link in links:
            if "NewsDetails.aspx" in link["href"]:
                return "https://sdaia.gov.sa" + link["href"]

        return None

    except:
        return None

# ======================
# جلب الأخبار (معدل 🔥)
# ======================

def fetch_direct_news():
    news_list = []

    latest_url = get_latest_sdaia_news()

    if not latest_url:
        print("❌ لم يتم العثور على خبر")
        return []

    content = get_news_content(latest_url)
    summary = summarize_with_ai(content)

    news_list.append({
        "title": "أحدث خبر سدايا",
        "link": latest_url,
        "summary": summary
    })

    return news_list

# ======================
# إنشاء HTML
# ======================

def create_html_page(news_list):
    today = datetime.now().strftime("%Y-%m-%d")

    html = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <title>النشرة التقنية</title>
    </head>
    <body>

    <h1>النشرة التقنية الأسبوعية</h1>
    <div>{today}</div>
    """

    for item in news_list:
        html += f"""
        <div>
            <b>{item['title']}</b>
            <p>{item['summary']}</p>
            <a href="{item['link']}">قراءة الخبر</a>
        </div>
        <hr>
        """

    html += "</body></html>"

    file = "Weekly_Tech_Report.html"

    with open(file, "w", encoding="utf-8") as f:
        f.write(html)

    print("✅ HTML Created")
    return file

# ======================
# إرسال الإيميل
# ======================

def send_email(file):
    with open(file, "r", encoding="utf-8") as f:
        html_content = f.read()

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "النشرة التقنية"
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL

    msg.attach(MIMEText(html_content, "html"))

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        server.quit()

        print("📧 Email Sent")

    except Exception as e:
        print("❌ Email Error:", e)

# ======================
# تشغيل
# ======================

def run_once():
    print("⏳ Running...")

    news = fetch_direct_news()

    file = create_html_page(news)

    send_email(file)

    print("✅ Done")

# ======================
# main
# ======================

if __name__ == "__main__":
    run_once()