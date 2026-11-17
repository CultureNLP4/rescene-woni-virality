import pandas as pd
import re
from pathlib import Path

# 1. 정치 관련 키워드 목록 (필요에 따라 단어를 추가하거나 빼도 됩니다)
POLITICAL_KEYWORDS = [
    "대통령", "국회", "국회의원", "여당", "야당", "민주당", "국민의힘", "국힘",
    "좌파", "우파", "빨갱이", "수꼴", "대깨", "찍먹", "탄핵", "계엄", "선동",
    "정권", "정부", "총선", "대선", "보수", "진보", "페미", "일베", "메갈",
    "윤석열", "이재명", "문재인", "박근혜", "한동훈", "조국"
]

def is_long_or_lyrics(raw_text):
    """원본 댓글(text_raw) 기준으로 12줄 이상이거나 글자 수가 너무 긴 가사/장문 도배면 True"""
    if not isinstance(raw_text, str):
        return True
    
    # ① 줄바꿈(\n) 기준으로 12줄 이상인 댓글 제거 (가사 복붙 등)
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    if len(lines) >= 12:
        return True
        
    # ② 줄바꿈 없이 한 줄로 길게 쓴 가사/장문 도배도 막기 위해 400자 이상 제거
    if len(raw_text) >= 400:
        return True
        
    return False

def is_political_or_noise(clean_text_str):
    """정치 키워드가 포함되었거나 의미 없는 반복 도배면 True"""
    if not clean_text_str:
        return True
        
    # ① 정치 관련 키워드 포함 여부 확인
    for kw in POLITICAL_KEYWORDS:
        if kw in clean_text_str:
            return True
            
    # ② 똑같은 글자가 5번 이상 연속 반복되는 도배 (예: ㅋㅋㅋㅋㅋㅋㅋ, 아아아아아)
    if re.search(r'(.)\1{4,}', clean_text_str):
        return True
        
    # ③ 한글/영문 없이 자음·모음만 있거나 숫자·기호로만 이루어진 경우 (예: ㅋㅋㅋ, 1234)
    if not re.search(r'[가-힣a-zA-Z]', clean_text_str):
        return True

    return False

def clean_text(text):
    if not isinstance(text, str):
        return ""
    # 1. URL 및 이메일 제거
    text = re.sub(r'http\S+|www\.\S+|https\S+', '', text, flags=re.MULTILINE)
    text = re.sub(r'\S+@\S+', '', text)
    # 2. 한글, 영문, 숫자, 기본 문장부호만 남기고 특수문자/이모지 제거
    text = re.sub(r'[^가-힣a-zA-Z0-9\s.,?!]', ' ', text)
    # 3. 연속 공백 정돈
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def process_file(file_path):
    print(f"\n==========================================")
    print(f"▶ [{file_path.name}] 전처리 시작 (장문/가사 + 정치 필터 포함)")
    print(f"==========================================")
    
    if not file_path.exists():
        print(f"❌ 오류: 파일이 존재하지 않습니다 -> {file_path}")
        return

    try:
        df = pd.read_csv(file_path, encoding='utf-8-sig')
    except Exception as e:
        print(f"❌ CSV 로드 실패: {e}")
        return

    initial_len = len(df)
    print(f"• 원본 데이터 건수: {initial_len}행")

    # 컬럼 자동 감지 (author_hash 유지)
    id_cols = [c for c in df.columns if c in ['author_hash', 'author_id', 'comment_id', 'author', 'id']]
    text_cols = [c for c in df.columns if c in ['text_raw', 'comment', 'text', 'content']]
    
    id_col = id_cols[0] if id_cols else None
    text_col = text_cols[0] if text_cols else df.columns[0]

    print(f"• 감지된 본문 컬럼: '{text_col}' / ID 컬럼: '{id_col}'")

    # 1. 중복 제거
    if id_col and text_col in df.columns:
        df = df.drop_duplicates(subset=[id_col, text_col])
    else:
        df = df.drop_duplicates(subset=[text_col])

    # 2. 동일 문구 3회 이상 복사·붙여넣기 도배 제거
    value_counts = df[text_col].value_counts()
    repeated_texts = value_counts[value_counts >= 3].index
    df = df[~df[text_col].isin(repeated_texts)]

    # 3. [추가] 줄바꿈 12행 이상 또는 400자 이상 극단적 장문(가사 복붙 등) 먼저 제거
    before_long = len(df)
    df = df[~df[text_col].apply(is_long_or_lyrics)]
    long_removed = before_long - len(df)

    # 4. 텍스트 정제 적용
    df['text_clean'] = df[text_col].astype(str).apply(clean_text)

    # 5. 결측치, 빈 문자열, 2자 미만 짧은 댓글 제거
    df = df[df['text_clean'] != '']
    df = df.dropna(subset=['text_clean'])
    df = df[df['text_clean'].str.len() >= 2]

    # 6. [추가] 정치 댓글 및 무의미한 반복 기호 필터 적용
    before_pol = len(df)
    df = df[~df['text_clean'].apply(is_political_or_noise)]
    pol_removed = before_pol - len(df)

    final_len = len(df)
    print(f"• 장문/가사(12행 이상) 제거: {long_removed}건")
    print(f"• 정치/노이즈 댓글 제거: {pol_removed}건")
    print(f"• 전처리 최종 완료: {initial_len}건 중 {final_len}건 남음 (총 {initial_len - final_len}건 제거됨)")

    # 덮어쓰기 저장
    df.to_csv(file_path, index=False, encoding='utf-8-sig')
    print(f"✅ [{file_path.name}] 저장 완료!\n")

if __name__ == "__main__":
    # data 폴더 내의 모든 CSV 파일 한 번에 전처리 실행
    data_folder = Path("./data")
    
    if data_folder.exists():
        csv_files = [f for f in data_folder.glob("*.csv") if f.name not in ["test_comments.csv", "my_data.csv"]]
        print(f"=== data 폴더 내 {len(csv_files)}개 파일 전처리 시작 ===")
        for csv_file in csv_files:
            process_file(csv_file)
    else:
        print("data 폴더를 찾을 수 없습니다.")
