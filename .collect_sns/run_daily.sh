#!/usr/bin/env bash
# SNS 트래커 일일 갱신 (셸에서 돌릴 수 있는 부분만)
# 사용:  bash .collect_sns/run_daily.sh
#  - 유튜브 두 채널 전체 재수집(제목·게시일·조회수·좋아요·댓글)
#  - 티스토리 전체 글 재수집(제목·게시일·요약)
#  - 쓰레드 두 계정(@all_in_one_enc, @cfs_korea_) 공개 게시물 재수집
#    (좋아요·댓글·리포스트. 조회수는 비로그인 화면에 없어 null)
#  - 홈페이지: 구글 시트 '홈페이지' 탭 전체 재수집(게시물·조회수). 실패하면 이전 수집분 유지
#  - 인스타그램: 시드(seed_ig_enriched.json) 유지 + 공개 추가분(posts_raw.json) 유지
#  - data/sns_contents.json · data/sns_contents.csv 재빌드
# 인스타 비로그인 수집은 브라우저(사람 손)로만 가능해 이 스크립트에 넣지 않았다.
# 새 시트 시드가 오면 instagram/enrich_seed.py → instagram/fetch_posts.py 순서로 갱신한다.
set -euo pipefail
cd "$(dirname "$0")"
echo "[1/11] YouTube @all_in_one_enc"
python3 youtube/collect_channel.py @all_in_one_enc youtube/aio_yt.json > /tmp/sns_aio.log 2>&1 || { echo "  실패 — /tmp/sns_aio.log"; exit 1; }
echo "[2/11] YouTube @CFSKOREA"
python3 youtube/collect_channel.py @CFSKOREA youtube/cfs_yt.json > /tmp/sns_cfs.log 2>&1 || { echo "  실패 — /tmp/sns_cfs.log"; exit 1; }
echo "[3/11] Tistory"
python3 tistory/collect_tistory.py > /tmp/sns_tt.log 2>&1 || { echo "  실패 — /tmp/sns_tt.log"; exit 1; }
# 쓰레드는 실패해도 이전 수집분(threads/*.json)으로 빌드를 계속한다.
echo "[4/11] Threads @all_in_one_enc"
python3 threads/collect_threads.py all_in_one_enc aio_threads.json > /tmp/sns_th_aio.log 2>&1 || echo "  실패 — /tmp/sns_th_aio.log (이전 수집분 유지)"
echo "[5/11] Threads @cfs_korea_"
python3 threads/collect_threads.py cfs_korea_ cfs_threads.json > /tmp/sns_th_cfs.log 2>&1 || echo "  실패 — /tmp/sns_th_cfs.log (이전 수집분 유지)"
# 홈페이지는 구글 시트 '홈페이지' 탭이 원본이다. 읽지 못하면 이전 수집분을 그대로 쓴다.
echo "[6/11] 홈페이지(구글 시트 · 홈페이지 탭)"
python3 homepage/collect_homepage.py > /tmp/sns_hw.log 2>&1 || echo "  실패 — /tmp/sns_hw.log (이전 수집분 유지)"
echo "[7/11] Build data"
SKIP_AEO_SCORE=1 python3 build_sns.py
echo "[8/11] AEO/GEO/SEO 평가 (시트 평가 보존 + 미평가분 자동 평가)"
python3 score_aeo_geo_seo.py --quiet
echo "[9/11] 매체별 수정 목록(action_items.json) 재생성"
python3 build_action_items.py > /tmp/sns_actions.log 2>&1 || echo "  실패 — /tmp/sns_actions.log (기존 action_items.json 유지)"
echo "[10/11] 평가 요약"
python3 - <<'PY'
import json
s=json.load(open('../data/aeo_geo_seo_summary.json'))
t=s['total']
print('  전 매체', t['scored'], '건 · SEO', t['seo'], '· AEO', t['aeo'], '· GEO', t['geo'], '· 종합', t['overall'], '· 등급', t['grades'])
th=(s.get('by_platform') or {}).get('threads') or {}
print('  쓰레드는 평가 제외(점수 합산 안 함) · 조회수·기본 반응·발행 건수만 집계:', th.get('note'))
hw=(s.get('by_platform') or {}).get('homepage') or {}
print('  홈페이지', hw.get('scored'), '건 · SEO', hw.get('seo'), '· AEO', hw.get('aeo'), '· GEO', hw.get('geo'), '· 종합', hw.get('overall'))
PY
echo "[11/11] 수집 원본 ↔ 빌드 결과 대조(신규 콘텐츠 누락 확인)"
if ! python3 check_data.py; then
  echo "  ✖ 수집 원본에 있는 신규 콘텐츠가 data/*.json에 빠졌습니다. 위 목록을 확인하고 빌드를 다시 돌리세요."
  exit 1
fi
echo "완료: data/sns_contents.json / data/sns_contents.csv / data/aeo_geo_seo_naver.json / data/aeo_geo_seo_summary.json / data/action_items.json"
echo "배포: cd .. && git add -A && git commit -m 'chore(sns): 일일 갱신' && git push origin main && git push origin main:gh-pages"
