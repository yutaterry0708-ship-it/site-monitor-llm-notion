"""
site-monitor-llm-notion/main.py
指定URLをスクレイプ → LLM要約 → Notion保存
"""
import os, time
from datetime import datetime

import anthropic
import google.generativeai as genai
from notion_client import Client
from playwright.sync_api import sync_playwright
from apscheduler.schedulers.blocking import BlockingScheduler
from dotenv import load_dotenv

load_dotenv(override=True)

notion  = Client(auth=os.environ["NOTION_TOKEN"])
claude  = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
genai.configure(api_key=os.environ["GEMINI_API_KEY"])

DB_ID   = os.environ["NOTION_DATABASE_ID"]
TARGETS = [
    # {"url": "https://example.com/news", "tag": "ニュース"},
]


def fetch_content(url: str) -> str:
    """JS描画後にテキスト取得（動的サイト対応）"""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page    = browser.new_page()
        page.goto(url, wait_until="networkidle", timeout=30_000)
        text = page.inner_text("body")
        browser.close()
    return text[:8000]


def summarize(text: str, url: str, provider: str = "claude") -> str:
    """Claude または Gemini で200字日本語要約"""
    prompt = (
        f"以下のWebページ本文を200字以内で日本語要約してください。\n"
        f"URL: {url}\n\n本文:\n{text}"
    )
    if provider == "claude":
        msg = claude.messages.create(
            model      = "claude-sonnet-4-6",
            max_tokens = 512,
            messages   = [{"role": "user", "content": prompt}],
        )
        return msg.content[0].text
    model = genai.GenerativeModel("gemini-2.5-flash")
    for _ in range(3):
        res = model.generate_content(prompt)
        if res.text:
            return res.text
        time.sleep(1)
    return "（要確認）Gemini応答を取得できませんでした"


def save_to_notion(url: str, summary: str, tag: str) -> None:
    notion.pages.create(
        parent     = {"database_id": DB_ID},
        properties = {
            "Name":   {"title":     [{"text": {"content": url}}]},
            "URL":    {"url":        url},
            "要約":   {"rich_text": [{"text": {"content": summary}}]},
            "タグ":   {"select":    {"name": tag}},
            "取得日": {"date":      {"start": datetime.now().isoformat()}},
        },
    )


def job() -> None:
    for t in TARGETS:
        try:
            text    = fetch_content(t["url"])
            summary = summarize(text, t["url"])
            save_to_notion(t["url"], summary, t.get("tag", "未分類"))
            print(f"[OK] {t['url']}")
        except Exception as e:
            print(f"[ERROR] {t['url']}: {e}")


if __name__ == "__main__":
    scheduler = BlockingScheduler()
    scheduler.add_job(job, "cron", hour=8, minute=0)
    print("Scheduler started.")
    scheduler.start()