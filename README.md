# 올인원 이엔씨 · CFS KOREA · 전체 콘텐츠 트래커 (2021~2026)

두 개의 네이버 계정 — 올인원 이엔씨(`kyk123146`)와 CFS KOREA / 씨에프에스코리아(`kyk123159`) — 의 **네이버 블로그 전체 글**과 **네이버 클립 전체 영상**을 한곳에 모은 정적 사이트 + 데이터셋입니다. 2026-10~11월만 담던 이전 버전을 **첫 글부터 오늘(2026-11-30)까지 전체 기간**으로 넓혔습니다.

- 대시보드: `index.html` (별도 빌드 없음, 정적 파일만으로 동작)
- 수집 시점: **2026-11-30 10:50 KST**
- 수집 결과 (총 **1,102건**)

| 계정 | 블로그 | 클립 | 합계 | 조회수(확인분) | 공감·좋아요 | 댓글 |
|---|---|---|---|---|---|---|
| 올인원 이엔씨 (`kyk123146`) | 785 | 43 | 828 | 13,286 (102건) | 57,824 | 27,848 |
| CFS KOREA (`kyk123159`) | 251 | 23 | 274 | 19,602 (23건) | 48,457 | 25,067 |
| **합계** | **1,036** | **66** | **1,102** | **32,888 (125건)** | **106,281** | **52,915** |

- 기간: **2021-02-05 ~ 2026-11-27** (올인원 이엔씨 첫 글 2021-02-05, CFS KOREA 첫 글 2024-04-02)
- 비공개·임시저장 글은 제외했습니다(공개 글 기준).

## 폴더 구조

```
naver-content-tracker/
├── index.html          # 대시보드 (contents.json + sns_contents.json + traffic.json fetch · 월별 리포트 + 홈페이지 유입분석)
├── sns.html            # 전 매체 트래커 (네이버·인스타·쓰레드·유튜브·티스토리·홈페이지 9종, contents.json + sns_contents.json + aeo_geo_seo_naver.json)
├── strategy.html       # 브랜드 전략·경쟁사·업계 인텔리전스 (data/intelligence.json + contents.json)
├── data/
│   ├── contents.json   # 전체 데이터 (메타 + 요약 + items, 두 계정 통합)
│   ├── blog.json       # 블로그만 (두 계정)
│   ├── clips.json      # 클립만 (두 계정)
│   ├── contents.csv    # 엑셀/구글시트용 CSV (UTF-8 BOM)
│   ├── sns_contents.json # 전 매체(인스타·쓰레드·유튜브·티스토리·홈페이지) 통합 데이터 (schema 3.2)
│   ├── sns_contents.csv  # SNS CSV (UTF-8 BOM, 12컬럼 + 평가 7컬럼)
│   ├── traffic.json    # 홈페이지(아임웹) 유입분석 — 브랜드별 월 방문·페이지뷰·채널그룹·Top10·입력폼 문의
│   ├── intelligence.json # 전략 페이지 데이터 (액션·키워드·경쟁사·트렌드·사이트 진단)
│   ├── action_items.json # ① 지금 당장 실행 — 매체별 수정 대상(우선순위·이슈·수정안·체크리스트)
│   ├── review_status.json # 피클 검토 확정 상태 (verified / needs_fix) — 비어 있으면 전부 미검토
│   └── review_status.example.json # review_status.json 작성 예시(2건)
└── README.md
```

## 엔드포인트

GitHub Pages 기준:

| 파일 | URL |
|---|---|
| 대시보드 | `https://allinoneenc-oss.github.io/naver-content-tracket/` |
| 전체 JSON | `https://allinoneenc-oss.github.io/naver-content-tracket/data/contents.json` |
| 전체 CSV | `https://allinoneenc-oss.github.io/naver-content-tracket/data/contents.csv` |
| 블로그 JSON | `https://allinoneenc-oss.github.io/naver-content-tracket/data/blog.json` |
| 클립 JSON | `https://allinoneenc-oss.github.io/naver-content-tracket/data/clips.json` |
| 전략 페이지 | `https://allinoneenc-oss.github.io/naver-content-tracket/strategy.html` |
| SNS 대시보드 | `https://allinoneenc-oss.github.io/naver-content-tracket/sns.html` |
| SNS JSON | `https://allinoneenc-oss.github.io/naver-content-tracket/data/sns_contents.json` |
| SNS CSV | `https://allinoneenc-oss.github.io/naver-content-tracket/data/sns_contents.csv` |
| 유입분석 JSON | `https://allinoneenc-oss.github.io/naver-content-tracket/data/traffic.json` |
| 네이버 AEO/GEO/SEO | `https://allinoneenc-oss.github.io/naver-content-tracket/data/aeo_geo_seo_naver.json` |
| 매체별 수정 목록 JSON | `https://allinoneenc-oss.github.io/naver-content-tracket/data/action_items.json` |
| 검토 확정 상태 JSON | `https://allinoneenc-oss.github.io/naver-content-tracket/data/review_status.json` |

## 홈페이지 유입분석 (`data/traffic.json`)

