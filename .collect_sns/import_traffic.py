#!/usr/bin/env python3
"""홈페이지(아임웹) 유입분석 → data/traffic.json

소스: downloads/tracker_sheet.xlsx 의 '유입분석' 탭
      (올인원E&C 1~46행 · CFS KOREA 48~92행, 아임웹 자체 분석 화면에서 받은 수치)
출력: data/traffic.json  (브랜드 → 월 → 방문/채널그룹/Top10/입력폼 문의)

규칙
- 월 키는 반드시 YYYY-MM. 시트에서 날짜셀(datetime)과 문자열('2026-11 (~26일)')이 섞여 있어 둘 다 정규화한다.
- '(~26일)' 같은 기준일 표기는 월 키에서 떼어 period_note 로 보존한다.
- 빈칸은 0이 아니라 null (페이지뷰 미집계 등 '모름').
- 브랜드 키는 대시보드와 동일하게 '올인원 이엔씨'(#2563eb) / 'CFS KOREA'(#ea580c).

사용: python3 .collect_sns/import_traffic.py [xlsx 경로]
"""
import datetime
import json
import os
import re
import sys

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BASE)
DEFAULT_XLSX = os.path.join(os.path.dirname(REPO), 'downloads', 'tracker_sheet.xlsx')
OUT = os.path.join(REPO, 'data', 'traffic.json')
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST).isoformat(timespec='seconds')

BRAND_META = {
    '올인원 이엔씨': {'color': '#2563eb', 'sheet_label': '올인원E&C', 'site': 'allinonepolishing.imweb.me'},
    'CFS KOREA': {'color': '#ea580c', 'sheet_label': 'CFS KOREA', 'site': 'cfskorea.co.kr'},
}
CHANNEL_ORDER = ['검색엔진', '직접방문', '유튜브', '네이버블로그', '인스타그램', '기타', '합계']


def cell_str(v):
    if v is None:
        return ''
    if isinstance(v, datetime.datetime):
        return v.strftime('%Y-%m-%d')
    return str(v).strip()


def num(v):
    """숫자만 통과, 그 외(빈칸·'-')는 None."""
    if v is None or v == '' or v == '-':
        return None
    if isinstance(v, (int, float)):
        return int(round(v))
    try:
        return int(round(float(str(v).replace(',', '').strip())))
    except Exception:
        return None


def norm_month(v):
    """(YYYY-MM, period_note) — '2026-11 (~26일)' → ('2026-11', '~26일')"""
    if isinstance(v, datetime.datetime):
        return f'{v.year:04d}-{v.month:02d}', None
    s = cell_str(v)
    m = re.match(r'^(\d{4})\s*[-./년]\s*(\d{1,2})', s)
    if not m:
        return None, None
    key = f'{int(m.group(1)):04d}-{int(m.group(2)):02d}'
    rest = s[m.end():].strip()
    note = None
    if rest:
        inner = re.search(r'[\(（](.+?)[\)）]', rest)
        note = (inner.group(1) if inner else rest).strip() or None
    return key, note


def brand_of(title):
    """브랜드는 제목 앞부분으로만 판단한다. (뒤에 'CFS KOREA 제외' 같은 설명이 붙음)"""
    head = title.split('유입분석')[0].upper()
    return 'CFS KOREA' if 'CFS' in head else '올인원 이엔씨'


def load_rows(xlsx):
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    ws = wb['유입분석']
    rows = []
    for r in range(1, ws.max_row + 1):
        rows.append([ws.cell(r, c).value for c in range(1, ws.max_column + 1)])
    return rows


def split_blocks(rows):
    """유입분석 탭을 브랜드 블록으로 나눈다(각 블록 첫 행이 '... 유입분석 (아임웹 · ...)')."""
    starts = [i for i, r in enumerate(rows) if '유입분석' in cell_str(r[0]) and '아임웹' in cell_str(r[0])]
    blocks = []
    for n, s in enumerate(starts):
        e = starts[n + 1] if n + 1 < len(starts) else len(rows)
        blocks.append((brand_of(cell_str(rows[s][0])), cell_str(rows[s][0]), rows[s:e]))
    return blocks


def sections(block):
    """블록 안의 '1. ...' 같은 번호 섹션을 [(제목, 헤더행, 데이터행들)] 로."""
    out = []
    cur = None
    for r in block:
        a = cell_str(r[0])
        m = re.match(r'^\d+\.\s*(.+)$', a)
        if m:
            if cur:
                out.append(cur)
            cur = {'title': m.group(1).strip(), 'header': None, 'rows': []}
            continue
        if cur is None:
            continue
        if cur['header'] is None:
            if any(cell_str(c) for c in r):
                cur['header'] = [cell_str(c) for c in r]
            continue
        if not any(v is not None and cell_str(v) != '' for v in r):
            if cur['rows']:
                out.append(cur)
                cur = None
            continue
        cur['rows'].append(r)
    if cur:
        out.append(cur)
    return out


