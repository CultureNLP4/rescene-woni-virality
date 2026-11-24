"""댓글 전처리: data/raw/*.csv → data/processed/*.csv

사용법:
    python preprocess.py                 # data/raw 전체 처리, 이미 있는 결과 파일은 건너뜀
    python preprocess.py B4 C1           # 지정한 파일만 처리
    python preprocess.py --overwrite     # 기존 결과 파일도 덮어씀
    python preprocess.py --add-norm      # 기존 결과 파일에 text_norm 열만 추가·갱신

입력 스키마는 두 가지를 모두 받는다.
  - collect_comments.py 출력: video_id, comment_id, author_hash, text_raw, ...
  - 조원 수집 도구 출력:      comment_id, video_id, ..., comment_text, ...
출력은 항상 아래 STANDARD_COLUMNS 10개 열이다.
  - text_clean: 한글 완성형·영문·숫자만 남긴 정제문 (rescene_analysis.py 입력)
  - text_norm:  자모·이모지를 보존한 감정·표현 분석용 정제문 (normalize_text 참고)
"""
import argparse
import re
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
RAW_DIR = BASE / "data" / "raw"
PROCESSED_DIR = BASE / "data" / "processed"

# 우리 조 표준 9개 컬럼 순서
STANDARD_COLUMNS = [
    "video_id",
    "comment_id",
    "author_hash",
    "text_raw",
    "published_at",
    "like_count",
    "reply_count",
    "collected_at",
    "text_clean",
    "text_norm",
]

# 정치 관련 키워드 (포함되면 제거)
POLITICAL_KEYWORDS = [
    "대통령", "국회", "국회의원", "여당", "야당", "민주당", "국민의힘", "국힘",
    "좌파", "우파", "빨갱이", "수꼴", "대깨", "찍먹", "탄핵", "계엄", "선동",
    "정권", "정부", "총선", "대선", "보수", "진보", "페미", "일베", "메갈",
    "윤석열", "이재명", "문재인", "박근혜", "한동훈", "조국",
]


def is_long_or_lyrics(raw_text):
    """12줄 이상이거나 400자 이상인 장문/가사 복붙이면 True"""
    if not isinstance(raw_text, str):
        return True
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    return len(lines) >= 12 or len(raw_text) >= 400


def is_political_or_noise(clean_text_str):
    """정치 키워드 포함, 같은 글자 5회 이상 반복, 한글/영문이 전혀 없으면 True"""
    if not clean_text_str:
        return True
    if any(kw in clean_text_str for kw in POLITICAL_KEYWORDS):
        return True
    if re.search(r"(.)\1{4,}", clean_text_str):
        return True
    if not re.search(r"[가-힣a-zA-Z]", clean_text_str):
        return True
    return False


