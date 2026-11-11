import pandas as pd
import re
from pathlib import Path

def clean_text(text):
    if not isinstance(text, str):
        return ""
    # 1. URL 및 이메일 제거[cite: 7]
    text = re.sub(r'http\S+|www\.\S+|https\S+', '', text, flags=re.MULTILINE)
    text = re.sub(r'\S+@\S+', '', text)
    # 2. 한글, 영문, 숫자, 기본 문장부호만 남기고 특수문자/이모지 제거[cite: 7]
    text = re.sub(r'[^가-힣a-zA-Z0-9\s.,?!]', ' ', text)
    # 3. 연속 공백 정돈[cite: 7]
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def process_file(file_path):
    print(f"\n==========================================")
    print(f"▶ [{file_path.name}] 전처리 작업을 시작합니다...")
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

    # 1. 중복 제거 (작성자 ID + 본문 조합 또는 본문 단독)[cite: 7]
    id_cols = [c for c in df.columns if c in ['author_id', 'comment_id', 'author', 'id']]
    text_cols = [c for c in df.columns if c in ['text_raw', 'comment', 'text', 'content']]
    
    id_col = id_cols[0] if id_cols else None
    text_col = text_cols[0] if text_cols else df.columns[0] # 지정된 컬럼이 없으면 첫 번째 컬럼 사용

    print(f"• 감지된 본문 컬럼: '{text_col}' / ID 컬럼: '{id_col}'")

    if id_col and text_col in df.columns:
        df = df.drop_duplicates(subset=[id_col, text_col])
    else:
        df = df.drop_duplicates(subset=[text_col])

    # 2. 텍스트 정제 적용[cite: 7]
    df['text_clean'] = df[text_col].astype(str).apply(clean_text)

    # 3. 결측치 및 빈 문자열 제거[cite: 7]
    df = df[df['text_clean'] != '']
    df = df.dropna(subset=['text_clean'])

    # 4. 2자 미만 짧은 댓글 제거[cite: 7]
    df = df[df['text_clean'].str.len() >= 2]

    final_len = len(df)
    print(f"• 전처리 완료: {initial_len}건 중 {final_len}건 남음 ({initial_len - final_len}건 제거됨)")

    # 덮어쓰기 저장
    df.to_csv(file_path, index=False, encoding='utf-8-sig')
    print(f"✅ [{file_path.name}] 저장 완료!\n")

if __name__ == "__main__":
    # data_A 폴더 내의 CSV 파일들만 지목해서 전처리 실행
    data_b_folder = Path("./data_B")
    
    if data_b_folder.exists():
        # test_comments.csv를 제외한 나머지 데이터 파일 전처리
        csv_files = [f for f in data_b_folder.glob("*.csv") if f.name != "test_comments.csv"]
        print(f"=== data_B 폴더 내 {len(csv_files)}개 파일 전처리 시작 ===")
        for csv_file in csv_files:
            process_file(csv_file)
    else:
        print("data_B 폴더를 찾을 수 없습니다.")