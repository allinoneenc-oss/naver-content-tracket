#!/usr/bin/env python3
"""티스토리(allinoneenc.tistory.com) 전체 글 수집: 제목·게시일·요약·URL.
조회수/댓글은 티스토리가 비로그인 화면에 노출하지 않아 시트 시드 값을 사용한다."""
import json, re, html, subprocess
ids=sorted({int(x) for x in re.findall(r'tistory\.com/(\d+)(?:<|$)', subprocess.run(
    ["curl","-sL","-m","20","https://allinoneenc.tistory.com/sitemap.xml"],capture_output=True,text=True).stdout)})
out=[]
for i in ids:
    url=f"https://allinoneenc.tistory.com/{i}"
    t=subprocess.run(["curl","-sL","-m","25","-A","Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0",url],capture_output=True,text=True).stdout
    m=re.search(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', t, re.S)
    title=desc=pub=None; cats=re.findall(r'<meta property="article:section" content="([^"]*)"', t)
    if m:
        try:
            d=json.loads(m.group(1).strip())
            title=d.get("headline"); desc=d.get("description"); pub=(d.get("datePublished") or "")[:10]
        except Exception: pass
    if not title and re.search(r'<title>([^<]*)',t):
        title=re.search(r'<title>([^<]*)',t).group(1)
    if title: title=html.unescape(title)
    if desc: desc=html.unescape(desc)
    out.append({"id":i,"url":url,"title":title,
                "published_at":pub,"description":desc,"category":cats[0] if cats else None})
    print(i, pub, (title or "")[:50], flush=True)
json.dump(out, open('tistory/tistory_posts.json','w'), ensure_ascii=False, indent=1)
print("saved", len(out))
