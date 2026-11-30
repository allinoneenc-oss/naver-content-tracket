import subprocess, re, html, json, sys, time
from concurrent.futures import ThreadPoolExecutor

UA="Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
def get(path):
    url="https://www.instagram.com"+path
    out=subprocess.run(["curl","-sL","-m","25","-A",UA,url],capture_output=True,text=True).stdout
    return out

def meta(txt, prop):
    m=re.search(r'<meta property="%s" content="([^"]*)"'%re.escape(prop), txt)
    return html.unescape(m.group(1)) if m else None

def parse(line):
    path, date, kind = line.strip().split('|')
    t=get(path)
    desc=meta(t,"og:description") or ""
    ogtype=meta(t,"og:type")
    m=re.match(r'([\d.,KMB만천]+)\s+likes?,\s+([\d.,KMB만천]+)\s+comments?', desc)
    likes=comments=None
    if m:
        def num(s):
            s=s.replace(',','')
            mm=re.match(r'([\d.]+)\s*([KMB만천])?', s)
            if not mm: return None
            v=float(mm.group(1)); u=mm.group(2)
            return int(v*{'K':1000,'M':1000000,'B':1000000000,'만':10000,'천':1000}.get(u,1))
        likes=num(m.group(1)); comments=num(m.group(2))
    # caption after "on <date>: "
    cap=None
    m2=re.search(r'on [A-Z][a-z]+ \d{1,2}, \d{4}: (.*)$', desc, re.S)
    if m2:
        cap=m2.group(1)
        if cap.startswith('"') and cap.endswith('". '): cap=cap[1:-3]
        elif cap.startswith('"') and cap.endswith('".'): cap=cap[1:-2]
        elif cap.startswith('"') and cap.endswith('"'): cap=cap[1:-1]
    return {"path":path,"grid_date":date,"kind":kind,"og_type":ogtype,
            "likes":likes,"comments":comments,"caption":(cap or "").strip(),
            "desc_present": bool(desc), "len":len(t)}

lines=[l for l in open('all_posts.txt') if l.strip()]
res=[]
with ThreadPoolExecutor(max_workers=5) as ex:
    for r in ex.map(parse, lines):
        res.append(r); print(r["path"], r["likes"], r["comments"], r["og_type"], (r["caption"] or "")[:40].replace("\n"," "), flush=True)
json.dump(res, open('posts_raw.json','w'), ensure_ascii=False, indent=1)
