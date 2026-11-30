#!/usr/bin/env python3
"""시트 시드 인스타 URL을 비로그인 공개 페이지(og:description)로 보강한다.
likes/comments/실제 게시일/캡션/계정명을 얻는다. 조회수·저장·공유는 시트 값 유지."""
import json, re, html, subprocess
from concurrent.futures import ThreadPoolExecutor
UA="Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
MONTHS={m:i for i,m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"],1)}
def fetch(r):
    url=r['link']
    t=subprocess.run(["curl","-sL","-m","25","-A",UA,url],capture_output=True,text=True).stdout
    m=re.search(r'<meta property="og:description" content="([^"]*)"', t)
    desc=html.unescape(m.group(1)) if m else ""
    out=dict(r)
    mm=re.match(r'([\d.,KMB]+)\s+likes?,\s+([\d.,KMB]+)\s+comments?\s+-\s+([\w.]+)\s+on\s+([A-Z][a-z]+)\s+(\d{1,2}),\s+(\d{4})', desc)
    out['og_found']=bool(mm)
    if mm:
        def num(s):
            s=s.replace(',','')
            x=re.match(r'([\d.]+)\s*([KMB])?',s); v=float(x.group(1)); u=x.group(2)
            return int(v*{'K':1e3,'M':1e6,'B':1e9}.get(u,1))
        out['likes']=num(mm.group(1)); out['og_comments']=num(mm.group(2)); out['ig_user']=mm.group(3)
        out['og_date']=f"{mm.group(6)}-{MONTHS[mm.group(4)]:02d}-{int(mm.group(5)):02d}"
        cap=desc[mm.end():]
        if cap.startswith(': '): cap=cap[2:]
        if cap.startswith('"') and cap.endswith('". '): cap=cap[1:-3]
        elif cap.startswith('"') and cap.endswith('".'): cap=cap[1:-2]
        elif cap.startswith('"') and cap.endswith('"'): cap=cap[1:-1]
        out['caption']=cap.strip()
    else:
        out['likes']=None; out['og_comments']=None; out['ig_user']=None; out['og_date']=None; out['caption']=None
    return out
rows=json.load(open('seed_ig.json'))
res=[]
with ThreadPoolExecutor(max_workers=5) as ex:
    for r in ex.map(fetch, rows):
        res.append(r)
        print(r['code'], r['ig_user'], r['og_date'], r['likes'], r['og_comments'], (r['caption'] or '')[:30].replace('\n',' '), flush=True)
json.dump(res, open('seed_ig_enriched.json','w'), ensure_ascii=False, indent=1)
print("no og:", sum(1 for r in res if not r['og_found']))
