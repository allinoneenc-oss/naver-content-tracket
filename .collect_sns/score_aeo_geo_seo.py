#!/usr/bin/env python3
"""AEO / GEO / SEO 전수 평가 엔진.

1) 시트(tracker_sheet.xlsx · AEO_GEO_SEO평가 197행)의 평가는 URL 기준으로 그대로 보존한다.
   → `.collect_sns/aeo_geo_seo_seed.json` (xlsx에서 한 번 뽑아 커밋, 매일 실행은 이 JSON을 읽는다)
2) 시트에 평가가 없는 콘텐츠는 제목·본문(요약)·카테고리·해시태그·지역·수치·Q&A 구조·
   출처/링크·CTA를 규칙으로 분석해 0~100점(SEO/AEO/GEO/종합), 등급, 이슈, 개선방안을 낸다.
   · 시공·패널 부문: 지역·평수·현장 수치로 평가
   · CFS장비 부문(장비·패드·약품·렌탈 지식형): 지역 대신 장비 모델명·스펙(입도 #, RPM, kW, mm, kg)·
     소모품·약품명, 서비스 범위(전국/렌탈/데모/AS)로 평가한다. (브랜드명은 CFS KOREA·CFSKOREA·씨에프에스 모두 인정)
3) 출력
   - data/sns_contents.json : 항목별 점수 필드 + meta.summary / by_month 평균 % (기존 스키마 유지)
   - data/sns_contents.csv  : 기존 11개 컬럼 뒤에 평가 7개 컬럼 추가
   - data/aeo_geo_seo_naver.json : 네이버(contents.json) URL별 점수·개선방안 + 월별·브랜드별 평균
   - data/aeo_geo_seo_summary.json : 전 매체 진단 요약(브랜드/매체/월 평균, 이슈 집계, 예시)

사용:
  python3 .collect_sns/score_aeo_geo_seo.py                 # 평가 + 저장
  python3 .collect_sns/score_aeo_geo_seo.py --dry-run       # 저장 없이 분포만
  python3 .collect_sns/score_aeo_geo_seo.py --import-xlsx /workspace/downloads/tracker_sheet.xlsx
"""
import argparse
import collections
import csv
import datetime
import io
import json
import os
import re
import statistics

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from business_line import classify as classify_business_line, LABELS as BUSINESS_LABELS

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BASE)
SEED_PATH = os.path.join(BASE, 'aeo_geo_seo_seed.json')
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
NOW_ISO = NOW.isoformat(timespec='seconds')

SHEET_URL = '/workspace/downloads/tracker_sheet.xlsx'

# ── 척도 보정 (2026-12-01 대표 피드백) ──────────────────
# 우리 키워드는 시공·장비·패널 같은 뾰족한 B2B 니치라, 일반 대형 키워드 기준의
# 100점 척도로 재면 구조적으로 낮게 나온다. 그래서 '기존 70점 달성 = 100점 만점'으로
# 환산해 표기한다(원점수 ÷ 0.7, 100점에서 멈춤). 원점수도 함께 남겨 둔다.
CALIBRATION_BASE = 70.0
CALIBRATION_NOTE = '니치 B2B 키워드 보정 기준 (기존 70% 달성 = 100% 만점 환산)'


def calibrate(score):
    """원점수(0~100) → 보정 점수(기존 70점 = 100점 만점, 상한 100)."""
    if score is None:
        return None
    return min(100, int(round(score * 100.0 / CALIBRATION_BASE)))


def grade_of(score):
    if score is None:
        return ''
    return '🟢' if score >= 70 else ('🟡' if score >= 45 else '🔴')

PLATFORM_LABEL = {
    'blog': '네이버 블로그', 'clip': '네이버 클립',
    'instagram_reel': '인스타 릴스', 'instagram_post': '인스타 캐러셀',
    'youtube_long': '유튜브 영상', 'youtube_short': '유튜브 쇼츠',
    'threads': '쓰레드',
    'tistory': '티스토리',
    'homepage': '홈페이지',
}
VIDEO_PLATFORMS = {'instagram_reel', 'instagram_post', 'youtube_long', 'youtube_short', 'clip'}
SOCIAL_PLATFORMS = {'instagram_reel', 'instagram_post', 'youtube_long', 'youtube_short', 'threads'}

# ── AEO·GEO·SEO 평가 제외 매체 (2026-12-02 사용자 요청) ──────────
# 쓰레드는 짧은 글·이미지 위주라 검색(AEO/SEO)·지역 인용(GEO) 자로 잴 대상이 아니다.
# 점수는 null로 두고, 조회수·기본 반응·발행 건수만 측정한다.
# → score_block/요약 평균·등급 합산에서 자동으로 빠진다(null은 평균에서 제외).
SCORE_EXCLUDED_PLATFORMS = {'threads'}
SCORE_EXCLUDED_NOTE = '평가 제외 · 조회수 전용 (쓰레드는 AEO·GEO·SEO 채점 대상 아님)'
TEXT_NAME = {'blog': '본문', 'clip': '캡션', 'instagram_reel': '캡션', 'instagram_post': '캡션',
             'youtube_long': '영상 설명', 'youtube_short': '영상 설명', 'threads': '본문', 'tistory': '본문',
             'homepage': '본문'}

# ── 지역명 ──────────────────────────────────────────────
REGIONS = [
    '서울', '경기', '인천', '부산', '대구', '대전', '광주', '울산', '세종', '강원',
    '충북', '충남', '전북', '전남', '경북', '경남', '제주', '수도권', '전국',
    '화성', '평택', '안산', '시흥', '김포', '파주', '용인', '수원', '성남', '하남',
    '남양주', '의왕', '군포', '광명', '부천', '안양', '오산', '이천', '양주', '포천',
    '동두천', '구리', '여주', '안성', '광주시', '강남', '서초', '송파', '마포', '영등포',
    '금천', '구로', '노원', '성동', '광진', '중랑', '강서', '양천', '관악', '동작',
    '용산', '종로', '은평', '서대문', '강북', '도봉', '강동', '시화', '반월', '남동',
    '부평', '검단', '청라', '송도', '창원', '김해', '양산', '포항', '구미', '천안',
    '아산', '청주', '전주', '익산', '군산', '목포', '순천', '여수', '춘천', '원주',
    '강릉', '서귀포', '당진', '평창', '진주', '논산', '음성', '진천', '김천', '안동',
]
REGION_SET = sorted(set(REGIONS), key=len, reverse=True)

# ── 서비스 키워드 ────────────────────────────────────────
SERVICE_TERMS = [
    '콘크리트 폴리싱', '콘크리트폴리싱', '콘크리트', '폴리싱', '테라조', '올플로', '에폭시',
    '우레탄', '하드너', '면갈이', '연마', '샌딩', '마루', '치핑', '아트치핑', '바닥 보수',
    '바닥보수', '바닥', '보수', '동해', '분진', '균열', '실러', '코팅', '집진', '그라인더',
    '연마기', '장비', '약품', '렌탈', '시공', '노출콘크리트', '유크리트', '건식 패널',
    '건식패널', '표면강화', '패드',
]

