# 리센느 × 원이 바이럴 분석

**유튜브 댓글을 통한 아이돌 인지도 확산 과정 분석: 리센느(RESCENE) 원이 사례를 중심으로** (문화콘텐츠와 자연어처리 4조 기말 프로젝트)

원이의 개인·예능 콘텐츠로 생긴 관심이 그룹과 음악으로 이어지는지를 유튜브 최상위 댓글로 분석합니다.
댓글 표현을 분석한 것이므로 인과관계는 단정하지 않습니다.

## 가설과 결과 요약

| 가설 | 내용 | 판정 | 근거 |
|---|---|---|---|
| H1 | 개인·예능형 콘텐츠에서 신규 이용자 표현 댓글의 비율이 음악 콘텐츠보다 높을 것이다 | 부분 지지 | 댓글 단위 A 1.6% > B 1.2% (p<0.001), 영상 단위 차이 없음 (p=0.714) |
| H2 | 개인에 대한 관심과 함께 그룹 또는 음악에 대한 관심을 나타내는 댓글이 관찰될 것이다 | 지지 | 원이 언급 댓글 중 그룹·음악 동시 언급 A 11.5%, B 37.1%, C 19.0% |
| H2-1 (탐색적) | 바이럴 이후 시간이 지날수록 음악 콘텐츠 댓글에서 원이 관심의 비중은 줄고 그룹·음악 관심의 비중은 커질 것이다 | 부분 지지 | 원이 6.9% → 2% 안팎, 그룹 23.2% → 30.0% 후 25~28% 유지, 음악은 뚜렷한 흐름 없음 |
| H3 | 바이럴 이후 음악 콘텐츠에서 신규 이용자 표현 및 원이·리센느·음악 관련 언급 비율이 증가할 것이다 | 부분 지지 | 원이 언급 비율비 2.96 등 언급 증가, 신규 이용자 표현은 변화 없음 (1.05, p=0.640) |
| H4 | 외부·광고 콘텐츠에서도 원이 또는 리센느를 자발적으로 언급하는 댓글이 관찰될 것이다 | 지지 | 광고 5편 모두에서 원이 직접 언급 (2.0~5.6%) |

