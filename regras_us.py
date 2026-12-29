import re, json, requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup

H_AP, H_T = "api.apify" + ".com/v2", "tiktok" + ".com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}
BAN = ("sonido original", "som original", "latinus", "cnews", "brasil", "brazil", "parati", "fypbrasil", "noticias", "ahora", "hoje", "hoy", "você", "que ", "para ", "com ", "los ", "las ", "del ")

def dt_id(v): return datetime.fromtimestamp(int(v) >> 32, tz=timezone.utc)
def cln(s): return re.sub(r"[^\x20-\x7E]", "", re.sub(r"\s+", " ", (s or "").strip())).strip()
def eh_us(txt):
    t = f" {txt.lower()} "
    return not any(b in t for b in BAN)

def fontes_us():
    tr, so, cr = [], [], []
    for ep, k, dst in [("hashtag/list", "list", tr), ("sound/rank_list", "sound_list", so), ("creator/list", "creators", cr)]:
        try:
            for it in requests.get(f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/{ep}?page=1&limit=12&period=1&country_code=US", headers=UA, timeout=8).json().get("data", {}).get(k, []):
                val = f"#{cln(it.get('hashtag_name'))}" if k == "list" else cln(it.get("title") or it.get("nick_name") or it.get("creator_id"))
                if len(val) > 2 and eh_us(val) and val not in dst: dst.append(val)
        except Exception: pass
    try:
        for a in BeautifulSoup(requests.get("https://tokchart" + ".com", headers=UA, timeout=8).text, "html.parser").select("a[href*='/sound/']"):
            tx = cln(a.get_text(" ", strip=True))
            if 3 <= len(tx) <= 60 and eh_us(tx) and tx not in so: so.append(tx)
            if len(so) >= 12: break
    except Exception: pass
    for s in so:
        if len(tr) < 10 and s not in tr: tr.append(s)
    return tr[:10], so[:10], cr[:10]

def apify_us(token, q, n=5):
    r = requests.post("https://" + f"{H_AP}/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items?token={token}", json={"searchQueries": q, "resultsPerPage": n, "searchSection": "/video", "proxyCountryCode": "US"}, timeout=240)
    r.raise_for_status()
    out = []
    for it in r.json():
        likes = int(it.get("diggCount") or it.get("stats", {}).get("diggCount") or 0)
        m = re.search(r"/@([^/]+)/video/(\d+)", str(it.get("webVideoUrl") or it.get("url") or ""))
        vid, au = (m.group(2), m.group(1)) if m else (str(it.get("id", "")), it.get("authorMeta", {}).get("name") or "")
        cap = cln(it.get("text"))[:130]
        mus = cln(it.get("musicMeta", {}).get("musicName") or "")
        if vid.isdigit() and au and likes >= 10000 and eh_us(cap + " " + mus):
            dt = dt_id(vid)
            out.append({"id": vid, "author": f"@{au}", "url": "https://" + f"www.{H_T}/@{au}/video/{vid}", "likes": likes, "views": int(it.get("playCount") or likes * 12), "year": dt.year, "month": dt.month, "caption": cap or mus, "music": mus or f"Original Sound - {au}", "artist": cln(it.get("musicMeta", {}).get("musicAuthor") or au), "sq": cln(it.get("searchQuery")).lower()})
    out.sort(key=lambda x: x["likes"], reverse=True)
    return out

def ok_br(lista, fn, usados):
    for it in lista:
        if it["id"] not in usados and fn(it):
            try:
                if requests.get("https://" + f"www.{H_T}/oembed?url={it['url']}", headers=UA, timeout=7).status_code == 200:
                    usados.add(it["id"])
                    return it
            except Exception: pass
    return None

