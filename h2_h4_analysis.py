"""H2(관심 확장)·H4(외부·광고 콘텐츠 언급) 검증

실행:
    python h2_h4_analysis.py                       # data/processed → results/
    python h2_h4_analysis.py --data DIR --out DIR

표준 라이브러리만 사용한다. 입력은 preprocess.py가 만든 A1–C5comments.csv이며,
키워드 매칭은 자모·이모지와 타임스탬프가 정리된 text_norm 열 기준이다.

H2. 개인(원이)에 대한 관심과 함께 그룹 또는 음악에 대한 관심을 나타내는 댓글이 관찰될 것이다.
    → 원이를 언급한 댓글을 PPT의 관심 확산 패턴으로 분류하고 비율을 낸다.
H4. 외부·광고 콘텐츠에서도 원이 또는 리센느를 자발적으로 언급하는 댓글이 관찰될 것이다.
    → 이벤트 응모 댓글을 제외하고 C 영상의 원이·리센느 언급 비율을 낸다.
       C는 리센느가 출연한 광고이므로, 그룹 언급보다 '원이 개인 언급'이 핵심 근거다.
"""
import argparse
import csv
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
KEYS = [f"{c}{n}" for c in "ABC" for n in range(1, 6)]
CATEGORY = {"A": "개인·예능", "B": "음악", "C": "외부·광고"}

# rescene_analysis.py의 WONI는 조사를 나열하는 방식이라 '원이야', '원이씨', '원이와',
# '원이님이', '원이에게' 등을 놓친다. 앞에 한글·숫자가 붙지 않은 '원이'는 모두 이름으로 본다.
# (앞 글자 제한으로 '만원이', '1000원이', '병원이' 같은 경우는 제외된다)
WONI = re.compile(r"(?<![가-힣0-9])원이|\bwoni\b", re.I)
GROUP = re.compile(r"리센느|rescene|센둥이", re.I)
MUSIC = re.compile(
    r"노래|음악|뮤비|뮤직비디오|음원|앨범|가사|멜로디|후렴"
    r"|러브\s*어택|love\s*attack|블룸|bloom|프리티\s*걸|pretty\s*girl|요요|yoyo"
    r"|\bsong|\bmusic|\bmv\b",
    re.I,
)
# 광고 이벤트 응모 댓글 (명시적인 응모 표현만; '이벤트 해주세요' 같은 요청은 남긴다)
# C(광고) 영상에만 적용한다. A·B에서는 '로또 당첨되게 해주세요' 같은 일반 댓글이 걸리기 때문.
EVENT = re.compile(r"참여\s*완료|응모|당첨|추첨|기프티콘|경품|이벤트\s*참여")

PATTERNS = ["개인만", "개인+그룹", "개인+음악", "개인+그룹+음악"]
EXPANSION = PATTERNS[1:]  # 그룹 또는 음악으로 확장된 패턴


def wilson(k, n, z=1.96):
    """비율 k/n의 95% Wilson 신뢰구간 (%, 소수 첫째 자리)"""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (round(100 * max(0.0, center - half), 1), round(100 * min(1.0, center + half), 1))


def pct(k, n):
    return round(100 * k / n, 1) if n else 0.0


