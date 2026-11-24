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
| `text_clean` | 한글 완성형·영문·숫자·`.,?!`만 남김 | `14 54 원이 너무 귀엽다` | 키워드 매칭 (`rescene_analysis.py`) |
| `text_norm` | URL·타임스탬프 삭제, 반복은 2개로 축약, 자모·이모지 보존 | `원이 너무 귀엽다ㅠㅠ ❤❤` | 감정 분석·표현 분석 |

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
python rescene_analysis.py data/processed
python rescene_analysis.py data/processed --sample team_sample.csv   # 라벨링용 표본 생성
python h1_analysis.py           # H1 검증 → results/h1_*.csv
python h2_h4_analysis.py        # H2·H4 검증 → results/h2_*.csv, h4_*.csv
```

수집한 `comments.csv`는 `data/raw/<키>comments.csv`로 복사한 뒤 전처리합니다.

### 전처리 규칙 (`preprocess.py`)

1. `comment_text` 열을 `text_raw`로 이름 통일
2. 같은 작성자(`author_hash`)의 같은 문구 중복 제거
3. 같은 문구가 3회 이상 나오면 도배로 보고 제거
4. 12줄 이상 또는 400자 이상(가사·장문 복붙) 제거
5. URL·이메일·이모지·특수문자를 지워 `text_clean` 생성
6. `text_clean`이 2자 미만이면 제거
7. 정치 키워드 포함, 같은 글자 5회 이상 반복, 한글·영문 없는 댓글 제거
8. `text_raw`에서 `text_norm` 생성 (행 수에는 영향 없음)

### 분석 내용 (`rescene_analysis.py`)

- **작성자 선후 관계**: A와 B 모두에 댓글을 단 작성자가 어느 쪽에 먼저 댓글을 달았는지
- **H1**: "원이/리센느 처음 봤다" 류의 첫 발견 댓글
- **H2**: A를 먼저 본 작성자가 B에 남긴 유입 경로 언급 ("원이 때문에 …")
- **H3**: B2·B3·B5의 2026-04 ~ 08 월별 원이·그룹·음악 언급 추이
- **H4**: C(광고) 댓글의 이름 언급 비율
- **특징 어휘**: B 댓글에서 A 먼저 본 집단과 B 먼저 본 집단의 특징 어휘 비교
- `--sample`: 영상·후보 여부로 층화한 수작업 라벨링용 표본 (seed 3054)

## 파일 구성

| 파일 | 역할 |
|---|---|
| `collect_comments.py` | 유튜브 최상위 댓글 수집 |
| `preprocess.py` | 전처리 (`data/raw` → `data/processed`) |
| `rescene_analysis.py` | 가설 탐색 분석 (작성자 선후 관계, H1–H4 건수, 특징 어휘, 라벨링 표본) |
| `h1_analysis.py` | H1(신규 이용자 표현 7유형 비율, A vs B 검정) 검증, 결과는 `results/` |
| `h2_h4_analysis.py` | H2(관심 확산 패턴)·H4(광고 콘텐츠 언급 비율) 검증, 결과는 `results/` |
| `csv_to_xlsx.py` | 수집한 `comments.csv`를 엑셀로 변환 |
| `upload_supabase.py`, `setup_tables.sql` | 수업용 Supabase `lab_*` 테이블 업로드 (분석에는 사용 안 함) |
| `output/` | 수집 로그 |
| `legacy/jtbc/` | 기반이 된 JTBC 프로젝트 코드 (사용 안 함) |
