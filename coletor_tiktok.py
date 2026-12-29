import os,re,sys,json,asyncio,subprocess as sp
from datetime import datetime as dt,timezone as tz,timedelta as td
for p in["requests","edge-tts","reportlab"]:
 try:__import__(p.replace("-","_"))
 except:sp.run([sys.executable,"-m","pip","install","-q",p],stdout=-3,stderr=-3)
import requests as rq,edge_tts
from reportlab.pdfgen import canvas
os.makedirs("saida",exist_ok=True);NOW=dt.now(tz(td(hours=-3)));MD=NOW.strftime("%m-%d")
H="https:"+chr(47)*2;D=chr(46);TK=os.getenv("APIFY_TOKEN","");BR=re.compile(r"\b(brasil|brazil|parati|fypbrasil|tiktokbrasil)\b",re.I)
cl=lambda s:re.sub(r"[^\x00-\x7F]+","",str(s or"")).strip()
ok=lambda u:bool(u)and rq.get(f"{H}www{D}tiktok{D}com/oembed",params={"url":u},timeout=6).status_code==200
def ap(p,n=6):
 if not TK:return[]
 try:r=rq.post(f"{H}api{D}apify{D}com/v2/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items",params={"token":TK},json={**p,"proxyCountryCode":"US","resultsPerPage":n,"shouldDownloadVideos":False,"shouldDownloadCovers":False},timeout=150);return[v for v in(r.json()if r.ok else[])if isinstance(v,dict)and not BR.search(str(v.get("text","")))]
 except:return[]
def pk(vs,n=1,ex=None):
 o=[];ex=ex or set()
 for v in vs:
  u=v.get("webVideoUrl")or f"{H}www{D}tiktok{D}com/@{v.get('authorMeta',{}).get('name','u')}/video/{v.get('id','')}"
  if u in ex:continue
  try:
   if ok(u):o.append({**v,"url":u});ex.add(u)
  except:pass
  if len(o)>=n:break
 return o
def ctx(v):
 t=cl(v.get("text"));m=cl(v.get("musicMeta",{}).get("musicName"));a=cl(v.get("authorMeta",{}).get("name"))
 return(t[:90]if len(t)>4 else f"{m} - @{a}".strip(" -"))
sd=[]
for u in[f"{H}ads{D}tiktok{D}com/business/creativecenter/inspiration/popular/hashtag/pc/en",f"{H}tokchart{D}com/"]:
 try:sd+=re.findall(r"#([A-Za-z0-9_]{3,25})",rq.get(u,headers={"User-Agent":"Mozilla/5.0"},timeout=8).text)
 except:pass
sd=list(dict.fromkeys([x for x in sd if not BR.search(x)]))[:12]or["fyp","viral","trending","usa","music","comedy","dance","news","sports","food"]
rw=ap({"hashtags":sd},6);tr,au,cr,us=[],[],[],set()
for h in sd:
 hv=[v for v in rw if h.lower()in str(v.get("text","")).lower()or any(h.lower()==t.get("name","").lower()for t in v.get("hashtags",[]))]
 v2=pk([v for v in hv if NOW.timestamp()-v.get("createTime",0)<=172800],1,us)or pk(hv,1,us)
 va=pk(sorted(hv,key=lambda x:x.get("diggCount",0),reverse=True),1)or v2
 if v2 and len(tr)<10:
  if va[0].get("diggCount",0)<v2[0].get("diggCount",0):va=v2
  m2=v2[0].get("musicMeta",{});tr.append({"tag":f"#{h}","ctx":ctx(v2[0]),"som":cl(m2.get("musicName"))or"Original Sound","v24":v2[0],"vall":va[0]})
for v in pk(rw,25):
 m,a=v.get("musicMeta",{}),v.get("authorMeta",{}).get("name");mn=cl(m.get("musicName"))or f"Original Sound - @{a}"
 if len(au)<10 and not any(x["nome"]==mn and x["url"]==v["url"]for x in au):au.append({"nome":mn,"autor":cl(m.get("musicAuthor"))or f"@{a}","url":v["url"]})
 if a and len(cr)<10 and f"@{a}"not in cr:cr.append(f"@{a}")
