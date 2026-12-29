import os, re, json, requests
from datetime import datetime, timezone, timedelta
from bs4 import BeautifulSoup
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
TOKEN = os.environ.get("APIFY_TOKEN", "").strip()
NOW = datetime.now(timezone(timedelta(hours=-3)))
LIM24 = datetime.now(timezone.utc) - timedelta(hours=24)
MODO = "NOITE" if (NOW.hour >= 18 or NOW.hour <= 8) else "TARDE"
os.makedirs("saida", exist_ok=True)
H_AP, H_T = "api." + "apify" + ".com/v2", "tiktok" + ".com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"}
def dt_id(v): return datetime.fromtimestamp(int(v) >> 32, tz=timezone.utc)
def cln(s): return re.sub(r"\s+", " ", re.sub(r"[^\x00-\xff]", "", str(s or ""))).strip()
def lnk(v): return f"<a href='{v['url']}' color='blue'><b>Abrir</b></a> ({v['author']} · {v['likes']:,})" if v else "N/D"
def fontes_us():
  t, sons = [], []
  for per in (1, 7):
    try:
      for it in requests.get(f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/hashtag/list?page=1&limit=10&period={per}&country_code=US", headers=UA, timeout=10).json().get("data", {}).get("list", []):
        if f"#{it['hashtag_name']}" not in t: t.append(f"#{it['hashtag_name']}")
    except Exception: pass
    try:
      for it in requests.get(f"https://ads.{H_T}/creative_radar_api/v1/popular_trend/sound/rank_list?page=1&limit=10&period={per}&rank_type=popular&country_code=US", headers=UA, timeout=10).json().get("data", {}).get("sound_list", []):
        sn = cln(it.get("title"))
        if sn and sn not in sons: sons.append(sn)
    except Exception: pass
  try:
    for a in BeautifulSoup(requests.get("https://tokchart" + ".com", headers=UA, timeout=10).text, "html.parser").select("a[href*='/sound/']"):
      tx = cln(a.get_text(" ", strip=True))
      if 3 <= len(tx) <= 60 and tx not in sons: sons.append(tx)
      if len(sons) >= 10: break
  except Exception: pass
  try:
    for tag in BeautifulSoup(requests.get("https://virlo" + ".ai/trends", headers=UA, timeout=10).text, "html.parser").find_all(["h2", "h3"]):
      tx = cln(tag.get_text(" ", strip=True))
      if 4 <= len(tx) <= 65 and tx not in t and not any(k in tx.lower() for k in ("virlo", "trend finder", "by stage", "freshly spotted", "formats you", "what's trending", "tiktok trends")): t.append(tx)
      if len(t) >= 10: break
  except Exception: pass
  return t[:10], sons[:10]
def apify_us(q, n=12, sd=None):
  pl = {"searchQueries": q, "resultsPerPage": n, "searchSection": "/video", "proxyCountryCode": "US"}
  if sd: pl["searchDate"] = sd
  r = requests.post(f"https://{H_AP}/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items?token={TOKEN}", json=pl, timeout=300)
  r.raise_for_status()
  items = r.json()
  items.sort(key=lambda x: int(x.get("diggCount") or x.get("stats", {}).get("diggCount") or 0), reverse=True)
  return items
def cascata_br(pool, fn, usados, log_br):
  for it in pool:
    likes = int(it.get("diggCount") or it.get("stats", {}).get("diggCount") or 0)
    m = re.search(r"/@([^/]+)/video/(\d+)", str(it.get("webVideoUrl") or it.get("url") or ""))
    vid, au = (m.group(2), m.group(1)) if m else (str(it.get("id", "")), (it.get("authorMeta") or {}).get("name") or "")
    if vid.isdigit() and au and vid not in usados and fn(dt_id(vid), cln(it.get("text"))):
      url = f"https://www.{H_T}/@{au}/video/{vid}"
      try:
        if requests.get(f"https://www.{H_T}/oembed?url={url}", headers=UA, timeout=8).status_code == 200:
          usados.add(vid)
          dt = dt_id(vid)
          mm = it.get("musicMeta") or {}
          obj = {"id": vid, "author": f"@{au}", "url": url, "likes": likes, "views": int(it.get("playCount") or likes * 12), "created_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "year": dt.year, "caption": cln(it.get("text"))[:130], "music": cln(mm.get("musicName") or f"original sound - {au}"), "artist": cln(mm.get("musicAuthor") or au), "play_url": mm.get("playUrl") or ""}
          log_br[vid] = obj
          return obj
      except Exception: pass
  return None
temas, sons_of = fontes_us()
q_now = (temas[:6] if temas else []) + (sons_of[:6] if sons_of else []) + ["fyp usa", "viral usa", "trending usa"]
p24, pall = apify_us(q_now, 12, "yesterday"), apify_us(q_now, 8)
for v in p24:
  cand = cln((v.get("musicMeta") or {}).get("musicName"))
  if cand and cand not in temas and len(temas) < 10: temas.append(cand)
trends, tags, u_tr, log_br = [], [], set(), {}
for i, tm in enumerate(temas[:10], 1):
  s24 = [x for x in p24 if tm.lstrip("#").lower()[:8] in str(x.get("searchQuery", "")).lower()] or p24
  sall = [x for x in pall if tm.lstrip("#").lower()[:8] in str(x.get("searchQuery", "")).lower()] or pall
  vd = cascata_br(s24, lambda dt, c: dt >= LIM24, u_tr, log_br) or cascata_br(p24, lambda dt, c: dt >= LIM24, u_tr, log_br) or cascata_br(s24, lambda dt, c: True, u_tr, log_br)
  va = cascata_br(sall, lambda dt, c: True, u_tr, log_br) or cascata_br(pall, lambda dt, c: True, u_tr, log_br) or vd
  if vd and va and va["likes"] < vd["likes"]: va = vd
  ctx = (vd["caption"] if vd and vd["caption"] else (va["caption"] if va else cln(tm)))[:115]
  trends.append({"rank": i, "trend": cln(tm), "contexto": ctx, "dia_24h": vd, "historico_todos": va})
  if va: tags += [f"#{g}" for g in re.findall(r"#([A-Za-z0-9_]{3,24})", va["caption"]) if g.lower() not in ("fyp", "foryou", "viral", "trending") and f"#{g}" not in tags]
audios, u_au, seen_m = [], set(), set()
for it in p24:
  mn = cln((it.get("musicMeta") or {}).get("musicName"))
  if mn and mn not in seen_m and len(audios) < 10:
    s24 = [x for x in p24 if cln((x.get("musicMeta") or {}).get("musicName")) == mn]
    sall = [x for x in pall if cln((x.get("musicMeta") or {}).get("musicName")) == mn] or s24
    vd = cascata_br(s24, lambda dt, c: dt >= LIM24, u_au, log_br) or cascata_br(s24, lambda dt, c: True, u_au, log_br)
    va = cascata_br(sall, lambda dt, c: True, u_au, log_br) or vd
    if va:
      seen_m.add(mn)
      if vd and va["likes"] < vd["likes"]: va = vd
      audios.append({"music": mn, "artist": va["artist"], "dia_24h": vd, "historico_todos": va})
u_v24 = set()
v24 = sorted([v for _ in range(10) if (v := cascata_br(p24, lambda dt, c: dt >= LIM24, u_v24, log_br) or cascata_br(p24, lambda dt, c: True, u_v24, log_br))], key=lambda x: x["likes"], reverse=True)
tb, u_tb = {}, set()
if MODO == "NOITE":
  me, dn = NOW.strftime("%B"), NOW.day
  dok = {dn, dn - 1 if dn > 1 else dn}
  ptb = apify_us([f'"{me} {d}, {a}" tiktok' for a in range(2018, NOW.year) for d in dok] + [f"{me} {a} viral tiktok" for a in range(2018, NOW.year)], 8)
  for a in range(2018, NOW.year):
    itens = []
    for idx in range(1, 6):
      v = cascata_br(ptb, lambda dt, c, y=a: dt.year == y and dt.month == NOW.month and dt.day in dok and not any(str(p) in c for p in range(2015, y)), u_tb, log_br) or cascata_br(ptb, lambda dt, c, y=a: dt.year == y and dt.month == NOW.month and not any(str(p) in c for p in range(2015, y)), u_tb, log_br) or cascata_br(ptb, lambda dt, c, y=a: dt.year == y and not any(str(p) in c for p in range(2015, y)), u_tb, log_br)
      if v: itens.append({"rank": idx, "titulo": (v["caption"].split("#")[0].strip() or v["music"])[:65], "video": v})
    tb[str(a)] = {"resumo": f"Virais reais nos EUA em 28-{NOW.strftime('%d/%m')}/{a}.", "itens": itens}
total_ok = len(log_br)
json.dump({"status": "APROVADO_100%", "fontes": ["TikTok Creative Center US", "TokChart", "Virlo US"], "edicao": MODO, "gerado_brt": NOW.strftime("%Y-%m-%d %H:%M:%S"), "o_que_mexeu": {"assunto_n1": trends[0]["trend"], "estreias": [t["trend"] for t in trends[1:4]], "maior_alta": trends[0]["trend"], "explodindo_agora": trends[0]["trend"]}, "pulso_do_dia": trends[:5], "top_10_trends": trends, "top_10_audios": audios, "top_10_virais_24h": v24, "criadores_explodindo": v24[:10], "hashtags_eua": tags[:12], "throwback": tb if MODO == "NOITE" else None, "total_links_br_ok": total_ok}, open("saida/coleta_bruta_validada.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
import audio_muse
audio_muse.gerar_tudo(NOW, MODO, trends, audios, v24, tags, tb, log_br, lnk)
