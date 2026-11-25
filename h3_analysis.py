"""H3(바이럴 전후 음악 콘텐츠 반응 변화) 검증

실행:
    python h3_analysis.py                              # 기준일 2026-05-02 (KST)
    python h3_analysis.py --viral-date 2026-05-22      # 다른 기준일
    python h3_analysis.py --window 90                  # 기준일 앞뒤 90일만 비교

H3. 바이럴 이후 음악 콘텐츠에서 신규 이용자 표현 및 원이·리센느·음악 관련 언급 비율이 증가할 것이다.
    PPT의 비교 항목 4개를 기준일 전후로 비교한다.
      1) 신규 유입 추정 표현 비율 (h1_analysis의 7유형)
      2) 원이·리센느·음악 키워드 언급 비율 (rescene_analysis의 정규식)
      3) 원이 → 그룹 → 음악 관심 확장 패턴 (원이 언급 댓글 중 그룹·음악까지 언급한 비율)
      4) 댓글 감성 (sentiment_analysis.py 결과가 있을 때)

대상은 바이럴 이전에 공개된 음악 콘텐츠 B2(LOVE ATTACK), B3(Bloom), B5(YoYo)이다.
B1·B4는 바이럴 이후 공개되어 '이전' 기간이 없다.

기준일 근거: A4(거제 야호 첫 등장 영상)의 일별 댓글이 2026-05-02에 급증하고(3→19건),
B2 댓글이 뒤따라 늘어난다. 2026-05-22은 A5(거제 1편) 공개일로, 두 번째 급증 시점이다.
"""
import argparse
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from h1_analysis import chi2_2x2, classify as new_user_types, fmt_p, holm, risk_ratio
from rescene_analysis import GROUP, MUSIC, WONI, load, pattern_of, pct, print_table, write_csv
from sentiment_analysis import RAW_LOG, read_done

BASE = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
TARGETS = ["B2", "B3", "B5"]

METRICS = [
    ("신규 이용자 표현", lambda r: bool(new_user_types(r["text_norm"]))),
    ("원이 언급", lambda r: bool(WONI.search(r["text_norm"]))),
    ("리센느 언급", lambda r: bool(GROUP.search(r["text_norm"]))),
    ("음악 언급", lambda r: bool(MUSIC.search(r["text_norm"]))),
    ("원이+그룹/음악 확장", lambda r: pattern_of(r["text_norm"]) not in (None, "개인만")),
]
SENTIMENTS = ["긍정", "부정", "중립", "혼합"]


def kst_date(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(KST).date()


def split(rows, viral, window):
    before, after = [], []
    for r in rows:
        d = kst_date(r["published_at"])
        if window and abs((d - viral).days) > window:
            continue
        (after if d >= viral else before).append(r)
    return before, after


def compare(label, before, after, predicate):
    kb = sum(map(predicate, before))
    ka = sum(map(predicate, after))
    nb, na = len(before), len(after)
    _, p = chi2_2x2(ka, na, kb, nb) if nb and na and (ka + kb) else (0, 1.0)
    rr, lo, hi = risk_ratio(ka, na, kb, nb)
    return [label, nb, kb, pct(kb, nb), na, ka, pct(ka, na),
            round(pct(ka, na) - pct(kb, nb), 1), f"{rr:.2f}", f"{lo:.2f}–{hi:.2f}", p]


def analyze(videos, viral, window, out_dir, suffix):
    sentiment = {cid: row for cid, row in read_done(RAW_LOG).items() if row.get("status") == "ok"}
    header = ["지표", "이전 n", "이전 건수", "이전(%)", "이후 n", "이후 건수", "이후(%)",
              "차이(%p)", "비율비 이후/이전", "95%CI", "p", "p(Holm)"]
    all_rows = []
    groups = {key: videos[key] for key in TARGETS}
    groups["B2+B3+B5"] = [r for key in TARGETS for r in videos[key]]
    for name, rows in groups.items():
        before, after = split(rows, viral, window)
        table = [compare(label, before, after, f) for label, f in METRICS]

        # 감성: 분류된 댓글만 분모로 사용
        sb = [r for r in before if r["comment_id"] in sentiment]
        sa = [r for r in after if r["comment_id"] in sentiment]
        coverage = (len(sb) + len(sa)) / max(1, len(before) + len(after))
        if sb and sa:
            for s in SENTIMENTS:
                table.append(compare(f"감성: {s}", sb, sa,
                                     lambda r, s=s: sentiment[r["comment_id"]]["label"] == s))
        adjusted = holm([row[-1] for row in table])
        for row, p_adj in zip(table, adjusted):
            row[-1] = fmt_p(row[-1])
            row.append(fmt_p(p_adj))

        print(f"\n[{name}] 이전 {len(before)}건 / 이후 {len(after)}건"
              + (f" / 감성 분류 {coverage:.0%}" if sb or sa else " / 감성 결과 없음"))
        print_table(header, table)
        all_rows += [[name, *row] for row in table]
    write_csv(out_dir / f"h3_before_after{suffix}.csv", ["영상", *header], all_rows)


def weekly_counts(videos, out_dir):
    """기준일 판단 근거: 주별 댓글 수 (월요일 시작, KST)"""
    counts = defaultdict(Counter)
    for key, rows in videos.items():
        for r in rows:
            d = kst_date(r["published_at"])
            counts[d - timedelta(days=d.weekday())][key] += 1
    keys = list(videos)
    rows = [[w.isoformat(), *(counts[w][k] for k in keys)] for w in sorted(counts)]
    write_csv(out_dir / "h3_weekly_counts.csv", ["주 시작(KST)", *keys], rows)


def main():
    parser = argparse.ArgumentParser(description="H3 바이럴 전후 비교")
    parser.add_argument("--data", type=Path, default=BASE / "data" / "processed")
    parser.add_argument("--out", type=Path, default=BASE / "results")
    parser.add_argument("--viral-date", type=date.fromisoformat, default=date(2026, 5, 2),
                        help="바이럴 기준일 (KST, 이 날부터 '이후')")
    parser.add_argument("--window", type=int, default=0, help="기준일 앞뒤 N일만 비교 (0이면 전체 기간)")
    args = parser.parse_args()
    videos = load(args.data)
    args.out.mkdir(parents=True, exist_ok=True)
    weekly_counts(videos, args.out)
    print(f"바이럴 기준일 {args.viral_date} (KST)" + (f", 앞뒤 {args.window}일" if args.window else ", 전체 기간"))
    suffix = f"_{args.viral_date:%Y%m%d}" + (f"_w{args.window}" if args.window else "")
    analyze(videos, args.viral_date, args.window, args.out, suffix)
    print(f"\n결과: {args.out}/h3_before_after{suffix}.csv, h3_weekly_counts.csv")


if __name__ == "__main__":
    main()