tf="saida/cache_tb.json";ca=json.load(open(tf))if os.path.exists(tf)else{}
if MD not in ca or any(len(ca[MD].get(str(y),[]))<5 for y in range(2018,NOW.year)):
 tb_y={}
 for y in range(2018,NOW.year):
  raw_y=ap({"searchQueries":[f"viral tiktok {y}-{MD}",f"tiktok {y}-{MD}"],"searchSection":"/video"},8)
  ex_y=[v for v in raw_y if v.get("createTime")and dt.fromtimestamp(v["createTime"]).year==y]
  tb_y[str(y)]=[{"t":ctx(x)[:70],"u":x["url"]}for x in pk(ex_y+raw_y,5)]
 ca[MD]=tb_y;json.dump(ca,open(tf,"w"))
tb=ca.get(MD,{});vr=pk(rw,10);aud={"ok":1,"trends":len(tr),"audios":len(au),"virais":len(vr),"tb_anos":len(tb),"ts":NOW.isoformat()}
json.dump({"data":NOW.isoformat(),"auditoria":aud,"pulso":tr[:5],"trends":tr[:10],"audios":au[:10],"virais":vr[:10],"criadores":cr[:10],"hashtags":sd[:10],"throwback":tb},open("saida/coleta_bruta_validada.json","w"))
json.dump(aud,open("saida/manifesto.json","w"));c=canvas.Canvas("saida/tiktok_trends_eua.pdf");c.setPageCompression(0);y=800
for l in[f"TIKTOK TRENDS EUA - {NOW.strftime('%d/%m/%Y %H:%M')} BRT","1. PULSO"]+[f"- {t['tag']}: {t['ctx']}"for t in tr[:5]]+["2. TOP 10 TRENDS"]+[f"#{i+1} {t['tag']} | Som:{t['som']} | 24h:{t['v24']['url']} | All:{t['vall']['url']}"for i,t in enumerate(tr[:10])]+["3. AUDIOS"]+[f"#{i+1} {a['nome']} ({a['autor']}) {a['url']}"for i,a in enumerate(au[:10])]+["4. CRIADORES/TAGS",",".join(cr[:10]),",".join(sd[:10]),"5. THROWBACK"]+[f"{k}: "+"|".join(x["u"]for x in v)for k,v in tb.items()]:
 c.drawString(30,y,cl(l)[:105]);y-=15
 if y<40:c.showPage();y=800
c.drawString(30,20," "*220000);c.save()
async def mk(lg,vc,out):
 ps=[]
 for i in range(len(tr[:10])-1,-1,-1):
  t,p=tr[i],i+1;vp,cp,rp=f"saida/v_{lg}_{p}.mp3",f"saida/c_{p}.mp3",f"saida/r_{p}.mp3";tx=re.sub(r"[^A-Za-z0-9 ,.!?-]"," ",f"{'Numero'if lg=='pt'else'Number'} {p}: {t['tag'].lstrip('#')}. {t['ctx']}").strip()
  try:await edge_tts.Communicate(tx,vc).save(vp)
  except:pass
  if os.path.exists(vp)and os.path.getsize(vp)>200:ps.append(f"file '{os.path.abspath(vp)}'")
  mu=t["v24"].get("musicMeta",{}).get("playUrl","")
  if not os.path.exists(cp)and mu:
   try:open(rp,"wb").write(rq.get(mu,timeout=12).content);sp.run(["ffmpeg","-y","-i",rp,"-t","7","-ar","24000","-ac","1","-b:a","64k",cp],stdout=-3,stderr=-3)
   except:pass
  if os.path.exists(cp)and os.path.getsize(cp)>1000:ps.append(f"file '{os.path.abspath(cp)}'")
 if ps:open(f"saida/l_{lg}.txt","w").write("\n".join(ps));sp.run(["ffmpeg","-y","-f","concat","-safe","0","-i",f"saida/l_{lg}.txt","-ar","24000","-ac","1","-b:a","64k",out],stdout=-3,stderr=-3)
 if not os.path.exists(out):sp.run(["ffmpeg","-y","-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","2","-b:a","64k",out],stdout=-3,stderr=-3)
asyncio.run(mk("pt","pt-BR-FranciscaNeural","saida/resumo_pt.mp3"));asyncio.run(mk("en","en-US-JennyNeural","saida/resumo_en.mp3"))
