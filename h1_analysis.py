"""H1(신규 이용자 표현 비율: 개인·예능 > 음악) 검증

실행:
    python h1_analysis.py                          # data/processed → results/
    python h1_analysis.py --data DIR --out DIR

표준 라이브러리만 사용한다. 키워드 매칭은 text_norm 열 기준이다.

H1. 개인·예능형 콘텐츠(A)에서 신규 이용자 표현 댓글의 비율이 음악 콘텐츠(B)보다 높을 것이다.
    신규 이용자 표현 비율 = 7유형 중 하나 이상이 포함된 댓글 수 ÷ 전체 분석 댓글 수 × 100

검정은 두 가지로 한다.
  1) 댓글 단위: A·B 전체 댓글을 합쳐 2×2 카이제곱 검정과 비율비(RR)
  2) 영상 단위: 영상 5개씩의 비율을 Mann-Whitney U 정확 검정으로 비교
     (A5 하나가 A 댓글의 68%를 차지하므로, 영상 단위 결과도 함께 봐야 한다)
"""
import argparse
import math
import random
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import re

from rescene_analysis import CATEGORY, KEYS, load, pct, print_table, wilson, write_csv

BASE = Path(__file__).resolve().parent

# PPT '신규 이용자 표현 분석'의 7유형.
# 정밀도를 우선해, 기존 팬도 흔히 쓰는 표현(문장 끝 '처음봄', '정주행', '입덕영상' 등)은 뺐다.
TYPES = {
    "최초 발견": (
        r"(?:처음|첨)\s*(?:알았|알게|봤는데|보는데|봤어요|봤습니다)"
        r"|오늘\s*(?:처음|첨)\s*(?:봤|보|알)"
        r"|이제(?:야|서야)?\s*(?:알았|알게)"
        r"|(?:리센느|원이|얘네|이\s*그룹|이\s*친구들|이\s*애들|애들|아이돌)\S{0,3}\s*(?:몰랐는데|모르는데|모르고|몰랐어)"
        r"|first time (?:seeing|watching|hearing)|just (?:found|discovered)|never heard of"
    ),
    "추천 유입": (
        r"알고리즘\S*\s*(?:타고|따라|덕분|때문|으로|로|에\s*(?:떠|떴|뜨|이끌|끌려|나와)|이\s*(?:데려|보여|추천|인도|이끌|띄워))"
        r"|추천\s*(?:으로|에\s*(?:떠|떴|뜨)|떠|떴|해줘서)"
        r"|유입\s*(?:됐|되었|돼서|되어|입니다|이에요|임|했|함|1인|인데)"
        r"|(?:쇼츠|숏츠|광고)\S{0,2}\s*(?:보고|타고)\s*(?:왔|옴|들어|넘어|여기)"
        r"|algorithm (?:brought|led|recommended|sent)|recommended (?:this|me)|came (?:here )?from"
    ),
    "인물 탐색": (
        r"(?:얘네|얘|이\s*분|저\s*분|이\s*친구들?|이\s*사람|이\s*여자|이\s*애들?|아이돌|가수|여자분?|언니|금발\S*)\S{0,3}\s*누구"
        r"|(?:멤버|애|여자분?|친구|언니|분)\S{0,2}\s*이름(?:이|은)?\s*(?:뭐|머)"
        r"|who\s*is\s*(?:she|this|that)|who'?s\s*(?:she|this|that)"
    ),
    "추가 탐색": (
        r"찾아\s*(?:봤|봄|보니|보게|보다가|보고\s*왔|보고\s*있)"
        r"|검색\s*(?:해서|해봤|해보니|해 봤|했|하다가|해봄|해보고)"
    ),
    "그룹 발견": (
        r"(?:리센느|아이돌|가수|걸그룹)(?:였|이었)(?:구나|어|네|다니|군|던)"
        r"|(?:유튜버|인플루언서|개그맨|연예인|배우|일반인|크리에이터)인\s*(?:줄|줄로)\s*(?:알았|만)"
        r"|(?:아이돌|가수|걸그룹)(?:인|인지)\s*(?:줄\s*)?몰"
        r"|이\s*노래\s*리센느(?:였|이었|노래|곡|꺼|거)"
        r"|(?:was|is) (?:an idol|in a (?:girl )?group)"
    ),
    "음악 탐색": (
        r"(?:노래|음악|곡|뮤비|앨범)\S*\s*(?:들어\s*(?:봐야|볼|봤|보니|봄|보게)|들으러|찾아\s*(?:들|봤|보)|보러\s*(?:왔|옴|가))"
        r"|(?:go|gonna) (?:listen|check out)"
    ),
    "팬 전환": (
        r"(?<!안\s)입덕(?!\s*(?:용|컷|영상|안))"
        r"|(?:팬|리마인)(?:이)?\s*(?:됨|됐|되었|되어|되버|돼버|됬|되기로|됩니다)"
        r"|덕질\s*시작"
        r"|구독\s*(?:박|누르|눌렀|완료|하고\s*갑|했습니다|했어요|하러|함\b)|즉구"
        r"|became a fan|new fan|subscribed"
    ),
}
PATTERNS = {name: re.compile(p, re.I) for name, p in TYPES.items()}
NAMES = list(TYPES)


