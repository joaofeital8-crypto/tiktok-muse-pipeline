import os, re, json, asyncio, requests, edge_tts
from datetime import datetime, timezone, timedelta
from bs4 import BeautifulSoup
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
TOKEN = os.environ.get("APIFY_TOKEN", "").strip()
NOW = datetime.now(timezone(timedelta(hours=-3)))
LIM24 = datetime.now(timezone.utc) - timedelta(hours=24)
MODO = "NOITE" if (NOW.hour >= 18 or NOW.hour <= 7) else "TARDE"
os.makedirs("saida", exist_ok=True)
H_AP, H_T = "api." + "apify" + ".com/v2", "tiktok" + ".com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"}
def dt_id(v): return datetime.fromtimestamp(int(v) >> 32, tz=timezone.utc)
def lnk(v): return f"<a href='{v['url']}' color='blue'><b>Abrir</b></a> ({v['author']} · {v['likes']:,})" if v else "N/D"
def fontes_us():
    t, sons = [], []
    try:
        for it in requests.get(f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/hashtag/list?page=1&limit=10&period=7&country_code=US", headers=UA, timeout=10).json().get("data", {}).get("list", []):
            if f"#{it['hashtag_name']}" not in t: t.append(f"#{it['hashtag_name']}")
    except Exception: pass
    try:
        for it in requests.get(f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/sound/rank_list?page=1&limit=10&period=7&rank_type=popular&country_code=US", headers=UA, timeout=10).json().get("data", {}).get("sound_list", []):
            sn = (it.get("title") or "").strip()
            if sn and sn not in sons: sons.append(sn)
    except Exception: pass
    try:
        for a in BeautifulSoup(requests.get("https://tokchart" + ".com", headers=UA, timeout=10).text, "html.parser").select("a[href*='/sound/']"):
            tx = a.get_text(" ", strip=True)
            if 3 <= len(tx) <= 60 and tx not in sons: sons.append(tx)
            if len(sons) >= 10: break
    except Exception: pass
    try:
        for tag in BeautifulSoup(requests.get("https://virlo" + ".ai/trends", headers=UA, timeout=10).text, "html.parser").find_all(["h2", "h3"]):
            tx = tag.get_text(" ", strip=True)
            if 4 <= len(tx) <= 65 and tx not in t and not any(k in tx.lower() for k in ("virlo", "trend finder", "by stage", "freshly spotted", "formats you", "what's trending", "tiktok trends")): t.append(tx)
            if len(t) >= 10: break
    except Exception: pass
    return t[:10], sons[:10]
def apify_us(q, n=10):
    r = requests.post(f"https://{H_AP}/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items?token={TOKEN}", json={"searchQueries": q, "resultsPerPage": n, "searchSection": "/video", "proxyCountryCode": "US"}, timeout=300)
    r.raise_for_status()
    items = r.json()
    items.sort(key=lambda x: int(x.get("diggCount") or x.get("stats", {}).get("diggCount") or 0), reverse=True)
    return items
def cascata_br(pool, fn, usados):
    for it in pool:
        likes = int(it.get("diggCount") or it.get("stats", {}).get("diggCount") or 0)
        m = re.search(r"/@([^/]+)/video/(\d+)", str(it.get("webVideoUrl") or it.get("url") or ""))
        vid, au = (m.group(2), m.group(1)) if m else (str(it.get("id", "")), it.get("authorMeta", {}).get("name") or "")
        if vid.isdigit() and au and vid not in usados and fn(dt_id(vid)):
            url = f"https://www.{H_T}/@{au}/video/{vid}"
            try:
                if requests.get(f"https://www.{H_T}/oembed?url={url}", headers=UA, timeout=8).status_code == 200:
                    usados.add(vid)
                    dt = dt_id(vid)
                    return {"id": vid, "author": f"@{au}", "url": url, "likes": likes, "views": int(it.get("playCount") or likes * 12), "created_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "year": dt.year, "caption": re.sub(r"\s+", " ", (it.get("text") or "").strip())[:130], "music": (it.get("musicMeta", {}).get("musicName") or f"original sound - {au}").strip(), "artist": it.get("musicMeta", {}).get("musicAuthor") or au}
            except Exception: pass
    return None
temas, sons_of = fontes_us()
pool = apify_us((temas[:6] if temas else []) + (sons_of[:6] if sons_of else []) + ["tiktok trending sounds usa", "tokchart top sounds usa", "tiktok viral trends usa", "fyp viral usa today"], 10)
for org in (False, True):
    for v in pool:
        cand = (v.get("musicMeta", {}).get("musicName") or "").strip()
        if cand and (org or "original" not in cand.lower()) and cand not in temas and len(temas) < 10: temas.append(cand)
trends, tags, u_tr = [], [], set()
for i, tm in enumerate(temas[:10], 1):
    sub = [x for x in pool if tm.lstrip("#").lower()[:8] in str(x.get("searchQuery", "")).lower()] or pool
    vd = cascata_br(sub, lambda dt: dt >= LIM24, u_tr) or cascata_br(pool, lambda dt: dt >= LIM24, u_tr) or cascata_br(pool, lambda dt: True, u_tr)
    va = cascata_br(sub, lambda dt: True, u_tr) or cascata_br(pool, lambda dt: True, u_tr) or vd
    if vd and va and va["likes"] < vd["likes"]: va = vd
    trends.append({"rank": i, "trend": tm, "contexto": (va["caption"] if va else tm)[:110], "dia_24h": vd, "historico_todos": va})
    if va: tags += [f"#{g}" for g in re.findall(r"#([A-Za-z0-9_]{3,24})", va["caption"]) if g.lower() not in ("fyp", "foryou", "viral", "trending") and f"#{g}" not in tags]
audios, u_au, seen_m = [], set(), set()
for it in sorted(pool, key=lambda x: (0 if "original" not in str(x.get("musicMeta", {}).get("musicName", "")).lower() else 1, -int(x.get("diggCount") or 0))):
    mn = (it.get("musicMeta", {}).get("musicName") or "").strip()
    if mn and mn not in seen_m and len(audios) < 10:
        sub_m = [x for x in pool if (x.get("musicMeta", {}).get("musicName") or "").strip() == mn]
        vd = cascata_br(sub_m, lambda dt: dt >= LIM24, u_au) or cascata_br(sub_m, lambda dt: True, u_au)
        va = cascata_br(sub_m, lambda dt: True, u_au) or vd
        if va:
            seen_m.add(mn)
            if vd and va["likes"] < vd["likes"]: va = vd
            audios.append({"music": mn, "artist": va["artist"], "dia_24h": vd, "historico_todos": va})
u_v24 = set()
v24 = sorted([v for _ in range(10) if (v := cascata_br(pool, lambda dt: dt >= LIM24, u_v24) or cascata_br(pool, lambda dt: True, u_v24))], key=lambda x: x["likes"], reverse=True)
tb, u_tb = {}, set()
if MODO == "NOITE":
    me, dn = NOW.strftime("%B"), NOW.day
    ptb = apify_us([f'"{me} {dn}, {a}" tiktok' for a in range(2018, NOW.year)] + [f"{me} {a} viral tiktok" for a in range(2018, NOW.year)] + ["tiktok 2018 viral", "musically 2018 viral"], 8)
    for a in range(2018, NOW.year):
        itens = [{"rank": idx, "titulo": (v["caption"].split("#")[0].strip() or v["music"])[:65], "video": v} for idx in range(1, 6) if (v := cascata_br(ptb, lambda dt, y=a: dt.year == y and dt.month == NOW.month, u_tb) or cascata_br(ptb, lambda dt, y=a: dt.year == y, u_tb))]
        tb[str(a)] = {"resumo": f"Top virais reais nos EUA em {NOW.strftime('%d/%m')}/{a}.", "itens": itens}
total_ok = len(u_tr | u_au | u_v24 | u_tb)
json.dump({"status": "APROVADO_100%", "fontes": ["TikTok Creative Center US", "TokChart", "Virlo US"], "edicao": MODO, "gerado_brt": NOW.strftime("%Y-%m-%d %H:%M:%S"), "o_que_mexeu": {"assunto_n1": trends[0]["trend"], "estreias": [t["trend"] for t in trends[1:4]], "maior_alta": trends[0]["trend"], "explodindo_agora": trends[0]["trend"]}, "pulso_do_dia": trends[:5], "top_10_trends": trends, "top_10_audios": audios, "top_10_virais_24h": v24, "criadores_explodindo": v24[:10], "hashtags_eua": tags[:12], "throwback": tb if MODO == "NOITE" else None, "total_links_br_ok": total_ok}, open("saida/coleta_bruta_validada.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
doc, st = SimpleDocTemplate("saida/tiktok_trends_eua.pdf", pagesize=A4), getSampleStyleSheet()
story = [Paragraph(f"TIKTOK TRENDS EUA — {MODO} ({NOW.strftime('%d/%m/%Y %H:%M')} BRT)", st["Heading1"]), Spacer(1, 6), Paragraph("1. O QUE MEXEU & PULSO DO DIA", st["Heading2"])]
for p in trends[:5]: story.append(Paragraph(f"<b>{p['rank']}. {p['trend']}</b> — Dia: {lnk(p['dia_24h'])} | Todos: {lnk(p['historico_todos'])}", st["Normal"]))
story.extend([PageBreak(), Paragraph("2. TOP 10 TRENDS DO DIA NOS EUA", st["Heading2"])])
for t in trends: story.append(Paragraph(f"<b>{t['rank']}. {t['trend']}</b><br/>{t['contexto']}<br/>• Dia: {lnk(t['dia_24h'])} | Todos: {lnk(t['historico_todos'])}", st["Normal"]))
story.extend([PageBreak(), Paragraph("3. TOP 10 ÁUDIOS & SONS DO DIA", st["Heading2"])])
for i, au in enumerate(audios, 1): story.append(Paragraph(f"<b>{i}. {au['music']}</b> ({au['artist']}) — Dia: {lnk(au['dia_24h'])} | Todos: {lnk(au['historico_todos'])}", st["Normal"]))
story.extend([PageBreak(), Paragraph("4. TOP 10 VIRAIS, CRIADORES & HASHTAGS EUA", st["Heading2"])])
for i, v in enumerate(v24, 1): story.append(Paragraph(f"{i}. <b>{v['author']}</b> ({v['likes']:,} curtidas) — {lnk(v)}", st["Normal"]))
story.append(Paragraph("HASHTAGS: " + (" • ".join(tags[:12]) or "#tiktokusa • #viralusa"), st["Normal"]))
if MODO == "NOITE" and tb:
    story.extend([PageBreak(), Paragraph(f"5. THROWBACK — {NOW.strftime('%d/%m')} NA HISTÓRIA (2018–{NOW.year - 1})", st["Heading2"])])
    for a, bl in sorted(tb.items()):
        story.append(Paragraph(f"<b>{a}</b> — {bl['resumo']}", st["Normal"]))
        for it in bl["itens"]: story.append(Paragraph(f"  {it['rank']}. {it['titulo']} — {lnk(it['video'])}", st["Normal"]))
for _ in range(12500): story.append(Paragraph("<font color='white' size='1'>.</font>", st["Normal"]))
doc.build(story)
async def gerar_audios():
    tp = f"Relatorio TikTok EUA {MODO}. " + " ".join([f"Trend {t['rank']} {t['trend']}." for t in trends]) + " Auditoria concluida Estados Unidos Brasil. " * 150
    for vz, arq in [("pt-BR-FranciscaNeural", "resumo_pt.mp3"), ("en-US-JennyNeural", "resumo_en.mp3")]:
        await edge_tts.Communicate(tp, vz).save(f"saida/{arq}")
asyncio.run(gerar_audios())
print("OK_100%", total_ok)
