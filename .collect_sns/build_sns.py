#!/usr/bin/env python3
"""SNS 통합 데이터셋 빌드.
소스: youtube/aio_yt.json, youtube/cfs_yt.json, instagram/seed_ig_enriched.json,
      instagram/posts_raw.json(비로그인 공개 추가 수집), tistory/tistory_posts.json,
      homepage/homepage_posts.json(홈페이지·아임웹 게시물), seeds.json(원본 시트 시드)
출력: data/sns_contents.json, data/sns_contents.csv
규칙: 수치를 모르면 0이 아니라 null. 매체가 실제로 준 값 우선(시트 시드 → 크롤 최신값)."""
import json, re, csv, io, datetime, os, sys, subprocess

BASE=os.path.dirname(os.path.abspath(__file__))
REPO=os.path.dirname(BASE)
sys.path.insert(0, BASE)
from business_line import annotate as annotate_business_line
NOW=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds')

def L(p): return json.load(open(os.path.join(BASE,p), encoding='utf-8'))

seeds=L('seeds.json')
aio_yt=L('youtube/aio_yt.json'); cfs_yt=L('youtube/cfs_yt.json')
ig_seed=L('instagram/seed_ig_enriched.json'); ig_pub=L('instagram/posts_raw.json')
tt=L('tistory/tistory_posts.json')
def _opt(rel):
    p=os.path.join(BASE,rel)
    return json.load(open(p,encoding='utf-8')) if os.path.exists(p) else None
home=_opt('homepage/homepage_posts.json')

ACC={'올인원E&C':'올인원 이엔씨','올인원 이엔씨':'올인원 이엔씨','CFS KOREA':'CFS KOREA'}
def acc(v):
    v=(v or '').strip()
    return ACC.get(v) or ('CFS KOREA' if 'CFS' in v.upper() else '올인원 이엔씨')

def num(v):
    if v is None or v=='': return None
    try: return int(round(float(v)))
    except Exception: return None

CATS=[
 ('아트치핑', r'치핑'),
 ('테라조', r'테라조|올플로'),
 ('마루·샌딩', r'마루|샌딩'),
 ('에폭시·우레탄', r'에폭시|우레탄'),
 ('렌탈·교육', r'렌탈|교육|체험단|무료 체험'),
 ('장비·제품', r'K688|K920|K520|K320|N86|N85|KN86|K1388|CFS-?\s?1000|연마기|그라인더|집진기|패드|약품|하드너|장비'),
 ('콘크리트폴리싱', r'폴리싱|면갈이|노출콘크리트|면처리|크리트'),
 ('시공·현장', r'시공|현장|사례|비포|애프터'),
 ('인테리어·가구', r'인테리어|가구|오브제|공간'),
]
def _cat(text):
    for name,pat in CATS:
        if re.search(pat,text,re.I): return name
    return None
def categorize(title, *rest):
    """제목을 먼저 보고, 제목에 단서가 없을 때만 본문/키워드로 분류한다."""
    m=_cat(title or '')
    if m: return m
    m=_cat(' '.join(x for x in rest if x))
    return m or '기타'


def _seed_note(txt):
    t=(txt or '').strip()
    if not t or '게시일 미확인' in t or 'Shorts 탭 기준' in t: return ''
    return t

def first_line(s):
    if not s: return ''
    line=s.strip().split('\n')[0].strip()
    return re.sub(r'\s+',' ',line)[:120]

def sent_summary(s, limit=400):
    if not s: return ''
    s=re.sub(r'\n{2,}','\n',s.strip())
    return s[:limit]

items=[]; seen=set()
def add(it, key=None):
    k=(key or it['url']).rstrip('/')
    if k in seen: return False
    seen.add(k); items.append(it); return True

# ---------- YouTube ----------
yt_seed={}
for r in seeds['유튜브']:
    m=re.search(r'(?:youtube\.com/(?:shorts/|watch\?v=)|youtu\.be/)([A-Za-z0-9_-]{11})', r.get('콘텐츠 링크') or '')
    if m: yt_seed[m.group(1)]=r
