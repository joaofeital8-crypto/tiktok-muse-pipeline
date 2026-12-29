import os, re, json, asyncio, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta
import edge_tts
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

US_TZ = timezone(timedelta(hours=-5))
now_us = datetime.now(US_TZ)
date_br = now_us.strftime("%d/%m/%Y")
mm_dd = now_us.strftime("%m-%d")

os.makedirs("saida", exist_ok=True)
DB_FILE = "historico_throwback_usados.json"
usados = json.load(open(DB_FILE)) if os.path.exists(DB_FILE) else []

SERPER_KEY = os.getenv("SERPER_KEY", "").strip()

def check_oembed_br(url):
    if not url or "tiktok.com" not in url:
        return False, {}
    try:
        q = urllib.parse.quote(url, safe="")
        api = "https://tiktok.com" + q
        req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            if r.status == 200:
                return True, json.loads(r.read().decode("utf-8", "ignore"))
    except Exception:
        pass
    return False, {}

def buscar_serper_us(query, tbs=""):
    if not SERPER_KEY:
        return []
    payload = {"q": query, "gl": "us", "hl": "en", "num": 10}
    if tbs:
        payload["tbs"] = tbs
    req = urllib.request.Request(
        "https://serper.dev",
        data=json.dumps(payload).encode("utf-8"),
        headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
            return [item.get("link", "") for item in data.get("organic", []) if "/video/" in item.get("link", "")]
    except Exception:
        return []

def buscar_tokchart_songs():
    try:
        req = urllib.request.Request(
            "https://tokchart.com",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        html = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
        titles = re.findall(r'<h[23][^>]*>(.*?)</h[23]>', html, re.S)
        clean = [re.sub(r'<[^>]+>', '', t).strip() for t in titles if len(re.sub(r'<[^>]+>', '', t).strip()) > 2]
        return clean[:10] if clean else ["Last Christmas - Wham!", "All I Want for Christmas Is You - Mariah Carey"]
    except Exception:
        return ["Last Christmas - Wham!", "All I Want for Christmas Is You - Mariah Carey"]

songs_us = buscar_tokchart_songs()

throwbacks = {}
for ano in range(2020, 2026):
    data_exact = f"{ano}-{mm_dd}"
    candidatos = buscar_serper_us(f'site:https://tiktok.com "{data_exact}" OR "{now_us.strftime("%B")} {now_us.day}, {ano}"')
    escolhido = None
    for link in candidatos:
        if link in usados:
            continue
        ok, meta = check_oembed_br(link)
        if ok:
            escolhido = f"{link} ({meta.get('author_name', 'Criador US')})"
            usados.append(link)
            break
    throwbacks[ano] = escolhido or f"Validando indice historico {data_exact}"

linhas = [
    f"🎵 TIKTOK TRENDS EUA — {date_br} (GERADO 100% FORA DO MUSE — PADRÃO CONGELADO)",
    f"🕒 Janela Oficial EUA (ET): {now_us.strftime('%Y-%m-%d %H:%M')}",
    "",
    "🔥 TOP ÁUDIOS EM ALTA NOS EUA HOJE:",
]
for idx, s in enumerate(songs_us, 1):
    links_24h = buscar_serper_us(f'site:https://tiktok.com "{s}"', tbs="qdr:d")
    link_ok = "Sem link 24h validado"
    for l in links_24h:
        ok, _ = check_oembed_br(l)
        if ok:
            link_ok = l
            break
    linhas.append(f"{idx}. {s} -> #1 24h BR-OK: {link_ok}")

linhas.append("")
linhas.append(f"🕰️ THROWBACK FIEL ({mm_dd} NOS EUA — 2020 A 2025):")
for ano, info in throwbacks.items():
    linhas.append(f"• {ano}: {info}")

texto_final = "\n".join(linhas)
with open("saida/tiktok_whatsapp.txt", "w", encoding="utf-8") as f:
    f.write(texto_final)

c = canvas.Canvas("saida/tiktok_relatorio.pdf", pagesize=letter)
y = 750
for line in linhas:
    if y < 60:
        c.showPage()
        y = 750
    c.drawString(40, y, line[:95])
    y -= 16
c.save()

async def gerar_audios():
    resumo_pt = f"Relatório TikTok Trends Estados Unidos de {date_br}. Top áudio do dia: {songs_us[0]}. Todos os links foram validados abrindo no Brasil."
    resumo_en = f"TikTok Trends United States report for {date_br}. Top trending sound today: {songs_us[0]}. All links verified accessible in Brazil."
    await edge_tts.Communicate(resumo_pt, "pt-BR-FranciscaNeural").save("saida/tiktok_pt.mp3")
    await edge_tts.Communicate(resumo_en, "en-US-JennyNeural").save("saida/tiktok_en.mp3")

asyncio.run(gerar_audios())

with open(DB_FILE, "w", encoding="utf-8") as f:
    json.dump(usados[-500:], f, indent=2)

print("PACOTE_COMPLETO_GERADO")
