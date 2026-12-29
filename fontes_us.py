import re, json, requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup

H_AP, H_T = "api.apify" + ".com/v2", "tiktok" + ".com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"}

def dt_id(v): return datetime.fromtimestamp(int(v) >> 32, tz=timezone.utc)
def cln(s): return re.sub(r"[^\x20-\x7EÀ-ÿ]", "", re.sub(r"\s+", " ", (s or "").strip())).strip()

def fontes_us(token):
    tr, so, cr = [], [], []
    urls_cc = [
        f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/hashtag/list?page=1&limit=15&period=1&country_code=US",
        f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/sound/rank_list?page=1&limit=15&period=1&rank_type=popular&country_code=US",
        f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/creator/list?page=1&limit=10&period=1&country_code=US"
    ]
    try:
        r = requests.post(f"https://{H_AP}/acts/apify~cheerio-scraper/run-sync-get-dataset-items?token={token}", json={"startUrls": [{"url": u} for u in urls_cc], "proxyConfiguration": {"useApifyProxy": True, "apifyProxyGroups": ["RESIDENTIAL"], "apifyProxyCountry": "US"}, "pageFunction": "async function pageFunction(c){return {url:c.request.url,json:c.json||JSON.parse(c.body)};}"}, timeout=90)
        for row in r.json():
            u, d = row.get("url", ""), row.get("json", {}).get("data", {})
            if "hashtag" in u:
                for it in d.get("list", []):
                    v = f"#{cln(it.get('hashtag_name'))}"
                    if len(v) > 2 and v not in tr: tr.append(v)
            elif "sound" in u:
                for it in d.get("sound_list", []):
                    v = cln(it.get("title"))
                    if v and v not in so: so.append(v)
            elif "creator" in u:
                for it in d.get("creators", []):
                    v = cln(it.get("nick_name") or it.get("creator_id"))
                    if v and v not in cr: cr.append(v)
    except Exception: pass
    try:
        for a in BeautifulSoup(requests.get("https://tokchart" + ".com", headers=UA, timeout=10).text, "html.parser").select("a[href*='/sound/']"):
            tx = cln(a.get_text(" ", strip=True))
            if 3 <= len(tx) <= 65 and tx not in so: so.append(tx)
            if len(so) >= 15: break
    except Exception: pass
    for s in so:
        if len(tr) < 10 and s not in tr: tr.append(s)
    return tr[:10], so[:10], cr[:10]

def apify_us(token, q, n=12):
    r = requests.post(f"https://{H_AP}/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items?token={token}", json={"searchQueries": q, "resultsPerPage": n, "searchSection": "/video", "proxyCountryCode": "US"}, timeout=300)
    r.raise_for_status()
    out = []
    for it in r.json():
        likes = int(it.get("diggCount") or it.get("stats", {}).get("diggCount") or 0)
        m = re.search(r"/@([^/]+)/video/(\d+)", str(it.get("webVideoUrl") or it.get("url") or ""))
        vid, au = (m.group(2), m.group(1)) if m else (str(it.get("id", "")), it.get("authorMeta", {}).get("name") or "")
        if vid.isdigit() and au:
            dt = dt_id(vid)
            out.append({"id": vid, "author": f"@{au}", "url": f"https://www.{H_T}/@{au}/video/{vid}", "likes": likes, "views": int(it.get("playCount") or likes * 12), "year": dt.year, "month": dt.month, "caption": cln(it.get("text"))[:130], "music": cln(it.get("musicMeta", {}).get("musicName") or f"original sound - {au}"), "artist": cln(it.get("musicMeta", {}).get("musicAuthor") or au), "sq": cln(it.get("searchQuery")).lower()})
    out.sort(key=lambda x: x["likes"], reverse=True)
    return out

def ok_br(lista, fn, usados):
    for it in lista:
        if it["id"] not in usados and fn(it):
            try:
                if requests.get(f"https://www.{H_T}/oembed?url={it['url']}", headers=UA, timeout=8).status_code == 200:
                    usados.add(it["id"])
                    return it
            except Exception: pass
    return None