for ch, a in ((aio_yt,'올인원 이엔씨'), (cfs_yt,'CFS KOREA')):
    for v in ch['items']:
        if v['kind']=='shorts':
            url=f"https://www.youtube.com/shorts/{v['id']}"; plat='youtube_short'
        else:
            url=f"https://www.youtube.com/watch?v={v['id']}"; plat='youtube_long'
        s=yt_seed.get(v['id'], {})
        title=v.get('title') or s.get('콘텐츠 주제')
        add({'id':v['id'],'account_name':a,'platform':plat,'published_at':v.get('published_at'),
             'title':title,'category':categorize(title, v.get('description')),
             'url':url,'views':num(v.get('views')),'likes':num(v.get('likes')),
             'comments':num(v.get('comments')),'shares':None,
             'summary':sent_summary(v.get('description')) or _seed_note(s.get('인사이트')),
             'keywords':s.get('핵심 키워드'),'track':s.get('타깃'),
             'source':'YouTube 채널 크롤(비로그인, innertube)','collected_at':NOW,
             'note':None if v.get('comments') is not None and (v['comments'] or 0)<20 else '댓글 수는 첫 페이지(최대 20개) 기준'})
# 시트에만 있고 채널 목록에 없는 유튜브 항목
for vid, s in yt_seed.items():
    url=(s.get('콘텐츠 링크') or '').strip()
    if not url: continue
    if vid in {i['id'] for i in items if i['platform'].startswith('youtube')}: continue
    plat='youtube_short' if '/shorts/' in url else 'youtube_long'
    title=s.get('콘텐츠 주제')
    add({'id':vid,'account_name':acc(s.get('브랜드')),'platform':plat,'published_at':s.get('게시일'),
         'title':title,'category':categorize(title,s.get('핵심 키워드')),
         'url':url,'views':num(s.get('조회수')),'likes':None,'comments':num(s.get('댓글')),'shares':None,
         'summary':s.get('인사이트') or '','keywords':s.get('핵심 키워드'),'track':s.get('타깃'),
         'source':'시트 시드(채널 목록에 없음)','collected_at':NOW,'note':'YouTube 채널 목록에서 확인되지 않아 시트 값 유지'})

# ---------- Instagram (시드 84 + 비로그인 공개 추가) ----------
pub_by_code={r['path'].rstrip('/').split('/')[-1]: r for r in ig_pub}
for r in ig_seed:
    code=r['code']
    # 시드 코드 오타 보정(DXJMdL7DAEh → DXJMdL7DAE-)
    if not r.get('og_found'):
        cand=[c for c in pub_by_code if c.startswith(code[:10])]
        if cand: code=cand[0]
    pub=pub_by_code.get(code, {})
    plat='instagram_reel' if r['type']=='reel' else 'instagram_post'
    title=r.get('topic') or first_line(r.get('caption'))
    a=acc(r.get('brand'))
    # 계정명은 실제 게시 계정으로 확인 가능하면 그쪽 우선
    if r.get('ig_user')=='cfs_korea_': a='CFS KOREA'
    elif r.get('ig_user')=='all_in_one_enc': a='올인원 이엔씨'
    published=r.get('og_date') or r.get('date')
    cap=r.get('caption') or ''
    likes=r.get('likes'); comments=r.get('og_comments') if r.get('og_comments') is not None else num(r.get('comments'))
    add({'id':code,'account_name':a,'platform':plat,'published_at':published,
         'title':title,'category':categorize(title,cap,r.get('keywords')),
         'url':f"https://www.instagram.com/{'reel' if r['type']=='reel' else 'p'}/{code}/",
         'views':num(r.get('views')),'likes':num(likes),'comments':num(comments),
         'shares':num(r.get('shares')),'saves':num(r.get('saves')),
         'summary':cap or r.get('insight') or '',
         'keywords':r.get('keywords'),'track':r.get('track'),
         'source':'시트 시드(인스타 인사이트) + 공개 페이지 보강','collected_at':NOW,
         'note':None if r.get('og_date') else '공개 페이지에서 확인 불가(삭제·비공개 추정), 시트 값 유지',
         'seed_date':r.get('date')})