아임웹 자체 분석(유입 경로 분석)에서 내려받은 시트 `유입분석` 탭을 파싱한 값입니다. 2026-10부터 제공됩니다.

- 생성: `python3 .collect_sns/import_traffic.py [xlsx 경로]` (기본 `../downloads/tracker_sheet.xlsx`)
- 구조: `brands[브랜드].months[YYYY-MM]` = 방문자·페이지뷰·채널그룹(클릭)·Top10·입력폼 문의. 빈칸은 0이 아니라 `null`.
- 월 키는 `YYYY-MM`으로 정규화하고, `(~26일)`·`(~30일)` 같은 기준일 표기는 `period_note`에 보존합니다.
- 월별 리포트(`index.html`)의 **📊 홈페이지 유입분석**은 페이지 **맨 아래에 접힌 토글**로 있습니다(기본 닫힘). 필요할 때만 펼쳐 선택한 달의 값을 두 브랜드로 비교합니다(전월 대비 증감·기준일 안내 포함). 데이터가 없는 달은 안내 문구를 보여줍니다.

## 홈페이지 게시물 (`platform: "homepage"`)

구글 시트 **홈페이지** 탭(`홈페이지!A1:Z200`)에 등록된 아임웹 게시물 전체를 `data/sns_contents.json`에 `platform: "homepage"`로 함께 담습니다.

- 수집: `python3 .collect_sns/homepage/collect_homepage.py` → `.collect_sns/homepage/homepage_posts.json` (시트를 못 읽으면 이전 수집분 유지)
- 구성: 올인원 이엔씨 시공사례 60건 + 블로그 포스트 34건, CFS KOREA 포스팅 27건 = 121건(2026-12-01 기준). 라벨은 `홈페이지`.
- 시트 컬럼: 브랜드·게시일·상태·콘텐츠 표지·콘텐츠 주제·콘텐츠 링크·핵심 키워드·타깃·조회수·공유·저장·댓글·인사이트. 빈 칸은 0이 아니라 `null`(모름)입니다.
- 시공사례·CFS 포스팅은 개별 글이 아니라 목록 URL(`/portfolio`, `/post`)로만 등록되어 있어 `url`이 같습니다. 그래서 `id`는 개별 글 번호(`idx=`)가 있으면 그것을, 없으면 `hw-portfolio-<해시>`처럼 만듭니다.
- AEO·GEO·SEO는 시트 `AEO_GEO_SEO평가` 탭의 홈페이지 121행을 **URL이 아니라 (브랜드·게시일·제목)으로 매칭**해 그대로 보존합니다(`score_aeo_geo_seo.py`의 `_homepage_seed_index`).

## 시트 연동 버튼

`index.html`·`sns.html` 상단 툴바에서 바로 쓸 수 있습니다.

- **📊 구글 시트 열기** — 마스터 시트(1Fj8SYpqvZ…)를 새 탭으로 엽니다.
- **📥 현재 화면 CSV 다운로드** — 지금 보고 있는 월/필터 결과를 UTF-8 BOM CSV로 내립니다(계정·매체·게시일·제목·조회·좋아요·댓글·공유·SEO/AEO/GEO/종합%·등급·개선방안·URL).
- **📋 시트 붙여넣기 복사** — 같은 결과를 탭(TSV) 구분으로 클립보드에 복사합니다. 구글 시트에서 `Ctrl+V`로 바로 붙습니다.

Claude 등에 붙여넣을 때는 `data/contents.json` 주소 하나면 됩니다(요약 통계까지 들어 있음). 1,102건 전체라 파일이 약 1.7MB입니다. 최근 글만 필요하면 `published_at`으로 잘라 쓰면 됩니다.

## 전략 페이지 (`strategy.html`)

같은 저장소의 별도 페이지로, 상단 내비게이션(`📊 콘텐츠 트래커` ↔ `🧭 브랜드 전략·시장 분석`)으로 오갑니다.

- 데이터는 전부 `data/intelligence.json`에서 옵니다: `actions`(실행 항목 20개), `keywords`(10개, `match` 배열로 contents.json과 대조), `competitors.items`(13곳), `trends`(10건), `site_audit`, `channel_plan`, `glossary`, `panel_market`.
- **`panel_market.business_model`**: 테라조 패널 사업 모델(제조·유통 전담, 직접 시공 없음)과 콘텐츠 카피 규칙·키워드별 처리 방식. 패널 탭 맨 위와 두 번째 섹션에서 표로 렌더링합니다.
- **`panel_market.panel_competitors`**: 국내 테라조 패널 제조·유통 경쟁사 11곳(업체명·구분·확인된 제품/규격·콘텐츠 채널 URL·콘텐츠 방식·강점·빈틈·우리가 가져올 것). 패널 탭 4번 섹션에 카드로, 경쟁사 탭 상단에 표로 렌더링합니다. `keyword_substitutes`(검색어를 잠식하는 대체재)와 `content_plan`(이 조사로 할 콘텐츠 5개)도 함께 들어 있습니다. 새 조사 때 이 블록만 바꾸면 화면이 그대로 갱신됩니다.
- 경쟁사 조사 원칙: 확인한 URL·규격·인증만 넣고, 확인되지 않은 값은 비워 둡니다(추정 금지).
- 키워드별 '전체 콘텐츠' 건수와 KPI는 `data/contents.json`을 실시간으로 읽어 계산합니다(키워드 추가 시 `match` 동의어만 채우면 됨). 이제 2021년 글까지 대조합니다.
- '왜 이 10개인가'의 '이미 이기는 축 / 비어 있는 축'도 데이터에서 자동 계산합니다.
- 내용을 고칠 때는 `intelligence.json`만 수정하면 페이지 코드는 건드릴 필요가 없습니다. `meta.updated_at`도 함께 갱신하세요.

