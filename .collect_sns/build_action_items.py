#!/usr/bin/env python3
"""① 지금 당장 실행 — 매체별 수정 목록(data/action_items.json) 생성.

입력
  data/contents.json            네이버 블로그·클립 (제목·URL·게시일·조회수·좋아요)
  data/aeo_geo_seo_naver.json   네이버 글별 AEO·GEO·SEO 점수/이슈/개선안(+시트만 있는 행)
  data/sns_contents.json        인스타·쓰레드·유튜브·티스토리·홈페이지 (점수·이슈·개선안)
  data/intelligence.json        전략 액션(E01~ 등) + 홈페이지 진단(site_audit)

출력
  data/action_items.json

우선순위 = 최근성(2026-09 이후 +40, 2026-10 이후 +10) + 저득점(90-종합)*0.8
          + 🟡 가점 12 + 🔴 가점 10 + 조회수(log) 최대 20.  매체당 상위 LIMIT 건만 담는다.
       (점수는 2026-12-01부터 기존 70점 = 100점 만점으로 환산된 척도다. 보정 90점 이상,
        즉 원점수 63점 이상으로 이미 충분한 콘텐츠는 수정 목록에서 빼고 담지 않는다.)
사용: python3 .collect_sns/build_action_items.py
"""
import json
import math
import os
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = timezone(timedelta(hours=9))
LIMIT = 60  # 매체당 담는 최대 건수
# 니치 B2B 보정(70점=100점) 척도에서 이 점수 이상은 '손볼 곳이 거의 없는' 콘텐츠로 본다.
GOOD_ENOUGH = 90

MEDIA = [
    ("blog", "네이버 블로그", "📝"),
    ("clip", "네이버 클립", "🎬"),
    ("instagram_reel", "인스타 릴스", "📱"),
    ("instagram_post", "인스타 캐러셀", "🖼"),
    ("threads", "쓰레드", "🧵"),
    ("youtube_long", "유튜브 영상", "▶️"),
    ("youtube_short", "유튜브 쇼츠", "⚡"),
    ("tistory", "티스토리", "✍️"),
    ("homepage", "홈페이지", "🏠"),
]
SITE = ("site_audit", "홈페이지 구조 진단", "🌐")

GUIDE = {
    "blog": "블로그는 검색 유입의 본진입니다. ① 제목에 [지역]+[공법] ② 첫 문단 첫 문장에 지역 ③ 글 끝 FAQ 3문항 — 이 셋만 넣어도 절반이 해결됩니다.",
    "clip": "클립은 노출은 되는데 클릭할 이유가 약합니다. 첫 3초 자막에 지역·공법, 설명란에 시공 수치 1개와 블로그 원문 링크를 붙이세요.",
    "instagram_reel": "릴스는 캡션 싸움입니다. 캡션 첫 줄에 지역+공법, 마지막 줄에 연락처·프로필 링크, 해시태그에 지역명 1~2개를 넣으세요.",
    "instagram_post": "캐러셀은 1장에 결론, 2~4장에 수치·공정, 마지막 장에 연락처. 같은 내용을 캡션에 텍스트로 다시 적어야 검색과 AI가 읽습니다.",
    "threads": "쓰레드는 짧을수록 정보가 사라집니다. 한 게시물에 지역·수치·결론 중 최소 2개를 넣고, 현장명과 사진을 붙이세요.",
    "youtube_long": "롱폼은 설명란과 자막이 검색 자산입니다. 제목·설명 첫 2줄에 지역+공법+수치, 고정댓글에 시공사례 링크를 넣으세요.",
    "youtube_short": "쇼츠는 제목과 고정댓글이 전부입니다. 제목에 지역·공법, 설명에 면적·공기, 고정댓글에 문의 링크를 넣으세요.",
    "tistory": "티스토리는 구글·AI 답변용 자산입니다. 소제목을 질문으로 바꾸고, 본문에 표(면적·공기·장비)와 출처 링크를 넣으세요.",
    "homepage": "홈페이지 포스트는 '검색해서 들어온 사람이 바로 믿는' 페이지입니다. 시공사례 카드에 공정·면적·공기를 텍스트로 적고, 글 끝에 문의 동선과 내부 링크(다른 사례·장비 페이지)를 넣으세요.",
    "site_audit": "홈페이지는 콘텐츠가 아니라 '구조'를 고칩니다. 오타·복제 블록을 먼저 지우고, 시공사례 카드에 텍스트를, 문의 전에 가격 밴드를 공개하세요.",
}

