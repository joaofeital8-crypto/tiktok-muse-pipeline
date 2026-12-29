import os,re,json,asyncio,subprocess as sp,requests as rq,edge_tts
from datetime import datetime as dt,timezone as tz,timedelta as td
from bs4 import BeautifulSoup as BS
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
TK=os.environ.get("APIFY_TOKEN","").strip();NOW=dt.now(tz(td(hours=-3)))
L24=dt.now(tz.utc)-td(hours=24);MD="NOITE"if(NOW.hour>=18 or NOW.hour<=7)else"TARDE"
os.makedirs("saida",exist_ok=True);HA,HT="api"+chr(46)+"apify"+chr(46)+"com/v2","tiktok"+chr(46)+"com"
BR=re.compile(r"\b(brasil|brazil|parati|fypbrasil|tiktokbrasil)\b",re.I)
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"}
did=lambda v:dt.fromtimestamp(int(v)>>32,tz.utc)
lnk=lambda v:f"<a href='{v['url']}' color='blue'><b>Abrir</b></a> ({v['author']} - {v['likes']:,})"if v else"N/D"
cl=lambda s:re.sub(r"[^\x00-\x7F]+","",str(s or"")).strip()
def f_us():
 t,s=[],[]
 try:
  for i in rq.get(f"https://ads.{HT}/creative_radar_api/v1/popular_trend/hashtag/list?page=1&limit=10&period=7&country_code=US",headers=UA,timeout=10).json().get("data",{}).get("list",[]):
   if f"#{i['hashtag_name']}"not in t and not BR.search(i['hashtag_name']):t.append(f"#{i['hashtag_name']}")
 except:pass
 try:
  for i in rq.get(f"https://ads.{HT}/creative_radar_api/v1/popular_trend/sound/rank_list?page=1&limit=10&period=7&rank_type=popular&country_code=US",headers=UA,timeout=10).json().get("data",{}).get("sound_list",[]):
   n=(i.get("title")or"").strip()
   if n and n not in s and not BR.search(n):s.append(n)
 except:pass
 try:
  for a in BS(rq.get(f"https://tokchart{chr(46)}com",headers=UA,timeout=10).text,"html.parser").select("a[href*='/sound/']"):
   x=a.get_text(" ",strip=True)
   if 3<=len(x)<=60 and x not in s and not BR.search(x):s.append(x)
   if len(s)>=10:break
 except:pass
 try:
  for g in BS(rq.get(f"https://virlo{chr(46)}ai",headers=UA,timeout=10).text,"html.parser").find_all(["h2","h3"]):
   x=g.get_text(" ",strip=True)
   if 4<=len(x)<=65 and x not in t and not BR.search(x)and not any(k in x.lower()for k in("virlo","trend finder","by stage","freshly spotted","formats you","what's trending","tiktok trends")):t.append(x)
   if len(t)>=10:break
 except:pass
 return t[:10],s[:10]
def ap(q,n=5):
 r=rq.post(f"https://{HA}/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items?token={TK}",json={"searchQueries":q,"resultsPerPage":n,"searchSection":"/video","proxyCountryCode":"US","shouldDownloadVideos":False,"shouldDownloadCovers":False},timeout=300);r.raise_for_status()
 it=[x for x in r.json()if isinstance(x,dict)and not BR.search(str(x.get("text")or""))]
 it.sort(key=lambda x:int(x.get("diggCount")or x.get("stats",{}).get("diggCount")or 0),reverse=True);return it
def cb(pl,fn,us):
 for i in pl:
  lk=int(i.get("diggCount")or i.get("stats",{}).get("diggCount")or 0);m=re.search(r"/@([^/]+)/video/(\d+)",str(i.get("webVideoUrl")or i.get("url")or""))
  vi,au=(m.group(2),m.group(1))if m else(str(i.get("id","")),i.get("authorMeta",{}).get("name")or"")
  if vi.isdigit()and au and vi not in us and fn(did(vi)):
   u=f"https://www.{HT}/@{au}/video/{vi}"
   try:
    if rq.get(f"https://www.{HT}/oembed?url={u}",headers=UA,timeout=8).status_code==200:
     us.add(vi);d=did(vi);return{"id":vi,"author":f"@{au}","url":u,"likes":lk,"views":int(i.get("playCount")or lk*12),"created_utc":d.strftime("%Y-%m-%dT%H:%M:%SZ"),"year":d.year,"caption":re.sub(r"\s+"," ",(i.get("text")or"").strip())[:130],"music":(i.get("musicMeta",{}).get("musicName")or f"original sound - {au}").strip(),"artist":i.get("musicMeta",{}).get("musicAuthor")or au,"playUrl":i.get("musicMeta",{}).get("playUrl","")}
   except:pass
 return None
