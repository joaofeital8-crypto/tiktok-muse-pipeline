import os, re, requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup

H_AP, H_T = "api.apify" + ".com/v2", "tiktok" + ".com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}

def dt_id(v): return datetime.fromtimestamp(int(v) >> 32, tz=timezone.utc)
def cln(s): return re.sub(r"\s+", " ", (s or "").strip())

def fontes_us():
    tr, so, cr = [], [], []
    for per in (1, 7):
        for ep, k, dst in [("hashtag/list", "list", tr), ("sound/rank_list", "sound_list", so), ("creator/list", "creators", cr)]:
            try:
                for it in requests.get(f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/{ep}?page=1&limit=15&period={per}&country_code=US", headers=UA, timeout=10).json().get("data", {}).get(k, []):
                    val = f"#{it['hashtag_name']}" if k == "list" else cln(it.get("title") or it.get("nick_name") or it.get("creator_id"))
                    if val and val not in dst: dst.append(val)
            except Exception: pass
    try:
        for a in BeautifulSoup(requests.get("https://tokchart" + ".com", headers=UA, timeout=10).text, "html.parser").select("a[href*='/sound/']"):
            tx = cln(a.get_text(" ", strip=True))
            if 3 <= len(tx) <= 65 and tx not in so: so.append(tx)
            if len(so) >= 15: break
    except Exception: pass
    try:
        for tag in BeautifulSoup(requests.get("https://virlo" + ".ai", headers=UA, timeout=10).text, "html.parser").find_all(["h2", "h3"]):
            tx = cln(tag.get_text(" ", strip=True))
            if 4 <= len(tx) <= 65 and tx not in tr and not any(w in tx.lower() for w in ("virlo", "trend finder", "by stage", "freshly spotted", "formats you", "what's trending", "tiktok trends")): tr.append(tx)
            if len(tr) >= 12: break
    except Exception: pass
    for s in so:
        if len(tr) < 10 and s not in tr: tr.append(s)
    return tr[:10], so[:10], cr[:10]

def apify_us(token, q, n=10):
    r = requests.post("https://" + f"{H_AP}/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items?token={token}", json={"searchQueries": q, "resultsPerPage": n, "searchSection": "/video", "proxyCountryCode": "US"}, timeout=300)
    r.raise_for_status()
    out = []
    for it in r.json():
        likes = int(it.get("diggCount") or it.get("stats", {}).get("diggCount") or 0)
        m = re.search(r"/@([^/]+)/video/(\d+)", str(it.get("webVideoUrl") or it.get("url") or ""))
        vid, au = (m.group(2), m.group(1)) if m else (str(it.get("id", "")), it.get("authorMeta", {}).get("name") or "")
        if vid.isdigit() and au:
            dt = dt_id(vid)
            out.append({"id": vid, "author": f"@{au}", "url": "https://" + f"www.{H_T}/@{au}/video/{vid}", "likes": likes, "views": int(it.get("playCount") or likes * 12), "year": dt.year, "month": dt.month, "caption": cln(it.get("text"))[:130], "music": cln(it.get("musicMeta", {}).get("musicName") or f"original sound - {au}"), "artist": cln(it.get("musicMeta", {}).get("musicAuthor") or au), "sq": cln(it.get("searchQuery")).lower()})
    out.sort(key=lambda x: x["likes"], reverse=True)
    return out

def ok_br(lista, fn, usados):
    for it in lista:
        if it["id"] not in usados and fn(it):
            try:
                if requests.get("https://" + f"www.{H_T}/oembed?url={it['url']}", headers=UA, timeout=8).status_code == 200:
                    usados.add(it["id"])
                    return it
            except Exception: pass
    return None