SPEC_RE = re.compile(
    r'\d[\d,\.]*\s*(?:평|㎡|m2|m²|mm|cm|시간|일|년|개월|개|%|톤|kg|마력|rpm|호|공기|층|건|회|배|℃|kw)', re.I)
NUM_RE = re.compile(r'\d')
PHONE_RE = re.compile(r'0\d{1,2}[-.\s]?\d{3,4}[-.\s]?\d{4}')
HASHTAG_RE = re.compile(r'#[\w가-힣]+')
URL_RE = re.compile(r'https?://|www\.[\w.-]+|[\w-]+\.(?:com|co\.kr|kr|me|net)\b', re.I)

CTA_WORDS = ['문의', '견적', '상담', '연락', '전화', '카톡', '카카오', '프로필 링크', '프로필링크',
             'DM', '댓글', '예약', '신청', '방문', '1분 견적']
CONTACT_WORDS = ['주소', '위치', '영업시간', '상담 시간', '오전', '오후', '카톡', '카카오톡', '전화']
EXPERIENCE_WORDS = ['시공', '현장', '사례', '후기', '비포', '애프터', '프로젝트', '작업', '직접']
SOURCE_WORDS = ['출처', '참고', '자료', '근거', '홈페이지', '시공사례', '케이스']
QUESTION_WORDS = ['까요', '나요', '인가요', '일까요', '무엇', '어떻게', '얼마', '차이', '왜',
                  '어떤', '언제', '방법', '가능할까', '있을까', '없을까', '해야']

BRAND_CANON = {
    '올인원 이엔씨': ['올인원 이엔씨', '올인원 E&C', '올인원E&C', 'ALL IN ONE E&C', 'all in one'],
    # 붙여쓰기(#CFSKOREA)·한글 표기(씨에프에스)도 브랜드 표기로 인정한다.
    'CFS KOREA': ['CFS KOREA', 'CFSKOREA', 'CFS코리아', '씨에프에스코리아', '씨에프에스', 'CFS 코리아', 'CFS-KOREA'],
}
BRAND_BAD = {
    '올인원 이엔씨': ['올인원이엔씨'],
}

# ── 장비·소모품 신호 (CFS장비 부문) ───────────────────────
# 시공 글은 '지역·평수'로, 장비 브랜드 글은 '모델명·스펙·소모품 규격·서비스 범위'로 평가한다.
EQUIP_MODEL_RE = re.compile(
    r'CFS[\s-]?K[\s-]?\d{3,4}|(?:KN|KP)[\s-]?\d{2,3}|\bK[\s-]?\d{3,4}\b|\bN[\s-]?8[56]\b', re.I)
UNIT_RE = re.compile(
    r'\d[\d,\.]*\s*(?:rpm|kw|kgf|kg|mm|cm|inch|인치|마력|v|hz|w)\b', re.I)
GRIT_RE = re.compile(r'#\s?\d{2,4}(?!\s?[평㎡])(?!\d)')
CHEM_TERMS = ['본드', '리튬하드너', '표면강화제', '하드너', '실러', '세라믹', '에폭시', '우레탄',
              '레진패드', '다이아패드', '다이아몬드패드', '메탈패드', '연마석', '브러시', '경화제',
              '염색제', '보수제', '약품', '소모품', '집진']
# 장비 그 자체를 가리키는 키워드 — 이 말이 제목·본문에 있으면 장비 콘텐츠로 인정해 가점
MACHINE_TERMS = ['연마기', '연마 장비', '연마장비', '연삭기', '광택기', '집진기', '연마패드',
                 '그라인더', '탈구기', '폴리싱머신', '폴리싱 머신']
COVERAGE_RE = re.compile(r'전국|전\s?지역|수도권')
SERVICE_HINT_RE = re.compile(r'렌탈|데모|A/?S|에이에스|출장|방문|배송|설치|유지보수|무상점검', re.I)


def equip_spec_level(text):
    """장비 모델명·스펙(단위)·소모품 규격(입도)·약품명·장비 키워드(연마기·연삭기 등) 신호를 가중 합산."""
    return (2 * len(EQUIP_MODEL_RE.findall(text))
            + len(UNIT_RE.findall(text))
            + len(GRIT_RE.findall(text))
            + len([c for c in CHEM_TERMS + MACHINE_TERMS if c in text]))


def service_hints(text):
    return sorted({m.group(0).upper().replace('/', '') for m in SERVICE_HINT_RE.finditer(text)})


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


# 시트에서 뽑은 점수가 이미 '70=100 보정' 값이면 다시 환산하지 않는다(이중 보정 방지).
# export_seed_from_xlsx가 시트 M1 안내문을 보고 판단해 seed meta.calibrated에 남긴다.
SEED_CALIBRATED = False


def norm_key(url):
    """시트·데이터의 URL을 같은 콘텐츠로 묶는 정규화 키."""
    u = (url or '').strip()
    m = re.search(r'instagram\.com/(?:reel|p|tv)/([A-Za-z0-9_-]+)', u)
    if m:
        return 'ig:' + m.group(1)
    m = re.search(r'(?:youtube\.com/(?:shorts/|watch\?v=)|youtu\.be/)([A-Za-z0-9_-]{11})', u)
    if m:
        return 'yt:' + m.group(1)
    m = re.search(r'clip\.naver\.com/contents.*seedMediaId=([0-9A-Fa-f]+)', u)
    if m:
        return 'clip:' + m.group(1).upper()
    m = re.search(r'blog\.naver\.com/([A-Za-z0-9_]+)/(\d+)', u)
    if m:
        return 'blog:%s:%s' % (m.group(1), m.group(2))
    m = re.search(r'tistory\.com/(\d+)', u)
    if m:
        return 'tt:' + m.group(1)
    return 'url:' + u.rstrip('/').split('?')[0].lower()


def has_any(text, words):
    return any(w in text for w in words)


def found_regions(text):
    return [r for r in REGION_SET if r in text]


def found_services(text):
    return [s for s in SERVICE_TERMS if s in text]


def brand_state(text, brand):
    canon = [c for c in BRAND_CANON.get(brand, []) if c in text]
    bad = [b for b in BRAND_BAD.get(brand, []) if b in text]
    if bad and not canon:
        return 'variant'
    if bad and canon:
        return 'mixed' if bad[0] not in canon else 'canon'
    if canon:
        return 'canon'
    if brand == '올인원 이엔씨' and re.search(r'올인원', text):
        return 'partial'
    # 장비 모델명(CFS-K520 등)에 들어간 'CFS'도 브랜드 단서로 부분 인정
    if brand == 'CFS KOREA' and re.search(r'CFS', text, re.I):
        return 'partial'
    return 'none'


def count_list_markers(text):
    return len(re.findall(r'(?:^|\n)\s*(?:[•·▪◦\-*▶■◆◇✔✅☑①-⑩➊-➓]|\d{1,2}[.)]|STEP|Q[.:)]|A[.:)])\s*', text))


def count_headings(text):
    return len(re.findall(r'(?:^|\n)\s*(?:[▶■◆◇\[【]|STEP|단계|①|②|③|1\)|2\))', text))