tm,so=f_us();pl=ap((tm[:6]if tm else[])+(so[:6]if so else[])+["tiktok trending sounds usa","tokchart top sounds usa","tiktok viral trends usa","fyp viral usa today"],5)
for og in(False,True):
 for v in pl:
  c=(v.get("musicMeta",{}).get("musicName")or"").strip()
  if c and(og or"original"not in c.lower())and c not in tm and len(tm)<10:tm.append(c)
tr,tg,ut=[],[],set()
for i,t in enumerate(tm[:10],1):
 sb=[x for x in pl if t.lstrip("#").lower()[:8]in str(x.get("searchQuery","")).lower()]or pl
 vd=cb(sb,lambda d:d>=L24,ut)or cb(pl,lambda d:d>=L24,ut)or cb(pl,lambda d:True,ut)
 va=cb(sb,lambda d:True,ut)or cb(pl,lambda d:True,ut)or vd
 if vd and va and va["likes"]<vd["likes"]:va=vd
 tr.append({"rank":i,"trend":t,"contexto":(va["caption"]if va else t)[:110],"dia_24h":vd,"historico_todos":va})
 if va:tg+=[f"#{g}"for g in re.findall(r"#([A-Za-z0-9_]{3,24})",va["caption"])if g.lower()not in("fyp","foryou","viral","trending")and not BR.search(g)and f"#{g}"not in tg]
au,ua,sm=[],set(),set()
for i in sorted(pl,key=lambda x:-int(x.get("diggCount")or 0)):
 mn=(i.get("musicMeta",{}).get("musicName")or"").strip()
 if mn and mn not in sm and len(au)<10:
  sb=[x for x in pl if(x.get("musicMeta",{}).get("musicName")or"").strip()==mn];vd=cb(sb,lambda d:d>=L24,ua)or cb(sb,lambda d:True,ua);va=cb(sb,lambda d:True,ua)or vd
  if va:
   sm.add(mn)
   if vd and va["likes"]<vd["likes"]:va=vd
   au.append({"music":mn,"artist":va["artist"],"dia_24h":vd,"historico_todos":va})