### ① 지금 당장 실행 — 매체별 수정 목록 (2026-11-30 개편)

탭을 매체별로 나누고, 콘텐츠 한 건마다 ‘무엇이 부족한지 → 무엇을 넣을지’를 펼쳐 보는 화면입니다.

- 구성: `전체` + `네이버 블로그`·`네이버 클립`·`인스타 릴스`·`인스타 캐러셀`·`유튜브 영상`·`유튜브 쇼츠`·`티스토리`·`홈페이지`·`홈페이지 구조 진단` 9개 매체. 쓰레드는 AEO·GEO·SEO 평가 제외라 2026-12-02부터 이 수정 목록·매체 탭에서 뺐습니다(대시보드에서 조회수·기본 반응·발행 건수만 측정).
- 목록 순서 = 최근 글(2026-10~11 우대) + 점수 낮은 글 + 조회수 높은 글. 매체당 상위 60건을 담고, 화면은 12건씩 보여주며 `더 보기`로 펼칩니다.
- 생성: `python3 .collect_sns/build_action_items.py` → `data/action_items.json`(약 470KB). 입력은 `contents.json` + `aeo_geo_seo_naver.json` + `sns_contents.json` + `intelligence.json`이라 평가·수집이 갱신되면 같이 다시 만들면 됩니다.
- `intelligence.json`의 전략 액션 29개(E01~E09 · A01~A07 · B01~B07 · C01~C06)는 화면 위 `🧭 전략 요약` 접이식과 매체별 상단 `이 매체에서 먼저 할 일` 칩으로 남겨 두었습니다.

### 수정 → 검토 워크플로

| 상태 | 화면 표기 | 어디에 저장되나 |
|---|---|---|
| 미착수 | ⬜ 수정 필요 | — |
| 사용자가 체크 | 🟡 수정됨 · 검토 대기 | 브라우저 `localStorage` `strategy-review-v1`(사람·기기별) |
| 피클 검토 통과 | ✅ 수정완료 · 검토완료 (체크 잠금, 초록 배지) | `data/review_status.json` → `status: "verified"` |
| 피클이 보완 요구 | 🟠 보완 필요 | `data/review_status.json` → `status: "needs_fix"` |

검토 대기 항목이 1건 이상이면 상단 **🔍 선택한 수정 건 피클에게 검토 요청하기 (N건)** 버튼이 켜지고, 누르면 아래 형식이 클립보드에 복사됩니다(복사 후 채팅에 붙여넣기).

```
[수정 검토 요청] 3건 · 2026-11-30
네이버 블로그 | 글 제목 | https://blog.naver.com/...
인스타 릴스 | 릴스 제목 | https://www.instagram.com/reel/...
```

**`data/review_status.json` 스키마** — 키는 `action_items.json`의 항목 `id`(콘텐츠는 URL, 사이트 진단은 `URL|사이트|항목`), 값은 아래 필드입니다.

```jsonc
{
  "items": {
    "https://blog.naver.com/kyk123146/224429169848": {
      "status": "verified",          // "verified"(검토완료) | "needs_fix"(보완 필요)
      "reviewed_at": "2026-12-01",  // 검토일 (YYYY-MM-DD)
      "reviewer": "피클",
      "score_before": 47,            // 선택 · 수정 전 종합 점수
      "score_after": 78,             // 선택 · 수정 후 재평가 점수
      "note": "제목·첫 문단에 평택 추가, 면적 1,200평 반영 확인. FAQ 3문항 추가됨."
    }
  },
  "updated_at": "2026-11-30T15:10:00+09:00"
}
```

- 검토 절차: 복사된 목록의 URL을 실제로 열어 수정 반영을 확인 → 점수를 다시 매기고 → `review_status.json`에 항목을 추가 → `main`·`gh-pages`에 커밋·푸시. 새로고침하면 해당 행이 ✅로 잠깁니다.
- `needs_fix`는 체크가 풀리지 않습니다. 다시 고친 뒤 사용자가 체크하면 🟡 검토 대기로 돌아가 재검토를 요청할 수 있습니다.
- 예시는 `data/review_status.example.json`(실제 항목 2건) 참고. `items`가 빈 `{ "items": {}, "updated_at": "..." }`가 초기 상태입니다.

## 데이터 스키마 (schema_version 3.1)

### `contents.json`