def classify(text):
    """댓글에 포함된 신규 이용자 표현 유형 목록"""
    return [name for name, p in PATTERNS.items() if p.search(text)]


# ---------------------------------------------------------------- 통계

def chi2_2x2(k1, n1, k2, n2):
    """2×2 카이제곱(연속성 보정 없음). (χ², p) 반환. 자유도 1."""
    table = [[k1, n1 - k1], [k2, n2 - k2]]
    total = n1 + n2
    cols = [k1 + k2, total - k1 - k2]
    chi2 = 0.0
    for row, n in zip(table, (n1, n2)):
        for observed, col in zip(row, cols):
            expected = n * col / total
            if expected:
                chi2 += (observed - expected) ** 2 / expected
    return chi2, math.erfc(math.sqrt(chi2 / 2))


def risk_ratio(k1, n1, k2, n2, z=1.96):
    """비율비 (k1/n1)/(k2/n2)와 95% CI (로그 정규 근사)"""
    if not (k1 and k2):
        return float("nan"), float("nan"), float("nan")
    rr = (k1 / n1) / (k2 / n2)
    se = math.sqrt(1 / k1 - 1 / n1 + 1 / k2 - 1 / n2)
    return rr, rr * math.exp(-z * se), rr * math.exp(z * se)


def mann_whitney_exact(a, b):
    """두 표본의 Mann-Whitney U와 정확 양측 p값 (표본이 작을 때용)"""
    def u_stat(x, y):
        return sum((xi > yi) + 0.5 * (xi == yi) for xi in x for yi in y)

    pooled = a + b
    u_obs = u_stat(a, b)
    center = len(a) * len(b) / 2
    extreme = total = 0
    for idx in combinations(range(len(pooled)), len(a)):
        chosen = set(idx)
        x = [pooled[i] for i in chosen]
        y = [pooled[i] for i in range(len(pooled)) if i not in chosen]
        total += 1
        extreme += abs(u_stat(x, y) - center) >= abs(u_obs - center) - 1e-9
    return u_obs, extreme / total


def holm(pvalues):
    """Holm 보정 p값 (입력 순서 유지)"""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.0] * len(pvalues)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


def fmt_p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


# ---------------------------------------------------------------- 분석