def avg_sentence_len(text):
    parts = [p.strip() for p in re.split(r'[.!?。\n]+', text) if p.strip()]
    if not parts:
        return 0
    return sum(len(p) for p in parts) / len(parts)


def clean_text(item):
    title = item.get('title') or ''
    body = item.get('content') or item.get('summary') or ''
    kw = item.get('keywords') or ''
    if isinstance(kw, list):
        kw = ' '.join(str(k) for k in kw)
    return title, body, kw


def score_item(item, now=NOW):
    title, body, kw = clean_text(item)
    full = (title + '\n' + body + '\n' + kw).strip()
    platform = item.get('platform') or 'blog'
    brand = item.get('account_name') or '올인원 이엔씨'
    text_name = TEXT_NAME.get(platform, '본문')
    body_len = len(body or '')
    # 수집기가 본문을 잘라 담은 경우(네이버 260자, 티스토리·유튜브 400자)에는
    # 글 끝에 붙는 해시태그·CTA·링크·연락처를 볼 수 없으므로 '측정 불가'로 두고
    # 점수 분모에서 뺀다(없다고 단정하지 않는다).
    trunc = ((platform in ('blog', 'clip') and body_len >= 240)
             or (platform in ('tistory', 'youtube_long', 'youtube_short') and body_len >= 360)
             or (platform in ('instagram_reel', 'instagram_post') and body_len >= 1200))

    regions = found_regions(full)
    title_regions = found_regions(title)
    services = found_services(full)
    title_services = found_services(title)
    # CFS장비(장비·소모품 지식형)는 지역·평수 대신 모델명·스펙·서비스 범위로 평가
    equip = classify_business_line(title, item.get('category'), item.get('keywords'),
                                   body or '', brand) == 'CFS장비'
    equip_specs = equip_spec_level(full)
    title_equip_specs = equip_spec_level(title)
    coverage_kr = bool(COVERAGE_RE.search(full))
    coverage_hints = service_hints(full)
    # 장비 콘텐츠의 SEO/GEO 근거 = 스펙·모델명 + 서비스 범위(전국/렌탈/데모/AS)
    equip_signals = equip_specs + (2 if coverage_kr else 0) + len(coverage_hints)
    specs = SPEC_RE.findall(full)
    digits = NUM_RE.findall(full)
    tags = HASHTAG_RE.findall(full)
    if not tags and kw:
        tags = [k for k in re.split(r'[,·/\s]+', kw) if k]
    has_question_title = ('?' in title) or has_any(title, QUESTION_WORDS)
    has_question_body = ('?' in body) or has_any(body, QUESTION_WORDS)
    qa_markers = len(re.findall(r'(?:^|\n)\s*(?:Q\s*[.:)]|A\s*[.:)]|FAQ|자주\s*묻는|질문\s*[.:]|답변\s*[.:])', full, re.I))
    q_marks = full.count('?')
    list_markers = count_list_markers(full)
    headings = count_headings(full)
    sentences = avg_sentence_len(full)
    brand_s = brand_state(full, brand)
    has_phone = bool(PHONE_RE.search(full))
    has_contact = has_phone or has_any(full, CONTACT_WORDS)
    has_cta = has_any(full, CTA_WORDS)
    has_link = bool(URL_RE.search(full))
    has_source = has_any(full, SOURCE_WORDS)
    exp = has_any(full, EXPERIENCE_WORDS) and bool(digits)
    title_len = len(title or '')

    issues, fixes, seen = [], [], set()

    def add(bucket, name, mx, earned, measured=True, issue=None, fix=None, concept=None):
        bucket.append({'name': name, 'max': mx, 'pts': max(0, min(mx, earned)), 'measured': measured})
        if measured and earned <= 0 and issue:
            concept = concept or name
            if concept in seen:
                return
            seen.add(concept)
            issues.append(issue)
            if fix:
                fixes.append(fix)

    # ── SEO ──────────────────────────────────────────────
    seo_checks = []
    if title_services:
        add(seo_checks, 'title_service', 22, 22)
    elif services:
        add(seo_checks, 'title_service', 22, 8)
    else:
        add(seo_checks, 'title_service', 22, 0, True, '서비스 키워드 없음',
            '제목에 핵심 서비스어(예: 콘크리트 폴리싱·테라조)를 넣으세요')
    if equip:
        if title_equip_specs >= 1:
            add(seo_checks, 'spec', 20, 20)
        elif equip_signals >= 4:
            add(seo_checks, 'spec', 20, 16)
        elif equip_signals >= 1:
            add(seo_checks, 'spec', 20, 9)
        else:
            add(seo_checks, 'spec', 20, 0, True, '장비 모델·스펙 없음',
                '제목·본문에 장비명(연마기·연삭기·광택기·집진기)이나 모델명(CFS-K520·KN86·KP-70)·입도(#)·RPM·kW·중량(kg) 같은 스펙, 또는 전국·렌탈·데모·AS 단서를 넣으세요',
                concept='spec')
    elif title_regions:
        add(seo_checks, 'region', 20, 20)
    elif regions:
        add(seo_checks, 'region', 20, 12)
    else:
        add(seo_checks, 'region', 20, 0, True, '지역명 없음',
            '제목·첫 문단에 시공 지역(예: 화성·평택·김포)을 넣으세요', concept='region')
    if len(specs) >= 2:
        add(seo_checks, 'facts', 16, 16)
    elif len(specs) == 1:
        add(seo_checks, 'facts', 16, 10)
    elif digits:
        add(seo_checks, 'facts', 16, 4)
    elif equip and equip_specs:
        add(seo_checks, 'facts', 16, 10)
    else:
        add(seo_checks, 'facts', 16, 0, True,
            '장비 모델·스펙 없음' if equip else '시공 수치·스펙 없음',
            text_name + ('에 모델명·입도(#)·RPM·중량(kg) 같은 확인된 스펙을 1개 이상 넣으세요' if equip
                         else '에 면적(평)·공기(일)·장비 모델 같은 확인된 숫자를 1개 이상 넣으세요'),
            concept='facts')
    if body_len >= 240:
        add(seo_checks, 'body_volume', 8, 8)
    elif body_len >= 120:
        add(seo_checks, 'body_volume', 8, 5)
    elif body_len >= 40:
        add(seo_checks, 'body_volume', 8, 2)
    else:
        add(seo_checks, 'body_volume', 8, 0, True, '본문 텍스트 부족',
            '상황→원인→해결 순서로 3문장 이상 적으세요')
    if brand_s == 'canon':
        add(seo_checks, 'brand', 12, 12)
    elif brand_s == 'partial':
        add(seo_checks, 'brand', 12, 9)
    elif brand_s == 'variant':
        add(seo_checks, 'brand', 12, 7, True, '브랜드명 표기 불일치',
            "브랜드명을 '올인원 이엔씨'(또는 올인원E&C) 한 가지로 통일하세요 — '올인원이엔씨' 혼용")
    elif brand_s == 'mixed':
        add(seo_checks, 'brand', 12, 7, True, '브랜드명 혼용',
            '한 글 안에서 브랜드 표기를 하나로 통일하세요')
    else:
        add(seo_checks, 'brand', 12, 0, True, '브랜드명 없음',
            '본문·해시태그에 브랜드명(CFS KOREA · #CFSKOREA)을 넣으세요' if brand == 'CFS KOREA'
            else '본문·해시태그에 브랜드명(올인원 이엔씨 / CFS KOREA)을 넣으세요')
    if not trunc:
        if len(tags) >= 5:
            add(seo_checks, 'tags', 8, 8)
        elif len(tags) >= 3:
            add(seo_checks, 'tags', 8, 6)
        elif len(tags) >= 1:
            add(seo_checks, 'tags', 8, 3)
        else:
            add(seo_checks, 'tags', 8, 0, True, '해시태그·키워드 부족',
                '해시태그 5~8개(모델명+소모품+공법)를 붙이세요' if equip
                else '해시태그 5~8개(지역+공법+공간 유형)를 붙이세요')
        if has_cta:
            add(seo_checks, 'cta', 6, 6)
        else:
            add(seo_checks, 'cta', 6, 0, True, '문의 CTA 없음',
                '마지막에 문의 CTA(전화·프로필 링크·댓글 키워드) 한 줄을 넣으세요')
    if 10 <= title_len <= 45:
        add(seo_checks, 'title_quality', 8, 8)
    elif title_len > 45:
        add(seo_checks, 'title_quality', 8, 5, True, '제목 길이 김',
            '제목은 45자 이내로 줄이고 핵심 키워드를 앞에 두세요')
    else:
        add(seo_checks, 'title_quality', 8, 3, True, '제목 짧음',
            '제목에 모델명·소모품·공법(예: 레진패드·본드)을 넣어 15자 이상으로 만드세요' if equip
            else '제목에 지역·공법·대상(공장·매장)을 넣어 15자 이상으로 만드세요')
    if not trunc:
        if has_link or has_source:
            add(seo_checks, 'link', 14, 14 if has_link else 8)
        else:
            add(seo_checks, 'link', 14, 0, True, '원문·시공사례 링크 없음',
                '본문 끝에 CFS KOREA 홈페이지(cfskorea.co.kr) 장비 상세·시공사례 링크를 넣으세요' if brand == 'CFS KOREA'
                else '본문 끝에 홈페이지 시공사례 링크(예: allinone-enc.com/portfolio)를 넣으세요')

    # ── AEO ──────────────────────────────────────────────
    aeo_checks = []
    if has_question_title:
        add(aeo_checks, 'question', 20, 20)
    elif has_question_body:
        add(aeo_checks, 'question', 20, 10)
    else:
        add(aeo_checks, 'question', 20, 0, True, '질문형 제목 없음',
            "'○○는 왜 생기나요?' 같은 질문을 제목·소제목으로 두고 바로 답하세요")
    if qa_markers >= 2:
        add(aeo_checks, 'qa', 18, 18)
    elif qa_markers == 1 or q_marks >= 2:
        add(aeo_checks, 'qa', 18, 11)
    elif q_marks == 1:
        add(aeo_checks, 'qa', 18, 5)
    else:
        add(aeo_checks, 'qa', 18, 0, True, 'Q&A 구조 없음',
            '글 끝에 FAQ 3문항(비용·기간·유지관리)을 Q/A 형태로 붙이세요')
    if list_markers >= 3:
        add(aeo_checks, 'list', 14, 14)
    elif list_markers >= 1:
        add(aeo_checks, 'list', 14, 7)
    else:
        add(aeo_checks, 'list', 14, 0, False)
    head = (title + '\n' + body)[:160]
    if (found_services(head) or found_regions(head)) and re.search(r'(입니다|이에요|예요|합니다|해요)', head):
        add(aeo_checks, 'direct_answer', 16, 16)
    elif found_services(head):
        add(aeo_checks, 'direct_answer', 16, 8)
    else:
        add(aeo_checks, 'direct_answer', 16, 0, True, '첫 문단 결론 없음',
            '첫 2문장에 결론(무엇을 어떻게 해결하는지)을 먼저 쓰세요')
    if headings >= 2:
        add(aeo_checks, 'headings', 10, 10)
    elif headings == 1:
        add(aeo_checks, 'headings', 10, 5)
    else:
        add(aeo_checks, 'headings', 10, 0, False)
    if sentences and sentences <= 50:
        add(aeo_checks, 'conciseness', 10, 10)
    elif sentences <= 80:
        add(aeo_checks, 'conciseness', 10, 7)
    else:
        add(aeo_checks, 'conciseness', 10, 3)
    entity = (1 if brand_s in ('canon', 'partial', 'variant', 'mixed') else 0) \
        + (1 if services else 0) + (1 if (regions or specs or (equip and equip_specs)) else 0)
    add(aeo_checks, 'entity', 12, {0: 0, 1: 3, 2: 7, 3: 12}[entity])

    # ── GEO ──────────────────────────────────────────────
    geo_checks = []
    if equip:
        # 장비 브랜드의 GEO = 지역 시공이 아니라 '어디서나 쓸 수 있는 장비' 증거(전국·렌탈·데모·AS)
        if coverage_kr and coverage_hints:
            add(geo_checks, 'coverage', 22, 22)
        elif coverage_kr or len(coverage_hints) >= 2:
            add(geo_checks, 'coverage', 22, 15)
        elif coverage_hints:
            add(geo_checks, 'coverage', 22, 10)
        else:
            add(geo_checks, 'coverage', 22, 0, True, '장비 서비스 범위 없음',
                "'전국 배송·렌탈·데모·AS' 중 하나와 서비스 범위(전국/수도권)를 본문에 넣으세요(AI·검색이 장비 구매처를 고를 때 인용)",
                concept='coverage')
    elif len(regions) >= 2:
        add(geo_checks, 'local', 22, 22)
    elif len(regions) == 1:
        add(geo_checks, 'local', 22, 14)
    else:
        add(geo_checks, 'local', 22, 0, True, '지역 정보 없음',
            '시공 지역과 인근 상권·공단 이름을 1개 이상 넣으세요(AI 지역 답변 인용)', concept='region')
    if len(specs) >= 2:
        add(geo_checks, 'facts', 16, 16)
    elif len(specs) == 1:
        add(geo_checks, 'facts', 16, 9)
    elif digits or (equip and equip_specs):
        add(geo_checks, 'facts', 16, 4)
    else:
        add(geo_checks, 'facts', 16, 0, True, '사실 수치 없음',
            '모델명·입도·RPM·중량 같은 장비 스펙을 넣으세요' if equip else
            '면적·공기·인원·장비 모델 등 검증 가능한 숫자를 넣으세요', concept='facts')
    if exp:
        add(geo_checks, 'experience', 12, 12)
    elif has_any(full, EXPERIENCE_WORDS):
        add(geo_checks, 'experience', 12, 6)
    else:
        add(geo_checks, 'experience', 12, 0, False)
    if brand_s in ('canon', 'partial'):
        add(geo_checks, 'brand', 10, 10)
    elif brand_s in ('variant', 'mixed'):
        add(geo_checks, 'brand', 10, 5)
    else:
        add(geo_checks, 'brand', 10, 0, False)
    if not trunc:
        if has_source:
            add(geo_checks, 'source', 12, 12)
        elif has_link:
            add(geo_checks, 'source', 12, 7)
        else:
            add(geo_checks, 'source', 12, 0, False)
        if has_phone:
            add(geo_checks, 'contact', 10, 10)
        elif has_contact:
            add(geo_checks, 'contact', 10, 6)
        elif has_cta:
            add(geo_checks, 'contact', 10, 4)
        else:
            add(geo_checks, 'contact', 10, 0, False)
    if headings >= 2 or list_markers >= 3:
        add(geo_checks, 'structure', 8, 8)
    elif headings == 1 or list_markers >= 1:
        add(geo_checks, 'structure', 8, 4)
    else:
        add(geo_checks, 'structure', 8, 0, False)
    published = (item.get('published_at') or '')[:10]
    try:
        age = (now.date() - datetime.date.fromisoformat(published)).days
    except Exception:
        age = 9999
    if age <= 180:
        add(geo_checks, 'freshness', 10, 10)
    elif age <= 365:
        add(geo_checks, 'freshness', 10, 5)
    elif age <= 730:
        add(geo_checks, 'freshness', 10, 0)
    else:
        add(geo_checks, 'freshness', 10, 0, True, '오래된 콘텐츠',
            '2년 지난 글은 최신 시공 사례·수치로 업데이트하거나 새 글로 다시 쓰세요')

    def total(checks):
        mx = sum(c['max'] for c in checks if c['measured'])
        pts = sum(c['pts'] for c in checks if c['measured'])
        return round(100 * pts / mx) if mx else 0

    seo_raw, aeo_raw, geo_raw = total(seo_checks), total(aeo_checks), total(geo_checks)
    # 기존 70점 = 100점 만점으로 환산한 뒤, 같은 가중치로 종합·등급을 다시 낸다.
    seo, aeo, geo = calibrate(seo_raw), calibrate(aeo_raw), calibrate(geo_raw)
    overall = round(0.34 * seo + 0.33 * aeo + 0.33 * geo)
    grade = grade_of(overall)

    def uniq(seq):
        out = []
        for x in seq:
            if x not in out:
                out.append(x)
        return out
    issues = uniq(issues)
    fixes = uniq(fixes)
    # 개선 우선순위: 배점이 큰 미충족 항목부터
    fix_by_name = {}
    for c in seo_checks + aeo_checks + geo_checks:
        if not c['measured'] or c['pts'] > 0:
            continue
        # 같은 이름이 여러 번 나오지 않게
        fix_by_name.setdefault(c['name'], c['max'])
    improvement = (' · '.join(fixes[:3]) if fixes else
                   ('장비 스펙·모델명·서비스 범위를 계속 갱신하세요.' if equip
                    else '현재 구조가 양호합니다. 시공 사례·수치를 계속 갱신하세요.'))
    method = '자동 평가(규칙 기반 v2 · 장비 분기)' if equip else '자동 평가(규칙 기반 v1)'

    return {
        'seo_score': seo, 'aeo_score': aeo, 'geo_score': geo, 'overall_score': overall,
        'grade': grade, 'issues': issues[:4], 'improvement': improvement,
        'source': method,
        'raw': {'seo': seo_raw, 'aeo': aeo_raw, 'geo': geo_raw},
        'hits': {
            'regions': regions, 'title_regions': title_regions, 'services': services[:4],
            'title_services': title_services[:3], 'specs': len(specs), 'hashtags': len(tags),
            'qa': qa_markers, 'questions': q_marks, 'lists': list_markers,
            'headings': headings, 'brand': brand_s, 'link': has_link, 'cta': has_cta,
            'phone': has_phone, 'chars': body_len, 'age_days': age, 'truncated': trunc,
            'business_line': 'CFS장비' if equip else None,
            'equip_specs': equip_specs if equip else 0,
            'coverage': coverage_hints if equip else [],
        },
    }


