#!/usr/bin/env python3
"""AI-Hot 热点抓取脚本：解析公开 RSS，分类去重后写入 data/news.json。"""
import feedparser
import json
import re
import hashlib
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
SOURCES = DATA / "sources.json"
NEWS = DATA / "news.json"

AGENT_KEYWORDS = [
    "agent", "agentic", "assistant", "copilot", "autonomous", "workflow",
    "tool use", "tool-use", "browser", "computer use", "multi-agent", "muse",
    "dots", "duet", "grok bot", "antigravity", "gemini agent",
]
MODEL_KEYWORDS = [
    "model", "llm", "gpt", "claude", "gemini", "deepseek", "qwen", "glm",
    "mistral", "open weights", "open-source", "parameter", "benchmark",
    "release", "launch", "fine-tun", "inference", "reasoning", "multimodal",
]


def clean(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def classify(title: str, summary: str, fallback: str) -> str:
    blob = f"{title} {summary}".lower()
    if any(k in blob for k in AGENT_KEYWORDS):
        return "agent"
    if any(k in blob for k in MODEL_KEYWORDS):
        return "model"
    return fallback


def parse_time(entry) -> str:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc).isoformat()
    return datetime.now(timezone.utc).isoformat()


def main():
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    items = []
    seen = set()

    for src in sources:
        feed = feedparser.parse(src["url"])
        if feed.bozo and not feed.entries:
            print(f"[skip] {src['name']}: 无法解析")
            continue
        for entry in feed.entries:
            title = clean(entry.get("title", ""))
            link = entry.get("link", "")
            summary = clean(entry.get("summary", entry.get("description", "")))
            if not title or not link:
                continue
            digest = hashlib.md5(link.encode("utf-8")).hexdigest()[:12]
            if digest in seen:
                continue
            seen.add(digest)
            category = classify(title, summary, src["category"])
            items.append({
                "id": digest,
                "title": title,
                "summary": summary[:300],
                "link": link,
                "source": src["name"],
                "category": category,
                "lang": src.get("lang", "en"),
                "published": parse_time(entry),
                "fetched": datetime.now(timezone.utc).isoformat(),
            })

    items.sort(key=lambda x: x["published"], reverse=True)
    payload = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "count": len(items),
        "items": items,
    }
    NEWS.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[done] 共 {len(items)} 条，写入 {NEWS.name}")


if __name__ == "__main__":
    main()
