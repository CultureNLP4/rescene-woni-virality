import argparse
import csv
import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent


def connect_db():
    load_dotenv(BASE / ".env")
    conn_str = os.getenv("SUPABASE_CONNECTION_STRING")
    if not conn_str:
        print("오류: .env에 SUPABASE_CONNECTION_STRING이 없습니다.")
        sys.exit(1)
    return psycopg2.connect(conn_str, sslmode="require", connect_timeout=10)


def check_db():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("SELECT current_database(), current_user")
    db, user = cur.fetchone()
    print(f"DB 연결 성공 / database: {db} / user: {user}")
    cur.close()
    conn.close()


def init_db():
    sql = (BASE / "setup_tables.sql").read_text(encoding="utf-8")
    conn = connect_db()
    cur = conn.cursor()
    cur.execute(sql)
    conn.commit()
    cur.close()
    conn.close()
    print("테이블 생성 완료: lab_videos, lab_comments")


def upload_folder(folder, title, channel):
    folder = Path(folder)
    csv_path = folder / "comments.csv"
    if not csv_path.exists():
        print(f"오류: {csv_path} 를 찾을 수 없습니다.")
        sys.exit(1)

    rows = list(csv.DictReader(csv_path.open(encoding="utf-8-sig")))
    if not rows:
        print("저장할 댓글이 없습니다.")
        return

    video_id = rows[0]["video_id"]
    conn = connect_db()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO public.lab_videos (video_id, title, channel_title, is_demo)
            VALUES (%s, %s, %s, false)
            ON CONFLICT (video_id) DO NOTHING
            """,
            (video_id, title, channel),
        )

        inserted = 0
        for r in rows:
            cur.execute(
                """
                INSERT INTO public.lab_comments
                    (comment_id, video_id, text_raw, published_at,
                     like_count, reply_count, collected_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (comment_id) DO NOTHING
                """,
                (
                    r["comment_id"],
                    r["video_id"],
                    r["text_raw"],
                    r["published_at"],
                    int(r["like_count"] or 0),
                    int(r["reply_count"] or 0),
                    r["collected_at"],
                ),
            )
            inserted += 1

        conn.commit()
        print(f"{folder.name}: {inserted}개 행 저장 시도 완료 (중복 comment_id는 자동 무시)")
    except Exception as e:
        conn.rollback()
        print("오류 발생, 롤백함:", e)
    finally:
        cur.close()
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-db", action="store_true")
    parser.add_argument("--init-db", action="store_true")
    parser.add_argument("--folder", type=str)
    parser.add_argument(
        "--title",
        default="'선거 이겨야 돼' 조급한 트럼프..\"한국이 이상하네\" 독촉 #뉴스다",
    )
    parser.add_argument("--channel", default="JTBC News")
    args = parser.parse_args()

    if args.check_db:
        check_db()
    elif args.init_db:
        init_db()
    elif args.folder:
        upload_folder(args.folder, args.title, args.channel)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()