def parse_block(brand, title, block):
    secs = sections(block)
    months = {}
    brand_notes = []
    intro = cell_str(block[1][0]) if len(block) > 1 else ''

    for sec in secs:
        t = sec['title']
        if '참고' in t:
            # 참고 섹션은 헤더 행이 없어 첫 문구가 header 로 잡힌다.
            head_txt = cell_str((sec['header'] or [''])[0])
            if head_txt and not head_txt.startswith('월'):
                brand_notes.append(head_txt)
            for r in sec['rows']:
                txt = cell_str(r[0])
                if txt:
                    brand_notes.append(txt)
            continue
        header = sec['header'] or []
        if '방문' in t and '요약' in t:
            for r in sec['rows']:
                key, pnote = norm_month(r[0])
                if not key:
                    continue
                m = months.setdefault(key, {})
                m['period_note'] = pnote
                m['visit_note'] = cell_str(r[3]) or None
                m['visitors'] = num(r[1])
                m['pageviews'] = num(r[2])
        elif '채널그룹' in t:
            for r in sec['rows']:
                key, pnote = norm_month(r[0])
                if not key:
                    continue
                m = months.setdefault(key, {})
                if pnote and not m.get('period_note'):
                    m['period_note'] = pnote
                groups = {}
                for i, name in enumerate(header[1:], start=1):
                    if not name:
                        continue
                    groups[name] = num(r[i])
                m['channel_groups'] = groups
                m['channel_total'] = groups.get('합계')
                m['channel_sum_check'] = sum(v for k, v in groups.items() if k != '합계' and isinstance(v, int))
        elif 'Top' in t or 'top' in t.lower():
            for r in sec['rows']:
                key, pnote = norm_month(r[0])
                if not key:
                    continue
                m = months.setdefault(key, {})
                m.setdefault('top_channels', []).append({
                    'rank': num(r[1]), 'channel': cell_str(r[2]),
                    'clicks': num(r[3]), 'category': cell_str(r[4]),
                })
        elif '문의' in t:
            fields = [h for h in header[1:] if h and h != '합계']
            for r in sec['rows']:
                key, pnote = norm_month(r[0])
                if not key:
                    continue
                m = months.setdefault(key, {})
                if pnote and not m.get('period_note'):
                    m['period_note'] = pnote
                vals = {name: num(r[i]) for i, name in enumerate(header[1:], start=1) if name}
                total = vals.pop('합계', None)
                if total is None:
                    total = sum(v for v in vals.values() if isinstance(v, int))
                m['inquiries'] = {'fields': vals, 'total': total}

    for key, m in months.items():
        m.setdefault('visitors', None)
        m.setdefault('pageviews', None)
        m.setdefault('visit_note', None)
        m.setdefault('period_note', None)
        m.setdefault('channel_groups', {n: None for n in CHANNEL_ORDER})
        m.setdefault('channel_total', None)
        m.setdefault('top_channels', [])
        m.setdefault('inquiries', {'fields': {}, 'total': None})
        m['top_channels'].sort(key=lambda x: (x['rank'] is None, x['rank']))
        m['inquiries']['fields'] = m['inquiries'].get('fields', {})

    meta = BRAND_META[brand]
    return {
        'brand': brand,
        'sheet_title': title,
        'intro': intro,
        'site': meta['site'],
        'sheet_label': meta['sheet_label'],
        'color': meta['color'],
        'notes': brand_notes,
        'months': dict(sorted(months.items())),
    }


def main():
    xlsx = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_XLSX
    rows = load_rows(xlsx)
    brands = {}
    for brand, title, block in split_blocks(rows):
        brands[brand] = parse_block(brand, title, block)
    if not brands:
        raise SystemExit('유입분석 탭에서 브랜드 블록을 찾지 못했습니다.')

    all_months = sorted({k for b in brands.values() for k in b['months']})
    counts = {k: {m: b['months'][m] for m in b['months']} for k, b in brands.items()}

    data = {
        'schema': 1,
        'meta': {
            'generated_at': NOW,
            'source': {'file': os.path.relpath(xlsx, os.path.dirname(REPO)), 'sheet': '유입분석'},
            'title': '홈페이지(아임웹) 유입분석 — 올인원 이엔씨 · CFS KOREA',
            'brands': {k: {'color': v['color'], 'site': v['site'], 'sheet_label': v['sheet_label']} for k, v in brands.items()},
            'months': all_months,
            'month_labels': {m: f'{m[:4]}년 {int(m[5:7])}월' for m in all_months},
            'notes': {k: v['notes'] for k, v in brands.items()},
            'method': [
                "아임웹 자체 분석(유입 경로 분석) 기준 수치이며, 구글애널리틱스·네이버 애널리틱스와는 집계 방식이 달라 숫자가 다를 수 있습니다.",
                "월 키는 YYYY-MM으로 정규화하고, '(~26일)'·'(~30일)' 같은 기준일 표기는 period_note에 보존했습니다.",
                "빈칸은 0이 아니라 null(미집계·모름)입니다. 올인원 이엔씨 2026-10 페이지뷰가 그 예입니다.",
                "입력폼 문의는 테스트 제출을 제외한 실제 문의 건수입니다.",
            ],
        },
        'brands': brands,
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')

    for brand, b in brands.items():
        print(f'[{brand}] {len(b["months"])}개월 · {", ".join(b["months"].keys()) or "없음"} · 참고 {len(b["notes"])}건')
        for m, v in b['months'].items():
            print(f'   {m} 방문 {v["visitors"]} · PV {v["pageviews"]} · 채널 {v["channel_total"]}'
                  f' · Top{v["top_channels"].__len__()} · 문의 {v["inquiries"]["total"]}'
                  f' · {v["period_note"] or v["visit_note"] or ""}')
    print('저장:', OUT, os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