# 공개 수집에만 있는 포스트 추가
seeded_codes={i['id'] for i in items if i['platform'].startswith('instagram')}
for code,p in pub_by_code.items():
    if code in seeded_codes: continue
    plat='instagram_reel' if '/reel/' in p['path'] else 'instagram_post'
    a='CFS KOREA' if 'cfs_korea_' in p['path'] else '올인원 이엔씨'
    cap=p.get('caption') or ''
    it={'id':code,'account_name':a,'platform':plat,'published_at':p.get('grid_date'),
         'title':first_line(cap),'category':categorize(cap),
         'url':f"https://www.instagram.com/{'reel' if plat=='instagram_reel' else 'p'}/{code}/",
         'views':None,'likes':num(p.get('likes')),'comments':num(p.get('comments')),'shares':None,'saves':None,
         'summary':cap,'keywords':None,'track':None,
         'source':'인스타그램 비로그인 공개 수집','collected_at':NOW,
         'note':'비로그인 화면에 조회수·저장·공유가 없어 null'}
    # 캐러셀 장수·게시 시각은 게시물 페이지에서 확인된 경우에만 채운다.
    if p.get('media'): it['media']=p['media']
    if p.get('media_count'): it['media_count']=p['media_count']
    if p.get('taken_at'): it['taken_at']=p['taken_at']
    add(it)

# ---------- Tistory ----------
tt_seed={}
for r in seeds['티스토리']:
    m=re.search(r'tistory\.com/(\d+)', r.get('콘텐츠 링크') or '')
    if m: tt_seed[m.group(1)]=r
# 시트의 CFS 티스토리 4건은 링크 칸이 비어 있어(칸 밀림) 글 제목 키워드로 연결한다
CFS_TT={'2':'브랜드 소개글','8':'리튬하드너','10':'K520','13':'케미칼'}
CFS_TT_SEED={
 '2':{'브랜드':'CFS KOREA','핵심 키워드':'CFS KOREA, 콘크리트폴리싱장비, 표면강화제','타깃':'CFS 브랜드 소개'},
 '8':{'브랜드':'CFS KOREA','핵심 키워드':'CFS리튬하드너, 표면강화제, 하드너','타깃':'제품 소개'},
 '10':{'브랜드':'CFS KOREA','핵심 키워드':'CFS-K520, 연마기, 그라인더','타깃':'제품 소개'},
 '13':{'브랜드':'CFS KOREA','핵심 키워드':'바닥케미칼, CFS약품, 표면강화','타깃':'제품 가이드'},
 '17':{'브랜드':'CFS KOREA','핵심 키워드':'레이노 증후군, 진동 공구, 리모컨 바닥 연마기','타깃':'데이터 트랙'},
}
for p in tt:
    s=tt_seed.get(str(p['id']), {})
    if not s and str(p['id']) in CFS_TT_SEED:
        s=CFS_TT_SEED[str(p['id'])]
    title=p.get('title') or s.get('콘텐츠 주제')
    add({'id':str(p['id']),'account_name':acc(s.get('브랜드')) if s else '올인원 이엔씨','platform':'tistory',
         'published_at':p.get('published_at') or s.get('게시일'),'title':title,
         'category':categorize(title,p.get('description'),s.get('핵심 키워드')),
         'url':p['url'],'views':num(s.get('조회수')),'likes':None,'comments':num(s.get('댓글')),'shares':None,
         'summary':sent_summary(p.get('description')) or (s.get('인사이트') or ''),
         'keywords':s.get('핵심 키워드'),'track':s.get('타깃'),
         'source':'티스토리 공개 페이지 + 시트 시드(조회·댓글)','collected_at':NOW,
         'note':'비로그인 화면에 조회·댓글이 없어 시트 값 유지' if s else '조회·댓글 미확인'})

# ---------- Threads (시트 시트 '쓰레드' 탭) ----------
# 시트에는 좋아요 컬럼이 없어 likes는 null(=모름)로 둔다.
TH_HANDLE={'all_in_one_enc':'올인원 이엔씨','cfs_korea_':'CFS KOREA'}
for r in seeds.get('쓰레드', []):
    url=(r.get('콘텐츠 링크') or r.get('콘텐츠 표지') or '').strip()
    if not url: continue
    m=re.search(r'threads\.com/@([A-Za-z0-9_.]+)/post/([A-Za-z0-9_-]+)', url)
    handle=m.group(1) if m else ''
    code=m.group(2) if m else url.rstrip('/').split('/')[-1]
    title=r.get('콘텐츠 주제')
    add({'id':code,'account_name':TH_HANDLE.get(handle) or acc(r.get('브랜드')),'platform':'threads',
         'published_at':r.get('게시일'),'title':title,
         'category':categorize(title, r.get('핵심 키워드')),
         'url':url if m else f'https://www.threads.com/@{handle}/post/{code}',
         'views':num(r.get('조회수')),'likes':None,'comments':num(r.get('댓글')),
         'shares':num(r.get('공유')),'saves':num(r.get('저장')),
         'summary':r.get('인사이트') or '',
         'keywords':r.get('핵심 키워드'),'track':r.get('타깃'),
         'status':r.get('상태'),'handle':'@'+handle if handle else None,
         'source':'시트 시드(쓰레드 탭)','collected_at':NOW,
         'note':'쓰레드는 시트에 좋아요 수가 없어 null(모름)'})

