#!/usr/bin/env python3
"""生成离线单文件版本：把最新热点内嵌进 index.html。"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
APP = BASE
DATA = BASE / "data" / "news.json"
DIST = BASE / "dist"
LIMIT = 160

news = json.loads(DATA.read_text(encoding="utf-8"))
news["items"] = news["items"][:LIMIT]

html = (APP / "index.html").read_text(encoding="utf-8")
embedded = "const EMBEDDED = " + json.dumps(news, ensure_ascii=False) + ";"
html = html.replace("const EMBEDDED = window.__NEWS__ || null;", embedded)

DIST.mkdir(exist_ok=True)
out = DIST / "ai-hot.html"
out.write_text(html, encoding="utf-8")
print(f"[done] 离线单文件 -> {out}（{len(news['items'])} 条）")
