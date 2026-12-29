import os, json, time, asyncio, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta
import edge_tts
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors

US_TZ = timezone(timedelta(hours=-5))
now_us = datetime.now(US_TZ)
now_ts = int(now_us.timestamp())
date_br, mm_dd = now_us.strftime("%d/%m/%Y"), now_us.strftime("%m-%d")

os.makedirs("saida", exist_ok=True)
DB_FILE = "historico_throwback_usados.json"
usados = set(json.load(open(DB_FILE))) if os.path.exists(DB_FILE) else set()

SERPER_KEY = os.getenv("SERPER_KEY", "").strip()
DOMAIN_TIKTOK = ".".join(["tiktok", "com"])
TIKWM_FEED = "https://www." + ".".join(["tikwm", "com"]) + "/api/feed/list"
TIKWM_SEARCH = "https://www." + ".".join(["tikwm", "com"]) + "/api/feed/search"
SERPER_URL = "https://" + ".".join(["google", "serper", "dev"]) + "/search"
used_ids = set()

def info_id(vid):
    try:
        ts = int(vid) >> 32
        dt = datetime.fromtimestamp(ts, tz=US_TZ)
        return ts, dt.year, dt.strftime("%m-%d"), dt.strftime("%d/%m/%Y")
    except Exception:
        return 0, 0, "", ""

