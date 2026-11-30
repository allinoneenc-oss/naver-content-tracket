#!/usr/bin/env bash
# SNS 트래커 일일 갱신 (셸에서 돌릴 수 있는 부분만)
# 사용:  bash .collect_sns/run_daily.sh
#  - 유튜브 두 채널 전체 재수집(제목·게시일·조회수·좋아요·댓글)
#  - 티스토리 전체 글 재수집(제목·게시일·요약)
#  - 쓰레드 두 계정(@all_in_one_enc, @cfs_korea_) 공개 게시물 재수집
#    (좋아요·댓글·리포스트. 조회수는 비로그인 화면에 없어 null)
#  - 인스타그램: 시드(seed_ig_enriched.json) 유지 + 공개 추가분(posts_raw.json) 유지
#  - data/sns_contents.json · data/sns_contents.csv 재빌드
# 인스타 비로그인 수집은 브라우저(사람 손)로만 가능해 이 스크립트에 넣지 않았다.
# 새 시트 시드가 오면 instagram/enrich_seed.py → instagram/fetch_posts.py 순서로 갱신한다.
set -euo pipefail
cd "$(dirname "$0")"
echo "[1/9] YouTube @all_in_one_enc"
python3 youtube/collect_channel.py @all_in_one_enc youtube/aio_yt.json > /tmp/sns_aio.log 2>&1 || { echo "  실패 — /tmp/sns_aio.log"; exit 1; }
echo "[2/9] YouTube @CFSKOREA"
python3 youtube/collect_channel.py @CFSKOREA youtube/cfs_yt.json > /tmp/sns_cfs.log 2>&1 || { echo "  실패 — /tmp/sns_cfs.log"; exit 1; }
echo "[3/9] Tistory"
python3 tistory/collect_tistory.py > /tmp/sns_tt.log 2>&1 || { echo "  실패 — /tmp/sns_tt.log"; exit 1; }
# 쓰레드는 실패해도 이전 수집분(threads/*.json)으로 빌드를 계속한다.
echo "[4/9] Threads @all_in_one_enc"
python3 threads/collect_threads.py all_in_one_enc aio_threads.json > /tmp/sns_th_aio.log 2>&1 || echo "  실패 — /tmp/sns_th_aio.log (이전 수집분 유지)"
echo "[5/9] Threads @cfs_korea_"
python3 threads/collect_threads.py cfs_korea_ cfs_threads.json > /tmp/sns_th_cfs.log 2>&1 || echo "  실패 — /tmp/sns_th_cfs.log (이전 수집분 유지)"
echo "[6/9] Build data"
SKIP_AEO_SCORE=1 python3 build_sns.py
echo "[7/9] AEO/GEO/SEO 평가 (시트 평가 보존 + 미평가분 자동 평가)"
python3 score_aeo_geo_seo.py --quiet
echo "[8/9] 매체별 수정 목록(action_items.json) 재생성"
python3 build_action_items.py > /tmp/sns_actions.log 2>&1 || echo "  실패 — /tmp/sns_actions.log (기존 action_items.json 유지)"
echo "[9/9] 평가 요약"
python3 - <<'PY'
import json
s=json.load(open('../data/aeo_geo_seo_summary.json'))
t=s['total']
print('  전 매체', t['scored'], '건 · SEO', t['seo'], '· AEO', t['aeo'], '· GEO', t['geo'], '· 종합', t['overall'], '· 등급', t['grades'])
PY
echo "완료: data/sns_contents.json / data/sns_contents.csv / data/aeo_geo_seo_naver.json / data/aeo_geo_seo_summary.json / data/action_items.json"
echo "배포: cd .. && git add -A && git commit -m 'chore(sns): 일일 갱신' && git push origin main && git push origin main:gh-pages"
