"""Clean raw comment CSVs into data/processed (발표자료의 전처리 기준)."""

from __future__ import annotations

from config import PROCESSED_DIR, RAW_DIR


def remove_duplicates(df):
    # TODO: 같은 댓글 반복 도배 시 1건만 남김
    raise NotImplementedError


def normalize_text(text: str) -> str:
    # TODO: 반복 문자 정리 (ㅋㅋㅋㅋㅋㅋ → ㅋㅋ)
    # TODO: URL, 불필요한 특수문자, 타임스탬프(2:15) 제거
    # TODO: 의미 있는 이모티콘과 구어체 표현은 보존
    raise NotImplementedError


def main() -> int:
    # TODO: RAW_DIR의 comments_*.csv를 읽어 정제 후 PROCESSED_DIR에 저장
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