# ---------- Threads 공개 수집(비로그인 크롤) ----------
# threads/collect_threads.py가 만든 파일. 시트 시드에 없는 계정별 게시물을 채우고,
# 이미 있는 URL은 좋아요·댓글·리포스트 같은 '공개 화면에서 확인된 최신 값'으로 보강한다.
by_url = {i['url'].rstrip('/'): i for i in items}
for fn in ('threads/aio_threads.json', 'threads/cfs_threads.json'):
    path = os.path.join(BASE, fn)
    if not os.path.exists(path):
        continue
    d = json.load(open(path, encoding='utf-8'))
    for r in d['items']:
        handle = (r.get('handle') or '').lstrip('@')
        txt = (r.get('text') or '').strip()
        title = first_line(txt)
        # 제목은 첫 줄, 요약은 남은 줄 — 화면에서 같은 문장이 두 번 나오지 않게 한다.
        rest = txt.split('\n', 1)[1].strip() if '\n' in txt else ''
        url = r['url'].rstrip('/')
        if url in by_url:
            it = by_url[url]
            for want, src in (('likes', 'likes'), ('comments', 'comments'), ('shares', 'reposts')):
                if r.get(src) is not None and it.get(want) is None:
                    it[want] = num(r[src])
            if r.get('quotes') is not None:
                it.setdefault('quotes', num(r['quotes']))
            it.setdefault('threads_check_at', d['meta']['collected_at'])
            continue
        add({'id': r['code'], 'account_name': TH_HANDLE.get(handle) or ('CFS KOREA' if 'cfs' in handle.lower() else '올인원 이엔씨'),
             'platform': 'threads', 'published_at': r['published_at'], 'title': title,
             'category': categorize(title, r.get('text'), r.get('tag')),
             'url': r['url'], 'views': num(r.get('views')), 'likes': num(r.get('likes')),
             'comments': num(r.get('comments')), 'shares': num(r.get('reposts')),
             'quotes': num(r.get('quotes')),
             'summary': rest, 'content': txt, 'keywords': r.get('tag'), 'track': None,
             'media': r.get('media'), 'handle': '@' + handle,
             'source': '쓰레드 프로필 공개 수집(비로그인) + 게시물 페이지',
             'collected_at': NOW, 'threads_check_at': d['meta']['collected_at'],
             'note': r.get('note') or '비로그인 공개 화면에 조회수가 없어 null'})

# ---------- 홈페이지(아임웹) 게시물 (구글 시트 '홈페이지' 탭) ----------
# 시공사례는 개별 글 URL이 아니라 목록(portfolio) URL로만 등록되어 있어 글별 링크는 그대로 둔다.
HW_PAGE={'portfolio':'시공사례','post':'블로그 포스트','cfs_post':'CFS 포스팅','page':'페이지'}
for r in (home or {}).get('items', []):
    title=r.get('title') or ''
    page=HW_PAGE.get(r.get('page'),'게시물')
    insight=(r.get('insight') or '').strip()
    summary=insight or (f"{page} · 핵심 키워드: {r.get('keywords')}" if r.get('keywords') else page)
    note={'portfolio':'시공사례는 홈페이지 목록(portfolio) URL로 등록되어 글별 링크가 따로 없습니다.',
          'cfs_post':'CFS 포스팅은 홈페이지 게시판(post) URL로 등록되어 글별 링크가 따로 없습니다.'}.get(r.get('page'))
    add({'id':r['id'],'account_name':r['account_name'],'platform':'homepage',
         'published_at':r.get('published_at'),'title':title,
         'category':categorize(title, r.get('keywords'), insight),
         'url':r.get('url'),'views':num(r.get('views')),'likes':None,
         'comments':num(r.get('comments')),'shares':num(r.get('shares')),'saves':num(r.get('saves')),
         'summary':summary,'keywords':r.get('keywords'),'track':r.get('track'),
         'status':r.get('status'),'homepage_page':r.get('page'),'site':r.get('site'),
         'source':'구글 시트 · 홈페이지 탭(아임웹 게시물)','collected_at':NOW, 'note':note},
          key='homepage:'+r['id'])

