#!/usr/bin/env python3
"""쓰레드(Threads) 공개 게시물 수집 — 비로그인.

동작
 1) 프로필 페이지(https://www.threads.com/@<handle>)를 Googlebot UA로 받아
    서버가 렌더링해 준 JSON(script type=application/json)에서 게시물을 뽑는다.
    → 비로그인 공개 화면은 최신 일부만 노출되고 그 아래는 로그인 벽이다.
 2) 게시물별로 permalink 페이지를 한 번씩 받아
    - 루트 글에 달린 답글(직접 댓글) 수를 세고
    - 조회수처럼 공개 화면에 없는 값은 비워 둔다(null).
 3) 결과를 threads/<out>.json 으로 저장한다. build_sns.py가 이 파일을 병합한다.

사용
  python3 threads/collect_threads.py cfs_korea_ cfs_threads.json
  python3 threads/collect_threads.py all_in_one_enc aio_threads.json
"""
import datetime
import json
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
KST = datetime.timezone(datetime.timedelta(hours=9))


def get(url, tries=3):
    last = ''
    for _ in range(tries):
        r = subprocess.run(['curl', '-sL', '-m', '40', '-A', UA, url],
                           capture_output=True, text=True)
        last = r.stdout or ''
        if len(last) > 50000 and 'application/json' in last:
            return last
    return last


def json_scripts(html):
    for s in re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', html, re.S):
        try:
            yield json.loads(s)
        except Exception:
            continue


def walk_posts(html):
    """페이지 안의 게시물 객체(code + taken_at)를 모두 모은다."""
    out = {}

    def walk(o):
        if isinstance(o, dict):
            if 'code' in o and 'taken_at' in o and 'user' in o:
                out.setdefault(o['code'], o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for d in json_scripts(html):
        walk(d)
    return out


def kst_date(ts):
    return datetime.datetime.fromtimestamp(ts, KST).strftime('%Y-%m-%d')


def kst_time(ts):
    return datetime.datetime.fromtimestamp(ts, KST).strftime('%Y-%m-%d %H:%M')


def text_of(p):
    cap = p.get('caption') or {}
    if isinstance(cap, dict) and cap.get('text'):
        return cap['text'].strip()
    parts = ((p.get('text_post_app_info') or {}).get('text_fragments') or {}).get('fragments') or []
    buf = []
    for f in parts:
        if f.get('plaintext'):
            buf.append(f['plaintext'])
    return ''.join(buf).strip()


def tag_of(p):
    th = (p.get('text_post_app_info') or {}).get('tag_header') or {}
    return th.get('display_name') or th.get('name')


def media_of(p):
    t = p.get('media_type')
    if t == 8:
        return 'carousel'
    if t == 2:
        return 'video'
    if t == 1:
        return 'image'
    if t == 19:
        return 'carousel'  # text+media 혼합
    return 'text'


def collect(handle, out_name):
    url = f'https://www.threads.com/@{handle}'
    html = get(url)
    open(os.path.join(BASE, f'profile_{handle}.html'), 'w', encoding='utf-8').write(html)
    found = walk_posts(html)
    own = {c: p for c, p in found.items()
           if ((p.get('user') or {}).get('username') or '').lower() == handle.lower()
           and not (p.get('text_post_app_info') or {}).get('is_reply')}
    print(f'[{handle}] 페이지에서 게시물 {len(own)}개 확인')

    # 프로필에 붙은 답글(직접 댓글) 수: permalink에서 루트 글에 달린 답글 객체를 센다.
    items = []
    for code, p in sorted(own.items(), key=lambda kv: kv[1]['taken_at']):
        ph = get(f'https://www.threads.com/@{handle}/post/{code}')
        replies = 0
        if ph:
            for c2, q in walk_posts(ph).items():
                if c2 == code:
                    continue
                tp = q.get('text_post_app_info') or {}
                ra = tp.get('reply_to_author') or {}
                if ra.get('username', '').lower() == handle.lower():
                    replies += 1
        tp = p.get('text_post_app_info') or {}
        direct = tp.get('direct_reply_count')
        comments = direct if isinstance(direct, int) else None
        if replies and (comments is None or replies > comments):
            comments = replies
        items.append({
            'code': code,
            'handle': '@' + handle,
            'url': f'https://www.threads.com/@{handle}/post/{code}',
            'published_at': kst_date(p['taken_at']),
            'published_time': kst_time(p['taken_at']),
            'taken_at': p['taken_at'],
            'text': text_of(p),
            'tag': tag_of(p),
            'media': media_of(p),
            'likes': p.get('like_count'),
            'comments': comments,
            'reposts': tp.get('repost_count'),
            'quotes': tp.get('quote_count'),
            'views': None,
            'note': '비로그인 공개 화면에 조회수가 없어 null',
        })
        print(' ', items[-1]['published_at'], code, 'like', items[-1]['likes'],
              'reply', items[-1]['comments'], 'repost', items[-1]['reposts'],
              (items[-1]['text'] or '')[:40].replace('\n', ' '), flush=True)

    out = {
        'meta': {
            'handle': '@' + handle,
            'profile_url': url,
            'collected_at': datetime.datetime.now(KST).isoformat(timespec='seconds'),
            'source': 'threads.com 프로필 페이지(비로그인, Googlebot UA 서버 렌더) + 게시물 permalink',
            'count': len(items),
            'limits': [
                '비로그인 공개 화면은 최신 게시물 일부만 보여주고 그 아래는 로그인 벽이다. 확인된 건수까지만 담았다.',
                '조회수는 비로그인 화면에 표시되지 않아 null(=모름)이다.',
                '댓글 수는 게시물 페이지에 실제로 붙어 있는 직접 답글 수와 서버가 준 direct_reply_count 중 큰 값이다.',
            ],
        },
        'items': items,
    }
    path = os.path.join(BASE, out_name)
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('저장', path, len(items), '건')
    return out


if __name__ == '__main__':
    handle = sys.argv[1] if len(sys.argv) > 1 else 'cfs_korea_'
    out_name = sys.argv[2] if len(sys.argv) > 2 else 'cfs_threads.json'
    collect(handle, out_name)
