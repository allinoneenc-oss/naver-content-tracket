#!/usr/bin/env python3
"""수집 원본 ↔ 빌드 결과 대조 검사.

새 콘텐츠를 수집해 놓고 빌드를 그 전에 돌려 목록에서 빠지는 일을 막는다
(2026-12-01 새벽: 인스타 신규 캐러셀 DgW-fzImjrh가 posts_raw.json에는 있는데
data/sns_contents.json에는 없어 대시보드·월별 리포트에 안 보였다).

검사 항목
 1. 인스타 공개 수집 원본(posts_raw.json, *_list.txt)의 모든 게시물이 sns 목록에 있는가
 2. 쓰레드 수집 원본(aio/cfs_threads.json)의 모든 URL이 sns 목록에 있는가
 3. 유튜브 수집 원본(aio_yt.json, cfs_yt.json)의 모든 영상이 sns 목록에 있는가
 4. 티스토리 수집 원본(tistory_posts.json)의 모든 글이 sns 목록에 있는가
 5. 홈페이지 수집 원본(homepage/homepage_posts.json)의 모든 게시물이 sns 목록에 있는가
 6. 각 원본의 최신 게시일이 sns 목록의 최신 게시일과 같은가(빌드가 뒤처지지 않았는가)
 7. 네이버(blog.json·clips.json) 원본의 모든 글이 contents.json에 있고, 최신 게시일이 같은가

하나라도 어긋나면 무엇이 빠졌는지 출력하고 종료코드 1로 끝난다.
사용: python3 .collect_sns/check_data.py [--quiet]
"""
import json, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BASE)
QUIET = '--quiet' in sys.argv


def load(rel, default=None):
    p = os.path.join(REPO, rel)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def items_of(d):
    if isinstance(d, dict):
        for k in ('items', 'posts', 'contents', 'list'):
            if isinstance(d.get(k), list):
                return d[k]
    return d if isinstance(d, list) else []


def code_of(path):
    return path.rstrip('/').split('/')[-1]


problems = []

sns = items_of(load('data/sns_contents.json', {}))
sns_ids = {str(x.get('id')) for x in sns}
sns_urls = {str(x.get('url', '')).rstrip('/') for x in sns}
sns_latest = max((x.get('published_at') or '' for x in sns), default='')

# 1) 인스타 공개 수집
ig_raw = load('.collect_sns/instagram/posts_raw.json', []) or []
missing = [r['path'] for r in ig_raw if code_of(r['path']) not in sns_ids]
if missing:
    problems.append(f'인스타 공개 수집 {len(missing)}건이 sns 목록에 없음: ' + ', '.join(missing[:8]))
ig_dates = [r.get('grid_date') for r in ig_raw if r.get('grid_date')]

ig_list_codes = set()
for fn in ('all_posts.txt', 'cfs_list.txt', 'aio_list.txt'):
    p = os.path.join(BASE, 'instagram', fn)
    if not os.path.exists(p):
        continue
    for line in open(p, encoding='utf-8'):
        if line.strip():
            ig_list_codes.add(code_of(line.split('|')[0]))
missing = sorted(c for c in ig_list_codes if c not in sns_ids)
if missing:
    problems.append(f'인스타 수집 목록({len(missing)}건)이 sns 목록에 없음: ' + ', '.join(missing[:8]))

# 2) 쓰레드
th_dates = []
for fn in ('threads/aio_threads.json', 'threads/cfs_threads.json'):
    d = load(os.path.join('.collect_sns', fn), {}) or {}
    for r in items_of(d):
        u = str(r.get('url', '')).rstrip('/')
        if u and u not in sns_urls:
            problems.append(f'쓰레드 수집분이 sns 목록에 없음: {u}')
        if r.get('published_at'):
            th_dates.append(r['published_at'])

# 3) 유튜브
yt_dates = []
for fn in ('youtube/aio_yt.json', 'youtube/cfs_yt.json'):
    d = load(os.path.join('.collect_sns', fn), {}) or {}
    for v in items_of(d):
        vid = str(v.get('id'))
        if vid not in sns_ids:
            problems.append(f'유튜브 수집분이 sns 목록에 없음: {vid} {v.get("title", "")[:40]}')
        if v.get('published_at'):
            yt_dates.append(v['published_at'])

# 4) 티스토리
tt = load('.collect_sns/tistory/tistory_posts.json') or load('.collect_sns/tistory_posts.json', []) or []
tt_dates = []
for p in items_of(tt):
    u = str(p.get('url', '')).rstrip('/')
    if u and u not in sns_urls:
        problems.append(f'티스토리 수집분이 sns 목록에 없음: {u}')
    if p.get('published_at'):
        tt_dates.append(p['published_at'])

# 5) 홈페이지
hw = load('.collect_sns/homepage/homepage_posts.json', {}) or {}
hw_items = items_of(hw)
hw_dates = []
for p in hw_items:
    pid = str(p.get('id', ''))
    u = str(p.get('url', '')).rstrip('/')
    # 시공사례·CFS 포스팅은 목록 URL을 공유하므로 id로 확인한다.
    if pid and pid not in sns_ids:
        problems.append(f'홈페이지 수집분이 sns 목록에 없음: {pid} {str(p.get("title", ""))[:40]}')
    if p.get('published_at'):
        hw_dates.append(p['published_at'])

# 6) 최신 게시일 대조
src_latest = max([d for d in ig_dates + th_dates + yt_dates + tt_dates + hw_dates if d], default='')
if src_latest and sns_latest and src_latest > sns_latest:
    problems.append(f'빌드가 뒤처짐: 수집 원본 최신 {src_latest} > sns 목록 최신 {sns_latest}')

# 7) 네이버
naver = items_of(load('data/contents.json', {}))
naver_ids = {str(x.get('id')) for x in naver}
naver_urls = {str(x.get('url', '')).rstrip('/') for x in naver}
naver_latest = max((x.get('published_at') or '' for x in naver), default='')
naver_src_dates = []
for rel, plat in (('data/blog.json', 'blog'), ('data/clips.json', 'clip')):
    for it in items_of(load(rel, {})):
        if str(it.get('id')) not in naver_ids and str(it.get('url', '')).rstrip('/') not in naver_urls:
            problems.append(f'네이버 {plat} 수집분이 contents.json에 없음: {str(it.get("title", ""))[:40]}')
        if it.get('published_at'):
            naver_src_dates.append(it['published_at'])
naver_src_latest = max(naver_src_dates, default='')
if naver_src_latest and naver_latest and naver_src_latest > naver_latest:
    problems.append(f'네이버 빌드가 뒤처짐: 원본 최신 {naver_src_latest} > contents.json 최신 {naver_latest}')

if not QUIET:
    print(f'sns {len(sns)}건 (최신 {sns_latest}) · contents {len(naver)}건 (최신 {naver_latest}) · 홈페이지 원본 {len(hw_items)}건')

if problems:
    print('\n[데이터 불일치]')
    for p in problems:
        print(' -', p)
    sys.exit(1)
if not QUIET:
    print('OK: 수집 원본과 빌드 결과가 모두 일치합니다.')
