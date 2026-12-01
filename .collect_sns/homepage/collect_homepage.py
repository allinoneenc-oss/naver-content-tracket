#!/usr/bin/env python3
"""홈페이지(아임웹) 게시물 수집 — 구글 시트 '홈페이지' 탭 A1:Z200.

소스: 구글 시트 1Fj8SYpqvZdCo1YpSfh2FF7QW1lBOK-YO3IowhrUJGFY 의 `홈페이지` 탭
출력: .collect_sns/homepage/homepage_posts.json

시트 컬럼 (13개)
  브랜드 · 게시일 · 상태 · 콘텐츠 표지 · 콘텐츠 주제 · 콘텐츠 링크 · 핵심 키워드 · 타깃 ·
  조회수 · 공유 · 저장 · 댓글 · 인사이트

규칙
 - 행이 9칸까지만 채워진 경우(공유·저장·댓글·인사이트 없음)도 13칸으로 맞춘다.
 - 조회수 등 수치는 '1,205' 같은 콤마 표기를 숫자로 바꾸고, 빈 칸은 0이 아니라 null(모름)로 둔다.
 - 시공사례 60건은 모두 https://allinonepolishing.imweb.me/portfolio 같은 목록 URL을 쓰고
   CFS 27건도 https://cfskorea.imweb.me/post 하나를 쓴다. 그래서 id는 개별 글 번호(idx=)가
   있으면 그것을, 없으면 (브랜드·게시일·제목·순번)으로 만든다.
 - 시트를 못 읽으면(GOOGLE 실패 등) 기존 homepage_posts.json을 그대로 쓴다.

사용:
  python3 .collect_sns/homepage/collect_homepage.py            # 시트에서 다시 수집
  python3 .collect_sns/homepage/collect_homepage.py --offline  # 기존 파일만 확인
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SHEET_ID = '1Fj8SYpqvZdCo1YpSfh2FF7QW1lBOK-YO3IowhrUJGFY'
RANGE = '홈페이지!A1:Z200'
OUT = os.path.join(BASE, 'homepage_posts.json')
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec='seconds')

COLUMNS = ['브랜드', '게시일', '상태', '콘텐츠 표지', '콘텐츠 주제', '콘텐츠 링크',
           '핵심 키워드', '타깃', '조회수', '공유', '저장', '댓글', '인사이트']

ACC = {'올인원E&C': '올인원 이엔씨', '올인원 이엔씨': '올인원 이엔씨', 'CFS KOREA': 'CFS KOREA',
       'CFS코리아': 'CFS KOREA'}
SITE = {'올인원 이엔씨': 'allinonepolishing.imweb.me', 'CFS KOREA': 'cfskorea.imweb.me'}


def num(v):
    """'1,205' / '18' / '' → 1205 / 18 / None."""
    if v is None:
        return None
    s = str(v).strip().replace(',', '')
    if not s:
        return None
    m = re.search(r'-?\d+(?:\.\d+)?', s)
    if not m:
        return None
    try:
        return int(round(float(m.group(0))))
    except Exception:
        return None


def acc(v):
    v = (v or '').strip()
    if v in ACC:
        return ACC[v]
    return 'CFS KOREA' if 'CFS' in v.upper() else '올인원 이엔씨'


def fetch_sheet():
    """gog로 홈페이지 탭을 읽는다. 실패하면 None."""
    cmd = ['gog', '--readonly', 'sheets', 'get', SHEET_ID, RANGE]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=110)
    except Exception as e:  # noqa: BLE001
        print(f'  시트 읽기 실패: {e}', file=sys.stderr)
        return None
    raw = (p.stdout or '').strip()
    if not raw:
        print(f'  시트 응답 없음 (exit {p.returncode})', file=sys.stderr)
        return None
    # 실행 환경이 붙이는 외부 콘텐츠 마커를 걷어내고 첫 JSON 객체를 읽는다.
    i = raw.find('{')
    if i > 0:
        raw = raw[i:]
    try:
        d = json.loads(raw)
    except Exception:  # noqa: BLE001
        print('  시트 응답을 JSON으로 읽지 못했습니다', file=sys.stderr)
        return None
    values = ((d.get('data') or {}).get('values')) or []
    if not values:
        print('  시트에 값이 없습니다', file=sys.stderr)
        return None
    return values


def normalize(values):
    head = [str(c).strip() for c in values[0]]
    idx = {name: (head.index(name) if name in head else None) for name in COLUMNS}
    rows, seen = [], {}
    for raw in values[1:]:
        if not raw or not str(raw[0]).strip():
            continue
        get = lambda name: (  # noqa: E731
            str(raw[idx[name]]).strip()
            if idx[name] is not None and idx[name] < len(raw) and raw[idx[name]] is not None
            else '')
        brand_raw = get('브랜드')
        topic = get('콘텐츠 주제')
        published = get('게시일')[:10]
        url = get('콘텐츠 링크')
        if not topic and not url:
            continue
        account = acc(brand_raw)
        m = re.search(r'idx=(\d+)', url)
        if m:
            cid = 'hw-' + m.group(1)
            page = 'post'
        elif 'imweb.me/portfolio' in url:
            page = 'portfolio'
            cid = None
        elif '/post' in url:
            page = 'cfs_post'
            cid = None
        else:
            page = 'page'
            cid = None
        if cid is None:
            base = hashlib.md5(f'{account}|{published}|{topic}'.encode()).hexdigest()[:10]
            n = seen.get(base, 0) + 1
            seen[base] = n
            cid = f'hw-{page}-{base}' + (f'-{n}' if n > 1 else '')
        rows.append({
            'id': cid,
            'brand_raw': brand_raw,
            'account_name': account,
            'published_at': published or None,
            'status': get('상태') or '발행',
            'cover': get('콘텐츠 표지') or None,
            'title': topic,
            'url': url,
            'keywords': get('핵심 키워드') or None,
            'track': get('타깃') or None,
            'views': num(get('조회수')),
            'shares': num(get('공유')),
            'saves': num(get('저장')),
            'comments': num(get('댓글')),
            'insight': get('인사이트') or None,
            'page': page,
            'site': SITE.get(account),
        })
    return rows


def save(rows, source):
    out = {
        'meta': {
            'source': source,
            'collected_at': NOW,
            'sheet_id': SHEET_ID,
            'range': RANGE,
            'count': len(rows),
            'columns': COLUMNS,
            'notes': [
                '홈페이지(아임웹) 시트에 등록된 게시물 전체입니다. 시공사례는 개별 글이 아니라 목록 URL(portfolio)로 등록되어 있습니다.',
                '조회수는 시트에 적힌 값 그대로이고, 빈 칸은 0이 아니라 null(모름)입니다. 공유·저장·댓글은 대부분 비어 있습니다.',
                '시트 조회수는 아임웹 관리자 화면 기준 누적값이라 네이버·SNS 지표와 집계 방식이 다릅니다.',
            ],
        },
        'items': rows,
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('saved', OUT, len(rows), '건')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--offline', action='store_true', help='시트를 읽지 않고 기존 파일만 확인')
    args = ap.parse_args()

    if not args.offline:
        values = fetch_sheet()
        if values:
            rows = normalize(values)
            if rows:
                save(rows, '구글 시트 · 홈페이지 탭')
                return
            print('  정규화된 행이 없습니다', file=sys.stderr)
        print('  시트 수집 실패 → 기존 homepage_posts.json 유지', file=sys.stderr)

    if not os.path.exists(OUT):
        print('homepage_posts.json 이 없습니다. 시트 수집에 성공해야 합니다.', file=sys.stderr)
        sys.exit(1)
    d = json.load(open(OUT, encoding='utf-8'))
    print('기존 파일 유지:', len(d.get('items') or []), '건')


if __name__ == '__main__':
    main()
