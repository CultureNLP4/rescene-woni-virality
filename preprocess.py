import pandas as pd
import re
from pathlib import Path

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
    "text_clean"
]

POLITICAL_KEYWORDS = [
    "대통령", "국회", "국회의원", "여당", "야당", "민주당", "국민의힘", "국힘",
    "좌파", "우파", "빨갱이", "수꼴", "대깨", "찍먹", "탄핵", "계엄", "선동",
    "정권", "정부", "총선", "대선", "보수", "진보", "페미", "일베", "메갈",
    "윤석열", "이재명", "문재인", "박근혜", "한동훈", "조국"
]

def is_long_or_lyrics(raw_text):
    if not isinstance(raw_text, str):
        return True
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if len(lines) >= 12 or len(raw_text) >= 400:
        return True
    return False

def is_political_or_noise(clean_text_str):
    if not clean_text_str:
        return True
    for kw in POLITICAL_KEYWORDS:
        if kw in clean_text_str:
            return True
    if re.search(r'(.)\1{4,}', clean_text_str):
        return True
    if not re.search(r'[가-힣a-zA-Z]', clean_text_str):
        return True
    return False

def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = re.sub(r'http\S+|www\.\S+|https\S+', '', text, flags=re.MULTILINE)
    text = re.sub(r'\S+@\S+', '', text)
    text = re.sub(r'[^가-힣a-zA-Z0-9\s.,?!]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def standardize_and_preprocess(file_path):
    print(f"\n==========================================")
    print(f"▶ [{file_path.name}] 스키마 표준화 + 전처리 시작")
    print(f"==========================================")
    
    try:
        df = pd.read_csv(file_path, encoding='utf-8-sig')
    except Exception:
        df = pd.read_csv(file_path, encoding='cp949')

    initial_len = len(df)

    # 1. 조원 파일의 'comment_text' 컬럼을 우리 표준인 'text_raw'로 이름 변경
    if 'comment_text' in df.columns and 'text_raw' not in df.columns:
        df = df.rename(columns={'comment_text': 'text_raw'})

    # 2. 중복 제거 (author_hash + text_raw 기준)
    df = df.drop_duplicates(subset=['author_hash', 'text_raw'])

    # 3. 동일 문구 3회 이상 복사·붙여넣기 도배 제거
    value_counts = df['text_raw'].value_counts()
    repeated_texts = value_counts[value_counts >= 3].index
    df = df[~df['text_raw'].isin(repeated_texts)]

    # 4. 12행 이상 장문/가사 복붙 제거
    df = df[~df['text_raw'].apply(is_long_or_lyrics)]

    # 5. text_clean 컬럼 새로 생성 (기존에 있던 값 덮어쓰기)
    df['text_clean'] = df['text_raw'].astype(str).apply(clean_text)

    # 6. 결측치, 빈 문자열, 2자 미만 짧은 댓글 제거
    df = df[df['text_clean'] != '']
    df = df.dropna(subset=['text_clean'])
    df = df[df['text_clean'].str.len() >= 2]

    # 7. 정치 댓글 및 무의미한 반복 기호 필터 적용
    df = df[~df['text_clean'].apply(is_political_or_noise)]

    # 8. 불필요한 여분 컬럼 제거 및 우리 표준 9개 컬럼 순서로 정렬
    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df = df[STANDARD_COLUMNS]

    final_len = len(df)
    print(f"• 완료: {initial_len}건 → {final_len}건 남음 ({initial_len - final_len}건 제거)")
    print(f"• 최종 컬럼 구조: {list(df.columns)}")

    df.to_csv(file_path, index=False, encoding='utf-8-sig')
    print(f"✅ [{file_path.name}] 표준 스키마 변환 및 저장 완료!")

if __name__ == "__main__":
    data_folder = Path("./data")
    # B4, B5 및 C1~C5 파일만 타겟팅하여 표준화 + 전처리 실행
    target_files = [f for f in data_folder.glob("*.csv") if f.name.startswith(("B4", "B5", "C"))]
    print(f"=== B4~C5 총 {len(target_files)}개 파일 표준화 및 전처리 시작 ===")
    for csv_file in sorted(target_files):
        standardize_and_preprocess(csv_file)