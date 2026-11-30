#!/usr/bin/env python3
"""쓰레드 수집분을 구글시트 '쓰레드' 탭 행(12열)으로 변환한다.

시트 '쓰레드' 탭 헤더(실측):
  게시일 | 상태 | 콘텐츠 표지 | 콘텐츠 주제 | 콘텐츠 링크 | 핵심 키워드 | 타깃 |
  조회수 | 공유 | 저장 | 댓글 | 인사이트
브랜드·좋아요 열이 없어 브랜드와 좋아요는 인사이트 열 앞머리에 적는다.
"""
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))

# 콘텐츠 주제 / 타깃은 글 내용을 보고 사람이 붙인 요약(시트 기존 행과 같은 방식)
TOPIC = {
    'Df6EJ0tjlO_': ('계정 첫 게시물 — 바닥 고민 댓글 유도형', '데이터 트랙'),
    'Df60Q5NjxgR': ('CFS-1000 무선 리모컨 연마기(100m)', '비주얼 트랙'),
    'Df8o-E0iW2C': ('KN86 리모컨 연마기 시연(작업폭 830mm)', '비주얼 트랙'),
    'Df9ZC3nDjw6': ('렌탈·구매 병행 사장님 500평 시공 후기', '비주얼 트랙'),
    'Df_NwJtilNm': ('연마·철거 자동화(혼자 작업)', '데이터 트랙'),
    'Df_93Z1CQTA': ('1만평 이상 현장용 더블 그라인더(연삭헤드 8개)', '데이터 트랙'),
    'DgByhgtCbjN': ('에폭시 철거 장비 렌탈', '비주얼 트랙'),
    'DgCirOzAl08': ('제품 해외 진출 소식', '데이터 트랙'),
    'DgEXWEcAksZ': ('자동 연마 시연 영상', '비주얼 트랙'),
    'DgEoHmBD5SK': ('리모컨 연마 시공팀 피드백', '데이터 트랙'),
    'DgFHfFOCg5A': ('분진 낀 현장 사진 AI 오해 해명', '비주얼 트랙'),
    'DgJn0WHEe_A': ('자동화 연마기로 공기 1일·인건비 2인 절감', '데이터 트랙'),
    'DgMhOcrgpUT': ('협소한 학교 현장 K-320 시공후기', '비주얼 트랙'),
    'DgO_H07jS5F': ('부산 가게 바닥 KP-70 광택기 시공후기', '비주얼 트랙'),
    'DgRq3HkAuJ-': ('정부지원사업비로 연마기·광택기 동시 렌탈', '데이터 트랙'),
    'DgOqhm6ihxS': ('테라조 타설 장인 듀오 — 건물 전체 인테리어', '비주얼 트랙'),
    'DgRPVYQkwZP': ('바닥시공 후 인테리어 공기 단축(보양·마감)', '데이터 트랙'),
    'DgTtPFuAA_Z': ('어떤 바닥 시공인지 맞춰보세요 퀴즈형', '비주얼 트랙'),
    'DgWY6JIjdu3': ('미장 실력 자부심형', '데이터 트랙'),
}
NOTE = {
    'Df6EJ0tjlO_': '개시 직후 댓글 7건 — 질문형 훅이 초기 반응을 만듦',
    'DgO_H07jS5F': '이 계정 최다 좋아요(6)·댓글 2 — 고객 후기형이 반응 좋음',
    'DgCirOzAl08': '해외 진출 소식에 축하 댓글 2건',
    'DgJn0WHEe_A': '절감 수치(1일·2인) 제시형',
    'DgRq3HkAuJ-': '정부지원사업비 렌탈 소재 — 문의 유도',
}


def rows_for(handle_file, brand, account_label):
    d = json.load(open(os.path.join(BASE, handle_file), encoding='utf-8'))
    out = []
    for r in d['items']:
        code = r['code']
        topic, track = TOPIC.get(code, ((r['text'] or '').split('\n')[0][:40], '비주얼 트랙'))
        insight = f"[{brand}] 좋아요 {r['likes']} · 리포스트 {r['reposts']} · 조회수는 비로그인 화면 미공개"
        if NOTE.get(code):
            insight += '. ' + NOTE[code]
        out.append([
            r['published_at'], '발행', r['url'], topic, r['url'],
            r['tag'] or '(태그없음)', track,
            '', str(r['reposts'] if r['reposts'] is not None else ''), '',
            str(r['comments'] if r['comments'] is not None else ''),
            insight,
        ])
    return out


if __name__ == '__main__':
    rows = rows_for('cfs_threads.json', 'CFS KOREA', '@cfs_korea_')
    only = sys.argv[1] if len(sys.argv) > 1 else 'cfs'
    if only == 'all':
        aio = [r for r in rows_for('aio_threads.json', '올인원 이엔씨', '@all_in_one_enc')
               if r[0] >= '2026-11-27']  # 시트에 없는 신규 4건만
        rows = sorted(rows + aio, key=lambda r: r[0])
    json.dump(rows, open(os.path.join(BASE, 'sheet_rows.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(rows), '행')
    for r in rows:
        print(r[0], '|', r[3], '|', r[11][:60])