```jsonc
{
  "meta": {
    "updated_at": "2026-11-30T10:50:00+09:00",
    "period": { "start": "2021-02-05", "end": "2026-11-27", "label": "전체 기간 (2021-02-05 ~ 2026-11-27)" },
    "accounts": [                       // 계정 목록 (2개)
      {
        "account_id": "kyk123146",
        "account_name": "올인원 이엔씨",
        "blog": { "id": "kyk123146", "name": "올인원 이엔씨", "url": "...", "total_posts_all_time": 785 },
        "clip": { "handle": "@allinone_enc", "name": "올인원 이엔씨", "url": "...", "total_clips_all_time": 43, "followers": 498, "following": 676 }
      },
      {
        "account_id": "kyk123159",
        "account_name": "CFS KOREA",
        "blog": { "id": "kyk123159", "name": "CFS KOREA (씨에프에스코리아)", "url": "...", "total_posts_all_time": 251 },
        "clip": { "handle": "cfs_korea_", "name": "씨에프에스코리아", "url": "...", "total_clips_all_time": 23, "followers": 493, "following": 471 }
      }
    ],
    "account": { ... },                 // 예전 단일 계정(kyk123146) 블록 — 하위 호환용으로 유지
    "summary": {
      "total": { "count": 1102, "views": 68053, "likes": 106281, "shares": 73, "comments": 52915, "views_known": 376, "shares_known": 1036 },
      "total_shares": 73,                                       // 공유수 합계 (블로그 글만)
      "by_platform": { "blog": {...}, "clip": {...} },      // 각 블록에 views_known·shares·shares_known 포함
      "by_year": { "2021": {...}, "2022": {...}, ... },      // 게시 연도별
      "by_month": { "2021-02": {...}, ... },                 // 게시 월별 (전체)
      "by_month_platform": { "2021-02": { "blog": {...}, "clip": {...} }, ... },
      "by_account": {                   // 계정별 요약 (+ by_platform, by_year 포함)
        "kyk123146": { "account_id": "kyk123146", "account_name": "올인원 이엔씨", "count": 828, "views": 13286, "views_known": 102, "likes": 57824, "shares": 54, "total_shares": 54, "comments": 27848, "by_platform": {...}, "by_year": {...} },
        "kyk123159": { ... }
      },
      "by_account_month":    { "kyk123146": { "2026-10": {...}, ... }, "kyk123159": {...} },
      "by_account_year":     { "kyk123146": { "2022": {...}, ... }, "kyk123159": {...} },
      "by_account_platform": { "kyk123146": { "blog": {...}, "clip": {...} }, "kyk123159": {...} }
    },
    "schema_version": "3.1",
    "ai_briefing_citations": {          // 채널(블로그) 단위 AI 브리핑 인용수. 글별로 나뉘지 않습니다.
      "kyk123146": {
        "blog": {
          "cumulative": 16000, "cumulative_display": "1.6만",
          "current_month": 2400, "current_month_display": "2.4천", "current_month_label": "11월",
          "two_months_ago": 2900, "two_months_ago_display": "2.9천", "two_months_ago_label": "9월",
          "two_months_ago_note": "11월 대상자 선정 기준",
          "observed_at": "2026-11-30T11:24:00+09:00",
          "scope": "channel", "source": "...", "note": "..."
        },
        "clip": null                   // 클립은 네이버가 인용수를 제공하지 않음
      },
      "kyk123159": { "blog": {...}, "clip": null }
    },
    "notes": ["..."]
  },
  "items": [
    {
      "platform": "blog",              // "blog" | "clip"
      "id": "224484438867",            // 블로그 logNo / 클립 mediaId
      "account_id": "kyk123159",       // "kyk123146" | "kyk123159"
      "account_name": "CFS KOREA",
      "title": "콘크리트 연마 실패 원인 1순위, ...",
      "content": "본문 요약 또는 클립 캡션",
      "category": "그라인딩패드",        // 클립은 "클립"
      "published_at": "2026-11-20",    // YYYY-MM-DD (게시일)
      "published_at_full": "2026-11-20T10:24:59+09:00",
      "url": "https://blog.naver.com/kyk123159/224484438867",
      "views": 18,                     // 조회수. 블로그는 오래된 글에서 null (아래 '지표 수집 기준' 참고)
      "likes": 35,                     // 블로그 공감 / 클립 좋아요
      "shares": 2,                     // 공유(스크랩) 수. 블로그만 숫자, 클립은 null (네이버 미제공)
      "comments": 7,
      "duration": null,                // 클립만 "01:10"
      "duration_seconds": null,        // 클립만 70
      "collected_at": "2026-11-30T10:50:00+09:00",
      "source": "수집 경로 설명",
      "note": "조회수 미수집 사유 등. 없으면 null"
    }
  ]
}
```

> `meta` 의 내용은 최상위에도 한 번 더 펼쳐 두었습니다(`updated_at`, `period`, `accounts`, `account`, `summary`, `ai_briefing_citations`). `meta.summary` 와 `summary` 는 같은 값입니다.
> `account_id` / `account_name` 은 **모든 item 에 반드시** 들어 있습니다. 이 두 필드로 계정을 구분합니다.
> **조회수가 `null` 인 항목이 있습니다.** 0이 아니라 '모름'입니다. 합계를 낼 때는 `views_known`(값이 있는 건수)과 함께 보세요.
> **`shares`(공유수)는 클립에서 항상 `null`** 입니다. 네이버 클립이 공유 수치를 제공하지 않아 0으로 채우지 않았습니다. 블로그 글은 네이버가 0을 포함한 실제 값을 주므로 0도 유효값입니다.

