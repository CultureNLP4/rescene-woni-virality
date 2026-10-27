# rescene-woni-virality

문화콘텐츠와 자연어처리(CNT3054) 4조 팀 프로젝트입니다.

유튜브 댓글로 리센느 원이가 어떻게 알려졌는지 봅니다.
원이 개인에 대한 관심이 리센느, 그리고 리센느 음악으로 이어지는지가 핵심입니다.

영상은 세 종류로 나눠서 비교합니다.

- A: 개인·예능 (브이로그, 예능 출연 등)
- B: 음악 (MV, 음방, 직캠)
- C: 외부·광고 (광고, 브랜드 협업, 타 채널 출연)

## 시작하기

[uv](https://docs.astral.sh/uv/)가 깔려 있어야 합니다.

```bash
uv sync
cp .env.example .env   # 열어서 키 채우기
```

`.env`에는 유튜브 API 키랑 LLM 설정(주소, 키, 모델명)을 넣으면 됩니다. 이 파일은 절대 커밋하지 않습니다.

## 댓글 수집

1. `videos.csv`에 영상을 추가합니다. `content_type`은 A/B/C 중 하나로 적습니다.

   ```csv
   video_id,content_type,note
   abc123XYZ00,A,원이 브이로그
   ```

2. 수집 스크립트를 실행합니다.

   ```bash
   uv run python scripts/collect_comments.py
   # 영상당 개수 제한: --max-comments 500
   ```

결과는 `data/raw/`에 영상별로 저장됩니다. `comments_<영상ID>.csv`가 댓글이고, `collection_log_<영상ID>.json`은 언제 몇 개 받았는지 남긴 기록입니다.
작성자 이름은 저장하지 않고 해시값(`author_hash`)만 남깁니다.

## 폴더

```
scripts/     수집, 전처리 등 코드
data/raw/    수집한 원본 댓글
data/processed/  전처리한 데이터
notebooks/   분석, 시각화
videos.csv   분석할 영상 목록
```

## 협업

커밋 메시지, 브랜치 이름 규칙은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다.