# 매체별로 먼저 볼 전략 액션(intelligence.json actions 의 id)
STRATEGY_IDS = {
    "blog": ["E01", "E02", "E03", "E04", "E05", "E06", "E09"],
    "clip": ["E01", "E02", "E05", "E06", "E08"],
    "instagram_reel": ["E02", "E06", "E08"],
    "instagram_post": ["E02", "E05", "E06"],
    "threads": ["E01", "E02", "E06"],
    "youtube_long": ["E02", "E05", "E06"],
    "youtube_short": ["E02", "E06", "E08"],
    "tistory": ["E01", "E02", "E03", "E06", "E09"],
    "homepage": ["E01", "E02", "E03", "E06", "E09"],
    "site_audit": ["A01", "A02", "A03", "A05", "A07"],
}

# 이슈 → 바로 넣을 수정 체크리스트 (라벨, 문장)
ISSUE_FIX = {
    "지역명 없음": ("지역", "제목과 첫 문단에 시공 지역(예: 화성·평택·김포)을 넣으세요."),
    "장비 모델·스펙 없음": ("스펙", "장비명(연마기·연삭기·광택기·집진기)·모델명(CFS-K520·KN86·KP-70)·입도(#)·RPM·kW·중량 같은 스펙, 또는 전국·렌탈·데모·AS 단서를 넣으세요."),
    "장비 서비스 범위 없음": ("서비스", "'전국 배송·렌탈·데모·AS' 중 하나와 서비스 범위(전국/수도권)를 본문에 넣으세요."),
    "시공 수치·스펙 없음": ("수치", "면적(평/㎡)·공기(일)·장비 모델 중 1개 이상을 본문에 넣으세요."),
    "Q&A 구조 없음": ("Q&A", "글 끝에 FAQ 3문항(비용·기간·유지관리)을 Q/A 형태로 붙이세요."),
    "질문형 제목 없음": ("제목", "질문형 소제목을 1개 이상 넣으세요(예: '콘크리트 폴리싱 비용은?')."),
    "브랜드명 없음": ("브랜드", "브랜드명(올인원 이엔씨 또는 CFS KOREA · #CFSKOREA)을 본문·해시태그에 넣으세요."),
    "원문·시공사례 링크 없음": ("링크", "글 끝에 시공사례·장비 상세 원문 링크를 1개 붙이세요."),
    "문의 CTA 없음": ("CTA", "본문 끝에 전화·상담 문의 CTA를 고정하세요."),
    "오래된 콘텐츠": ("최신성", "2년 지난 글입니다. 최근 시공 사례·수치로 업데이트하거나 새 글로 다시 쓰세요."),
    "본문 텍스트 부족": ("본문", "상황→원인→해결 순서로 3문장 이상 살을 붙이세요."),
    "서비스 키워드 없음": ("키워드", "제목·첫 문단에 서비스 키워드(콘크리트 폴리싱·바닥 연마 등)를 넣으세요."),
    "해시태그·키워드 부족": ("해시태그", "관련 해시태그 5개 이상(모델명·소모품, 또는 지역명 1~2개)을 넣으세요."),
    "첫 문단 결론 없음": ("첫 문단", "첫 문단 첫 문장에 결론(지역·공법·결과)을 쓰세요."),
}


