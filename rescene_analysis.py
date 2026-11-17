"""Run: python rescene_analysis.py "path/to/data" --sample team_sample.csv
Python 3.9+ standard library only. The CSV directory must contain A1–C5comments.csv.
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

NEW = re.compile(r'(?:원이|리센느|rescene)(?:를|을|는|은|도)?\s*(?:(?:오늘|이번에|여기서|이 영상으로)\s*)?처음\s*(?:봤|봄|보는데|알게|알았)|처음\s*(?:보는|알게 된)\s*(?:리센느|rescene)|first time (?:seeing|hearing of|discovering) (?:woni|rescene)', re.I)
WONI = re.compile(r'(?<![가-힣])원이(?:가|를|는|도|랑|한테|의|님|보고|때문|덕분)?(?![가-힣])|\bwoni\b', re.I)
GROUP = re.compile(r'리센느|rescene', re.I)
MUSIC = re.compile(r'노래|음악|뮤비|뮤직비디오|음원|\bsong\b|\bmusic\b', re.I)
ROUTE = re.compile(r'때문에|덕분에|보고|타고|에서\s*왔|찾아|검색|because|came here|brought me', re.I)
CANDIDATE = re.compile(r'처음|첨\s*(?:봤|보|알|듣)|누구|알고리즘|추천|찾아|입덕|였구나|이었구나|first time|who is|came (?:here|from)|discover', re.I)
KST = timezone(timedelta(hours=9))


def load(data):
    videos = {}
    ids = set()
    for category in 'ABC':
        for number in range(1, 6):
            key = f'{category}{number}'
            with (data / f'{key}comments.csv').open(encoding='utf-8-sig', newline='') as source:
                rows = []
                for r in csv.DictReader(source):
                    comment_id = r['comment_id']
                    author = r['author_hash'].strip()
                    if comment_id in ids or not author:
                        raise ValueError(f'{key}: duplicate comment ID or missing author hash')
                    ids.add(comment_id)
                    text = r.get('text_clean', r.get('comment_text', '')) or ''
                    stamp = datetime.fromisoformat(r['published_at'].replace('Z', '+00:00'))
                    rows.append((comment_id, text, author, stamp, r['published_at'][:7]))
                videos[key] = rows
    return videos


def author_sequences(videos):
    first = defaultdict(dict)
    for key, rows in videos.items():
        times = defaultdict(list)
        for _, _, author, stamp, _ in rows:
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
        for _, text, author, _, month in rows:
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
        for _, text, author, _, _ in rows:
            cohort = direction.get(author)
            if cohort not in ('A first', 'B first'):
                continue
            tokens = re.findall(r'[가-힣a-z]{2,}', text.lower())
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
        for cid, text, _, _, _ in rows:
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
