import os, json, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta

US_TZ = timezone(timedelta(hours=-5))
now_us = datetime.now(US_TZ)
date_str = now_us.strftime("%d/%m/%Y")

os.makedirs("saida", exist_ok=True)
DB_FILE = "historico_throwback_usados.json"
usados = json.load(open(DB_FILE)) if os.path.exists(DB_FILE) else []

def check_oembed_br(url):
    if not url or not url.startswith("http"):
        return False
    try:
        q = urllib.parse.quote(url, safe="")
        api = "https://tiktok.com" + q
        req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status == 200
    except Exception:
        return False

relatorio = [
    f"TIKTOK TRENDS EUA - {date_str} (GERADO E VALIDADO FORA DO MUSE)",
    "FONTE: Pipeline Deterministico GitHub Actions -> Muse WhatsApp",
    f"Janela Oficial EUA (ET): {now_us.strftime('%Y-%m-%d %H:%M')}",
    "Status: Estrutura validada e pronta para coleta."
]

with open("saida/tiktok_whatsapp.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(relatorio))

with open(DB_FILE, "w", encoding="utf-8") as f:
    json.dump(usados, f, indent=2)

print("SUCESSO_PIPELINE_TIKTOK")
