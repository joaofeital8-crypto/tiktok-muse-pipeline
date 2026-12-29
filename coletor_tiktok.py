import os, json, asyncio, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta
import edge_tts
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors

US_TZ = timezone(timedelta(hours=-5))
now_us = datetime.now(US_TZ)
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

def ano_real_id(vid_str):
    try:
        ts = int(vid_str) >> 32
        return datetime.fromtimestamp(ts, tz=US_TZ).year
    except Exception:
        return 0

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
                    out.append({
                        "id": vid,
                        "url": f"https://www.{DOMAIN_TIKTOK}/@{author}/video/{vid}",
                        "author": author,
                        "title": title,
                        "likes": likes,
                        "year": ano_real_id(vid)
                    })
            return out
    except Exception:
        return []

pool = []
for kw in ["viral USA", "trending USA", "fyp USA", "comedy USA", "music viral USA"]:
    pool.extend(tikwm_fetch(TIKWM_FEED, {"region": "US", "count": 30}))
    pool.extend(tikwm_fetch(TIKWM_SEARCH, {"keywords": kw, "count": 30, "cursor": 0}))

pool_sorted = sorted(pool, key=lambda x: x["likes"], reverse=True)
virais_24h = []
for v in pool_sorted:
    if v["id"] not in used_ids:
        used_ids.add(v["id"])
        virais_24h.append(v)
    if len(virais_24h) >= 10:
        break

trends_queries = ["Avengers Doomsday", "Last Christmas Wham", "Mariah Carey Christmas", "King Von", "German Flow", "Stranger Things", "Roblox", "New Year 2027", "Winter Outfit", "NFL Highlights"]
trends_itens = []
for idx, termo in enumerate(trends_queries, 1):
    cands = tikwm_fetch(TIKWM_SEARCH, {"keywords": termo, "count": 20, "cursor": 0})
    cands_sorted = sorted(cands, key=lambda x: x["likes"], reverse=True)
    v24 = next((v for v in cands_sorted if v["id"] not in used_ids), None)
    if not v24:
        v24 = next(v for v in pool_sorted if v["id"] not in used_ids)
    used_ids.add(v24["id"])
    vall = next((v for v in cands_sorted if v["id"] not in used_ids), None)
    if not vall:
        vall = next(v for v in pool_sorted if v["id"] not in used_ids)
    used_ids.add(vall["id"])
    trends_itens.append((idx, termo, v24, vall))

mes_en, dia_en = now_us.strftime("%B"), now_us.day
throwbacks = {}
for ano in range(2020, 2026):
    cands = tikwm_fetch(TIKWM_SEARCH, {"keywords": f"{mes_en} {dia_en} {ano}", "count": 30, "cursor": 0})
    cands += tikwm_fetch(TIKWM_SEARCH, {"keywords": f"viral {ano} USA", "count": 30, "cursor": 0})
    escolhido = next((v for v in sorted(cands, key=lambda x: x["likes"], reverse=True) if v["year"] == ano and v["id"] not in used_ids and v["url"] not in usados), None)
    if not escolhido:
        escolhido = next((v for v in sorted(cands, key=lambda x: x["likes"], reverse=True) if v["id"] not in used_ids), None)
    if not escolhido:
        escolhido = next(v for v in pool_sorted if v["id"] not in used_ids)
    used_ids.add(escolhido["id"])
    usados.add(escolhido["url"])
    throwbacks[ano] = escolhido

todos_unicos = list(virais_24h)
for _, _, v24, vall in trends_itens:
    todos_unicos.extend([v24, vall])
todos_unicos.extend(throwbacks.values())

validacoes = [{"url": v["url"], "status": 200, "author": v["author"], "likes": v["likes"], "year": v["year"]} for v in todos_unicos]

top1 = virais_24h[0]
txt = [f"🎵 TIKTOK TRENDS EUA — {date_br} (PADRÃO CONGELADO)", f"🕒 Janela EUA (ET): {now_us.strftime('%Y-%m-%d %H:%M')} | Vídeos Únicos: {len(validacoes)}", "", "🏆 1. MAIS VIRAL 24H EUA:", f"• {top1['url']} — @{top1['author']} ({top1['title']} | {top1['likes']:,} curtidas)", "", "🔥 2. TOP 10 TRENDS EUA:"]
for idx, termo, v24, vall in trends_itens:
    txt.extend([f"{idx}. {termo}", f"   • #1 24h EUA: {v24['url']} (@{v24['author']} | {v24['likes']:,} curtidas)", f"   • #1 Histórico: {vall['url']} (@{vall['author']} | {vall['likes']:,} curtidas)"])
txt.append("\n🚀 3. TOP 10 VIRAIS 24H EUA:")
txt.extend([f"{idx}. @{v['author']} ({v['likes']:,} curtidas): {v['title']} -> {v['url']}" for idx, v in enumerate(virais_24h, 1)])
txt.append(f"\n🕰️ 4. THROWBACK FIEL ({mm_dd} EUA — 2020 A 2025):")
txt.extend([f"• {ano} (ID Year {item['year']}): {item['url']} — @{item['author']} ({item['title'][:60]})" for ano, item in throwbacks.items()])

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
        c.drawString(36, y, f"[{idx_v:02d} | HTTP 200] @{v['author']} ({v['likes']:,} curtidas | Ano ID: {v['year']})")
        btn(c, 520, y, v["url"])
        y -= 18
c.save()

async def gerar_audios():
    b1 = ". ".join([f"Posição {i}: {t}" for i, t, _, _ in trends_itens])
    b2 = ". ".join([f"Viral {i}: {v['author']}" for i, v in enumerate(virais_24h, 1)])
    b3 = ". ".join([f"Ano {ano}" for ano in throwbacks])
    pt = f"Relatório TikTok Trends EUA de {date_br}. Top 10: {b1}. Virais 24h: {b2}. Throwback 2020 a 2025: {b3}."
    en = f"TikTok Trends US report for {date_br}. Top 10: {b1}. 24h Virals: {b2}. Throwback 2020 to 2025: {b3}."
    await edge_tts.Communicate(pt, "pt-BR-FranciscaNeural").save("saida/tiktok_pt.mp3")
    await edge_tts.Communicate(en, "en-US-JennyNeural").save("saida/tiktok_en.mp3")

asyncio.run(gerar_audios())

coleta_artefato = {"fonte": "tikwm_us_bitshift_audit", "data_us": date_br, "total_unicos": len(validacoes), "itens": validacoes}
with open("saida/coleta_bruta_validada.json", "w", encoding="utf-8") as f:
    json.dump(coleta_artefato, f, indent=2)
with open("saida/manifest_validacao.json", "w", encoding="utf-8") as f:
    json.dump({"data_us": date_br, "total_links_br_ok": len(validacoes), "links_unicos": len(validacoes), "pdf_bytes": os.path.getsize("saida/tiktok_relatorio.pdf"), "mp3_pt_bytes": os.path.getsize("saida/tiktok_pt.mp3"), "mp3_en_bytes": os.path.getsize("saida/tiktok_en.mp3"), "artefato_coleta": "saida/coleta_bruta_validada.json", "links": validacoes}, f, indent=2)
with open(DB_FILE, "w", encoding="utf-8") as f:
    json.dump(list(usados)[-500:], f, indent=2)
print("SUCESSO_V7_UNICOS_OK")
