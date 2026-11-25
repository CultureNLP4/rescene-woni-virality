# 리센느 × 원이 바이럴 분석

원이 개인 콘텐츠(A)를 본 시청자가 리센느 MV(B)로 넘어가는지, 그리고 광고(C)에서도 이름이 언급되는지를 유튜브 최상위 댓글로 분석합니다.

## 데이터

| 키 | 분류 | 영상 |
|---|---|---|
| A1 | 원이 개인 콘텐츠 | 현대차도 모르는데 운전을 어떻게 해 |
| A2 | 〃 | 원이, 편안함에 이르렀나 l 나의연수아저씨 졸업식 |
| A3 | 〃 | 선민 삼촌과 콩나물 국밥 |
| A4 | 〃 | 갸루의 자세에 대해서 배워보았습니다 |
| A5 | 〃 | 갸루와 거제에 왔습니다 (거제 1편) |
| B1 | 리센느 MV | 'Pretty Girl' Special Video |
| B2 | 〃 | 'LOVE ATTACK' Official MV |
| B3 | 〃 | 'Bloom' Official MV |
| B4 | 〃 | 'With' Official MV |
| B5 | 〃 | 'YoYo' MV |
| C1 | 광고 | 나랑드사이다 X 리센느 |
| C2 | 〃 | 우리은행 X RESCENE '우리는 해' |
| C3 | 〃 | CU X 리센느 |
| C4 | 〃 | 리센느 X 카사베르디 |
| C5 | 〃 | 메가패스 X 리센느 |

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

### 바이럴 전후 비교 (`rescene_analysis.py h3`)

- 대상: 바이럴 이전에 공개된 음악 콘텐츠 B2(LOVE ATTACK)·B3(Bloom)·B5(YoYo). B1·B4는 바이럴 이후 공개라 제외
- 기준일 2026-05-02 (KST): A4(거제 야호가 처음 나온 영상)의 일별 댓글이 3건에서 19건으로 급증하고 B2 댓글이 뒤따라 늘어난 날.
  2026-05-22(A5 거제 1편 공개, 2차 급증)는 민감도 분석에 사용. 주별 댓글 수는 `results/h3_weekly_counts.csv`
- 비교 항목(PPT): 신규 이용자 표현 비율(H1 사전), 원이·리센느·음악 언급 비율, 원이→그룹·음악 확장 비율(H2 정규식), 감성 분포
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

### 탐색 분석 (`rescene_analysis.py explore`)

- **작성자 선후 관계**: A와 B 모두에 댓글을 단 작성자가 어느 쪽에 먼저 댓글을 달았는지
- **H1**: "원이/리센느 처음 봤다" 류의 첫 발견 댓글
- **H2**: A를 먼저 본 작성자가 B에 남긴 유입 경로 언급 ("원이 때문에 …")
- **H3**: B2·B3·B5의 2026-04 ~ 08 월별 원이·그룹·음악 언급 추이 (탐색용, 검증은 `rescene_analysis.py h3`)
- **H4**: C(광고) 댓글의 이름 언급 비율
- **특징 어휘**: B 댓글에서 A 먼저 본 집단과 B 먼저 본 집단의 특징 어휘 비교
- `--sample`: 영상·후보 여부로 층화한 수작업 라벨링용 표본 (seed 3054)

### 시각화 (`visualization/`)

`results/`의 CSV를 읽어 발표용 그래프 8장을 `results/visualization/`에 저장합니다.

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

## 파일 구성

| 파일 | 역할 |
|---|---|
| `collect_comments.py` | 유튜브 최상위 댓글 수집 |
| `preprocess.py` | 전처리 (`data/raw` → `data/processed`) |
| `rescene_analysis.py` | 공통 정의(정규식·로딩)와 분석 전체: 탐색 분석(`explore`), 가설 검증(`h1`–`h4`), 결과는 `results/` |
| `sentiment_analysis.py` | LLM zero-shot 분류: 감정분류(원응답 `data/sentiment/llm_raw.jsonl`)와 광고 시청 표현 분류(원응답 `data/ad_viewing/llm_raw.jsonl`) |
| `visualization/` | 그래프 생성 코드(`make_figures.py`)와 글꼴, 결과는 `results/visualization/` |
| `csv_to_xlsx.py` | 수집한 `comments.csv`를 엑셀로 변환 |
| `upload_supabase.py`, `setup_tables.sql` | 수업용 Supabase `lab_*` 테이블 업로드 (분석에는 사용 안 함) |
| `output/` | 수집 로그 |
| `legacy/jtbc/` | 기반이 된 JTBC 프로젝트 코드 (사용 안 함) |