def load(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def norm_url(u):
    if not u:
        return ""
    u = u.strip().split("#")[0].split("?")[0]
    if u.startswith("http://"):
        u = "https://" + u[7:]
    return u.rstrip("/")


BRAND = {"올인원 이엔씨": "올인원 E&C", "CFS KOREA": "CFS KOREA", "올인원E&C": "올인원 E&C"}


def brand_of(account_name):
    return BRAND.get(account_name, account_name or "공통")


def checklist_from(issues, improvement):
    out, seen = [], set()
    for iss in issues or []:
        hit = ISSUE_FIX.get(iss)
        if not hit:
            # 시트 평가의 복합 이슈(가드레일 등)는 원문을 그대로 안내로 쓴다
            for key, val in ISSUE_FIX.items():
                if key in iss:
                    hit = val
                    break
        if hit and hit[1] not in seen:
            seen.add(hit[1])
            out.append({"label": hit[0], "text": hit[1]})
    if not out and improvement:
        for part in improvement.split(" · "):
            part = part.strip()
            if part:
                out.append({"label": "수정", "text": part})
    return out


def priority(it):
    """보정 척도(70점=100점) 기준 우선순위. 점수가 낮을수록, 최근 글일수록 위로."""
    score = 0.0
    pub = it.get("published_at") or ""
    if pub >= "2026-10-01":
        score += 70
    elif pub >= "2026-09-01":
        score += 55
    elif pub >= "2026-06-01":
        score += 25
    ov = it.get("overall")
    if ov is not None:
        score += max(0.0, GOOD_ENOUGH - ov) * 0.8
        if ov < 70:
            score += 12  # 🟡 — 개선 여지가 큼
        if ov < 45:
            score += 10  # 🔴
    views = it.get("views")
    if views:
        score += min(18.0, math.log10(views + 1) * 6)
    if (it.get("score_source") or it.get("source") or "").startswith("시트"):
        score += 3  # 손으로 평가된 건은 우선 확인
    return round(score, 2)


def main():
    contents = load("contents.json")
    naver = load("aeo_geo_seo_naver.json")
    sns = load("sns_contents.json")
    intel = load("intelligence.json")

    scores = {}
    for url, v in naver["items"].items():
        scores[norm_url(url)] = v
    for row in naver.get("sheet_only", []):
        u = norm_url(row.get("url"))
        if u and u not in scores and row.get("overall_score") is not None:
            scores[u] = {
                "seo_score": row.get("seo_score"),
                "aeo_score": row.get("aeo_score"),
                "geo_score": row.get("geo_score"),
                "overall_score": row.get("overall_score"),
                "grade": row.get("grade"),
                "issues": row.get("issues") or [],
                "improvement": row.get("improvement") or "",
                "source": row.get("source") or "시트 평가(보존)",
                "business_line": None,
            }

    items = []
    skipped = {"good": 0}

    def add(**kw):
        s = scores.get(norm_url(kw.get("url")), {})
        issues = kw.get("issues") or s.get("issues") or []
        improvement = kw.get("improvement") or s.get("improvement") or ""
        it = {
            "id": kw.get("item_key") or norm_url(kw.get("url")),
            "media": kw["media"],
            "title": (kw.get("title") or "(제목 없음)").strip(),
            "url": kw.get("url") or "",
            "published_at": (kw.get("published_at") or "")[:10],
            "brand": brand_of(kw.get("account_name")),
            "account_name": kw.get("account_name"),
            "category": kw.get("category") or None,
            "views": kw.get("views"),
            "likes": kw.get("likes"),
            "seo": kw.get("seo", s.get("seo_score")),
            "aeo": kw.get("aeo", s.get("aeo_score")),
            "geo": kw.get("geo", s.get("geo_score")),
            "overall": kw.get("overall", s.get("overall_score")),
            "grade": kw.get("grade", s.get("grade")),
            "issues": issues,
            "improvement": improvement,
            "checklist": checklist_from(issues, improvement),
            "score_source": kw.get("score_source") or s.get("source") or "미평가",
        }
        it["priority"] = priority(it)
        # 보정 90점 이상(원점수 63점↑)은 "이미 충분"으로 보고 수정 목록에서 뺀다.
        if it.get("overall") is not None and it["overall"] >= GOOD_ENOUGH:
            skipped["good"] += 1
            return
        items.append(it)

    # 네이버 블로그·클립
    for c in contents.get("items", []):
        if c.get("platform") not in ("blog", "clip"):
            continue
        if not c.get("url"):
            continue
        add(media=c["platform"], title=c.get("title"), url=c.get("url"),
            published_at=c.get("published_at"), account_name=c.get("account_name"),
            category=c.get("category"), views=c.get("views"), likes=c.get("likes"))

    # SNS
    for c in sns.get("items", []):
        p = c.get("platform")
        if p not in dict((m[0], m[1]) for m in MEDIA):
            continue
        if not c.get("url"):
            continue
        add(media=p, title=c.get("title"), url=c.get("url"),
            published_at=c.get("published_at"), account_name=c.get("account_name"),
            category=c.get("category"), views=c.get("views"), likes=c.get("likes"),
            seo=c.get("seo_score"), aeo=c.get("aeo_score"), geo=c.get("geo_score"),
            overall=c.get("overall_score"), grade=c.get("aeo_geo_seo_grade"),
            issues=c.get("aeo_geo_seo_issues"), improvement=c.get("aeo_geo_seo_improvement"),
            score_source=c.get("aeo_geo_seo_source"),
            # 홈페이지 시공사례·CFS 포스팅은 목록 URL을 공유해 URL을 id로 쓸 수 없다.
            item_key=(c.get("id") if p == "homepage" else None))

    # 홈페이지 진단 → 사이트 진단 항목
    site_items = []
    for key, label in (("allinone", "올인원 E&C"), ("cfs", "CFS KOREA")):
        b = intel.get("site_audit", {}).get(key) or {}
        url = "https://allinone-enc.com/" if key == "allinone" else "https://www.cfskorea.co.kr/"
        for i, f in enumerate(b.get("findings", [])):
            site_url = f.get("evidence") or url
            fix = f.get("fix") or ""
            site_items.append({
                "id": norm_url(site_url) + "|" + b.get("label", key) + "|" + (f.get("area") or str(i)),
                "media": "site_audit",
                "title": f"[{b.get('label','')}] {f.get('area','')} — {f.get('finding','')}",
                "url": site_url,
                "published_at": "",
                "brand": label,
                "account_name": label,
                "category": f.get("area"),
                "views": None, "likes": None,
                "seo": None, "aeo": None, "geo": None, "overall": None,
                "grade": {"치명": "🔴", "중요": "🟡", "보통": "🔵"}.get(f.get("severity"), "🟡"),
                "issues": [f.get("severity", ""), f.get("area", "")],
                "improvement": fix,
                "checklist": [{"label": "수정", "text": p.strip()} for p in fix.replace("·", "·\n").split("\n") if p.strip()],
                "score_source": "사이트 진단",
                "severity": f.get("severity"),
            })
    sev_rank = {"치명": 0, "중요": 1, "보통": 2}
    site_items.sort(key=lambda x: sev_rank.get(x.get("severity"), 3))
    for it in site_items:
        it["priority"] = 100 - sev_rank.get(it.get("severity"), 3)

    media_out = []
    for key, label, icon in MEDIA + [SITE]:
        bucket = site_items if key == "site_audit" else [i for i in items if i["media"] == key]
        if key != "site_audit":
            bucket.sort(key=lambda x: (-x["priority"], x["published_at"] or ""), reverse=False)
        total = len(bucket)
        shown = bucket[:LIMIT]
        media_out.append({
            "key": key,
            "label": label,
            "icon": icon,
            "guide": GUIDE[key],
            "strategy_ids": STRATEGY_IDS[key],
            "count": total,
            "items": shown,
        })

    actions = []
    for a in intel.get("actions", []):
        actions.append({k: a.get(k) for k in ("id", "urgency", "owner", "title", "why", "how", "impact", "effort")})

    out = {
        "meta": {
            "generated_at": datetime.now(KST).isoformat(timespec="seconds"),
            "source": "data/contents.json + data/aeo_geo_seo_naver.json + data/sns_contents.json + data/intelligence.json",
            "method": "우선순위 = 최근성(2026-09 이후 가점, 2026-10 이후 최대) + 저득점(90-종합) + 🟡·🔴 가점 + 조회수(log) · 매체당 상위 %d건 · 보정 %d점 이상은 제외" % (LIMIT, GOOD_ENOUGH),
            "score_scale": "니치 B2B 키워드 보정 기준 (기존 70% 달성 = 100% 만점 환산)",
            "excluded_good": skipped["good"],
            "review_key": "id (= 콘텐츠 URL, 사이트 진단은 URL|사이트|항목)",
            "limit_per_media": LIMIT,
            "total_items": sum(m["count"] for m in media_out),
        },
        "strategy": actions,
        "media": media_out,
    }
    path = os.path.join(ROOT, "data", "action_items.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", path)
    for m in media_out:
        print(" ", m["label"], m["count"], "건 (담은", len(m["items"]), ")")


if __name__ == "__main__":
    main()