### `contents.csv`

컬럼: `platform,id,account_id,account_name,title,category,published_at,url,views,likes,shares,comments,duration,content,collected_at,note`
인코딩: **UTF-8 with BOM**(엑셀에서 한글 깨짐 없음), 구분자 쉼표, 값에 쉼표·줄바꿈이 있으면 따옴표로 감쌈.

### `blog.json` / `clips.json`

`{ "updated_at", "period", "accounts", "summary", "items": [...] }` 형태로, `items` 에 해당 플랫폼만 들어 있습니다(두 계정 모두 포함). `accounts` 각 계정 블록에는 그 계정의 `ai_briefing_citations` 가 붙습니다.

## 지표 수집 기준 (중요)

| 지표 | 출처 | 비고 |
|---|---|---|
| 블로그 목록·제목·카테고리·요약 | `m.blog.naver.com/api/blogs/{blogId}/post-list` (10건 단위 전체 페이지 순회) | 공개 글이면 로그인 없이 1,036건 전부 |
| 블로그 공감(좋아요)·공유·댓글 수 | 위 API의 `sympathyCnt`·`shareCnt`·`commentCnt` | 글마다 값 있음. 2024년 글은 공감 200~300·댓글 150~200대가 많음(서로이웃 활동 영향으로 보임) |
| 블로그 글별 누적 조회수 | 로그인한 블로그 소유자 화면의 블로그 홈 **전체보기 글 목록 `조회수` 컬럼**(30줄 보기, 9페이지) | **네이버가 소유자에게만 노출**합니다(2026-11-30 확인). CFS KOREA는 251건 전부(2021~2026, 2025·2024년 글까지 값 노출) 수집, 올인원 이엔씨는 최근 1년 59건만 수집했고 나머지 726건은 `views: null` |
| AI 브리핑 인용수 | 로그인한 소유자 화면의 블로그 홈 프로필 ⓘ ‘AI 브리핑 인용수’ 패널 (`blog.naver.com/{id}`) | **채널(블로그) 단위·본인에게만 공개**. 네이버는 2026년 1월부터 집계해 매일 갱신하고 `1.6만`·`2.4천`처럼 반올림해 보여줍니다. 그래서 화면 표기 문자열과 환산 추정값을 함께 저장합니다(`cumulative_display` / `cumulative`). 클립 채널은 인용수를 제공하지 않습니다(`clip: null`) |
| 클립 조회수·좋아요·댓글·재생시간 | `creatorhub-api.naver.com` 클립 피드 API | 66건 전부. 오래된 클립은 네이버가 좋아요·댓글을 0으로 표시하는 경우가 있음(원본 유지) |
| 클립 게시일 | 같은 API의 `publishedTime` | 분 단위까지 정확 |

네이버는 조회수와 공감수의 집계 기준이 달라, 공감수가 조회수보다 크게 표시되는 글도 있습니다(예: CFS KOREA 2026-11-20 글). 원본 값 그대로 기록했습니다.

블로그 글별 조회수는 소유자 로그인 상태에서 블로그 홈 **전체보기 → 30줄 보기** 목록의 `조회수` 컬럼으로 받습니다. CFS KOREA는 9페이지(252행)를 끝까지 넘겨 251건 전부를 채웠고, 올인원 이엔씨는 아직 최근 1년 59건만 들어 있습니다(나머지 726건은 `views: null`). 올인원도 같은 방법으로 27페이지를 넘기면 채울 수 있습니다.

## 대시보드 기능 (`index.html` — 2026-11-30 월별 리포트로 개편)

- **보고 월 선택**: 상단 드롭다운/‹ › 로 월 전환(기본값 = 데이터가 있는 최신 월, 예: 2026-11). 주소에 `?month=2026-11`로 공유 가능.
- **선택한 달 KPI 7개**: 발행 콘텐츠 · 총 조회수 · 반응 합계 · **AEO · GEO · SEO · 종합 적합도(%)** — 전월 대비 증감 표시
- **이 달 브랜드 성과**: 올인원 이엔씨 vs CFS KOREA 카드(조회·좋아요·댓글·반응 + 적합도 바), 성과 비교 표(발행·네이버/인스타/유튜브/쓰레드/티스토리/홈페이지·조회·좋아요·댓글·공유·반응), 적합도 비교 표(AEO/GEO/SEO/종합/등급 분포)
- **이 달 매체별 성과**: 매체별 발행·조회 막대 + 매체별 AEO/GEO/SEO 표
- **최근 12개월 추이**: 발행 막대(브랜드 적층) + AEO/GEO/SEO 평균 선 그래프(SVG) + 월별 표
- **이 달 개선 과제**: 가장 많이 빠진 항목 Top 5(누르면 목록 필터), **이 달 콘텐츠**: AEO/GEO/SEO/종합 배지 + 등급 + ‘개선안’ 펼침(이슈·수정 제안)
- 데이터 URL 6종(contents·sns_contents JSON/CSV, aeo_geo_seo_naver·summary JSON) 복사 버튼
- 이전의 전체 기간(2021~2026) 혼재 뷰·AI 브리핑 인용수 표는 메인에서 빼고, 인용수는 `strategy.html` 상단에 그대로 있습니다.

