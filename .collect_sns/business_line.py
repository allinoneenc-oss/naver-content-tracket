#!/usr/bin/env python3
"""사업 부문(패널 / CFS장비 / 시공) 분류.

대표 요청: 모든 콘텐츠(네이버 1,102 + SNS 242 = 1,344건)를 사업 부문 3가지로 나눠 본다.

우선순위
1) 패널  — 테라조 패널·건식패널·올플로·써모플렉스 등 '패널' 제품/시공
2) CFS장비 — CFS KOREA 계정 콘텐츠 전부 + 연마기·그라인더·집진기·패드·약품·하드너·실러·렌탈 등 장비·소모품 글
3) 시공  — 콘크리트 폴리싱·테라조 바닥 시공·아트치핑·유크리트·에폭시 면갈이·현장 사례, 그 밖의 일반 콘텐츠(기본값)

사업 구조상 두 브랜드가 두 부문을 맡는다: CFS KOREA = 장비·소모품, 올인원 이엔씨 = 시공/패널.
그래서 CFS KOREA 글로는 장비 키워드가 제목에 없어도(예: '콘크리트연삭기를 활용한 카페 작업')
CFS장비로 둔다. 올인원 글이 장비를 직접 주제로 한 경우만 CFS장비로 올리고,
시공·현장 사례가 주된 글은 시공으로 남긴다.
"""
import re

LABELS = ('패널', 'CFS장비', '시공')
LABEL_EMOJI = {'패널': '📦', 'CFS장비': '⚙️', '시공': '🏗️'}

PANEL = re.compile(r'패널|올플로|써모플렉스|건식\s*패널|건식\s*시공', re.I)
# 장비 '판매'를 말하는 제목용 (연마기·연삭기 같은 기계 명사만 — '하드너/실러/약품'은 시공 과정에도 나오므로 뺐다)
MACHINE = re.compile(r'연마기|연삭기|그라인더|집진기|광택기|탈구기|렌탈', re.I)
EQUIP = re.compile(
    r'연마기|연삭기|탈구기|그라인더|집진기|광택기|연마\s*장비|장비|연마\s*패드|레진\s*패드|메탈\s*패드|'
    r'다이아(?:몬드)?\s*패드|그라인딩\s*패드|패드|하드너|실러|약품|경화제|렌탈|소모품|'
    r'강화제|염색제|보수제|CFS[-\s]?K?\s?\d{3,4}|K\s?(?:688|920|520|320|1388)|N\s?8[56]', re.I)
SITE = re.compile(
    r'시공|현장|사례|비포|애프터|공장|창고|매장|카페|아파트|주택|빌딩|학교|병원|호텔|'
    r'식당|베이커리|쇼룸|주방|오피스|상가|마트|체육관|주차장|대형\s*카페', re.I)

# 네이버 블로그 카테고리 중 장비·소모품이 분명한 것 (SNS '장비·제품'은 제목과 무관하게 붙어 있어 쓰지 않는다)
EQUIP_CATS = {'그라인더', '그라인딩패드', '집진기', '고속광택기',
              '강화제 및 실러', '염색제', '보수제'}
SITE_CATS = {'시공 완료 모습', '시공·현장'}


def classify(title='', category='', keywords='', summary='', account=''):
    t = title or ''
    c = category or ''
    if PANEL.search(t) or PANEL.search(c):
        return '패널'
    if account == 'CFS KOREA':
        return 'CFS장비'
    site_title = bool(SITE.search(t)) or c in SITE_CATS
    if c in EQUIP_CATS and not site_title:
        return 'CFS장비'
    if MACHINE.search(t) and not site_title:
        return 'CFS장비'
    return '시공'


def annotate(item):
    """item(dict)에 business_line을 채우고 돌려준다."""
    item['business_line'] = classify(
        title=item.get('title'), category=item.get('category'),
        keywords=item.get('keywords'), summary=item.get('summary') or item.get('content') or '',
        account=item.get('account_name'))
    return item


if __name__ == '__main__':
    import json, collections, sys, os
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rows = []
    for p in ('data/sns_contents.json', 'data/contents.json'):
        d = json.load(open(os.path.join(repo, p), encoding='utf-8'))
        for it in d.get('items') or []:
            rows.append(annotate(dict(it)))
    print(collections.Counter(r['business_line'] for r in rows))
    for b in LABELS:
        print('\n###', b)
        for r in [x for x in rows if x['business_line'] == b][:12]:
            print(' -', (r.get('published_at') or '')[:10], r.get('account_name'), '|', r.get('title'), '|', r.get('category'))