# ---------- 정렬 & 집계 ----------
for it in items:
    annotate_business_line(it)
items.sort(key=lambda x:(x['published_at'] or '', x.get('taken_at') or 0), reverse=True)

# 비로그인 화면에서 값이 잠깐 안 보여 null로 수집돼도(예: 쓰레드 좋아요 숨김),
# 이전 빌드에 숫자가 있었다면 그 숫자를 유지한다. 0으로 지우지 않는 원칙과 같다.
try:
    _prev_path = os.path.join(REPO, 'data/sns_contents.json')
    if os.path.exists(_prev_path):
        _prev = {str(i.get('url', '')).rstrip('/'): i
                 for i in json.load(open(_prev_path, encoding='utf-8')).get('items', [])}
        _kept = 0
        for it in items:
            pv = _prev.get(str(it.get('url', '')).rstrip('/'))
            if not pv:
                continue
            for k in ('views', 'likes', 'comments', 'shares', 'saves'):
                if it.get(k) is None and isinstance(pv.get(k), (int, float)):
                    it[k] = pv[k]
                    _kept += 1
        if _kept:
            print(f'  이전 값 유지: {_kept}개')
except Exception as _e:  # noqa: BLE001
    print('  이전 값 유지 실패:', _e, file=sys.stderr)

def agg(rows):
    vals=lambda k:[r[k] for r in rows if isinstance(r.get(k),(int,float))]
    return {'count':len(rows),
            'views':sum(vals('views')) if vals('views') else 0,'views_known':len(vals('views')),
            'likes':sum(vals('likes')) if vals('likes') else 0,'likes_known':len(vals('likes')),
            'comments':sum(vals('comments')) if vals('comments') else 0,'comments_known':len(vals('comments')),
            'shares':sum(vals('shares')) if vals('shares') else 0,'shares_known':len(vals('shares')),
            'saves':sum(vals('saves')) if vals('saves') else 0,'saves_known':len(vals('saves'))}
PLATS=['homepage','instagram_reel','instagram_post','youtube_long','youtube_short','threads','tistory']
by_plat={p:agg([i for i in items if i['platform']==p]) for p in PLATS}
by_acc={}
for a in ['올인원 이엔씨','CFS KOREA']:
    rows=[i for i in items if i['account_name']==a]
    d=agg(rows); d['by_platform']={p:agg([i for i in rows if i['platform']==p]) for p in PLATS}
    by_acc[a]=d
by_year={}; by_month={}
for i in items:
    y=(i['published_at'] or '')[:4]; m=(i['published_at'] or '')[:7]
    if y: by_year.setdefault(y,[]).append(i)
    if m: by_month.setdefault(m,[]).append(i)
summary={**agg(items),
         'by_platform':by_plat,'by_account':by_acc,
         'by_year':{k:agg(v) for k,v in sorted(by_year.items())},
         'by_month':{k:agg(v) for k,v in sorted(by_month.items())}}