## 배포 (GitHub Pages)

- 저장소: <https://github.com/allinoneenc-oss/naver-content-tracket>
- 사이트: <https://allinoneenc-oss.github.io/naver-content-tracket/>
- Pages 는 **`gh-pages` 브랜치 루트(`/`)** 에서 배포됩니다. (Pickle 의 GitHub 연결 권한으로는 Pages 설정 API 의 소스 변경이 403 으로 막혀, `gh-pages` 브랜치 푸시로 Pages 가 켜진 상태입니다. 소스를 `main` 으로 바꾸려면 저장소 Settings → Pages 에서 직접 변경하면 됩니다.)
- 내용을 갱신할 때는 두 브랜치를 함께 올려 주세요:

```bash
git add -A && git commit -m "update"
git push origin main
git push origin main:gh-pages
```

## 로컬 실행

```bash
cd naver-content-tracker
python3 -m http.server 8000
# http://localhost:8000
```

`index.html` 을 파일로 직접 열면 브라우저 보안 정책 때문에 `fetch` 가 막혀 데이터가 보이지 않습니다. 반드시 로컬 서버로 열어 주세요.

## SNS 트래커 (`sns.html` + `data/sns_contents.json`) — 2026-11-30 추가

인스타그램·쓰레드·유튜브·티스토리·홈페이지를 같은 스키마(schema 3.2)로 모은 두 번째 데이터셋입니다. 네이버 파일(`index.html`, `strategy.html`, `data/contents.*`, `data/blog.json`, `data/clips.json`, `data/intelligence.json`)은 건드리지 않았습니다.

- 대시보드: `sns.html` (**전 매체 9종**: 네이버 블로그·클립 + 인스타 릴스·캐러셀 + 쓰레드 + 유튜브 영상·쇼츠 + 티스토리 + 홈페이지) — `sns_contents.json`에 더해 `data/contents.json`·`data/aeo_geo_seo_naver.json`도 읽어 네이버를 함께 보여줍니다. 파일 자체는 SNS 전용 스키마 그대로입니다.
- `index.html` 상단에는 네이버 + SNS를 합친 **전 매체 통합 브랜드 비교**(브랜드 카드·매체별 차트·월별 추이)와 **전 매체 콘텐츠 목록**(매체/브랜드/연도 필터)이 있습니다.
- 수집 시점: **2026-11-30** · 총 **261건**

| 브랜드 | 인스타 릴스 | 인스타 캐러셀 | 쓰레드 | 유튜브 영상 | 유튜브 쇼츠 | 티스토리 | 합계 |
|---|---|---|---|---|---|---|---|
| 올인원 이엔씨 | 46 | 6 | 31 | 18 | 58 | 10 | 169 |
| CFS KOREA | 29 | 6 | 15 | 9 | 29 | 4 | 92 |
| **합계** | **75** | **12** | **46** | **27** | **87** | **14** | **261** |

채널: 인스타 `@all_in_one_enc`(1,070 팔로워·게시물 507) · `@cfs_korea_`(129) / 쓰레드 `@all_in_one_enc`(31건)·`@cfs_korea_`(15건) / 유튜브 `@all_in_one_enc`(76개·조회 855,152) · `@CFSKOREA`(38개·조회 28,754) / 티스토리 `allinoneenc.tistory.com`(14편, 두 브랜드 공용)

### 수집 방법과 한계

| 매체 | 방법 | 비고 |
|---|---|---|
| 유튜브 | 채널 동영상·Shorts 탭 + innertube `next` (비로그인, KST 기준 게시일) | 제목·게시일·조회수·좋아요 수집. 댓글 수는 댓글 첫 페이지(최대 20개) 기준 |
| 인스타그램 | 시트 시드 84건(인사이트 조회수·공유·저장·댓글) + 공개 페이지 보강(좋아요·댓글·실제 게시일·캡션) + 비로그인 피드 추가 수집 | **비로그인은 프로필 피드가 일부만 노출되고(계정별 24~36건), 릴스 조회수·저장·공유가 보이지 않습니다.** 그래서 조회수·저장·공유는 시트 값, 나머지는 공개 페이지 값 |
| 쓰레드 | 프로필 페이지를 Googlebot UA로 받아 서버가 렌더한 JSON에서 게시물 추출 + 게시물 페이지로 댓글 확인(`.collect_sns/threads/collect_threads.py`) · 시트 `쓰레드` 탭 시드와 병합 | **비로그인은 최신 15건까지만 노출되고 그 아래는 로그인 벽입니다.** 좋아요·댓글·리포스트는 공개 화면 최신값, **조회수는 비로그인 화면에 없어 시트 값이 없으면 null(모름)**. 목록에 없는 계정 글은 시트 시드 27건이 그대로 남습니다 |
| 티스토리 | sitemap + 글 페이지(JSON-LD) | 제목·게시일·요약 수집. **조회수·댓글은 티스토리가 비로그인에 노출하지 않아 시트 값**(일부만 값 있음 → 나머지 null) |
| 홈페이지(아임웹) | 구글 시트 `홈페이지` 탭 전체를 `gog sheets get`으로 읽어 정규화(`.collect_sns/homepage/collect_homepage.py`) | 게시물·게시일·조회수는 시트(아임웹 관리자 집계) 값. **좋아요는 시트에 없어 null(모름)**. 시공사례·CFS 포스팅은 목록 URL만 있어 글별 링크가 따로 없다 |