H2-1은 결과를 본 뒤 추가한 탐색적 가설이며, 기간별 비율은 유의성 검정을 하지 않은 기술 통계입니다.
분석의 한계는 아래 [한계](#한계) 절에 모았습니다.

### 보고서 표와 결과 파일

| 보고서 | 파일 |
|---|---|
| 표 1 분석 영상과 수집 건수 | A1~B3: `output/<영상ID>_20261115*/collection_log.json`의 `saved_rows`, B4~C5: `data/raw/` |
| 표 2 주별 댓글 수 | `results/h3_weekly_counts.csv` |
| 표 5 집단별 신규 이용자 표현 비율 | `results/h1_by_video.csv`, `results/h1_test.csv` |
| 표 6 유형별 비율비 | `results/h1_by_type.csv` |
| 표 7 원이 언급 댓글 중 그룹·음악 확장 비율 | `results/h2_patterns.csv` |
| 표 8 28일 단위 관심 비율 (H2-1) | `results/h2_timeline_20260502_28d_context.csv` (`video`가 `ALL`인 행) |
| 직접 연결 표현 80건 (H2-1) | `results/h2_routes_20260502_context.csv` |
| 표 9 기준일 전후 비교 (H3) | `results/h3_before_after_20260502.csv`, 민감도 분석은 `*_w90.csv`, `h3_before_after_20260522*.csv` |
| 표 10 광고 영상의 원이·리센느 언급 비율 | `results/h4_mentions.csv`, 의도적·반복 시청 표현은 `results/h4_viewing_by_video.csv` |
| 표 11 집단별 감성 비율 | `results/sentiment_by_video.csv` |

## 데이터

| 키 | 분류 | 영상 | 게시일 | 수집 건수 | 전처리 후 |
|---|---|---|---|---:|---:|
| A1 | 개인·예능형 | 현대차도 모르는데 운전을 어떻게 해 | 2025.08.15 | 1,419 | 1,288 |
| A2 | 〃 | 원이, 편안함에 이르렀나 l 나의연수아저씨 졸업식 | 2026.07.03 | 7,839 | 7,358 |
| A3 | 〃 | 선민 삼촌과 콩나물 국밥 | 2026.02.05 | 2,794 | 2,656 |
| A4 | 〃 | 갸루의 자세에 대해서 배워보았습니다 | 2026.03.20 | 5,996 | 5,480 |
| A5 | 〃 | 갸루와 거제에 왔습니다 (거제 1편) | 2026.05.22 | 38,125 | 36,210 |
| B1 | 음악형 | 'Pretty Girl' Special Video | 2026.07.08 | 17,262 | 14,914 |
| B2 | 〃 | 'LOVE ATTACK' Official MV | 2024.08.27 | 12,757 | 11,153 |
| B3 | 〃 | 'Bloom' Official MV | 2025.11.25 | 3,049 | 2,520 |
| B4 | 〃 | 'With' Official MV | 2026.11.03 | 19,709 | 17,855 |
| B5 | 〃 | 'YoYo' MV | 2024.02.29 | 3,629 | 3,444 |
| C1 | 외부·광고형 | 나랑드사이다 X 리센느 | 2026.08.07 | 3,704 | 3,567 |
| C2 | 〃 | 우리은행 X RESCENE '우리는 해' | 2026.10.30 | 2,911 | 2,785 |
| C3 | 〃 | CU X 리센느 | 2026.08.26 | 2,873 | 2,742 |
| C4 | 〃 | 리센느 X 카사베르디 | 2026.06.25 | 2,285 | 2,194 |
| C5 | 〃 | 메가패스 X 리센느 | 2026.10.07 | 465 | 451 |
| 합계 | | | | 124,817 | 114,617 |

수집일은 A1~B3이 2026-11-15, B4~C5가 2026-11-11입니다.

- `data/raw/` — 전처리 전 원본
- `data/processed/` — 전처리 후 데이터 (분석 입력)

> **주의:** A1–A5, B1–B3은 2026-11-15에 `author_hash`를 포함해 다시 수집한 원본이 리포에 없습니다.
> `data/raw/`의 해당 파일은 2026-11-11 수집본(1차 정제됨, `author_hash` 없음)이라,
> 다시 전처리해도 `data/processed/`와 같아지지 않고 분석에도 쓸 수 없습니다.
> B4–C5는 원본에서 그대로 재현됩니다.

전처리 후 데이터는 아래 10개 열로 통일되어 있습니다.

`video_id, comment_id, author_hash, text_raw, published_at, like_count, reply_count, collected_at, text_clean, text_norm`

| 텍스트 열 | 내용 | 예시 (`14:54 원이 너무 귀엽다ㅠㅠㅠㅠ ❤❤❤`) | 용도 |
|---|---|---|---|
| `text_raw` | 원문 | 그대로 | – |
| `text_clean` | 한글 완성형·영문·숫자·`.,?!`만 남김 | `14 54 원이 너무 귀엽다` | 전처리 필터 기준 |
| `text_norm` | URL·타임스탬프 삭제, 반복은 2개로 축약, 자모·이모지 보존 | `원이 너무 귀엽다ㅠㅠ ❤❤` | 키워드 매칭·감정 분석 |

## 파이프라인

```bash
uv sync   # 또는 pip install -e .

# 1. 수집: .env에 google_cloud_api_key 필요. output/<영상ID>_<시각>/comments.csv 생성
python collect_comments.py --video <영상 URL 또는 ID> --max-pages 500

# 2. 전처리: data/raw → data/processed (기존 결과는 --overwrite 없이는 건너뜀)
python preprocess.py            # 전체
python preprocess.py B4 C1      # 일부만
python preprocess.py --add-norm # 기존 결과에 text_norm 열만 추가·갱신 (행은 그대로)

# 3. 분석 (표준 라이브러리만 사용)
python rescene_analysis.py explore                          # 탐색 분석 (작성자 선후, 월별 추이, 특징 어휘)
python rescene_analysis.py explore --sample team_sample.csv   # 라벨링용 표본 생성
python rescene_analysis.py h1                               # H1 검증 → results/h1_*.csv
python rescene_analysis.py h2                               # H2 검증 → results/h2_*.csv
python rescene_analysis.py h2 --bin-days 28                  # H2 28일 단위 관심 비율 추이
python rescene_analysis.py h4                               # H4 검증 → results/h4_*.csv

# 4. 감정분석 (LLM zero-shot, .env에 LLM_BASE_URL·LLM_API_KEY·LLM_MODEL 필요)
python sentiment_analysis.py smoke              # 1건 연결 점검
python sentiment_analysis.py run                # 기본 범위를 20개 묶음·동시 10요청으로 분류, 중단돼도 이어서 처리
python sentiment_analysis.py summarize          # → results/sentiment_*.csv

# 4-1. 광고 시청 표현 분류 (H4 보강, C 영상: 의도적 시청·반복 시청·이벤트 참여)
python sentiment_analysis.py ad-test --n 50     # 시험 분류 → data/ad_viewing/test_sample.csv
python sentiment_analysis.py ad-run             # C 영상 전체 댓글, 중단돼도 이어서 처리
python sentiment_analysis.py ad-summarize       # → results/h4_viewing_*.csv

# 5. H3 바이럴 전후 비교 (감정 결과가 있으면 감성 항목도 포함)
python rescene_analysis.py h3                               # 기준일 2026-05-02, 전체 기간
python rescene_analysis.py h3 --window 90                   # 기준일 앞뒤 90일만
python rescene_analysis.py h3 --viral-date 2026-05-22       # 민감도 분석: 2차 급증일 기준

# 6. 시각화 (matplotlib 필요) → results/visualization/*.png
python visualization/make_figures.py
```

수집한 `comments.csv`는 `data/raw/<키>comments.csv`로 복사한 뒤 전처리합니다.

### 감정분석 (`sentiment_analysis.py`)

CNT3054 W7 실습(`week07/lab.py`)의 zero-shot 방식을 유튜브 댓글에 적용했습니다.

- 라벨: 긍정 / 부정 / 중립 / 혼합 (W7 실습의 정의를 따르고, 응원·질문·정보 공유를 명시)
- 평가 대상(target): `영상과 출연자(원이·리센느 포함)`
- 입력: `text_norm`과 영상 제목만 전송 (`author_hash` 등 식별 정보는 보내지 않음)
- 출력: JSON `{label, evidence}`. `evidence`가 해당 댓글 원문의 연속 인용이 아니면 `invalid_evidence`로 처리
- 유튜브 댓글용 추가 규칙: 구어체 칭찬('미쳤다', '개웃기다'), 감동의 'ㅠㅠ', 대상이 아닌 사람에 대한 불만, 광고 영상의 브랜드 평가 구분
- 분류 범위: H3에 쓰는 B2·B3·B5는 전체, 나머지 12개 영상은 영상당 300건 무작위 표본(seed 3054). 집계(`summarize`)도 같은 범위만 사용
- 묶음 분류: 한 요청에 댓글 20개(`--batch-size 20`). 판단 기준은 한 건씩 보낼 때와 같고 입출력 형식만 다름.
  서버 처리량이 응답 토큰 생성 속도에 묶여 있어, 한 건씩(약 2.4건/초) 대비 약 3배(약 7.6건/초) 빠름.
  한 건씩 분류한 640건과의 일치율은 91~95%이며, 차이는 대부분 긍정·중립 경계 사례
- 응답에서 빠진 댓글(`missing`)과 요청 실패는 자동으로 다시 보냄 (최대 3회차)
- temperature 0, 프롬프트 전문(한 건용·묶음용)과 모델 ID는 `data/sentiment/run_metadata.json`에 기록
- 한계: 분류 결과는 사람 판단으로 정확도를 검증하지 않았습니다.

### H2-1(탐색적): 바이럴 이후 관심 대상의 변화

`h2`는 기존 `h2_patterns.csv`, `h2_examples.csv`(H2)와 함께 H2-1용 시계열을 생성한다.
보고서의 H2-1 결과는 이 시계열에서 나오며, 명령과 파일명에는 `h2`를 그대로 쓴다.
H1·H3·H4와 감정·광고 분류가 공유하는 정규식은 그대로 사용한다.

```bash
# API 없이 곡명을 보강한 사전 기반 탐색
python -X utf8 rescene_analysis.py h2
python -X utf8 rescene_analysis.py h2 --bin-days 28
python -X utf8 rescene_analysis.py h2 --viral-date 2026-05-22

# 실제 문맥 분류는 명시적으로 실행해야 한다. 기존 LLM 환경변수를 재사용하며 비용이 발생한다.
python -X utf8 h2_context.py prompt
python -X utf8 h2_context.py classify --per-video 5
python -X utf8 h2_context.py classify --since 2026-05-02 --batch-size 20 --workers 4
python -X utf8 rescene_analysis.py h2 --context-log data/h2_context/labels.jsonl
python -X utf8 rescene_analysis.py h2 --bin-days 28 --context-log data/h2_context/labels.jsonl
python -X utf8 visualization/make_figures.py --h2-only

# 표준 라이브러리 회귀 테스트, 실제 API 호출 없음
python -X utf8 -m unittest discover -s tests -v
```

- 대상은 B2·B3·B5로 고정하고 기준일 2026-05-02부터 KST로 7일 또는 28일씩 나눈다.
  이 세 편은 기준일 이전부터 공개돼 있어 기간마다 비교 영상이 동일하다.
  B1·B4는 기준일 이후 공개돼 신작 추가의 영향이 섞일 수 있으므로 이번 H2-1 범위에서 제외했다.
  H2-1 자체가 바이럴 이전 공개 영상만 요구하는 것은 아니며, 두 영상의 추가 분석은 후속 범위다.
  `--targets`와 `--viral-date`로 바꿀 수 있다. 합계(`ALL`)와 영상별 결과를 함께 확인한다.
  세 영상의 수집 종료일 중 가장 이른 날짜까지 비교하며, 마지막 수집일 자체는 일부만 수집됐을 수 있다.
- 사전은 LOVE ATTACK·러브어택, Pretty Girl·프리티걸, Bloom·블룸, YoYo·요요,
  With·위드를 포함한다. 일반 단어인 with·bloom·위드는 음악 단서가 동반될 때만 음악으로 센다.
  단독으로 나오는 모호한 곡명은 `ambiguous_title`로 표시한다.
- 문맥 분류는 원이·그룹·음악을 각각 판단하고, 작성자가 직접 밝힌 유입 경로와 단순 동시 언급을 구분한다.
  이미 알던 곡과 그룹을 연결하는 경우도 별도 라벨로 기록한다. 부정적 평가도 관심 대상 언급에 포함한다.
  모델이 인용한 각 근거가 댓글 원문에 있는지 확인한다. 인용 검사는 의미 분류의 정확도 검증을 대체하지 않는다.
- `h2_context.py`는 팀의 LLM 요청 함수를 재사용한다. 댓글과 영상 제목만 전송하고 작성자 해시는 보내지 않는다.
  OpenAI 공식 주소의 GPT-6 호출에는 `max_completion_tokens`와 `reasoning_effort=none`을 사용하고
  `temperature`는 보내지 않는다. 기존 호환 서버의 호출 인자는 유지한다.
  프롬프트, 입력 텍스트 해시, 모델과 상태를 기록하며 완료한 댓글은 재사용한다.
  입력·프롬프트·요청 모델이 바뀌면 다시 분류한다. 같은 로그를 쓰는 실행은 한 번에 하나만 진행한다.
  `--since`는 분류할 기간을 제한하며, `--workers`는 동시 요청 수다. 로그는 주 실행 흐름에서 순서대로 기록한다.
  형식·인용 검사 실패 건은 같은 명령을 다시 실행하면 재시도한다. 필요하면 `--batch-size 5`로 줄인다.
  `data/h2_context/run_metadata.json`에 실제 생성 설정과 입력 파일 해시를 기록한다.
- 시계열의 원이·그룹·음악 비율은 중복 가능하다. 8개 `pattern_*` 열은 겹치지 않는 관심 조합이다.
  `explicit_path`는 문맥 분류에서 작성자가 밝힌 관심 연결 사례 수이며, 사전 탐색에서는 빈칸이다.
- 사전 결과의 분모는 전체 댓글이다. 문맥 결과는 유효하고 불확실하지 않은 분류만 분모로 사용한다.
  미분류·오류·불확실 결과는 자동으로 사전 분류에 섞지 않고, 전체 대비 포함 비율을 `coverage_pct`로 제공한다.
  일부만 분류한 시험 결과로 전체 관심 비율을 결론 내리지 않는다.
- 고유 작성자 비율도 같은 구간에서 계정당 한 번씩 계산한다. 구간별 작성자 구성은 바뀔 수 있으므로
  동일 계정의 관심 전환이나 인과효과를 확정하는 지표로 해석하지 않는다.
  댓글 비율의 Wilson 구간은 댓글 독립성 가정이 있어 반복 작성의 영향을 고려해야 한다.

출력 파일의 날짜·간격·방법을 파일명에 넣어 사전 결과와 문맥 결과를 비교할 수 있다.

| 파일 | 내용 |
|---|---|
| `h2_timeline_20260502_7d_dictionary.csv` | 영상별·합계의 시간별 관심 비율, 8개 조합, 고유 작성자 비율 |
| `h2_labels_20260502_7d_dictionary.csv` | 집계에 사용한 댓글별 검색 결과와 모호한 곡명 표시 |
| `h2_timeline_20260502_7d_context.csv` | 문맥 분류 로그를 지정했을 때의 시계열과 분류 커버리지 |
| `h2_labels_20260502_7d_context.csv` | 댓글별 문맥 라벨과 근거 인용, 유입 경로 |
| `h2_timeline_*.json` | 분석 설정, 입력 CSV 해시, 사용 모델, 해석 시 주의점 |

H2-1(탐색적): 바이럴 이후 시간이 지날수록 음악 콘텐츠 댓글에서 원이 관심의 비중은 줄고 그룹·음악 관심의 비중은 커질 것이다.
총합 추이와 함께 같은 영상 안의 변화를 확인하고, 곡 공개와 프로모션 시기의 영향을 해석에 반영한다.

#### 현재 H2-1 문맥 분류 결과

2026-05-02부터 공통 수집 종료일인 2026-11-11까지 B2 5,828건, B3 970건, B5 285건,
총 7,083건을 gpt-6-luna로 분류했다. 형식과 원문 인용 및 유입 방향 검사 후 7,083건 모두 유효한 응답을 확보했다.
관심 대상 자체가 불확실한 82건을 제외한 7,001건을 비율의 분모로 사용했다.
거절된 응답은 작은 묶음으로 재시도했고, 마지막 두 건은 false 항목에서 생략된 빈 인용 필드만 보정했다.
사람이 독립적으로 작성한 정답 라벨과의 분류 정확도는 아직 평가하지 않았다.

| 대상 | 첫 완전한 28일 구간 05-02∼05-29 | 마지막 완전한 28일 구간 09-19∼10-16 |
|---|---|---|
| 원이 | 6.9% | 2.1% |
| 그룹 | 23.2% | 26.8% |
| 음악 | 49.5% | 39.5% |
| 비율의 분모 | 810건 | 678건 |

원이 언급 비중은 초기에 비해 감소했고 그룹은 일부 구간에서 높아졌다.
음악 비율은 약 40∼51% 사이에서 오르내려 지속적인 증가가 관찰되지 않았다.
시계열만으로 원이에서 그룹과 음악으로 관심이 점진적으로 확장됐다고 확정하기에는 근거가 부족하다.
표는 기술 통계이며 기간별 비율 차이의 통계적 유의성을 검정한 결과는 아니다.
10-17∼11-11은 마지막 부분 기간으로 그래프에는 포함하고 위 비교에서는 제외했다.

AI가 직접 연결 표현으로 분류한 댓글은 원이·관련 예능에서 그룹·음악으로 이어진 39건과
이미 알던 곡을 그룹과 연결한 41건이다.
전체 댓글과 근거는 `results/h2_routes_20260502_context.csv`에서 확인한다.
이 두 경로의 합계 80건은 동일한 방향의 팬 전환을 뜻하지 않으며, 작성자 수나 실제 유입률로 해석하지 않는다.

### H3 바이럴 전후 비교 (`rescene_analysis.py h3`)

- 대상: 바이럴 이전에 공개된 음악 콘텐츠 B2(LOVE ATTACK)·B3(Bloom)·B5(YoYo). B1·B4는 바이럴 이후 공개라 제외
- 기준일 2026-05-02 (KST): A4(부캐릭터 '갸루 미나미'와 '거제 야호'가 처음 나온 영상)의 일별 댓글이 4월 하순 하루 평균 약 4건에서 19건으로 늘고 B2 댓글이 뒤따라 늘어난 날.
  2026-05-22(A5 거제 1편 공개, 2차 급증)는 민감도 분석에 사용. 주별 댓글 수는 `results/h3_weekly_counts.csv`
- 비교 항목: 신규 이용자 표현 비율(H1 사전), 원이·리센느·음악 언급 비율, 원이→그룹·음악 확장 비율(H2 정규식), 감성 분포
- 검정: 지표별 전후 2×2 카이제곱, 비율비와 95% 신뢰구간, 영상별 Holm 보정
- 주의: 전체 기간 비교의 '이전'은 대부분 곡 공개 직후(2024~2025) 댓글이라 바이럴 효과와 시기 효과가 섞임.
  앞뒤 90일 비교는 이전 기간 댓글이 약 200건뿐이라 검정력이 낮음

### 전처리 규칙 (`preprocess.py`)

1. `comment_text` 열을 `text_raw`로 이름 통일
2. 같은 작성자(`author_hash`)의 같은 문구 중복 제거
3. 같은 문구가 3회 이상 나오면 도배로 보고 제거
4. 12줄 이상 또는 400자 이상(가사·장문 복붙) 제거
5. URL·이메일·이모지·특수문자를 지워 `text_clean` 생성
6. `text_clean`이 2자 미만이면 제거
7. 정치 키워드 포함, 같은 글자 5회 이상 반복, 한글·영문 없는 댓글 제거
8. `text_raw`에서 `text_norm` 생성 (행 수에는 영향 없음)

1번은 열 이름 통일이라, 보고서 표 3에서는 2~8번을 7단계로 정리했다.

### 탐색 분석 (`rescene_analysis.py explore`)

- **작성자 선후 관계**: A와 B 모두에 댓글을 단 작성자가 어느 쪽에 먼저 댓글을 달았는지
- **H1**: "원이/리센느 처음 봤다" 류의 첫 발견 댓글
- **H2**: A를 먼저 본 작성자가 B에 남긴 유입 경로 언급 ("원이 때문에 …")
- **H3**: B2·B3·B5의 2026-04 ~ 08 월별 원이·그룹·음악 언급 추이 (탐색용, 검증은 `rescene_analysis.py h3`)
- **H4**: C(광고) 댓글의 이름 언급 비율
- **특징 어휘**: B 댓글에서 A 먼저 본 집단과 B 먼저 본 집단의 특징 어휘 비교
- `--sample`: 영상·후보 여부로 층화한 수작업 라벨링용 표본 (seed 3054)

### 시각화 (`visualization/`)

`results/`의 CSV를 읽어 발표용 그래프를 `results/visualization/`에 저장합니다.
기존 8장에 더해 전체 H2-1 문맥 분류의 28일 집계가 있으면 시계열 2장을 생성합니다.

| 파일 | 내용 |
|---|---|
| [`01_weekly_comments.png`](results/visualization/01_weekly_comments.png) | 주별 댓글 수 추이 (원이 콘텐츠 A4·A5 / 바이럴 이전 MV B2·B3·B5), 기준일 표시 |
| [`02_h1_rate_by_video.png`](results/visualization/02_h1_rate_by_video.png) | H1 영상별 신규 이용자 표현 비율과 95% 신뢰구간 |
| [`03_h1_type_ratio.png`](results/visualization/03_h1_type_ratio.png) | H1 유형별 A/B 비율비 |
| [`04_h2_patterns.png`](results/visualization/04_h2_patterns.png) | H2 원이 언급 댓글의 확산 패턴 구성 |
| [`05_h3_before_after.png`](results/visualization/05_h3_before_after.png) | H3 바이럴 전후 비율비 (B2+B3+B5, 기준일 2026-05-02) |
| [`06_h4_woni_mentions.png`](results/visualization/06_h4_woni_mentions.png) | H4 영상별 원이 언급 비율 |
| [`07_sentiment_by_video.png`](results/visualization/07_sentiment_by_video.png) | 영상별 감성 분포 |
| [`08_h4_ad_viewing.png`](results/visualization/08_h4_ad_viewing.png) | H4 보강: 광고 영상별 의도적·반복 시청 표현 비율 (이벤트 참여 댓글 제외) |
| [`09_h2_interest_timeline.png`](results/visualization/09_h2_interest_timeline.png) | H2-1 원이·그룹·음악 관심 비율의 28일별 추이와 영상별 비교 |
| [`10_h2_interest_composition.png`](results/visualization/10_h2_interest_composition.png) | H2-1 겹치지 않는 관심 조합과 기간별 분석 댓글 수 |

- 글꼴: 시스템 글꼴 대신 `visualization/fonts/`의 Noto Sans KR(Regular·Bold)만 사용합니다.
  같은 이름의 글꼴이 설치돼 있어도 프로젝트 파일이 선택되도록 강제하고, 실행할 때 확인합니다.
- 글꼴 라이선스: SIL Open Font License 1.1 (`visualization/fonts/OFL.txt`), 원본 파일을 수정 없이 포함
- 색: A/B/C 분류는 모든 그래프에서 같은 색이며, 한 그래프에 함께 쓰는 색 조합은 색각 이상 구분 검증을 통과한 조합만 사용

#### 그래프 미리보기

![주별 댓글 수 추이](results/visualization/01_weekly_comments.png)

![H1 영상별 신규 이용자 표현 비율](results/visualization/02_h1_rate_by_video.png)

![H1 유형별 A/B 비율비](results/visualization/03_h1_type_ratio.png)

![H2 원이 언급 댓글의 확산 패턴](results/visualization/04_h2_patterns.png)

![H3 바이럴 전후 비교](results/visualization/05_h3_before_after.png)

![H4 영상별 원이 언급 비율](results/visualization/06_h4_woni_mentions.png)

![영상별 감성 분포](results/visualization/07_sentiment_by_video.png)

![광고 영상별 의도적·반복 시청 표현 비율](results/visualization/08_h4_ad_viewing.png)

![바이럴 이후 관심 대상별 추이](results/visualization/09_h2_interest_timeline.png)

![댓글의 관심 대상 조합](results/visualization/10_h2_interest_composition.png)

## 한계

- 키워드 사전과 LLM 분류를 사람이 만든 정답으로 검증하지 않았다.
- 같은 문구 반복 제거로 "리센느", "노래 좋다" 같은 짧은 댓글이 빠져 언급 비율이 낮게 잡혔을 수 있다.
- 화제성이 큰 영상 위주로 골랐고, A 댓글의 68%가 A5에서 나왔다.
- 기준일 앞뒤 90일만 비교하면 이전 기간 표본이 작아 H3 결과가 불안정하다.
- H2-1은 결과를 본 뒤 추가한 탐색적 가설이다. 기간별 비율은 기술 통계이며 유의성 검정은 하지 않았다.
- B4는 공개 후 약 8일간(2026-11-03~11-11)의 댓글만 수집되어 공개 직후 팬 댓글의 비중이 클 수 있다.
- 리센느는 2026년 6월 문화체육관광부·한국콘텐츠진흥원의 「2026 중소기획사 글로벌 도약 지원사업」 지원 대상에 선정되었다.
  이후 공개된 B1·B4와 광고(C)에는 지원된 홍보의 영향이 섞였을 수 있다.
- A1~A5, B1~B3의 재수집 원본은 저장소에 없어 해당 영상의 전처리를 재현할 수 없다([데이터](#데이터) 절의 주의 참고).
- 최상위 댓글만 다뤘고, 댓글 표현에 기반하므로 실제 유입 규모나 인과관계는 판단할 수 없다.

## 파일 구성

| 파일 | 역할 |
|---|---|
| `collect_comments.py` | 유튜브 최상위 댓글 수집 |
| `preprocess.py` | 전처리 (`data/raw` → `data/processed`) |
| `rescene_analysis.py` | 공통 정의(정규식·로딩)와 분석 전체: 탐색 분석(`explore`), 가설 검증(`h1`–`h4`), 결과는 `results/` |
| `h2_context.py` | H2 전용 곡명 사전, 문맥 분류와 근거 검증, 시간별 관심 비율 집계 |
| `sentiment_analysis.py` | LLM zero-shot 분류: 감정분류(원응답 `data/sentiment/llm_raw.jsonl`)와 광고 시청 표현 분류(원응답 `data/ad_viewing/llm_raw.jsonl`) |
| `visualization/` | 그래프 생성 코드(`make_figures.py`)와 글꼴, 결과는 `results/visualization/` |
| `csv_to_xlsx.py` | 수집한 `comments.csv`를 엑셀로 변환 |
| `upload_supabase.py`, `setup_tables.sql` | 수업용 Supabase `lab_*` 테이블 업로드 (분석에는 사용 안 함) |
| `output/` | 수집 로그 |
| `legacy/jtbc/` | 기반이 된 JTBC 프로젝트 코드 (사용 안 함) |