def analyze(videos, out_dir, examples_per_cell=10):
    totals = Counter()
    any_hits = Counter()
    type_hits = defaultdict(Counter)
    examples = defaultdict(list)
    for key, rows in videos.items():
        for r in rows:
            found = classify(r["text_norm"])
            for g in (key, key[0]):
                totals[g] += 1
                any_hits[g] += bool(found)
                type_hits[g].update(found)
            for name in found:
                examples[key[0], name].append((key, r["comment_id"], r["text_norm"]))

    # 1. 영상·분류별 비율
    print("=" * 70)
    print("H1-1. 신규 이용자 표현 비율 (7유형 중 하나 이상)")
    print("=" * 70)
    header = ["구분", "전체", "신규표현", "비율(%)", "95%CI", *NAMES]
    table = []
    for g in KEYS + list("ABC"):
        lo, hi = wilson(any_hits[g], totals[g])
        label = f"{g} 전체({CATEGORY[g]})" if g in CATEGORY else g
        table.append([label, totals[g], any_hits[g], pct(any_hits[g], totals[g]), f"{lo}–{hi}",
                      *(type_hits[g][n] for n in NAMES)])
    print_table(header, table)
    write_csv(out_dir / "h1_by_video.csv", header, table)

    # 2. A vs B 검정
    print("\n" + "=" * 70)
    print("H1-2. A(개인·예능) vs B(음악) 검정")
    print("=" * 70)
    kA, nA, kB, nB = any_hits["A"], totals["A"], any_hits["B"], totals["B"]
    chi2, p = chi2_2x2(kA, nA, kB, nB)
    rr, rr_lo, rr_hi = risk_ratio(kA, nA, kB, nB)
    rate_a = [pct(any_hits[k], totals[k]) for k in KEYS if k[0] == "A"]
    rate_b = [pct(any_hits[k], totals[k]) for k in KEYS if k[0] == "B"]
    u, p_mw = mann_whitney_exact(rate_a, rate_b)
    summary = [
        ["댓글 단위", "A 비율(%)", pct(kA, nA)],
        ["댓글 단위", "B 비율(%)", pct(kB, nB)],
        ["댓글 단위", "비율비 A/B", f"{rr:.2f} (95%CI {rr_lo:.2f}–{rr_hi:.2f})"],
        ["댓글 단위", "카이제곱", f"χ²={chi2:.1f}, p={fmt_p(p)}"],
        ["영상 단위", "A 영상별 비율(%)", " / ".join(map(str, rate_a))],
        ["영상 단위", "B 영상별 비율(%)", " / ".join(map(str, rate_b))],
        ["영상 단위", "평균 A vs B(%)",
         f"{sum(rate_a) / len(rate_a):.2f} vs {sum(rate_b) / len(rate_b):.2f}"],
        ["영상 단위", "Mann-Whitney U", f"U={u:g}/25, 정확 양측 p={p_mw:.3f}"],
    ]
    print_table(["단위", "항목", "값"], summary)
    write_csv(out_dir / "h1_test.csv", ["단위", "항목", "값"], summary)

    # 3. 유형별 A vs B
    print("\n" + "=" * 70)
    print("H1-3. 유형별 A vs B (Holm 보정)")
    print("=" * 70)
    rows = []
    pvalues = []
    for name in NAMES:
        a, b = type_hits["A"][name], type_hits["B"][name]
        _, p_type = chi2_2x2(a, nA, b, nB)
        rr_t, lo_t, hi_t = risk_ratio(a, nA, b, nB)
        pvalues.append(p_type)
        rows.append([name, a, pct(a, nA), b, pct(b, nB), f"{rr_t:.2f}", f"{lo_t:.2f}–{hi_t:.2f}"])
    for row, p_raw, p_adj in zip(rows, pvalues, holm(pvalues)):
        row += [fmt_p(p_raw), fmt_p(p_adj)]
    header = ["유형", "A건수", "A(%)", "B건수", "B(%)", "비율비A/B", "95%CI", "p", "p(Holm)"]
    print_table(header, rows)
    write_csv(out_dir / "h1_by_type.csv", header, rows)

    # 4. 사례 (분류 정확도 확인용)
    rng = random.Random(3054)
    sample_rows = []
    for category in "ABC":
        for name in NAMES:
            pool = examples[category, name]
            for key, cid, text in rng.sample(pool, min(examples_per_cell, len(pool))):
                sample_rows.append([category, name, key, cid, text, ""])
    write_csv(out_dir / "h1_examples.csv",
              ["분류", "유형", "영상", "comment_id", "text_norm", "정답여부(O/X)"], sample_rows)
    print("\n  유형별 사례 1건 (A)")
    for name in NAMES:
        pool = examples["A", name]
        if pool:
            print(f"  [{name}] {pool[0][2][:80]}")


def main():
    parser = argparse.ArgumentParser(description="H1 검증")
    parser.add_argument("--data", type=Path, default=BASE / "data" / "processed")
    parser.add_argument("--out", type=Path, default=BASE / "results")
    args = parser.parse_args()
    videos = load(args.data)
    args.out.mkdir(parents=True, exist_ok=True)
    analyze(videos, args.out)
    print(f"\n결과 CSV: {args.out}/h1_by_video.csv, h1_test.csv, h1_by_type.csv, h1_examples.csv")


if __name__ == "__main__":
    main()
