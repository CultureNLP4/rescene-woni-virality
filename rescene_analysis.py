"""리센느 원이 댓글 분석 (탐색 분석과 가설 H1–H4 검증)

실행:
    python rescene_analysis.py explore                         # 작성자 선후·월별 추이 등 탐색 분석
    python rescene_analysis.py explore --sample team_sample.csv  # 라벨링용 표본도 생성
    python rescene_analysis.py h1                              # 신규 이용자 표현
    python rescene_analysis.py h2                              # 관심 확장 패턴
    python rescene_analysis.py h2 --bin-days 28                 # H2 곡명 보강 시계열
    python rescene_analysis.py h2 --context-log data/h2_context/labels.jsonl
    python rescene_analysis.py h3                              # 바이럴 전후 (기준일 2026-05-02, 전체 기간)
    python rescene_analysis.py h3 --viral-date 2026-05-22 --window 90
    python rescene_analysis.py h4                              # 광고 영상 언급
    공통 옵션: --data DIR (기본 data/processed), --out DIR (기본 results)

표준 라이브러리만 사용한다. 입력은 preprocess.py가 만든 A1–C5comments.csv이며,
키워드 매칭은 자모·이모지를 보존하고 타임스탬프·URL을 정리한 text_norm 열 기준이다.

H1. 개인·예능형 콘텐츠(A)에서 신규 이용자 표현 댓글의 비율이 음악 콘텐츠(B)보다 높을 것이다.
    신규 이용자 표현 비율 = 7유형 중 하나 이상이 포함된 댓글 수 ÷ 전체 분석 댓글 수 × 100
    1) 댓글 단위: A·B 전체 댓글을 합쳐 2×2 카이제곱 검정과 비율비(RR)
    2) 영상 단위: 영상 5개씩의 비율을 Mann-Whitney U 정확 검정으로 비교
       (A5 하나가 A 댓글의 68%를 차지하므로, 영상 단위 결과도 함께 봐야 한다)
H2. 개인(원이)에 대한 관심과 함께 그룹 또는 음악에 대한 관심을 나타내는 댓글이 관찰될 것이다.
    → 원이를 언급한 댓글을 PPT의 관심 확산 패턴으로 분류하고 비율을 낸다.
    → H2 전용 곡명 사전 또는 문맥 분류 로그로 기준일 이후 고정 영상의 시계열도 낸다.
H3. 바이럴 이후 음악 콘텐츠에서 신규 이용자 표현 및 원이·리센느·음악 관련 언급 비율이 증가할 것이다.
    → 바이럴 이전에 공개된 B2(LOVE ATTACK), B3(Bloom), B5(YoYo)를 기준일 전후로 비교한다.
       B1·B4는 바이럴 이후 공개되어 '이전' 기간이 없다.
       기준일 근거: A4(거제 야호 첫 등장 영상)의 일별 댓글이 2026-05-02에 급증하고(3→19건),
       B2 댓글이 뒤따라 늘어난다. 2026-05-22은 A5(거제 1편) 공개일로, 두 번째 급증 시점이다.
       감성 비교는 sentiment_analysis.py 결과가 있을 때 함께 낸다.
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
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
from statistics import median

BASE = Path(__file__).resolve().parent
KEYS = [f"{c}{n}" for c in "ABC" for n in range(1, 6)]
CATEGORY = {"A": "개인·예능", "B": "음악", "C": "외부·광고"}
KST = timezone(timedelta(hours=9))

NEW = re.compile(r'(?:원이|리센느|rescene)(?:를|을|는|은|도)?\s*(?:(?:오늘|이번에|여기서|이 영상으로)\s*)?처음\s*(?:봤|봄|보는데|알게|알았)|처음\s*(?:보는|알게 된)\s*(?:리센느|rescene)|first time (?:seeing|hearing of|discovering) (?:woni|rescene)', re.I)
# 앞에 한글·숫자가 붙지 않은 '원이'는 뒤에 오는 조사와 관계없이 이름으로 본다('원이야', '원이씨', '원이님이' 포함).
# 앞 글자 제한으로 '만원이', '1000원이', '병원이' 같은 경우는 제외된다.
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
ROUTE = re.compile(r'때문에|덕분에|보고|타고|에서\s*왔|찾아|검색|because|came here|brought me', re.I)
CANDIDATE = re.compile(r'처음|첨\s*(?:봤|보|알|듣)|누구|알고리즘|추천|찾아|입덕|였구나|이었구나|first time|who is|came (?:here|from)|discover', re.I)

PATTERNS = ["개인만", "개인+그룹", "개인+음악", "개인+그룹+음악"]
EXPANSION = PATTERNS[1:]  # 그룹 또는 음악으로 확장된 패턴


# ---------------------------------------------------------------- 공통 함수

def load(data):
    """영상 키 → 댓글 행(dict) 목록. 댓글 ID 중복이나 author_hash 누락이 있으면 중단한다."""
    videos = {}
    ids = set()
    csv.field_size_limit(10**9)
    for key in KEYS:
        with (data / f'{key}comments.csv').open(encoding='utf-8-sig', newline='') as source:
            rows = list(csv.DictReader(source))
        if rows and 'text_norm' not in rows[0]:
            raise SystemExit(f"{key}: text_norm 열이 없습니다. python preprocess.py --add-norm 을 먼저 실행하세요.")
        for r in rows:
            if r['comment_id'] in ids or not r['author_hash'].strip():
                raise ValueError(f'{key}: duplicate comment ID or missing author hash')
            ids.add(r['comment_id'])
            r['text_norm'] = r['text_norm'] or ''
        videos[key] = rows
    return videos


def timestamp(row):
    return datetime.fromisoformat(row['published_at'].replace('Z', '+00:00'))


def pattern_of(text):
    """원이 언급 댓글의 관심 확산 패턴 (원이 미언급이면 None)"""
    if not WONI.search(text):
        return None
    group, music = bool(GROUP.search(text)), bool(MUSIC.search(text))
    return PATTERNS[group + 2 * music]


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


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def print_table(header, rows):
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    for line in [header] + rows:
        print("  " + "  ".join(str(x).rjust(w) for x, w in zip(line, widths)))


# ---------------------------------------------------------------- 탐색 분석

def author_sequences(videos):
    first = defaultdict(dict)
    for key, rows in videos.items():
        times = defaultdict(list)
        for r in rows:
            author, stamp = r['author_hash'], timestamp(r)
            times[author].append(stamp)
            category = key[0]
            first[author][category] = min(stamp, first[author].get(category, stamp))
        repeats = [sorted(stamps) for stamps in times.values() if len(stamps) > 1]
        distinct_days = sum(a.astimezone(KST).date() != b.astimezone(KST).date()
                            for a, b, *_ in repeats)
        print(key, 'comments/authors/repeat/different KST date:',
              len(rows), len(times), len(repeats), distinct_days)
    direction = {}
    delays = []
    for author, timestamps in first.items():
        if not {'A', 'B'} <= timestamps.keys():
            continue
        days = (timestamps['B'] - timestamps['A']).total_seconds() / 86400
        direction[author] = 'A first' if days > 0 else 'B first' if days < 0 else 'tie'
        if days > 0:
            delays.append(days)
    print('Authors across A and B:', Counter(direction.values()))
    if delays:
        print('A-first median days:', median(delays))
    return direction


def hypothesis_counts(videos, direction):
    for key, rows in videos.items():
        mentions = 0
        discovered = []
        paths = []
        monthly = defaultdict(Counter)
        for r in rows:
            text, author, month = r['text_norm'], r['author_hash'], r['published_at'][:7]
            woni, group, music = (bool(pattern.search(text)) for pattern in (WONI, GROUP, MUSIC))
            mentions += woni or group
            if NEW.search(text):
                discovered.append(text)
            if key.startswith('B') and direction.get(author) == 'A first':
                if woni and (group or music) and ROUTE.search(text):
                    paths.append(text)
            monthly[month].update(total=1, woni=int(woni), group=int(group), music=int(music))
        print(key, 'H1 narrow candidates:', len(discovered))
        if key.startswith(('A', 'B')):
            for text in discovered:
                print('  REVIEW H1:', text)
        for text in paths:
            print('  REVIEW H2:', text[:350])
        if key in ('B2', 'B3', 'B5'):
            for month in ('2026-04', '2026-05', '2026-06', '2026-07', '2026-08'):
                print('  H3 exploratory:', month, dict(monthly[month]))
        if key.startswith('C'):
            print('  H4 name matches (including event comments):', mentions, '/', len(rows))


def characteristic_terms(videos, direction):
    counts = defaultdict(Counter)
    totals = Counter()
    for key, rows in videos.items():
        if not key.startswith('B'):
            continue
        for r in rows:
            cohort = direction.get(r['author_hash'])
            if cohort not in ('A first', 'B first'):
                continue
            tokens = re.findall(r'[가-힣a-z]{2,}', r['text_norm'].lower())
            counts[cohort].update(set(tokens + [' '.join(pair) for pair in zip(tokens, tokens[1:])]))
            totals[cohort] += 1
    print('Music comment denominators:', totals)
    for cohort, other in [('A first', 'B first'), ('B first', 'A first')]:
        if not totals[cohort] or not totals[other]:
            continue
        scored = []
        for term, count in counts[cohort].items():
            if count < 25:
                continue
            other_count = counts[other][term]
            idf = 1 + math.log((1 + sum(totals.values())) / (1 + count + other_count))
            score = (count / totals[cohort] - other_count / totals[other]) * idf
            scored.append((score, term, count, other_count))
        print(cohort, sorted(scored, reverse=True)[:20])


def write_sample(videos, output):
    strata = defaultdict(list)
    for key, rows in videos.items():
        for r in rows:
            cid, text = r['comment_id'], r['text_norm']
            strata[key, bool(CANDIDATE.search(text))].append((cid, text))
    rng = random.Random(3054)
    with output.open('x', encoding='utf-8-sig', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['video', 'comment_id', 'stratum', 'stratum_size', 'sample_size',
                         'comment', 'first_target', 'source_content', 'path', 'uncertain'])
        for (key, candidate), rows in sorted(strata.items()):
            n = min(len(rows), 20 if candidate else 10)
            for cid, text in rng.sample(rows, n):
                if text.lstrip().startswith(('=', '+', '-', '@')):
                    text = "'" + text
                writer.writerow([key, cid, int(candidate), len(rows), n, text, '', '', '', ''])


# ---------------------------------------------------------------- H1 신규 이용자 표현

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
TYPE_PATTERNS = {name: re.compile(p, re.I) for name, p in TYPES.items()}
TYPE_NAMES = list(TYPES)


def new_user_types(text):
    """댓글에 포함된 신규 이용자 표현 유형 목록"""
    return [name for name, p in TYPE_PATTERNS.items() if p.search(text)]


# ---------------------------------------------------------------- 통계 검정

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


# ---------------------------------------------------------------- H1 분석

def analyze_h1(videos, out_dir, examples_per_cell=10):
    totals = Counter()
    any_hits = Counter()
    type_hits = defaultdict(Counter)
    examples = defaultdict(list)
    for key, rows in videos.items():
        for r in rows:
            found = new_user_types(r["text_norm"])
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
    header = ["구분", "전체", "신규표현", "비율(%)", "95%CI", *TYPE_NAMES]
    table = []
    for g in KEYS + list("ABC"):
        lo, hi = wilson(any_hits[g], totals[g])
        label = f"{g} 전체({CATEGORY[g]})" if g in CATEGORY else g
        table.append([label, totals[g], any_hits[g], pct(any_hits[g], totals[g]), f"{lo}–{hi}",
                      *(type_hits[g][n] for n in TYPE_NAMES)])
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
    for name in TYPE_NAMES:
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
        for name in TYPE_NAMES:
            pool = examples[category, name]
            for key, cid, text in rng.sample(pool, min(examples_per_cell, len(pool))):
                sample_rows.append([category, name, key, cid, text, ""])
    write_csv(out_dir / "h1_examples.csv",
              ["분류", "유형", "영상", "comment_id", "text_norm", "정답여부(O/X)"], sample_rows)
    print("\n  유형별 사례 1건 (A)")
    for name in TYPE_NAMES:
        pool = examples["A", name]
        if pool:
            print(f"  [{name}] {pool[0][2][:80]}")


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


# ---------------------------------------------------------------- H3

H3_TARGETS = ["B2", "B3", "B5"]  # 바이럴 이전에 공개된 음악 콘텐츠 (B1·B4는 이후 공개)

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


def analyze_h3(videos, viral, window, out_dir, suffix):
    from sentiment_analysis import RAW_LOG, read_done  # sentiment_analysis가 이 모듈을 불러오므로 실행 시점에 가져온다
    sentiment ={cid: row for cid, row in read_done(RAW_LOG).items() if row.get("status") == "ok"}
    header = ["지표", "이전 n", "이전 건수", "이전(%)", "이후 n", "이후 건수", "이후(%)",
              "차이(%p)", "비율비 이후/이전", "95%CI", "p", "p(Holm)"]
    all_rows = []
    groups = {key: videos[key] for key in H3_TARGETS}
    groups["B2+B3+B5"] = [r for key in H3_TARGETS for r in videos[key]]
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




# ---------------------------------------------------------------- 실행

def run_explore(videos, args):
    print('Total comments:', sum(map(len, videos.values())))
    direction = author_sequences(videos)
    hypothesis_counts(videos, direction)
    characteristic_terms(videos, direction)
    if args.sample:
        write_sample(videos, args.sample)


def run_h1(videos, args):
    analyze_h1(videos, args.out)
    print(f"\n결과 CSV: {args.out}/h1_by_video.csv, h1_test.csv, h1_by_type.csv, h1_examples.csv")


def run_h2(videos, args):
    from h2_context import analyze_timeline

    # 문맥 로그를 먼저 검증해 잘못된 입력으로 기존 결과 일부만 갱신되는 일을 피한다.
    analyze_timeline(videos, args)
    analyze_h2(videos, args.out)
    print(f"\n결과 CSV: {args.out}/h2_patterns.csv, h2_examples.csv, h2_timeline_*.csv")


def run_h3(videos, args):
    weekly_counts(videos, args.out)
    print(f"바이럴 기준일 {args.viral_date} (KST)" + (f", 앞뒤 {args.window}일" if args.window else ", 전체 기간"))
    suffix = f"_{args.viral_date:%Y%m%d}" + (f"_w{args.window}" if args.window else "")
    analyze_h3(videos, args.viral_date, args.window, args.out, suffix)
    print(f"\n결과: {args.out}/h3_before_after{suffix}.csv, h3_weekly_counts.csv")


def run_h4(videos, args):
    analyze_h4(videos, args.out)
    print(f"\n결과 CSV: {args.out}/h4_mentions.csv, h4_woni_examples.csv, h4_excluded_events.csv")


def main():
    parser = argparse.ArgumentParser(description="리센느 원이 댓글 분석")
    parser.add_argument("--data", type=Path, default=BASE / "data" / "processed")
    parser.add_argument("--out", type=Path, default=BASE / "results")
    sub = parser.add_subparsers(dest="command", required=True)
    explore = sub.add_parser("explore", help="작성자 선후·월별 추이 등 탐색 분석")
    explore.add_argument("--sample", type=Path, help="라벨링용 표본 CSV를 새로 만들 경로")
    sub.add_parser("h1", help="신규 이용자 표현 (A vs B)")
    h2 = sub.add_parser("h2", help="관심 확장 패턴과 곡명·문맥 기반 시계열")
    h2.add_argument("--viral-date", type=date.fromisoformat, default=date(2026, 5, 2))
    h2.add_argument("--bin-days", type=int, choices=(7, 28), default=7,
                    help="기준일부터 7일 또는 28일 간격으로 집계 (KST)")
    h2.add_argument("--targets", nargs="+", choices=KEYS, default=["B2", "B3", "B5"],
                    help="시계열에 포함할 고정 영상 집합 (기본 바이럴 이전 공개 MV)")
    h2.add_argument("--context-log", type=Path,
                    help="h2_context.py classify로 생성한 문맥 분류 JSONL (없으면 사전 탐색만)")
    h3 = sub.add_parser("h3", help="바이럴 전후 비교 (B2·B3·B5)")
    h3.add_argument("--viral-date", type=date.fromisoformat, default=date(2026, 5, 2),
                    help="바이럴 기준일 (KST, 이 날부터 '이후')")
    h3.add_argument("--window", type=int, default=0, help="기준일 앞뒤 N일만 비교 (0이면 전체 기간)")
    sub.add_parser("h4", help="광고 영상의 원이·리센느 언급")
    args = parser.parse_args()

    videos = load(args.data)
    args.out.mkdir(parents=True, exist_ok=True)
    {"explore": run_explore, "h1": run_h1, "h2": run_h2, "h3": run_h3, "h4": run_h4}[args.command](videos, args)


if __name__ == "__main__":
    main()