# ── 시트 시드 ────────────────────────────────────────────
def export_seed_from_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb['AEO_GEO_SEO평가']
    # 시트 M1에 보정 안내문이 있으면 그 시트 점수는 이미 70=100 보정값이다.
    note = ''
    for r in ws.iter_rows(min_row=1, max_row=4, min_col=13, max_col=13, values_only=True):
        if r and r[0]:
            note = str(r[0])
            break
    calibrated = '보정' in note
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r or not r[0]:
            continue
        pub = r[2]
        if isinstance(pub, datetime.datetime):
            pub = pub.date().isoformat()
        elif pub is not None:
            pub = str(pub)[:10]
        rows.append({
            'channel': r[0], 'brand': r[1], 'published_at': pub,
            'topic': r[3], 'url': r[4],
            'seo': r[5], 'aeo': r[6], 'geo': r[7], 'overall': r[8], 'grade': r[9],
            'issues': r[10], 'improvement': r[11],
        })
    out = {
        'meta': {
            'source': 'downloads/tracker_sheet.xlsx · AEO_GEO_SEO평가',
            'exported_at': NOW_ISO,
            'rows': len(rows),
            'columns': ['채널', '브랜드', '게시일', '콘텐츠 주제', '콘텐츠 링크',
                        'SEO점수', 'AEO점수', 'GEO점수', '종합점수', '등급', '주요 이슈', '수정 제안'],
            'note': '시트 평가는 URL 정규화 매칭으로 그대로 보존한다(재평가하지 않음).',
            'calibrated': calibrated,
            'calibration_note': note,
        },
        'rows': rows,
    }
    with open(SEED_PATH, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('seed rows:', len(rows), '→', SEED_PATH)
    return out


def load_seed():
    if not os.path.exists(SEED_PATH):
        if os.path.exists(SHEET_URL):
            return export_seed_from_xlsx(SHEET_URL)
        raise SystemExit('시드가 없습니다. --import-xlsx 로 시트에서 먼저 뽑아 주세요.')
    return load_json(SEED_PATH)


def seed_by_key(seed):
    out = {}
    for r in seed['rows']:
        k = norm_key(r.get('url'))
        if k.startswith('url:') and (not r.get('url')):
            continue
        out.setdefault(k, []).append(r)
    return out


def _nk(s):
    return re.sub(r'\s+', '', s or '').lower()


def hw_brand(v):
    return 'CFS KOREA' if 'CFS' in (v or '').upper() else '올인원 이엔씨'


def _homepage_seed_index(seed_rows):
    """홈페이지 시트 행은 시공사례·CFS 포스팅이 같은 목록 URL을 공유해 URL만으로는 구분되지 않는다.
    그래서 (브랜드, 게시일, 제목)으로 묶고, 같은 키가 여럿이면 순서대로 하나씩 꺼내 쓴다."""
    out = collections.defaultdict(list)
    for r in seed_rows:
        if not (r.get('channel') or '').startswith('홈페이지'):
            continue
        out[(hw_brand(r.get('brand')), (r.get('published_at') or '')[:10], _nk(r.get('topic')))] \
            .append(r)
    return out


def seed_eval(rows):
    """같은 URL에 시트 행이 여럿이면 첫 행을 쓴다.

    시트 점수(원점수 100점 척도)도 자동 평가분과 같은 '70점=100점' 기준으로 환산해
    대시보드에서 모든 매체가 같은 자로 비교되게 한다. 원점수는 raw로 남긴다.
    """
    r = rows[0]
    issues = r.get('issues')
    if isinstance(issues, str):
        issues = [issues]
    raw = {k: (None if r.get(k) is None else int(round(r[k]))) for k in ('seo', 'aeo', 'geo')}
    raw['overall'] = None if r.get('overall') is None else int(round(r['overall']))
    if SEED_CALIBRATED:
        # 시트가 이미 보정 척도(70=100)라면 값을 그대로 쓴다.
        seo, aeo, geo = raw['seo'], raw['aeo'], raw['geo']
        overall = raw['overall'] if raw['overall'] is not None else (
            round(0.34 * seo + 0.33 * aeo + 0.33 * geo) if None not in (seo, aeo, geo) else None)
    else:
        seo, aeo, geo = calibrate(raw['seo']), calibrate(raw['aeo']), calibrate(raw['geo'])
        if None not in (seo, aeo, geo):
            overall = round(0.34 * seo + 0.33 * aeo + 0.33 * geo)
        else:
            overall = calibrate(raw['overall'])
    return {
        'seo_score': seo, 'aeo_score': aeo, 'geo_score': geo, 'overall_score': overall,
        'grade': grade_of(overall) or (r.get('grade') or '🟡'),
        'issues': [str(x) for x in (issues or []) if x],
        'improvement': r.get('improvement') or '',
        'source': '시트 평가(보존 · 70=100 보정)',
        'raw': raw,
    }


# ── 집계 ────────────────────────────────────────────────
def avg(rows, key):
    vals = [r[key] for r in rows if isinstance(r.get(key), (int, float))]
    return round(sum(vals) / len(vals), 1) if vals else None


def grade_counts(rows):
    c = collections.Counter(r.get('aeo_geo_seo_grade') or r.get('grade') for r in rows)
    return {'🟢': c.get('🟢', 0), '🟡': c.get('🟡', 0), '🔴': c.get('🔴', 0)}


def score_block(rows):
    # 평가 제외 매체(쓰레드)는 점수가 없어도 명시적으로 빼 둔다.
    rows = [r for r in rows if r.get('platform') not in SCORE_EXCLUDED_PLATFORMS]
    scored = [r for r in rows if isinstance(r.get('overall_score'), (int, float))]
    if not scored:
        return {'scored': 0, 'seo': None, 'aeo': None, 'geo': None, 'overall': None, 'grades': {}}
    return {
        'scored': len(scored),
        'seo': avg(scored, 'seo_score'), 'aeo': avg(scored, 'aeo_score'),
        'geo': avg(scored, 'geo_score'), 'overall': avg(scored, 'overall_score'),
        'grades': grade_counts(scored),
    }


def summary_with_scores(base_summary, items):
    """기존 요약 dict에 aeo_geo_seo 평균 블록을 채운다."""
    if not base_summary:
        return base_summary
    by_plat = base_summary.get('by_platform') or {}
    by_acc = base_summary.get('by_account') or {}
    by_month = base_summary.get('by_month') or {}
    base_summary['aeo_geo_seo'] = score_block(items)
    for p in by_plat:
        by_plat[p]['aeo_geo_seo'] = score_block([r for r in items if r.get('platform') == p])
        if p in SCORE_EXCLUDED_PLATFORMS:
            by_plat[p]['aeo_geo_seo'].update({'excluded': True, 'note': SCORE_EXCLUDED_NOTE})
    for a in by_acc:
        rows = [r for r in items if r.get('account_name') == a]
        by_acc[a]['aeo_geo_seo'] = score_block(rows)
        if 'by_platform' in by_acc[a]:
            for p in by_acc[a]['by_platform']:
                by_acc[a]['by_platform'][p]['aeo_geo_seo'] = score_block([r for r in rows if r.get('platform') == p])
    for m in by_month:
        by_month[m]['aeo_geo_seo'] = score_block([r for r in items if (r.get('published_at') or '')[:7] == m])
    return base_summary


def write_sns_csv(items):
    cols = ['account_name', 'platform', 'published_at', 'title', 'category', 'business_line', 'url',
            'views', 'likes', 'comments', 'shares', 'summary',
            'seo_score', 'aeo_score', 'geo_score', 'overall_score',
            'aeo_geo_seo_grade', 'aeo_geo_seo_issues', 'aeo_geo_seo_improvement']
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(cols)
    for i in items:
        row = []
        for c in cols:
            if c == 'aeo_geo_seo_issues':
                v = i.get('aeo_geo_seo_issues') or []
                row.append('; '.join(v) if isinstance(v, list) else (v or ''))
            else:
                v = i.get(c)
                row.append('' if v is None else v)
        w.writerow(row)
    with open(os.path.join(REPO, 'data/sns_contents.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        f.write(buf.getvalue())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--import-xlsx', metavar='PATH')
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args()

    if args.import_xlsx:
        export_seed_from_xlsx(args.import_xlsx)

    seed = load_seed()
    global SEED_CALIBRATED
    SEED_CALIBRATED = bool((seed.get('meta') or {}).get('calibrated'))
    skey = seed_by_key(seed)
    hw_idx = _homepage_seed_index(seed['rows'])

    sns = load_json(os.path.join(REPO, 'data/sns_contents.json'))
    naver = load_json(os.path.join(REPO, 'data/contents.json'))

    stats = collections.Counter()
    issue_counter = collections.Counter()
    issue_examples = collections.defaultdict(list)

    # ── SNS ─────────────────────────────────────────────
    sns_items = sns.get('items') or []
    for it in sns_items:
        # 쓰레드는 채점하지 않고 조회수·반응·발행 건수만 남긴다.
        if it.get('platform') in SCORE_EXCLUDED_PLATFORMS:
            it['seo_score'] = None
            it['aeo_score'] = None
            it['geo_score'] = None
            it['overall_score'] = None
            it['aeo_geo_seo_grade'] = ''
            it['aeo_geo_seo_raw'] = None
            it['aeo_geo_seo_issues'] = []
            it['aeo_geo_seo_improvement'] = '쓰레드는 AEO·GEO·SEO 평가 제외 — 조회수·인스타 유입 전환용으로만 봅니다.'
            it['aeo_geo_seo_source'] = SCORE_EXCLUDED_NOTE
            it['aeo_geo_seo_excluded'] = True
            it['business_line'] = classify_business_line(
                it.get('title'), it.get('category'), it.get('keywords'),
                it.get('summary') or '', it.get('account_name'))
            stats['excluded_sns'] += 1
            continue
        it.pop('aeo_geo_seo_excluded', None)
        key = norm_key(it.get('url')) or ('id:' + str(it.get('id')))
        ev = None
        # 홈페이지(아임웹)는 목록 URL을 공유해 URL 매칭이 안 되므로 (브랜드·게시일·제목)으로 먼저 찾는다.
        if it.get('platform') == 'homepage':
            hk = (it.get('account_name'), (it.get('published_at') or '')[:10], _nk(it.get('title')))
            bucket = hw_idx.get(hk)
            if bucket:
                ev = seed_eval([bucket.pop(0)])
                stats['seed_homepage'] += 1
        if ev is not None:
            pass
        elif key in skey:
            ev = seed_eval(skey[key])
            stats['seed_sns'] += 1
        else:
            auto = score_item(it)
            ev = {k: auto[k] for k in ('seo_score', 'aeo_score', 'geo_score', 'overall_score',
                                       'grade', 'issues', 'improvement', 'source', 'raw')}
            stats['auto_sns'] += 1
        it['seo_score'] = ev['seo_score']
        it['aeo_score'] = ev['aeo_score']
        it['geo_score'] = ev['geo_score']
        it['overall_score'] = ev['overall_score']
        it['aeo_geo_seo_grade'] = ev['grade']
        it['aeo_geo_seo_raw'] = ev.get('raw')
        it['aeo_geo_seo_issues'] = ev['issues']
        it['aeo_geo_seo_improvement'] = ev['improvement']
        it['aeo_geo_seo_source'] = ev['source']
        it['business_line'] = classify_business_line(
            it.get('title'), it.get('category'), it.get('keywords'),
            it.get('summary') or '', it.get('account_name'))
        for iss in ev['issues']:
            issue_counter[iss] += 1
            if len(issue_examples[iss]) < 3:
                issue_examples[iss].append({'title': it.get('title'), 'url': it.get('url'),
                                            'platform': it.get('platform'), 'account': it.get('account_name'),
                                            'published_at': it.get('published_at')})

    sns['items'] = sns_items
    summary_with_scores(sns.get('summary') or {}, sns_items)
    if isinstance(sns.get('summary'), dict):
        sns['summary']['by_business_line'] = {
            b: {'count': len([r for r in sns_items if r.get('business_line') == b]),
                **score_block([r for r in sns_items if r.get('business_line') == b])}
            for b in BUSINESS_LABELS}
    if isinstance(sns.get('meta', {}).get('summary'), dict):
        summary_with_scores(sns['meta']['summary'], sns_items)
    meta = sns.setdefault('meta', {})
    meta['aeo_geo_seo'] = {
        'updated_at': NOW_ISO,
        'fields': ['seo_score', 'aeo_score', 'geo_score', 'overall_score',
                   'aeo_geo_seo_grade', 'aeo_geo_seo_issues', 'aeo_geo_seo_improvement'],
        'seed_items': stats['seed_sns'], 'auto_items': stats['auto_sns'],
        'method': '시트 197행 평가는 URL 매칭으로 보존하고, 나머지는 .collect_sns/score_aeo_geo_seo.py 규칙으로 평가 — 시공·패널은 지역·수치·Q&A·링크·CTA, CFS장비는 모델명·스펙·서비스 범위(전국/렌탈/데모/AS)',
        'weights': {'overall': 'SEO 34% + AEO 33% + GEO 33%'},
        'grades': {'🟢': '70점 이상', '🟡': '45~69점', '🔴': '45점 미만'},
        'calibration': {'note': CALIBRATION_NOTE, 'formula': 'min(100, round(원점수 ÷ 0.7))',
                        'raw_field': 'aeo_geo_seo_raw', 'applies_to': 'seo · aeo · geo · overall'},
        'score_excluded_platforms': sorted(SCORE_EXCLUDED_PLATFORMS),
        'score_excluded_note': SCORE_EXCLUDED_NOTE,
    }

    # ── 네이버 ───────────────────────────────────────────
    nv_items = naver.get('items') or []
    idx_items = {}
    nv_scored = []
    for it in nv_items:
        url = it.get('url') or ''
        key = norm_key(url)
        if key in skey:
            ev = seed_eval(skey[key])
            stats['seed_naver'] += 1
        else:
            auto = score_item(it)
            ev = {k: auto[k] for k in ('seo_score', 'aeo_score', 'geo_score', 'overall_score',
                                       'grade', 'issues', 'improvement', 'source', 'raw')}
            stats['auto_naver'] += 1
        row = {
            'seo_score': ev['seo_score'], 'aeo_score': ev['aeo_score'],
            'geo_score': ev['geo_score'], 'overall_score': ev['overall_score'],
            'grade': ev['grade'], 'issues': ev['issues'], 'improvement': ev['improvement'],
            'source': ev['source'], 'raw': ev.get('raw'),
            'business_line': classify_business_line(it.get('title'), it.get('category'),
                                                   it.get('keywords'), it.get('content') or '',
                                                   it.get('account_name')),
        }
        idx_items[url] = row
        nv_scored.append({**row, 'url': url, 'platform': it.get('platform'),
                          'account_name': it.get('account_name'), 'title': it.get('title'),
                          'category': it.get('category'), 'published_at': it.get('published_at')})
        for iss in ev['issues']:
            issue_counter[iss] += 1
            if len(issue_examples[iss]) < 3:
                issue_examples[iss].append({'title': it.get('title'), 'url': url,
                                            'platform': it.get('platform'), 'account': it.get('account_name'),
                                            'published_at': it.get('published_at')})

    # 시트에만 있는 행(홈페이지·쓰레드)
    naver_keys = {norm_key(i.get('url')) for i in nv_items}
    sns_keys = {norm_key(i.get('url')) for i in sns_items}
    sheet_only = []
    for k, rows in skey.items():
        if k in naver_keys or k in sns_keys:
            continue
        for r in rows:
            # 시트에 남아 있는 쓰레드 평가는 무시한다(대시보드 평가 제외 대상).
            if (r.get('channel') or '').startswith('쓰레드') or 'threads.com' in (r.get('url') or ''):
                stats['excluded_sheet'] += 1
                continue
            s_seo, s_aeo, s_geo = r.get('seo'), r.get('aeo'), r.get('geo')
            c_seo = calibrate(None if s_seo is None else int(round(s_seo)))
            c_aeo = calibrate(None if s_aeo is None else int(round(s_aeo)))
            c_geo = calibrate(None if s_geo is None else int(round(s_geo)))
            if None not in (c_seo, c_aeo, c_geo):
                c_all = round(0.34 * c_seo + 0.33 * c_aeo + 0.33 * c_geo)
            else:
                c_all = calibrate(None if r.get('overall') is None else int(round(r['overall'])))
            sheet_only.append({
                'channel': r.get('channel'), 'brand': r.get('brand'), 'published_at': r.get('published_at'),
                'topic': r.get('topic'), 'url': r.get('url'),
                'seo_score': c_seo, 'aeo_score': c_aeo, 'geo_score': c_geo,
                'overall_score': c_all, 'grade': grade_of(c_all) or r.get('grade'),
                'issues': [r['issues']] if r.get('issues') else [],
                'improvement': r.get('improvement'), 'source': '시트 평가(보존 · 70=100 보정)',
                'raw': {'seo': s_seo, 'aeo': s_aeo, 'geo': s_geo, 'overall': r.get('overall')},
            })

    def nv_block(rows):
        return score_block(rows)

    nv_by_month = {}
    for m in sorted({(i.get('published_at') or '')[:7] for i in nv_scored if i.get('published_at')}):
        rows = [i for i in nv_scored if (i.get('published_at') or '')[:7] == m]
        nv_by_month[m] = {
            'count': len(rows),
            'total': nv_block(rows),
            'by_account': {a: nv_block([r for r in rows if r['account_name'] == a])
                           for a in ('올인원 이엔씨', 'CFS KOREA')},
            'by_platform': {p: nv_block([r for r in rows if r['platform'] == p])
                            for p in ('blog', 'clip')},
        }
    nv_by_account = {a: nv_block([r for r in nv_scored if r['account_name'] == a])
                     for a in ('올인원 이엔씨', 'CFS KOREA')}
    nv_out = {
        'meta': {
            'updated_at': NOW_ISO,
            'source': 'data/contents.json (네이버 블로그·클립) + .collect_sns/aeo_geo_seo_seed.json',
            'method': 'URL 정규화 키 기준 매칭. 시트 평가는 그대로, 미평가분은 규칙 평가.',
            'weights': {'overall': 'SEO 34% + AEO 33% + GEO 33%'},
            'grades': {'🟢': '70점 이상', '🟡': '45~69점', '🔴': '45점 미만'},
            'calibration': {'note': CALIBRATION_NOTE, 'formula': 'min(100, round(원점수 ÷ 0.7))',
                            'raw_field': 'raw', 'applies_to': 'seo · aeo · geo · overall'},
            'counts': {
                'naver_items': len(nv_scored), 'seed_matched': stats['seed_naver'],
                'auto_scored': stats['auto_naver'], 'sheet_only_rows': len(sheet_only),
                'seed_rows_total': len(seed['rows']),
            },
        },
        'summary': {'total': nv_block(nv_scored), 'by_account': nv_by_account,
                    'by_business_line': {b: {'count': len([r for r in nv_scored if r.get('business_line') == b]),
                                             **nv_block([r for r in nv_scored if r.get('business_line') == b])}
                                         for b in BUSINESS_LABELS},
                    'by_platform': {p: nv_block([r for r in nv_scored if r['platform'] == p])
                                    for p in ('blog', 'clip')}},
        'by_month': nv_by_month,
        'items': idx_items,
        'sheet_only': sheet_only,
    }

    # ── 전 매체 진단 요약 ────────────────────────────────
    all_rows = []
    for it in sns_items:
        all_rows.append({'platform': it.get('platform'), 'account_name': it.get('account_name'),
                         'published_at': it.get('published_at'), 'title': it.get('title'),
                         'url': it.get('url'), 'seo_score': it.get('seo_score'),
                         'aeo_score': it.get('aeo_score'), 'geo_score': it.get('geo_score'),
                         'overall_score': it.get('overall_score'), 'grade': it.get('aeo_geo_seo_grade'),
                         'source': it.get('aeo_geo_seo_source')})
    all_rows += nv_scored
    by_platform = {p: nv_block([r for r in all_rows if r['platform'] == p]) for p in PLATFORM_LABEL}
    for p in SCORE_EXCLUDED_PLATFORMS:
        if p in by_platform:
            by_platform[p].update({'excluded': True, 'note': SCORE_EXCLUDED_NOTE})
    by_account = {a: nv_block([r for r in all_rows if r['account_name'] == a])
                  for a in ('올인원 이엔씨', 'CFS KOREA')}
    by_month = {}
    for m in sorted({(r.get('published_at') or '')[:7] for r in all_rows if r.get('published_at')}):
        by_month[m] = nv_block([r for r in all_rows if (r.get('published_at') or '')[:7] == m])
    total_block = nv_block(all_rows)
    by_business = {b: nv_block([r for r in all_rows if r.get('business_line') == b]) for b in BUSINESS_LABELS}
    issue_list = []
    issue_total = len([r for r in all_rows if isinstance(r.get('overall_score'), (int, float))])
    for iss, n in issue_counter.most_common(20):
        issue_list.append({
            'issue': iss, 'count': n,
            'share': round(n / issue_total * 100, 1) if issue_total else 0,
            'examples': issue_examples[iss],
        })
    worst = sorted([r for r in all_rows if isinstance(r.get('overall_score'), (int, float))],
                   key=lambda r: (r['overall_score'], r.get('published_at') or ''))[:10]
    best = sorted([r for r in all_rows if isinstance(r.get('overall_score'), (int, float))],
                  key=lambda r: (-r['overall_score'], r.get('published_at') or ''))[:10]
    sum_out = {
        'meta': {
            'updated_at': NOW_ISO,
            'total_items': len(all_rows),
            'seed_items': stats['seed_sns'] + stats['seed_naver'],
            'auto_items': stats['auto_sns'] + stats['auto_naver'],
            'platforms': PLATFORM_LABEL,
            'business_lines': {b: len([r for r in all_rows if r.get('business_line') == b]) for b in BUSINESS_LABELS},
            'method': '시트 평가 보존 + 규칙 기반 자동 평가',
            'weights': {'seo': 34, 'aeo': 33, 'geo': 33},
            'grade_cut': {'green': 70, 'yellow': 45},
            'score_excluded_platforms': sorted(SCORE_EXCLUDED_PLATFORMS),
            'score_excluded_items': stats['excluded_sns'] + stats['excluded_sheet'],
            'score_excluded_note': SCORE_EXCLUDED_NOTE,
            'calibration': {'note': CALIBRATION_NOTE, 'formula': 'min(100, round(원점수 ÷ 0.7))',
                            'applies_to': 'seo · aeo · geo · overall (시트 시드 포함 전 매체)'},
        },
        'total': total_block,
        'by_account': by_account,
        'by_platform': by_platform,
        'by_business_line': by_business,
        'by_month': by_month,
        'issues': issue_list,
        'worst': worst,
        'best': best,
    }

    if args.dry_run:
        print('dry-run: 저장하지 않음')
    else:
        with open(os.path.join(REPO, 'data/sns_contents.json'), 'w', encoding='utf-8') as f:
            json.dump(sns, f, ensure_ascii=False, indent=1)
        write_sns_csv(sns_items)
        with open(os.path.join(REPO, 'data/aeo_geo_seo_naver.json'), 'w', encoding='utf-8') as f:
            json.dump(nv_out, f, ensure_ascii=False, indent=1)
        with open(os.path.join(REPO, 'data/aeo_geo_seo_summary.json'), 'w', encoding='utf-8') as f:
            json.dump(sum_out, f, ensure_ascii=False, indent=1)
        print('saved: data/sns_contents.json/.csv, data/aeo_geo_seo_naver.json, data/aeo_geo_seo_summary.json')

    if not args.quiet:
        print('counts', dict(stats))
        print('all items', len(all_rows), 'scores', {k: total_block[k] for k in ('seo', 'aeo', 'geo', 'overall')})
        print('grades', total_block['grades'])
        for a, b in by_account.items():
            print(' ', a, b)
        for p, b in by_platform.items():
            print(' ', p, b)
        print('top issues', [(i['issue'], i['count']) for i in issue_list[:10]])
        print('by_month last', list(by_month.items())[-3:])


if __name__ == '__main__':
    main()
