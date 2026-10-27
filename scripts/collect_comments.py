"""Collect top-level YouTube comments for every video in videos.csv into CSV files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import CONTENT_TYPES, RAW_DIR, VIDEOS_CSV, youtube_api_key


FIELDS = ["comment_id", "video_id", "content_type", "video_url", "video_title",
          "video_published_at", "author_hash", "comment_text", "published_at",
          "updated_at", "like_count", "reply_count", "collected_at"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_author(channel_id: str) -> str:
    # 작성자 식별 정보는 저장하지 않고, 같은 작성자 여부만 구분할 수 있게 해시로 남긴다.
    return hashlib.sha256(channel_id.encode()).hexdigest()[:16] if channel_id else ""


def read_videos(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        videos = [row for row in csv.DictReader(file) if row.get("video_id")]
    for video in videos:
        if video["content_type"] not in CONTENT_TYPES:
            raise RuntimeError(f"알 수 없는 content_type: {video['content_type']} ({video['video_id']})")
    return videos


def get_video_metadata(youtube, video_id: str, content_type: str) -> dict[str, str]:
    response = youtube.videos().list(part="snippet", id=video_id).execute()
    items = response.get("items", [])
    if not items:
        raise RuntimeError(f"영상을 찾을 수 없습니다: {video_id}")
    snippet = items[0]["snippet"]
    return {
        "video_id": video_id,
        "content_type": content_type,
        "video_url": f"https://www.youtube.com/watch?v={video_id}",
        "video_title": snippet["title"],
        "video_published_at": snippet["publishedAt"],
    }


def collect_comments(youtube, video: dict[str, str], max_comments: int | None
                     ) -> tuple[list[dict[str, object]], dict[str, object]]:
    comments: list[dict[str, object]] = []
    seen_ids: set[str] = set()
    page_token: str | None = None
    pages_received = 0
    stop_reason = "no_next_page_token"

    while True:
        try:
            response = youtube.commentThreads().list(
                part="snippet", videoId=video["video_id"], maxResults=100,
                order="time", textFormat="plainText", pageToken=page_token,
            ).execute()
        except HttpError as error:
            stop_reason = f"youtube_api_error_{error.resp.status}"
            break

        pages_received += 1
        collected_at = utc_now()
        for item in response.get("items", []):
            thread = item["snippet"]
            comment = thread["topLevelComment"]
            snippet = comment["snippet"]
            if comment["id"] in seen_ids:
                continue
            seen_ids.add(comment["id"])
            comments.append({
                **video,
                "comment_id": comment["id"],
                "author_hash": hash_author(snippet.get("authorChannelId", {}).get("value", "")),
                "comment_text": snippet.get("textDisplay", ""),
                "published_at": snippet.get("publishedAt", ""),
                "updated_at": snippet.get("updatedAt", ""),
                "like_count": snippet.get("likeCount", 0),
                "reply_count": thread.get("totalReplyCount", 0),
                "collected_at": collected_at,
            })

        page_token = response.get("nextPageToken")
        if max_comments is not None and len(comments) >= max_comments:
            comments = comments[:max_comments]
            stop_reason = "max_comments_reached"
            break
        if not page_token:
            break

    return comments, {
        "video_id": video["video_id"],
        "content_type": video["content_type"],
        "video_url": video["video_url"],
        "comment_scope": "top_level_comments_only",
        "order": "time",
        "max_results_per_page": 100,
        "max_comments": max_comments,
        "pages_received": pages_received,
        "comments_collected": len(comments),
        "more_pages_remaining": bool(page_token),
        "stop_reason": stop_reason,
    }


def write_csv(comments: list[dict[str, object]], path: Path) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(comments)


def main() -> int:
    parser = argparse.ArgumentParser(description="videos.csv의 영상별 YouTube 댓글 CSV 수집")
    parser.add_argument("--videos", type=Path, default=VIDEOS_CSV)
    parser.add_argument("--output-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--max-comments", type=int, default=None, help="영상별 최대 수집 댓글 수")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    try:
        videos = read_videos(args.videos)
        youtube = build("youtube", "v3", developerKey=youtube_api_key())
    except (OSError, RuntimeError) as error:
        print(f"준비 실패: {error}", file=sys.stderr)
        return 1
    if not videos:
        print(f"수집할 영상이 없습니다: {args.videos}", file=sys.stderr)
        return 1

    failed = 0
    for row in videos:
        video_id = row["video_id"]
        started_at = utc_now()
        try:
            video = get_video_metadata(youtube, video_id, row["content_type"])
            comments, log = collect_comments(youtube, video, args.max_comments)
        except (HttpError, RuntimeError) as error:
            print(f"[{video_id}] 수집 실패: {error}", file=sys.stderr)
            failed += 1
            continue
        log["collection_started_at"] = started_at
        log["collection_finished_at"] = utc_now()
        write_csv(comments, args.output_dir / f"comments_{video_id}.csv")
        (args.output_dir / f"collection_log_{video_id}.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{video_id}] {len(comments)}개 수집 ({log['stop_reason']})")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