def load(data_dir):
    videos = {}
    csv.field_size_limit(10**9)
    for key in KEYS:
        with (data_dir / f"{key}comments.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        if rows and "text_norm" not in rows[0]:
            raise SystemExit(f"{key}: text_norm 열이 없습니다. python preprocess.py --add-norm 을 먼저 실행하세요.")
        videos[key] = rows
    return videos


def pattern_of(text):
    """원이 언급 댓글의 관심 확산 패턴 (원이 미언급이면 None)"""
    if not WONI.search(text):
        return None
    group, music = bool(GROUP.search(text)), bool(MUSIC.search(text))
    return PATTERNS[group + 2 * music]


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def print_table(header, rows):
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    for line in [header] + rows:
        print("  " + "  ".join(str(x).rjust(w) for x, w in zip(line, widths)))


# ---------------------------------------------------------------- H2

def analyze_h2(videos, out_dir, examples_per_cell=5):
    print("\n" + "=" * 70)
    print("H2. 원이 언급 댓글의 관심 확산 패턴")
    print("=" * 70)

    groups = {key: key for key in KEYS}
    groups.update({c: c for c in "ABC"})
    counts = defaultdict(Counter)       # 그룹키 → 패턴별 건수
    totals = Counter()                  # 그룹키 → 전체 댓글 수
    examples = defaultdict(list)        # (분류, 패턴) → 댓글
    for key, rows in videos.items():
        for r in rows:
            pattern = pattern_of(r["text_norm"])
            for g in (key, key[0]):
                totals[g] += 1
                if pattern:
                    counts[g][pattern] += 1
            if pattern in EXPANSION:
                examples[key[0], pattern].append((key, r["comment_id"], r["text_norm"]))

    header = ["구분", "전체", "원이언급", "개인만", "개인+그룹", "개인+음악", "개인+그룹+음악",
              "확장(건)", "확장/원이언급(%)", "95%CI", "확장/전체(%)"]
    table = []
    for g in KEYS + list("ABC"):
        c, n = counts[g], totals[g]
        woni = sum(c.values())
        expanded = sum(c[p] for p in EXPANSION)
        lo, hi = wilson(expanded, woni)
        label = f"{g} 전체({CATEGORY[g]})" if g in CATEGORY else g
        table.append([label, n, woni, *(c[p] for p in PATTERNS), expanded,
                      pct(expanded, woni), f"{lo}–{hi}", pct(expanded, n)])
    print_table(header, table[-3:])
    print("  (영상별 결과는 results/h2_patterns.csv)")
    write_csv(out_dir / "h2_patterns.csv", header, table)

    rng = random.Random(3054)
    sample_rows = []
    print("\n  패턴별 사례 (분류별 무작위 2건)")
    for category in "ABC":
        for pattern in EXPANSION:
            pool = examples[category, pattern]
            picked = rng.sample(pool, min(examples_per_cell, len(pool)))
            for i, (key, cid, text) in enumerate(picked):
                sample_rows.append([category, pattern, key, cid, text])
                if i < 2:
                    print(f"  [{category} {pattern}] {key}: {text[:80]}")
    write_csv(out_dir / "h2_examples.csv", ["분류", "패턴", "영상", "comment_id", "text_norm"], sample_rows)


# ---------------------------------------------------------------- H4

def analyze_h4(videos, out_dir, examples_per_video=10):
    print("\n" + "=" * 70)
    print("H4. 영상별 원이·리센느 언급 비율 (이벤트 응모 댓글 제외)")
    print("=" * 70)

    header = ["영상", "분류", "전체", "이벤트제외(C만)", "분석대상", "원이언급", "원이(%)", "원이95%CI",
              "리센느언급", "리센느(%)", "원이또는리센느", "합계(%)"]
    table = []
    excluded_rows = []
    example_rows = []
    rng = random.Random(3054)
    for key, rows in videos.items():
        kept = []
        for r in rows:
            if key.startswith("C") and EVENT.search(r["text_norm"]):
                excluded_rows.append([key, r["comment_id"], r["text_norm"]])
            else:
                kept.append(r)
        n = len(kept)
        woni = [r for r in kept if WONI.search(r["text_norm"])]
        group = sum(bool(GROUP.search(r["text_norm"])) for r in kept)
        either = sum(bool(WONI.search(r["text_norm"]) or GROUP.search(r["text_norm"])) for r in kept)
        lo, hi = wilson(len(woni), n)
        table.append([key, CATEGORY[key[0]], len(rows), len(rows) - n, n, len(woni), pct(len(woni), n),
                      f"{lo}–{hi}", group, pct(group, n), either, pct(either, n)])
        if key.startswith("C"):
            for r in rng.sample(woni, min(examples_per_video, len(woni))):
                example_rows.append([key, r["comment_id"], r["text_norm"]])

    print_table(header, [row for row in table if row[0].startswith("C")])
    print("\n  참고: A·B 영상의 같은 지표")
    print_table(header, [row for row in table if not row[0].startswith("C")])
    write_csv(out_dir / "h4_mentions.csv", header, table)
    write_csv(out_dir / "h4_woni_examples.csv", ["영상", "comment_id", "text_norm"], example_rows)
    write_csv(out_dir / "h4_excluded_events.csv", ["영상", "comment_id", "text_norm"], excluded_rows)

    print("\n  C 영상 원이 언급 사례 (영상별 1건)")
    seen = set()
    for key, _, text in example_rows:
        if key not in seen:
            seen.add(key)
            print(f"  {key}: {text[:80]}")


def main():
    parser = argparse.ArgumentParser(description="H2·H4 검증")
    parser.add_argument("--data", type=Path, default=BASE / "data" / "processed")
    parser.add_argument("--out", type=Path, default=BASE / "results")
    args = parser.parse_args()

    videos = load(args.data)
    args.out.mkdir(parents=True, exist_ok=True)
    print("전체 댓글:", sum(map(len, videos.values())))
    analyze_h2(videos, args.out)
    analyze_h4(videos, args.out)
    print(f"\n결과 CSV: {args.out}/h2_patterns.csv, h2_examples.csv, h4_mentions.csv, "
          "h4_woni_examples.csv, h4_excluded_events.csv")


if __name__ == "__main__":
    main()