- 값이 없으면 0이 아니라 `null`(화면에서는 `–`)입니다. 합계 옆 `확인 N건`이 실제 값이 있는 건수입니다.
- 인스타 시트의 게시일과 실제 게시일이 다른 건이 있어 `published_at`은 공개 페이지 기준, 시트 게시일은 `seed_date`(JSON)에 보존했습니다.
- `sns_contents.csv`는 12컬럼(`account_name,platform,published_at,title,category,business_line,url,views,likes,comments,shares,summary`) 뒤에 평가 7컬럼(`seo_score,aeo_score,geo_score,overall_score,aeo_geo_seo_grade,aeo_geo_seo_issues,aeo_geo_seo_improvement`)이 붙은 19컬럼입니다. `saves`·`keywords`·`source`·`note` 등은 JSON에만 있습니다.
- **사업 부문 `business_line`**: 모든 콘텐츠를 `패널` / `CFS장비` / `시공` 셋으로 나눕니다. 패널 키워드(테라조 패널·올플로·써모플렉스·건식 패널)가 제목·카테고리에 있으면 `패널`, CFS KOREA 계정 글이면 `CFS장비`, 나머지(올인원 시공·현장·일반)는 `시공`입니다. 분류 함수는 `.collect_sns/business_line.py` 하나이고 `build_sns.py`·`score_aeo_geo_seo.py`가 매 실행마다 다시 채웁니다(JSON·CSV·`aeo_geo_seo_naver.json` 저장). 화면(`index.html`·`sns.html`)에도 같은 규칙의 fallback 분류가 있어, 값이 없으면 제목·카테고리·계정으로 그 자리에서 분류합니다.
- 수집 스크립트: `.collect_sns/` — `youtube/collect_channel.py`(채널 전체), `instagram/enrich_seed.py`(시드 보강), `instagram/fetch_posts.py`(공개 피드), `threads/collect_threads.py`(쓰레드 공개 게시물), `tistory/collect_tistory.py`, `homepage/collect_homepage.py`(홈페이지 시트), `build_sns.py`(병합·집계·CSV), `score_aeo_geo_seo.py`(AEO/GEO/SEO 평가), `import_traffic.py`(아임웹 유입분석 → traffic.json)

## AEO · GEO · SEO 평가 — 2026-11-30 추가

전 매체 콘텐츠를 0~100점으로 평가하고 항목별 등급·이슈·수정 제안을 붙입니다.

| 파일 | 내용 |
|---|---|
| `.collect_sns/aeo_geo_seo_seed.json` | 시트 `AEO_GEO_SEO평가` 197행을 그대로 뽑아 둔 시드(채널·브랜드·게시일·주제·링크·SEO/AEO/GEO/종합·등급·이슈·수정 제안) |
| `.collect_sns/score_aeo_geo_seo.py` | 평가 엔진. `--import-xlsx <xlsx>`로 시드 재생성, `--dry-run`으로 분포 확인 |
| `data/sns_contents.json` | 각 항목에 `seo_score, aeo_score, geo_score, overall_score, aeo_geo_seo_grade, aeo_geo_seo_issues, aeo_geo_seo_improvement, aeo_geo_seo_source` 추가. 쓰레드는 이 값들이 모두 null(`aeo_geo_seo_excluded: true`). `meta.summary`·`summary.by_month`에 `aeo_geo_seo` 평균 블록(쓰레드 제외) |
| `data/sns_contents.csv` | 위 7개 컬럼 추가(18컬럼) |
| `data/aeo_geo_seo_naver.json` | 네이버 `contents.json` **URL별** 점수·이슈·개선안(`items`) + 월별/브랜드별/매체별 평균(`by_month`, `summary`) + 시트에만 있는 121행(`sheet_only`: 홈페이지) |
| `data/aeo_geo_seo_summary.json` | 전 매체 진단 요약: 브랜드/매체/월 평균, 이슈 집계(건수·비율·예시), 상·하위 콘텐츠 |

### 평가 방법

