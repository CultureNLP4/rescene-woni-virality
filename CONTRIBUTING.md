# Contributing Guide

> 브랜치명, 커밋 메시지, PR 제목은 모두 **영어 소문자**로 씁니다.
> 단, 커밋 메시지와 PR 제목에서 파일명·코드 이름(`README.md`, `TfidfVectorizer` 등)은 원래 표기를 그대로 씁니다.

## 커밋 메시지

[Conventional Commits](https://www.conventionalcommits.org/ko/v1.0.0/) 형식을 따릅니다.

```
<type>(<scope>): <subject>

<body>

<footer>
```

- `scope`, `body`, `footer`는 선택입니다.
- 메시지 전체를 영어 소문자로 씁니다. 파일명·코드 이름은 원래 표기대로 씁니다.
  - 예: `docs: update README.md`, `refactor: replace CountVectorizer with TfidfVectorizer`
- `subject`는 50자 이내, 마침표 없이 "무엇을 했는지"를 명령형(`add`, `fix`, `update` 등)으로 적습니다.
- `body`에는 변경 이유와 맥락을 적습니다. 72자 정도에서 줄을 바꿉니다.

### Type

| type | 용도 |
| --- | --- |
| `feat` | 새 기능 (분석 스크립트, 모델, 전처리 단계 추가 등) |
| `fix` | 버그 수정 |
| `data` | 데이터 수집·정제 스크립트 또는 데이터 스키마 변경 |
| `exp` | 실험, 노트북, 하이퍼파라미터 조정 |
| `refactor` | 동작 변화 없는 코드 구조 개선 |
| `docs` | 문서 (README, 보고서, 주석) |
| `chore` | 설정, 의존성, `.gitignore` 등 잡무 |

### 예시

```
feat(crawler): add youtube comment crawler
```

```
fix(preprocess): fix tokenization of comments with emoji

the regex split surrogate pairs and broke tokens.
replace emoji with the emoji library before tokenizing.
```

## 브랜치

- `main`: 항상 실행 가능한 상태를 유지합니다. 직접 push하지 않습니다.
- 작업 브랜치는 `<type>/<description>` 형식으로 만듭니다.
  - `type`은 위 커밋 메시지의 type을 그대로 씁니다. (Conventional Commits 명세의 일부는 아니고, 팀 내 규칙입니다.)
  - `description`은 영어 소문자로, 단어 사이를 `-`로 잇습니다.
  - 예: `feat/comment-crawler`, `exp/sentiment-baseline`, `docs/readme`

## Pull Request

1. 작업 브랜치에서 커밋 후 push합니다.
2. `main`으로 PR을 엽니다. 제목은 커밋 메시지 형식을 따르고, 영어 소문자로 씁니다.
   - 예: `feat(crawler): add youtube comment crawler`
3. 본문에 **무엇을, 왜** 바꿨는지와 확인 방법(실행 명령, 결과 요약)을 적습니다.
4. 팀원 1명 이상 리뷰 후 merge합니다.

## 주의사항

- API 키, 토큰 등 비밀값은 `.env`에만 두고 커밋하지 않습니다.
- 대용량 데이터나 모델 파일은 저장소에 올리지 않고, 받는 방법을 README에 적습니다.
