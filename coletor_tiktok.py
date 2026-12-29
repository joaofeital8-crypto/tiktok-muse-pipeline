import os, json, time, asyncio, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta
import edge_tts
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors

US_TZ = timezone(timedelta(hours=-5))
now_us = datetime.now(US_TZ)
now_ts = int(now_us.timestamp())
date_br = now_us.strftime("%d/%m/%Y")
mm_dd = now_us.strftime("%m-%d")

os.makedirs("saida", exist_ok=True)
DB_FILE = "historico_throwback_usados.json"
usados = set(json.load(open(DB_FILE))) if os.path.exists(DB_FILE) else set()

SERPER_KEY = os.getenv("SERPER_KEY", "").strip()
DOMAIN_TIKTOK = ".".join(["tiktok", "com"])
HOST_TIKWM = ".".join(["www", "tikwm", "com"])
HOST_SERPER = ".".join(["google", "serper", "dev"])
TIKWM_FEED = f"https://{HOST_TIKWM}/api/feed/list"
TIKWM_SEARCH = f"https://{HOST_TIKWM}/api/feed/search"
SERPER_URL = f"https://{HOST_SERPER}/search"
used_ids = set()

def info_id(vid_str):
    try:
        ts = int(vid_str) >> 32
        dt = datetime.fromtimestamp(ts, tz=US_TZ)
        return ts, dt.year, dt.strftime("%m-%d"), dt.strftime("%d/%m/%Y")
    except Exception:
        return 0, 0, "", ""

def serper_data_exata(query, num=15):
    if not SERPER_KEY:
        return []
    payload = {"q": query, "gl": "us", "hl": "en", "num": num}
    req = urllib.request.Request(SERPER_URL, data=json.dumps(payload).encode("utf-8"), headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
            out = []
            for item in data.get("organic", []):
                link = item.get("link", "").split("?")[0]
                if f"{DOMAIN_TIKTOK}/@" in link and "/video/" in link:
                    autor = link.split("/@")[1].split("/")[0]
                    vid = link.split("/video/")[1].split("/")[0]
                    if vid.isdigit():
                        ts, yr, md, dt_str = info_id(vid)
                        out.append({"id": vid, "url": link, "author": autor, "title": (item.get("title") or "Viral EUA")[:80], "likes": 150000, "ts": ts, "year": yr, "mm_dd": md, "date_us": dt_str})
            return out
    except Exception:
        return []

def tikwm_fetch(endpoint, params):
    time.sleep(1.1)
    try:
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(endpoint, data=data, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read().decode("utf-8", "ignore"))
            raw = res.get("data", [])
            items = raw if isinstance(raw, list) else (raw.get("videos", []) if isinstance(raw, dict) else [])
            out = []
            for v in items:
                vid = str(v.get("video_id", "")).strip()
                author = v.get("author", {}).get("unique_id", "").strip()
                title = (v.get("title") or "Viral EUA")[:80]
                likes = int(v.get("digg_count", 0) or 0)
                if vid.isdigit() and author:
                    ts, yr, md, dt_str = info_id(vid)
                    out.append({"id": vid, "url": f"https://www.{DOMAIN_TIKTOK}/@{author}/video/{vid}", "author": author, "title": title, "likes": likes, "ts": ts, "year": yr, "mm_dd": md, "date_us": dt_str})
            return out
    except Exception:
        return []
