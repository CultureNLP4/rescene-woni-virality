# results

## 공통 표기

- **구분 / 영상**
  - A1–A5: 원이 개인·예능
  - B1–B5: 음악
  - C1–C5: 외부·광고
  - `A 전체` 등은 집단 합계
- **95%CI**: 비율의 Wilson 95% 신뢰구간이다. 비율비에서는 로그 신뢰구간이다.
- **p(Holm)**: 같은 표 안의 여러 검정에 Holm 보정을 적용한 p값이다.
- **text_norm**: 정규화된 댓글 원문이다.

## H1 — 신규 이용자 표현 (`rescene_analysis.py h1`)

| 파일 | 내용 |
|---|---|
| `h1_by_video.csv` | 영상·집단별 신규 이용자 표현 비율과 7개 유형별 건수 |
| `h1_test.csv` | A와 B 비교. 댓글 단위(카이제곱, 비율비)와 영상 단위(Mann-Whitney) |
| `h1_by_type.csv` | 유형별 A/B 비율비와 검정 결과 |
| `h1_examples.csv` | 유형별 예시 댓글. `정답여부(O/X)` 열은 수동 검토용으로 비어 있음 |

## H2 — 관심 확장 패턴 (`rescene_analysis.py h2`)

| 파일 | 내용 |
|---|---|
| `h2_patterns.csv` | 원이 언급 댓글의 패턴별 건수(개인만, 개인+그룹, 개인+음악, 개인+그룹+음악)와 확장 비율 |
| `h2_examples.csv` | 패턴별 예시 댓글 |

## H3 — 바이럴 전후 비교 (`rescene_analysis.py h3`)

| 파일 | 내용 |
|---|---|
| `h3_before_after_20260502.csv` | 기본 결과. 기준일 2026-05-02, 전체 기간을 전후로 나눠 비교 |
| `h3_before_after_20260502_w90.csv` | 같은 기준일에서 앞뒤 90일만 비교 |
| `h3_before_after_20260522.csv` | 기준일 2026-05-22(A5 공개일), 전체 기간 |
| `h3_before_after_20260522_w90.csv` | 기준일 2026-05-22, 앞뒤 90일 |
| `h3_weekly_counts.csv` | 영상별 주간 댓글 수(월요일 시작, KST). 기준일 판단 근거 |

- 비교 대상은 바이럴 이전에 공개된 B2, B3, B5와 그 합계다.
- 지표는 신규 이용자 표현, 원이·리센느·음악 언급, 원이+그룹/음악 확장, 감성 4종이다.

## H4 — 광고 영상의 언급 (`rescene_analysis.py h4`)

| 파일 | 내용 |
|---|---|
| `h4_mentions.csv` | 영상별 원이·리센느 언급 비율. C 영상은 이벤트 참여 댓글을 뺀 수치 |
| `h4_woni_examples.csv` | C 영상에서 원이를 언급한 예시 댓글 |
| `h4_excluded_events.csv` | 이벤트 참여 댓글로 판단해 제외한 C 영상 댓글 |

## 감성 분류 (`sentiment_analysis.py summarize`)

| 파일 | 내용 |
|---|---|
| `sentiment_labels.csv` | 댓글별 감성 라벨(긍정/부정/중립/혼합)과 근거 인용(`evidence`) |
| `sentiment_by_video.csv` | 영상·집단별 감성 비율 |

- B2, B3, B5는 전체 댓글을 분류했고, 나머지 영상은 영상별 무작위 300건을 분류했다.
- 분류 모델은 gpt-6.2-sol이며 zero-shot 방식이다. 사람이 검증한 라벨은 없다.
- 원본 응답 로그는 `data/sentiment/llm_raw.jsonl`에 있다.

## 광고 시청 표현 분류 (`sentiment_analysis.py ad-summarize`)

| 파일 | 내용 |
|---|---|
| `h4_viewing_by_video.csv` | C 영상별 의도적 시청·반복 시청 표현 비율 (이벤트 참여 댓글 제외), 해당 댓글 중 원이·리센느 언급 비율 |
| `h4_viewing_review.csv` | 의도적·반복 시청으로 분류된 댓글 전체. `검토(O/X)` 열은 수동 검토용으로 비어 있음 |

- C 영상 전체 댓글을 분류한 뒤(`ad-run`) 생성된다. 시험 분류 결과는 `data/ad_viewing/test_sample.csv`에 있다.
- 이벤트 참여 판단은 LLM의 event 항목과 H4의 이벤트 정규식 중 하나라도 해당하면 제외한다.

## 그래프 (`visualization/make_figures.py`)

`visualization/` 폴더의 PNG 8개는 위 CSV로 그린 발표용 그래프다.

| 파일 | 내용 |
|---|---|
| `01_weekly_comments.png` | 주별 댓글 수 |
| `02_h1_rate_by_video.png` | 영상별 신규 이용자 표현 비율 |
| `03_h1_type_ratio.png` | 신규 이용자 표현 유형별 비율비 (A/B) |
| `04_h2_patterns.png` | 원이 언급 댓글의 관심 확장 패턴 |
| `05_h3_before_after.png` | 바이럴 기준일 전후 지표 변화 |
| `06_h4_woni_mentions.png` | 영상별 원이 언급 비율 |
| `07_sentiment_by_video.png` | 영상별 댓글 감성 분포 |
| `08_h4_ad_viewing.png` | 광고 영상별 의도적·반복 시청 표현 비율 |

## 다시 만들기

```bash
python rescene_analysis.py h1
python rescene_analysis.py h2
python rescene_analysis.py h4
python rescene_analysis.py h3                                     # 기준일 05-02, 전체 기간
python rescene_analysis.py h3 --window 90                         # 앞뒤 90일
python rescene_analysis.py h3 --viral-date 2026-05-22             # 다른 기준일
python rescene_analysis.py h3 --viral-date 2026-05-22 --window 90
python sentiment_analysis.py summarize                  # LLM 재호출 없이 로그에서 집계
python sentiment_analysis.py ad-summarize               # 광고 시청 표현 집계
python visualization/make_figures.py
```
