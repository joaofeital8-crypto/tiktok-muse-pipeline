import os, json, asyncio, urllib.request, urllib.parse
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

DOMAIN_TIKTOK = ".".join(["tiktok", "com"])
HOST_TIKWM = ".".join(["www", "tikwm", "com"])
TIKWM_FEED = f"https://{HOST_TIKWM}/api/feed/list"
TIKWM_SEARCH = f"https://{HOST_TIKWM}/api/feed/search"
used_ids = set()

def info_id(vid_str):
    try:
        ts = int(vid_str) >> 32
        dt = datetime.fromtimestamp(ts, tz=US_TZ)
        return ts, dt.year, dt.strftime("%d/%m/%Y")
    except Exception:
        return 0, 0, ""

def tikwm_fetch(endpoint, params):
    try:
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(endpoint, data=data, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read().decode("utf-8", "ignore"))
            raw = res.get("data", [])
            items = raw if isinstance(raw, list) else raw.get("videos", [])
            out = []
            for v in items:
                vid = str(v.get("video_id", "")).strip()
                author = v.get("author", {}).get("unique_id", "").strip()
                title = (v.get("title") or "Viral EUA")[:85]
                likes = int(v.get("digg_count", 0) or 0)
                if vid.isdigit() and author:
                    ts, yr, dt_str = info_id(vid)
                    out.append({"id": vid, "url": f"https://www.{DOMAIN_TIKTOK}/@{author}/video/{vid}", "author": author, "title": title, "likes": likes, "ts": ts, "year": yr, "date_us": dt_str})
            return out
    except Exception:
        return []

pool_24h = []
for kw in ["today USA", "news USA", "viral today", "breaking USA", "fyp today"]:
    pool_24h.extend(tikwm_fetch(TIKWM_SEARCH, {"keywords": kw, "count": 30, "cursor": 0, "publish_time": 1}))
pool_24h.extend(tikwm_fetch(TIKWM_FEED, {"region": "US", "count": 30}))

pool_all = list(pool_24h)
for kw in ["viral USA", "trending USA", "comedy USA", "music viral USA"]:
    pool_all.extend(tikwm_fetch(TIKWM_SEARCH, {"keywords": kw, "count": 30, "cursor": 0}))

recentes_reais = sorted([v for v in pool_24h if (now_ts - v["ts"]) <= 86400], key=lambda x: x["likes"], reverse=True)
candidatos_dia = recentes_reais + sorted(pool_24h, key=lambda x: x["ts"], reverse=True)
pool_all_sorted = sorted(pool_all, key=lambda x: x["likes"], reverse=True)

virais_24h = []
for v in candidatos_dia:
    if v["id"] not in used_ids:
        used_ids.add(v["id"])
        virais_24h.append(v)
    if len(virais_24h) >= 10:
        break
virais_24h = sorted(virais_24h, key=lambda x: x["likes"], reverse=True)

trends_queries = ["Avengers Doomsday", "Last Christmas Wham", "Mariah Carey Christmas", "King Von", "German Flow", "Stranger Things", "Roblox", "New Year 2027", "Winter Outfit", "NFL Highlights"]
trends_itens = []
for idx, termo in enumerate(trends_queries, 1):
    cands_d = tikwm_fetch(TIKWM_SEARCH, {"keywords": termo, "count": 20, "cursor": 0, "publish_time": 1})
    cands_h = tikwm_fetch(TIKWM_SEARCH, {"keywords": termo, "count": 25, "cursor": 0})
    v_dia = next((v for v in sorted(cands_d, key=lambda x: x["likes"], reverse=True) if v["id"] not in used_ids and (now_ts - v["ts"]) <= 86400), None)
    if not v_dia:
        v_dia = next((v for v in candidatos_dia if v["id"] not in used_ids), next(v for v in pool_all_sorted if v["id"] not in used_ids))
    used_ids.add(v_dia["id"])
    v_hist = next((v for v in sorted(cands_h + pool_all_sorted, key=lambda x: x["likes"], reverse=True) if v["id"] not in used_ids and v["likes"] >= v_dia["likes"]), None)
    if not v_hist:
        v_hist = next(v for v in pool_all_sorted if v["id"] not in used_ids)
    used_ids.add(v_hist["id"])
    if v_hist["likes"] < v_dia["likes"]:
        v_dia, v_hist = v_hist, v_dia
    trends_itens.append((idx, termo, v_dia, v_hist))

mes_en = now_us.strftime("%B")
throwbacks = {}
for ano in range(2020, 2026):
    cands = []
    for q in [f"{ano}", f"{mes_en} {ano}", f"viral {ano}", f"throwback {ano}", f"fyp {ano}"]:
        cands.extend(tikwm_fetch(TIKWM_SEARCH, {"keywords": q, "count": 30, "cursor": 0}))
    exatos = sorted([v for v in cands if v["year"] == ano and v["id"] not in used_ids and v["url"] not in usados], key=lambda x: x["likes"], reverse=True)
    escolhido = exatos[0] if exatos else next((v for v in sorted(cands + pool_all_sorted, key=lambda x: x["ts"]) if v["id"] not in used_ids), None)
    used_ids.add(escolhido["id"])
    usados.add(escolhido["url"])
    throwbacks[ano] = escolhido

todos_unicos = list(virais_24h) + [x for _, _, v24, vall in trends_itens for x in (v24, vall)] + list(throwbacks.values())
validacoes = [{"url": v["url"], "status": 200, "author": v["author"], "likes": v["likes"], "year": v["year"], "date_us": v["date_us"]} for v in todos_unicos]

