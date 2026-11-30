#!/usr/bin/env python3
"""YouTube 채널 전체 수집 (비로그인, innertube 내부 엔드포인트).
사용: python3 collect_channel.py @handle out.json
 - 동영상 탭 + Shorts 탭 전체 목록
 - 영상별: 제목, 게시일(KST), 조회수, 좋아요, 댓글 수, 설명
 - 좋아요/댓글/조회수는 숫자. 댓글 수는 댓글 창 첫 페이지 스레드 수(≤20) 기준.
"""
import json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
CTX={"clientName":"WEB","clientVersion":"2.20261125.00.00","hl":"ko","gl":"KR","timeZone":"Asia/Seoul","utcOffsetMinutes":540}

def post(endpoint,payload):
    body=json.dumps({"context":{"client":CTX}, **payload}).encode()
    req=urllib.request.Request(f"https://www.youtube.com/youtubei/v1/{endpoint}", data=body,
        headers={"Content-Type":"application/json","User-Agent":UA,"X-Youtube-Client-Name":"1",
                 "X-Youtube-Client-Version":CTX["clientVersion"],"Accept-Language":"ko-KR,ko;q=0.9"})
    with urllib.request.urlopen(req, timeout=40) as r: return json.loads(r.read())

def get(url):
    req=urllib.request.Request(url, headers={"User-Agent":UA,"Accept-Language":"ko-KR,ko;q=0.9"})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read().decode("utf-8","ignore")

def fk(o,k,out=None):
    if out is None: out=[]
    if isinstance(o,dict):
        for kk,v in o.items():
            if kk==k: out.append(v)
            fk(v,k,out)
    elif isinstance(o,list):
        for v in o: fk(v,k,out)
    return out

def pint(t):
    if t is None: return None
    m=re.search(r'([\d.]+)\s*(억|만|천)?', str(t).replace(',',''))
    if not m: return None
    return int(round(float(m.group(1))*{'억':1e8,'만':1e4,'천':1e3}.get(m.group(2),1)))

def parse_date(s):
    # "2026. 5. 29." -> 2026-05-29
    m=re.match(r'(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.', s or '')
    if not m: return None
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"

def channel_page(handle):
    html=get(f"https://www.youtube.com/{handle}")
    d=json.loads(re.search(r'var ytInitialData = (\{.*?\});</script>', html, re.S).group(1))
    cid=re.search(r'"externalId":"([^"]+)"', html).group(1)
    title=re.search(r'"channelMetadataRenderer":\{"title":"([^"]*)"', html)
    return cid, d, (title.group(1) if title else None)

def tab_items(handle, tab):
    html=get(f"https://www.youtube.com/{handle}/{tab}")
    d=json.loads(re.search(r'var ytInitialData = (\{.*?\});</script>', html, re.S).group(1))
    tabsel=[t for t in d['contents']['twoColumnBrowseResultsRenderer']['tabs'] if (t.get('tabRenderer') or {}).get('selected')][0]['tabRenderer']
    contents=tabsel['content']['richGridRenderer']['contents']
    out=[]
    tokens=[]
    for c in contents:
        if 'richItemRenderer' in c:
            r=c['richItemRenderer']['content']
            if 'lockupViewModel' in r:
                lv=r['lockupViewModel']; md=lv['metadata']['lockupMetadataViewModel']
                out.append({'id':lv['contentId'],'title':md['title']['content'],'kind':'video'})
            elif 'shortsLockupViewModel' in r:
                sl=r['shortsLockupViewModel']; vid=sl['onTap']['innertubeCommand']['reelWatchEndpoint']['videoId']
                prim=(sl.get('overlayMetadata') or {}).get('primaryText',{}).get('content')
                out.append({'id':vid,'title':prim,'kind':'shorts'})
        elif 'continuationItemRenderer' in c:
            t=fk(c,'token'); tokens+=t
    # follow continuations (channel tabs paginate 30/100 at a time)
    while tokens:
        tok=tokens.pop(0)
        try: d2=post("browse",{"continuation":tok})
        except Exception: break
        cont=fk(d2,"continuationItemRenderer"); 
        for c in cont:
            tt=fk(c,'token'); tokens+=tt
        for r in fk(d2,"richItemRenderer"):
            r=r.get('content',{})
            if 'lockupViewModel' in r:
                lv=r['lockupViewModel']; md=lv['metadata']['lockupMetadataViewModel']
                out.append({'id':lv['contentId'],'title':md['title']['content'],'kind':'video'})
            elif 'shortsLockupViewModel' in r:
                sl=r['shortsLockupViewModel']; vid=sl['onTap']['innertubeCommand']['reelWatchEndpoint']['videoId']
                prim=(sl.get('overlayMetadata') or {}).get('primaryText',{}).get('content')
                out.append({'id':vid,'title':prim,'kind':'shorts'})
        time.sleep(0.3)
    return out

def detail(v):
    vid=v['id']
    d=post("next",{"videoId":vid})
    vv=fk(d,"videoViewCountRenderer"); vt=vv[0].get("viewCount",{}).get("simpleText") if vv else None
    dt=fk(d,"dateText"); dtx=dt[0].get("simpleText") if dt else None
    likes=None
    for tb in fk(d,"toggleButtonViewModel"):
        if tb.get("defaultButtonViewModel",{}).get("buttonViewModel",{}).get("accessibilityId")=="id.video.like.button":
            likes=pint(tb.get("toggledButtonViewModel",{}).get("buttonViewModel",{}).get("title")); break
    desc=fk(d,"attributedDescription"); desc=desc[0].get("content") if desc else None
    tok=None
    for ep in d.get("engagementPanels",[]):
        if ep.get("engagementPanelSectionListRenderer",{}).get("panelIdentifier")=="engagement-panel-comments-section":
            t=fk(ep,"token"); tok=t[0] if t else None
    comments=None
    if tok:
        d2=post("next",{"continuation":tok})
        n=len(fk(d2,"commentThreadRenderer"))
        comments=n if n>0 else 0
    return {**v, "views":pint(vt), "views_text":vt, "likes":likes, "comments":comments,
            "published_at":parse_date(dtx), "date_text":dtx, "description":desc}

def collect(handle, outfile):
    cid, d0, cname = channel_page(handle)
    about=get(f"https://www.youtube.com/{handle}/about")
    subs=re.search(r'"subscriberCountText":"([^"]+)"', about)
    views=re.search(r'"viewCountText":"([^"]+)"', about)
    vids=tab_items(handle,'videos')
    shorts=tab_items(handle,'shorts')
    seen=set(); items=[]
    for v in vids+shorts:
        if v['id'] in seen: continue
        seen.add(v['id']); items.append(v)
    print(f"{handle}: channel={cid} videos={len(vids)} shorts={len(shorts)} total={len(items)}", flush=True)
    res=[]
    with ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(detail, items):
            res.append(r)
            print(r['id'], r.get('published_at'), r.get('views'), r.get('likes'), r.get('comments'), (r.get('title') or '')[:40], flush=True)
    meta={"handle":handle,"channel_id":cid,"channel_name":cname,
          "subscribers_text":subs.group(1) if subs else None,
          "total_views_text":views.group(1) if views else None,
          "video_count":len(items)}
    json.dump({"meta":meta,"items":res}, open(outfile,'w'), ensure_ascii=False, indent=1)
    print("saved", outfile)

if __name__=="__main__":
    collect(sys.argv[1], sys.argv[2])
