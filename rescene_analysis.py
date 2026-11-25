"""Run: python rescene_analysis.py "path/to/data" --sample team_sample.csv
Python 3.9+ standard library only. The CSV directory must contain A1–C5comments.csv.

공통 정의(영상 키, 키워드 정규식, 데이터 로딩, 비율·표 출력 함수)를 둔다.
가설별 분석 스크립트도 이 정의를 가져다 쓴다.
키워드 매칭은 자모·이모지를 보존하고 타임스탬프·URL을 정리한 text_norm 열 기준이다.
"""
import argparse
import csv
import math
import random
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('--sample', type=Path, help='Optional path for a new annotation CSV')
    args = parser.parse_args()
    videos = load(args.data)
    print('Total comments:', sum(map(len, videos.values())))
    direction = author_sequences(videos)
    hypothesis_counts(videos, direction)
    characteristic_terms(videos, direction)
    if args.sample:
        write_sample(videos, args.sample)


if __name__ == '__main__':
    main()