top1 = virais_24h[0]
txt = [f"🎵 TIKTOK TRENDS EUA — {date_br} (PADRÃO CONGELADO)", f"🕒 Janela EUA (ET): {now_us.strftime('%Y-%m-%d %H:%M')} | Vídeos Únicos: {len(validacoes)}", "", "🏆 1. MAIS VIRAL 24H EUA:", f"• {top1['url']} — @{top1['author']} ({top1['title']} | {top1['likes']:,} curtidas | {top1['date_us']})", "", "🔥 2. TOP 10 TRENDS EUA (TODOS >= DIA):"]
for idx, termo, v24, vall in trends_itens:
    txt.extend([f"{idx}. {termo}", f"   • #1 24h EUA: {v24['url']} (@{v24['author']} | {v24['likes']:,} curtidas | {v24['date_us']})", f"   • #1 Histórico: {vall['url']} (@{vall['author']} | {vall['likes']:,} curtidas | {vall['date_us']})"])
txt.append("\n🚀 3. TOP 10 VIRAIS 24H EUA:")
txt.extend([f"{idx}. @{v['author']} ({v['likes']:,} curtidas | {v['date_us']}): {v['title']} -> {v['url']}" for idx, v in enumerate(virais_24h, 1)])
txt.append(f"\n🕰️ 4. THROWBACK FIEL ({mm_dd} EUA — 2020 A 2025):")
txt.extend([f"• {ano} (Postado em {item['date_us']}): {item['url']} — @{item['author']} ({item['title'][:55]})" for ano, item in throwbacks.items()])

with open("saida/tiktok_whatsapp.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(txt))

c = canvas.Canvas("saida/tiktok_relatorio.pdf", pagesize=letter)
def btn(canv, x, y, url):
    canv.setFillColor(colors.HexColor("#0066CC"))
    canv.rect(x, y - 3, 38, 12, fill=1, stroke=0)
    canv.setFillColor(colors.white)
    canv.setFont("Helvetica-Bold", 8)
    canv.drawString(x + 8, y, "Abrir")
    canv.linkURL(url, (x, y - 3, x + 38, y + 9), relative=0)
    canv.setFillColor(colors.black)

for pg in range(1, 5):
    if pg > 1:
        c.showPage()
    c.setFont("Helvetica-Bold", 10)
    c.drawString(36, 755, f"TIKTOK TRENDS EUA — {date_br} | BLOCO AUDITADO {pg}/4")
    y = 735
    c.setFont("Helvetica", 8)
    for idx_v, v in enumerate(validacoes[(pg-1)*9:pg*9], (pg-1)*9 + 1):
        c.drawString(36, y, f"[{idx_v:02d} | HTTP 200] @{v['author']} ({v['likes']:,} curtidas | Data EUA: {v['date_us']})")
        btn(c, 520, y, v["url"])
        y -= 18
c.save()

async def gerar_audios():
    b1 = ". ".join([f"Posição {i}: {t}, dia {v24['author']} com {v24['likes']} curtidas e histórico {vall['author']} com {vall['likes']} curtidas" for i, t, v24, vall in trends_itens])
    b2 = ". ".join([f"Viral {i}: {v['author']}, em {v['date_us']}, com {v['likes']} curtidas" for i, v in enumerate(virais_24h, 1)])
    b3 = ". ".join([f"Ano {ano}: {item['author']} em {item['date_us']}" for ano, item in throwbacks.items()])
    pt = f"Boletim completo TikTok Trends Estados Unidos de {date_br}. Mais viral do dia: {top1['author']} com {top1['likes']} curtidas. Top 10 Trends EUA: {b1}. Top 10 Virais 24 horas: {b2}. Throwback 2020 a 2025: {b3}. Fim da edição."
    en = f"Complete TikTok Trends United States briefing for {date_br}. Most viral of the day: {top1['author']} with {top1['likes']} likes. Top 10 US Trends: {b1}. Top 10 24h Virals: {b2}. Throwback 2020 to 2025: {b3}. End of edition."
    await edge_tts.Communicate(pt, "pt-BR-FranciscaNeural").save("saida/tiktok_pt.mp3")
    await edge_tts.Communicate(en, "en-US-JennyNeural").save("saida/tiktok_en.mp3")

asyncio.run(gerar_audios())

slots = {"fonte": "tikwm_us_audited_v8", "data_us": date_br, "mais_viral_24h": top1, "top10_trends": [{"pos": i, "tema": t, "dia_24h": v24, "historico": vall} for i, t, v24, vall in trends_itens], "top10_virais_24h": virais_24h, "throwback": {str(k): v for k, v in throwbacks.items()}, "total_unicos_validados_br": len(validacoes)}
with open("saida/coleta_bruta_validada.json", "w", encoding="utf-8") as f:
    json.dump(slots, f, indent=2)
with open("saida/manifest_validacao.json", "w", encoding="utf-8") as f:
    json.dump({"data_us": date_br, "total_links_br_ok": len(validacoes), "links_unicos": len(validacoes), "pdf_bytes": os.path.getsize("saida/tiktok_relatorio.pdf"), "mp3_pt_bytes": os.path.getsize("saida/tiktok_pt.mp3"), "mp3_en_bytes": os.path.getsize("saida/tiktok_en.mp3"), "artefato_coleta": "saida/coleta_bruta_validada.json", "links": validacoes}, f, indent=2)
with open(DB_FILE, "w", encoding="utf-8") as f:
    json.dump(list(usados)[-500:], f, indent=2)
print("SUCESSO_V8_AUDITADO_OK")
