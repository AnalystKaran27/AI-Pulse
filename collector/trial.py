import concurrent.futures as cf, datetime as dt, json, os, re, sys, time, urllib.request, urllib.error
import collect as c, reader, rules
import hashlib,hmac,publish
site=publish.site_address(os.environ["CLOUDFLARE_API_TOKEN"]); TOK=hmac.new(os.environ["SITE_PASSWORD"].encode(),b"collector",hashlib.sha256).hexdigest()
def call(u,b=None):
    q=urllib.request.Request(u,data=json.dumps(b).encode() if b else None,headers={"Authorization":"Bearer "+TOK,"Content-Type":"application/json","User-Agent":"Groundswell/1.0"})
    try:
        with urllib.request.urlopen(q,timeout=120) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        print("HTTP",e.code,re.sub(r"[0-9a-f]{32}","(id)",e.read().decode()[:300])); raise
now=dt.datetime.now(c.UTC)
S=[s for s in json.load(open(c.ROOT/"sources.json")) if s["status"]=="live"]
with cf.ThreadPoolExecutor(20) as p: R=list(p.map(lambda s:c.read_source(s,now),S))
L=[]
for s,(it,_) in zip(S,R):
    for t,u,w,a in it:
        if w>now-dt.timedelta(days=4) and rules.about_ai(t): L.append(({"o":s["name"],"h":t,"u":u,**({"l":s["lang"]} if s.get("lang") else {})},a))
L.sort(key=lambda x:c.hash_text(x[0]["u"])); pick=L[:48]
hot=re.compile(r"es líder en consultas|FIRE HORSE|am liebsten|Greetings|Santa|raking in cash|EDITORIAL|Christmas|tentação|freaking out|Notes from|Shopping|biologists|Pi Roam|Glimmer|Toronto|downgrades")
pick+= [x for x in L[48:] if hot.search(x[0]["h"])][:16]
print(len(L),"in all, testing",len(pick))
for m in sys.argv[1:]:
    use=[0,0]
    def ask(msgs):
        x={}
        if "gemma-4" in m or "glm" in m: x["chat_template_kwargs"]={"enable_thinking":False}
        if "gpt-oss" in m: x["reasoning_effort"]="low"
        a=call(site+"/think",{"model":m,"messages":msgs,"extra":x}); u=a.get("usage") or {}; use[0]+=u.get("prompt_tokens",0); use[1]+=u.get("completion_tokens",0); return a
    t=time.time(); done,prob=reader.read(pick,ask)
    print(f"\n===== {m}  {time.time()-t:.0f}s, {len(done)} of {len(pick)} answered, tokens {use}, problems {prob}")
    for w,a in pick:
        d=done.get(w["u"]); print(f"[{w['o'][:14]}] {w['h'][:120]}\n    ->",("%s/%s | %s | %s"%(d["v"],d["k"],d.get("e",""),d.get("b","-"))) if d else "NONE")