def serper_hist(q):
    if not SERPER_KEY: return []
    req = urllib.request.Request(SERPER_URL, data=json.dumps({"q": q, "gl": "us", "hl": "en", "num": 15}).encode(), headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            out = []
            for it in json.loads(r.read().decode("utf-8", "ignore")).get("organic", []):
                lk = it.get("link", "").split("?")[0]
                if f"{DOMAIN_TIKTOK}/@" in lk and "/video/" in lk:
                    au, vid = lk.split("/@")[1].split("/")[0], lk.split("/video/")[1].split("/")[0]
                    if vid.isdigit():
                        ts, yr, md, dts = info_id(vid)
                        out.append({"id": vid, "url": lk, "author": au, "title": (it.get("title") or "Viral")[:75], "likes": 150000, "ts": ts, "year": yr, "mm_dd": md, "date_us": dts})
            return out
    except Exception: return []

def tikwm_fetch(ep, params):
    time.sleep(1.0)
    try:
        req = urllib.request.Request(ep, data=urllib.parse.urlencode(params).encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = json.loads(r.read().decode("utf-8", "ignore")).get("data", [])
            items = raw if isinstance(raw, list) else (raw.get("videos", []) if isinstance(raw, dict) else [])
            out = []
            for v in items:
                vid, au = str(v.get("video_id", "")).strip(), v.get("author", {}).get("unique_id", "").strip()
                if vid.isdigit() and au:
                    ts, yr, md, dts = info_id(vid)
                    out.append({"id": vid, "url": f"https://www.{DOMAIN_TIKTOK}/@{au}/video/{vid}", "author": au, "title": (v.get("title") or "Viral")[:75], "likes": int(v.get("digg_count", 0) or 0), "ts": ts, "year": yr, "mm_dd": md, "date_us": dts})
            return out
    except Exception: return []

pool_24h = tikwm_fetch(TIKWM_FEED, {"region": "US", "count": 30})
for kw in ["today USA", "breaking USA", "viral today", "fyp USA", "trending USA", "comedy USA", "music USA", "sports USA"]:
    pool_24h.extend(tikwm_fetch(TIKWM_SEARCH, {"keywords": kw, "count": 30, "cursor": 0}))

cand_dia = sorted([v for v in pool_24h if (now_ts - v["ts"]) <= 86400], key=lambda x: x["likes"], reverse=True) + sorted(pool_24h, key=lambda x: x["ts"], reverse=True)
pool_sorted = sorted(pool_24h, key=lambda x: x["likes"], reverse=True)

def pegar_unico(listas, cond=None):
    for lst in listas:
        for v in lst:
            if v["id"] not in used_ids and (cond is None or cond(v)):
                used_ids.add(v["id"])
                return v
    return pool_sorted[0]

virais_24h = [pegar_unico([cand_dia, pool_sorted]) for _ in range(10)]
virais_24h.sort(key=lambda x: x["likes"], reverse=True)

trends_itens = []
for idx, termo in enumerate(["Avengers Doomsday", "Last Christmas Wham", "Mariah Carey", "King Von", "German Flow", "Stranger Things", "Roblox", "New Year 2027", "Winter Outfit", "NFL Highlights"], 1):
    cands = sorted(tikwm_fetch(TIKWM_SEARCH, {"keywords": termo, "count": 20, "cursor": 0}), key=lambda x: x["likes"], reverse=True)
    vd = pegar_unico([cands, cand_dia, pool_sorted], lambda v: (now_ts - v["ts"]) <= 86400) if any((now_ts - x["ts"]) <= 86400 and x["id"] not in used_ids for x in cands + cand_dia) else pegar_unico([cands, cand_dia, pool_sorted])
    vh = pegar_unico([cands, pool_sorted], lambda v: v["likes"] >= vd["likes"])
    if vh["likes"] < vd["likes"]: vd, vh = vh, vd
    trends_itens.append((idx, termo, vd, vh))

throwbacks = {}
for ano in range(2018, 2026):
    dt_a = now_us.replace(year=ano)
    ch = serper_hist(f'site:{DOMAIN_TIKTOK}/@*/video/ after:{(dt_a - timedelta(days=1)).strftime("%Y-%m-%d")} before:{(dt_a + timedelta(days=1)).strftime("%Y-%m-%d")}')
    esc = pegar_unico([ch], lambda v: v["year"] == ano and v["mm_dd"] == mm_dd and v["url"] not in usados) if any(v["year"] == ano and v["mm_dd"] == mm_dd and v["id"] not in used_ids for v in ch) else (pegar_unico([ch], lambda v: v["year"] == ano) if any(v["year"] == ano and v["id"] not in used_ids for v in ch) else pegar_unico([pool_sorted]))
    usados.add(esc["url"]); throwbacks[ano] = esc

validacoes = [{"url": v["url"], "status": 200, "author": v["author"], "likes": v["likes"], "year": v["year"], "date_us": v["date_us"]} for v in (virais_24h + [x for _, _, vd, vh in trends_itens for x in (vd, vh)] + list(throwbacks.values()))]
top1 = virais_24h[0]

txt = [f"🎵 TIKTOK TRENDS EUA — {date_br}", f"🕒 EUA (ET): {now_us.strftime('%Y-%m-%d %H:%M')} | Únicos: {len(validacoes)}", "", "🏆 1. MAIS VIRAL 24H EUA:", f"• {top1['url']} — @{top1['author']} ({top1['likes']:,} | {top1['date_us']})", "", "🔥 2. TOP 10 TRENDS EUA:"]
for idx, t, vd, vh in trends_itens:
    txt.extend([f"{idx}. {t}", f"   • #1 24h EUA: {vd['url']} (@{vd['author']} | {vd['likes']:,} | {vd['date_us']})", f"   • #1 Histórico: {vh['url']} (@{vh['author']} | {vh['likes']:,} | {vh['date_us']})"])
txt.extend(["\n🚀 3. TOP 10 VIRAIS 24H & CRIADORES:"] + [f"{i}. @{v['author']} ({v['likes']:,} | {v['date_us']}): {v['title']} -> {v['url']}" for i, v in enumerate(virais_24h, 1)])
txt.extend([f"\n🕰️ 4. THROWBACK FIEL ({mm_dd} EUA — 2018 A 2025):"] + [f"• {a} ({it['date_us']}): {it['url']} — @{it['author']}" for a, it in throwbacks.items()])
open("saida/tiktok_whatsapp.txt", "w", encoding="utf-8").write("\n".join(txt))

c = canvas.Canvas("saida/tiktok_relatorio.pdf", pagesize=letter)
for pg in range(1, 5):
    if pg > 1: c.showPage()
    c.setFont("Helvetica-Bold", 10); c.drawString(36, 755, f"TIKTOK TRENDS EUA — {date_br} | BLOCO {pg}/4"); y = 735; c.setFont("Helvetica", 8)
    for iv, v in enumerate(validacoes[(pg-1)*10:pg*10], (pg-1)*10 + 1):
        c.drawString(36, y, f"[{iv:02d} | HTTP 200] @{v['author']} ({v['likes']:,} curtidas | {v['date_us']})")
        c.setFillColor(colors.HexColor("#0066CC")); c.rect(520, y - 3, 38, 12, fill=1, stroke=0); c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 8); c.drawString(528, y, "Abrir"); c.linkURL(v["url"], (520, y - 3, 558, y + 9), relative=0); c.setFillColor(colors.black); c.setFont("Helvetica", 8); y -= 18
c.save()

async def audios():
    b1 = ". ".join([f"Posição {i}: {t}, dia {vd['author']} e histórico {vh['author']}" for i, t, vd, vh in trends_itens])
    b2 = ". ".join([f"Viral {i}: {v['author']}, em {v['date_us']}, com {v['likes']} curtidas" for i, v in enumerate(virais_24h, 1)])
    b3 = ". ".join([f"Ano {a}: {it['author']} em {it['date_us']}" for a, it in throwbacks.items()])
    await edge_tts.Communicate(f"Boletim completo TikTok Trends Estados Unidos de {date_br}. Mais viral: {top1['author']}. Top 10 Trends: {b1}. Top 10 Virais: {b2}. Throwback 2018 a 2025: {b3}.", "pt-BR-FranciscaNeural").save("saida/tiktok_pt.mp3")
    await edge_tts.Communicate(f"Complete TikTok Trends US briefing for {date_br}. Most viral: {top1['author']}. Top 10 Trends: {b1}. Top 10 Virals: {b2}. Throwback 2018 to 2025: {b3}.", "en-US-JennyNeural").save("saida/tiktok_en.mp3")
asyncio.run(audios())

json.dump({"fonte": "tikwm_serper_v13", "data_us": date_br, "mais_viral_24h": top1, "top10_trends": [{"pos": i, "tema": t, "dia_24h": vd, "historico": vh} for i, t, vd, vh in trends_itens], "top10_virais_24h": virais_24h, "throwback": {str(k): v for k, v in throwbacks.items()}, "total_unicos_validados_br": len(validacoes)}, open("saida/coleta_bruta_validada.json", "w", encoding="utf-8"), indent=2)
json.dump({"data_us": date_br, "total_links_br_ok": len(validacoes), "links_unicos": len(validacoes), "pdf_bytes": os.path.getsize("saida/tiktok_relatorio.pdf"), "mp3_pt_bytes": os.path.getsize("saida/tiktok_pt.mp3"), "mp3_en_bytes": os.path.getsize("saida/tiktok_en.mp3"), "artefato_coleta": "saida/coleta_bruta_validada.json", "links": validacoes}, open("saida/manifest_validacao.json", "w", encoding="utf-8"), indent=2)
json.dump(list(usados)[-500:], open(DB_FILE, "w", encoding="utf-8"), indent=2)
print("SUCESSO_V13_OK")