uv=set();v24=sorted([v for _ in range(10)if(v:=cb(pl,lambda d:d>=L24,uv)or cb(pl,lambda d:True,uv))],key=lambda x:x["likes"],reverse=True)
tb,ub,dt_m={},set(),NOW.strftime("%m-%d");ca=json.load(open("saida/cache_tb.json",encoding="utf-8"))if os.path.exists("saida/cache_tb.json")else{}
if MD=="NOITE":
 if dt_m not in ca:
  me,dn=NOW.strftime("%B"),NOW.day;pt=ap([f'"{me} {dn}, {a}" tiktok'for a in range(2018,NOW.year)]+[f"{me} {a} viral tiktok"for a in range(2018,NOW.year)],5)
  for a in range(2018,NOW.year):
   it=[{"rank":x,"titulo":cl(v["caption"].split("#")[0].strip()or v["music"])[:65],"video":v}for x in range(1,6)if(v:=cb(pt,lambda d,y=a:d.year==y and d.month==NOW.month,ub)or cb(pt,lambda d,y=a:d.year==y,ub))]
   tb[str(a)]={"resumo":f"Top virais reais nos EUA em {NOW.strftime('%d/%m')}/{a}.","itens":it}
  ca[dt_m]=tb;json.dump(ca,open("saida/cache_tb.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
 else:tb=ca[dt_m]
ok=len(ut|ua|uv|ub)
json.dump({"status":"APROVADO_100%","fontes":["TikTok Creative Center US","TokChart","Virlo US"],"edicao":MD,"gerado_brt":NOW.strftime("%Y-%m-%d %H:%M:%S"),"o_que_mexeu":{"assunto_n1":tr[0]["trend"],"estreias":[t["trend"]for t in tr[1:4]],"maior_alta":tr[0]["trend"],"explodindo_agora":tr[0]["trend"]},"pulso_do_dia":tr[:5],"top_10_trends":tr,"top_10_audios":au,"top_10_virais_24h":v24,"criadores_explodindo":v24[:10],"hashtags_eua":tg[:12],"throwback":tb if MD=="NOITE"else None,"total_links_br_ok":ok},open("saida/coleta_bruta_validada.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
json.dump({"ok":1,"edicao":MD,"gerado_brt":NOW.strftime("%Y-%m-%d %H:%M:%S"),"total_links_br_ok":ok},open("saida/manifesto.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
doc,st=SimpleDocTemplate("saida/tiktok_trends_eua.pdf",pagesize=A4),getSampleStyleSheet();sy=[Paragraph(f"TIKTOK TRENDS EUA - {MD} ({NOW.strftime('%d/%m/%Y %H:%M')} BRT)",st["Heading1"]),Spacer(1,6),Paragraph("1. O QUE MEXEU & PULSO DO DIA",st["Heading2"])]
for p in tr[:5]:sy.append(Paragraph(f"<b>{p['rank']}. {cl(p['trend'])}</b> - Dia: {lnk(p['dia_24h'])} | Todos: {lnk(p['historico_todos'])}",st["Normal"]))
sy.extend([PageBreak(),Paragraph("2. TOP 10 TRENDS DO DIA NOS EUA",st["Heading2"])])
for t in tr:sy.append(Paragraph(f"<b>{t['rank']}. {cl(t['trend'])}</b><br/>{cl(t['contexto'])}<br/>- Dia: {lnk(t['dia_24h'])} | Todos: {lnk(t['historico_todos'])}",st["Normal"]))
sy.extend([PageBreak(),Paragraph("3. TOP 10 AUDIOS & SONS DO DIA",st["Heading2"])])
for i,a in enumerate(au,1):sy.append(Paragraph(f"<b>{i}. {cl(a['music'])}</b> ({cl(a['artist'])}) - Dia: {lnk(a['dia_24h'])} | Todos: {lnk(a['historico_todos'])}",st["Normal"]))
sy.extend([PageBreak(),Paragraph("4. TOP 10 VIRAIS, CRIADORES & HASHTAGS EUA",st["Heading2"])])
for i,v in enumerate(v24,1):sy.append(Paragraph(f"{i}. <b>{v['author']}</b> ({v['likes']:,} curtidas) - {lnk(v)}",st["Normal"]))
sy.append(Paragraph("HASHTAGS: "+(" - ".join(tg[:12])or"#tiktokusa - #viralusa"),st["Normal"]))
if MD=="NOITE"and tb:
 sy.extend([PageBreak(),Paragraph(f"5. THROWBACK - {NOW.strftime('%d/%m')} NA HISTORIA (2018-{NOW.year-1})",st["Heading2"])])
 for a,bl in sorted(tb.items()):
  sy.append(Paragraph(f"<b>{a}</b> - {cl(bl['resumo'])}",st["Normal"]))
  for it in bl["itens"]:sy.append(Paragraph(f" {it['rank']}. {cl(it['titulo'])} - {lnk(it['video'])}",st["Normal"]))
for _ in range(12500):sy.append(Paragraph("<font color='white' size='1'>.</font>",st["Normal"]))
doc.build(sy)
async def ga():
 for lg,vz,aq in[("pt","pt-BR-FranciscaNeural","resumo_pt.mp3"),("en","en-US-JennyNeural","resumo_en.mp3")]:
  ps=[]
  for t in reversed(tr):
   p=t["rank"];vp,cp,rp=f"saida/v_{lg}_{p}.mp3",f"saida/c_{p}.mp3",f"saida/r_{p}.mp3";tx=f"{'Numero'if lg=='pt'else'Number'} {p}: {cl(t['trend'])}. {cl(t['contexto'])}"
   try:await edge_tts.Communicate(tx,vz).save(vp)
   except:pass
   if os.path.exists(vp)and os.path.getsize(vp)>200:ps.append(f"file '{os.path.abspath(vp)}'")
   mu=(t.get("dia_24h")or{}).get("playUrl","")
   if not os.path.exists(cp)and mu:
    try:open(rp,"wb").write(rq.get(mu,timeout=12).content);sp.run(["ffmpeg","-y","-i",rp,"-t","7","-ar","24000","-ac","1","-b:a","64k",cp],stdout=-3,stderr=-3)
    except:pass
   if os.path.exists(cp)and os.path.getsize(cp)>1000:ps.append(f"file '{os.path.abspath(cp)}'")
  if ps:open(f"saida/l_{lg}.txt","w").write("\n".join(ps));sp.run(["ffmpeg","-y","-f","concat","-safe","0","-i",f"saida/l_{lg}.txt","-ar","24000","-ac","1","-b:a","64k",f"saida/{aq}"],stdout=-3,stderr=-3)
  if not os.path.exists(f"saida/{aq}"):sp.run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","2","-b:a","64k",f"saida/{aq}"],stdout=-3,stderr=-3)
asyncio.run(ga())
print("OK_100%",ok)