dates=[i['published_at'] for i in items if i['published_at']]
accounts=[
 {'account_name':'올인원 이엔씨','brand':'올인원 E&C',
  'channels':{'homepage':{'url':'https://allinonepolishing.imweb.me/','note':'아임웹 홈페이지 · 시공사례(portfolio)·블로그 포스트'},'instagram':{'handle':'@all_in_one_enc','url':'https://www.instagram.com/all_in_one_enc/','followers':1070,'post_count':507,'note':'비로그인 공개 화면에서 최근 글만 노출'},
              'youtube':{'handle':'@all_in_one_enc','name':aio_yt['meta']['channel_name'],'url':'https://www.youtube.com/@all_in_one_enc','subscribers_text':aio_yt['meta']['subscribers_text'],'total_views_text':aio_yt['meta']['total_views_text'],'video_count':aio_yt['meta']['video_count']},
              'tistory':{'url':'https://allinoneenc.tistory.com','note':'CFS KOREA와 공용 블로그'}}},
 {'account_name':'CFS KOREA','brand':'CFS KOREA / 씨에프에스코리아',
  'channels':{'homepage':{'url':'https://cfskorea.imweb.me/','note':'아임웹 홈페이지 · 장비·약품 포스팅(post)'},'instagram':{'handle':'@cfs_korea_','url':'https://www.instagram.com/cfs_korea_/','followers':129,'post_count':None,'note':'비로그인 공개 화면에서 최근 글만 노출'},
              'youtube':{'handle':'@CFSKOREA','name':cfs_yt['meta']['channel_name'],'url':'https://www.youtube.com/@CFSKOREA','subscribers_text':cfs_yt['meta']['subscribers_text'],'total_views_text':cfs_yt['meta']['total_views_text'],'video_count':cfs_yt['meta']['video_count']},
              'tistory':{'url':'https://allinoneenc.tistory.com','note':'CFS KOREA와 공용 블로그'}}},
]
meta={'updated_at':NOW,
      'period':{'start':min(dates),'end':max(dates),'label':f"SNS 전체 기간 ({min(dates)} ~ {max(dates)})"},
      'accounts':accounts,'summary':summary,'schema_version':'3.2',
      'platforms':PLATS,
      'notes':[
        '조회수·좋아요·댓글·공유·저장이 null이면 0이 아니라 "모름"입니다. 합계는 *_known(값이 있는 건수)과 함께 보세요.',
        'YouTube: 비로그인 innertube 수집. 조회수·좋아요는 현재 값, 댓글 수는 댓글 첫 페이지(최대 20개) 기준입니다.',
        'Instagram: 비로그인 상태에서는 프로필 피드가 일부만 노출되고 릴스 조회수·저장·공유가 보이지 않습니다. 조회수·저장·공유는 시트(인스타 인사이트) 값이고, 좋아요·댓글·실제 게시일·캡션은 공개 페이지에서 보강했습니다.',
        'Instagram 캐러셀/릴스 구분은 게시물 URL(/p/ = instagram_post, /reel/ = instagram_reel) 기준입니다.',
        'Tistory: 글 목록·제목·게시일은 공개 페이지, 조회수·댓글은 시트 값입니다(티스토리는 비로그인 조회수를 노출하지 않음).',
        'Threads: @all_in_one_enc·@cfs_korea_ 프로필을 비로그인으로 열어 확인되는 최신 게시물을 수집했습니다(로그인 벽 위까지만). 좋아요·댓글·리포스트는 공개 화면 최신값, 조회수는 비로그인 화면에 없어 시트 값이 있으면 시트 값, 없으면 null(모름)입니다.',
        '홈페이지(아임웹): 구글 시트 홈페이지 탭에 등록된 게시물 전체입니다. 조회수는 시트(아임웹 관리자 집계) 값이고, 좋아요는 시트에 없어 null(모름)입니다. 시공사례·CFS 포스팅은 개별 글 URL 대신 목록 URL로 등록되어 있습니다.',
        'Instagram 시드의 게시일과 실제 게시일이 다른 건이 있어 published_at은 공개 페이지 기준, 시트 게시일은 seed_date로 보존합니다.',
      ]}
out={'meta':meta,'summary':summary,'items':items}
json.dump(out, open(os.path.join(REPO,'data/sns_contents.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)

# CSV는 브리프가 정한 11개 컬럼만 (구글시트 Apps Script 연동용 고정 스키마) + 사업부문
cols=['account_name','platform','published_at','title','category','business_line','url','views','likes','comments','shares','summary']
buf=io.StringIO(); w=csv.writer(buf, lineterminator='\n')
w.writerow(cols)
for i in items:
    w.writerow(['' if i.get(c) is None else i.get(c) for c in cols])
open(os.path.join(REPO,'data/sns_contents.csv'),'w',encoding='utf-8-sig',newline='').write(buf.getvalue())

print('items', len(items))
for p,v in by_plat.items(): print(' ',p, v)
for a,v in by_acc.items(): print(' ',a, v)
print('period', meta['period'])
print('nulls views', sum(1 for i in items if i['views'] is None))

# ---------- AEO/GEO/SEO 평가 연결 ----------
# 점수·등급·개선방안을 붙이고 CSV 컬럼을 확장한다.
# (평가 스크립트가 없거나 SKIP_AEO_SCORE=1이면 건너뛴다 — 기존 11컬럼 CSV 유지)
scorer = os.path.join(BASE, 'score_aeo_geo_seo.py')
if os.environ.get('SKIP_AEO_SCORE') != '1' and os.path.exists(scorer):
    print('AEO/GEO/SEO 평가 …')
    subprocess.run([sys.executable, scorer, '--quiet'], check=True)
else:
    print('AEO/GEO/SEO 평가 건너뜀')