- **시트 평가 보존**: 시트 197행 중 AEO·GEO·SEO 평가 대상 170건(릴스9·캐러셀3·유튜브9·블로그13·클립11·티스토리4·홈페이지121)은 점수·등급·이슈·수정 제안을 **재평가하지 않고 그대로** 씁니다(시트의 쓰레드 27행은 2026-12-02 삭제 — 쓰레드 평가 제외). 홈페이지 121행은 목록 URL을 공유해서 URL이 아니라 (브랜드·게시일·제목)으로 매칭합니다. `sheet_only`는 빈 배열입니다.
- **쓰레드 평가 제외(2026-12-02)**: 쓰레드는 `SCORE_EXCLUDED_PLATFORMS = {'threads'}`로 AEO·GEO·SEO 채점 대상에서 뺐습니다. `seo_score·aeo_score·geo_score·overall_score = null`, `aeo_geo_seo_excluded = true`, `aeo_geo_seo_source = '평가 제외 · 조회수 전용 …'`으로 남기고, 평균·등급 합산(`score_block`)과 매체별 요약(`by_platform.threads.aeo_geo_seo`는 `excluded: true`), `action_items.json`, 키워드 커버리지에서 모두 빠집니다. 대시보드에는 **발행 건수·조회수·기본 반응**만 표시하고 적합도 칸은 `제외`로 보입니다.
- **자동 평가(규칙 기반 v2)**: 나머지 항목은 제목·요약·카테고리·해시태그·수치·Q&A 구조·링크·CTA를 규칙으로 채점하며, **사업 부문에 따라 기준을 나눕니다.**
  - **시공·패널**: SEO = 서비스 키워드·**지역명**·시공 수치·본문량, AEO = 질문형 제목·Q&A·첫 문단 결론, GEO = **지역 정보**·사실 수치·시공 경험 등
  - **CFS장비(장비·패드·약품·렌탈 지식형)**: 지역·평수 대신 장비 근거로 채점 — SEO = 장비명(`연마기·연삭기·광택기·집진기·연마패드`)·모델명(`CFS-K520·KN86·KP-70`)·스펙(`입도 #·RPM·kW·mm·kg`)·소모품·약품명, GEO = **서비스 범위(`전국·수도권` + `렌탈·데모·AS·출장·배송·설치`)**. 장비 글에는 '지역명 없음' 감점이 붙지 않습니다.
  - **브랜드 표기**: `CFS KOREA`·`CFSKOREA`·`CFS코리아`·`씨에프에스(코리아)`를 모두 정식 표기로 인정(모델명의 `CFS`만 있으면 부분 인정).
  - AEO는 공통: 질문형 제목, Q&A/FAQ 마커, 목록 구조, 첫 문단 결론, 소제목, 문장 길이, 브랜드+서비스+지역/수치 동시 등장
  - **종합 = SEO 34% + AEO 33% + GEO 33%**, 등급 **🟢 70↑ / 🟡 45~69 / 🔴 45↓**
- **척도 보정(2026-12-01)**: 우리 키워드가 시공·장비·패널 같은 뾰족한 B2B 니치라 일반 대형 키워드 100점 척도에서는 구조적으로 낮게 나옵니다. 그래서 **기존 70점 달성 = 100점 만점**으로 환산해 표기합니다 — `min(100, round(원점수 ÷ 0.7))`을 `seo`·`aeo`·`geo`에 각각 적용하고, 종합은 환산값에 같은 가중치(34/33/33)로 다시 냅니다. 등급 경계(70/45)는 그대로입니다. 시트 시드 점수도 같은 방식으로 환산하며, 원점수는 `aeo_geo_seo_raw`(네이버는 `raw`)에 남깁니다. `build_action_items.py`의 우선순위·제외 기준(보정 90점 이상은 수정 목록에서 제외)도 이 척도를 씁니다.
- **구글 시트 동기화(2026-12-01)**: 시트 `AEO_GEO_SEO평가` 탭의 F~J열(SEO·AEO·GEO·종합·등급)도 대시보드와 같은 값으로 맞춰 두었습니다(M1에 보정 기준 안내). 시트를 다시 시드로 뽑을 때는 `--import-xlsx`를 쓰며, M1 안내문이 있으면 `seed.meta.calibrated=true`가 되어 이중 환산하지 않습니다.
- **측정 불가 처리**: 네이버 글은 수집 본문이 260자(티스토리·유튜브 설명 400자)로 잘려 있어, 글 끝의 해시태그·CTA·링크·연락처는 점수 분모에서 제외했습니다(없다고 단정하지 않음).
- **자동 실행**: `build_sns.py`가 빌드 끝에 `score_aeo_geo_seo.py`를 호출하고(끄려면 `SKIP_AEO_SCORE=1`), `run_daily.sh`는 [7/8] 단계에서 평가를 돌린 뒤 요약을 출력합니다.

### 화면 반영

- `index.html`: 선택한 달의 **AEO·GEO·SEO·종합 %** 를 브랜드·매체·콘텐츠 단위로 표시, 12개월 추이에 세 지표 선 그래프.
- `sns.html`: 콘텐츠 목록에 SEO/AEO/GEO/종합 배지 + ‘개선안’ 펼침(이슈·수정 제안), 매체별·브랜드별 평균 적합도 차트와 12개월 적합도 추이, 등급 필터.
- `strategy.html`: ‘지금 당장 실행’에 평가 기반 액션 E01~E09 추가(체크박스로 진행 관리), **⑥ AEO·GEO·SEO 진단** 탭에서 브랜드/매체 평균·이슈 순위·상하위 콘텐츠 확인.