def clean_text(text):
    """URL·이메일 제거 → 한글/영문/숫자/기본 문장부호만 남김 → 공백 정리"""
    if not isinstance(text, str):
        return ""
    text = re.sub(r"http\S+|www\.\S+|https\S+", "", text, flags=re.MULTILINE)
    text = re.sub(r"\S+@\S+", "", text)
    text = re.sub(r"[^가-힣a-zA-Z0-9\s.,?!]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# 영상 타임스탬프 (2:15, 14:54, 1:02:03). 바로 뒤에 한글이 붙는 경우(19:18부터)도 잡는다.
TIMESTAMP = re.compile(r"(?<![\d:])\d{1,2}:\d{2}(?::\d{2})?(?![\d:])")
# 같은 문자(이모지 변형 선택자 포함)가 3번 이상 반복. 숫자는 제외(1000만뷰 보존)
REPEAT = re.compile(r"(\D️?)\1{2,}")
ZERO_WIDTH = re.compile(r"[​-‍﻿]")


def normalize_text(text):
    """감정·표현 분석용 정제 (PPT 전처리 규칙)

    text_clean과 달리 자모(ㅋㅋ, ㅠㅠ, ㄷㄷ)와 이모지를 보존하고,
    URL·이메일·타임스탬프만 지운 뒤 반복 문자를 2개로 줄인다.
    예) '14:54 원이 너무 귀엽다ㅠㅠㅠㅠ ❤❤❤' → '원이 너무 귀엽다ㅠㅠ ❤❤'
    """
    if not isinstance(text, str):
        return ""
    text = ZERO_WIDTH.sub("", text)
    text = re.sub(r"http\S+|www\.\S+", "", text)
    text = re.sub(r"\S+@\S+", "", text)
    text = TIMESTAMP.sub("", text)
    text = REPEAT.sub(r"\1\1", text)
    return re.sub(r"\s+", " ", text).strip()


def preprocess(df):
    """원본 DataFrame을 받아 표준 9개 열의 전처리 결과를 돌려준다."""
    # 1. 조원 수집 도구의 'comment_text'를 표준 'text_raw'로 맞춤
    if "comment_text" in df.columns and "text_raw" not in df.columns:
        df = df.rename(columns={"comment_text": "text_raw"})

    # 2. 중복 제거 (같은 작성자의 같은 문구; author_hash가 없으면 comment_id 기준)
    id_col = "author_hash" if "author_hash" in df.columns else "comment_id"
    df = df.drop_duplicates(subset=[id_col, "text_raw"])

    # 3. 동일 문구 3회 이상 복사·붙여넣기 도배 제거
    value_counts = df["text_raw"].value_counts()
    df = df[~df["text_raw"].isin(value_counts[value_counts >= 3].index)]

    # 4. 장문/가사 복붙 제거
    df = df[~df["text_raw"].apply(is_long_or_lyrics)]

    # 5. text_clean 생성 (원본에 있던 값은 덮어씀)
    df = df.assign(text_clean=df["text_raw"].astype(str).apply(clean_text))

    # 6. 빈 문자열·결측·2자 미만 제거
    df = df[df["text_clean"] != ""]
    df = df.dropna(subset=["text_clean"])
    df = df[df["text_clean"].str.len() >= 2]

    # 7. 정치 댓글 및 무의미한 반복 제거
    df = df[~df["text_clean"].apply(is_political_or_noise)]

    # 8. 감정·표현 분석용 text_norm 생성 (행은 바꾸지 않음)
    df = df.assign(text_norm=df["text_raw"].apply(normalize_text))

    # 9. 표준 열 순서로 정렬 (없는 열은 빈 값)
    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[STANDARD_COLUMNS]


def process_file(src, dst):
    df = pd.read_csv(src, encoding="utf-8-sig")
    has_author = "author_hash" in df.columns
    out = preprocess(df)
    out.to_csv(dst, index=False, encoding="utf-8-sig")
    print(f"• {src.name}: {len(df)}건 → {len(out)}건 ({len(df) - len(out)}건 제거)")
    if not has_author:
        print("  ⚠ 원본에 author_hash가 없어 결과의 author_hash가 비어 있습니다. "
              "rescene_analysis.py에서 사용할 수 없습니다.")


def add_norm(path):
    """이미 전처리된 파일에 text_norm 열만 (다시) 계산해 넣는다. 다른 열과 행은 그대로 둔다."""
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    df["text_norm"] = df["text_raw"].apply(normalize_text)
    df = df[[c for c in df.columns if c != "text_norm"] + ["text_norm"]]
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"• {path.name}: text_norm 갱신 ({len(df)}행)")


def main():
    parser = argparse.ArgumentParser(description="data/raw → data/processed 댓글 전처리")
    parser.add_argument("keys", nargs="*", help="처리할 파일 키 (예: A1 B4). 생략하면 전체")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--out-dir", type=Path, default=PROCESSED_DIR)
    parser.add_argument("--overwrite", action="store_true", help="이미 있는 결과 파일도 덮어씀")
    parser.add_argument("--add-norm", action="store_true",
                        help="out-dir의 기존 결과 파일에 text_norm 열만 추가·갱신")
    args = parser.parse_args()

    if args.add_norm:
        if args.keys:
            targets = [args.out_dir / f"{key}comments.csv" for key in args.keys]
        else:
            targets = sorted(args.out_dir.glob("*comments.csv"))
        missing = [t for t in targets if not t.exists()]
        if missing or not targets:
            parser.error(f"결과 파일이 없습니다: {[str(t) for t in missing] or args.out_dir}")
        for target in targets:
            add_norm(target)
        return

    if args.keys:
        sources = [args.raw_dir / f"{key}comments.csv" for key in args.keys]
    else:
        sources = sorted(args.raw_dir.glob("*comments.csv"))
    missing = [s for s in sources if not s.exists()]
    if missing or not sources:
        parser.error(f"원본 파일이 없습니다: {[str(s) for s in missing] or args.raw_dir}")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for src in sources:
        dst = args.out_dir / src.name
        if dst.exists() and not args.overwrite:
            print(f"• {src.name}: 결과 파일이 이미 있어 건너뜀 (--overwrite로 덮어쓰기)")
            continue
        process_file(src, dst)


if __name__ == "__main__":
    main()
