"""Refresh ARAM Mayhem item and augment picks from OP.GG champion pages."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1] / 'work'
PAGES = ROOT / 'stats'


def fetch(url, path, refresh):
    if path.exists() and not refresh:
        return gzip.decompress(path.read_bytes()).decode()
    time.sleep(.15)
    payload = subprocess.check_output([
        "curl", "-fsSL", "--compressed", "--retry", "2", "--max-time", "40", url
    ])
    path.write_bytes(gzip.compress(payload, compresslevel=2))
    return payload.decode()


def augments(doc):
    # Read only the per-champion leaderboard, excluding site-wide recommendations.
    for chunk in re.findall(r'self\.__next_f\.push\((.*?)\)</script>', doc, re.S):
        if 'performance' not in chunk or 'popular' not in chunk:
            continue
        part = json.loads(chunk)[1]
        if isinstance(part, str):
            marker = re.search(r'"data":(\[\{"id":\d+,"tier":\d+,"performance":)', part)
            if marker:
                rows = json.JSONDecoder().raw_decode(part[marker.start(1):])[0]
                if len(rows) > 30 and any(x['popular'] > 0 for x in rows):
                    return rows
    raise ValueError('No augment leaderboard')


def equipment(doc):
    tables = {}
    for m in re.finditer(r'<table\b.*?</table>', doc, re.S):
        table = m.group()
        if '<caption>Core Items Table</caption>' not in table:
            continue
        heading = re.findall(r'>(Core builds|Boots|Starter items|Items)</div>', doc[m.start()-250:m.start()])
        if not heading:
            raise ValueError('Missing item table heading')
        tables[heading[-1]] = [
            [int(x) for x in re.findall(r'/item/(\d+)\.png', row)]
            for row in re.findall(r'<tr\b.*?</tr>', table, re.S)
            if '/item/' in row
        ]
    return {
        'core': tables.get('Core builds', []),
        'boots': [x[0] for x in tables.get('Boots', [])],
        'items': [x[0] for x in tables.get('Items', [])],
    }


def load_champion(name, patch, refresh):
    data = {}
    for page in ('augments', 'items'):
        url = f'https://op.gg/lol/modes/aram-mayhem/{name.lower()}/{page}'
        path = PAGES / f'{patch}-{name}-{page}.html.gz'
        doc = fetch(url, path, refresh)
        title = re.search(r'<title>(.*?)</title>', doc).group(1)
        if f'ARAM: Mayhem Build Patch {patch}:' not in title:
            raise ValueError(f'Patch mismatch at {url}: {title}')
        if page == 'augments':
            rows = augments(doc)
            data['augs'] = [
                {k: row[k] for k in ('id', 'tier', 'popular', 'performance')}
                for row in rows if 'key' in row and row['popular'] > 0
            ]
        else:
            data.update(equipment(doc))
    # Where few core builds are reported, supplement with the 26.24 six-item
    # recommendations (2026-12-12, all regions) from
    # https://www.metasrc.com/lol/mayhem/champions/{name.lower()}/build
    supplements = {
        'Evelynn': [6655, 3020, 4646, 4645, 3089, 3135],
        'Kled': [3084, 3111, 3748, 2501, 3071, 3053],
        'Yorick': [3084, 3111, 6662, 3065, 3075, 3004],
        'Urgot': [3084, 3111, 3748, 3071, 6665, 2501],
        'Warwick': [6631, 3111, 3153, 3065, 3075, 6333],
    }
    if patch == '16.24' and name in supplements and len(data['core']) < 2:
        a, shoe, b, c, d, e = supplements[name]
        data['core'].append([a, b, c])
        data['boots'] = list(dict.fromkeys(data['boots'] + [shoe]))
        data['items'] = list(dict.fromkeys(data['items'] + [a,b,c,d,e]))
        data['supplement'] = 'METAsrc 26.24'
    if not data['core'] or not data['items']:
        raise ValueError(name + ' has insufficient item data')
    return data, rows


def save(file, values):
    out = ROOT / f'{file}.json'
    tmp = out.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(sorted(values.items())), ensure_ascii=False, separators=(',', ':')))
    tmp.replace(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', default='16.24.1')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    PAGES.mkdir(parents=True, exist_ok=True)
    champions = json.loads(fetch(
        f'https://ddragon.leagueoflegends.com/cdn/{args.version}/data/en_US/champion.json',
        PAGES / f'{args.version}-champion.json.gz', args.refresh))['data']
    patch = args.version.rsplit('.', 1)[0]
    results, names, failures = {}, {}, []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = {pool.submit(load_champion, key, patch, args.refresh): key for key in champions}
        for future in as_completed(jobs):
            name = jobs[future]
            try:
                results[name], rows = future.result()
                for row in rows:
                    if 'key' not in row:
                        continue
                    names[row['id']] = {k: row[k] for k in ('id', 'key', 'name', 'rarity')}
                if len(results) % 15 == 1:
                    print(len(results), '/', len(champions), name, flush=True)
                    save('stats-progress', results)
                    save('stats-augs', names)
            except Exception as exc:
                print(name, exc, file=sys.stderr, flush=True)
                failures.append(name)
    if failures:
        save('stats-progress', results)
        sys.exit(f'Failed for {len(failures)} champions: {failures}')
    save('stats-augs', names)
    save('stats', results)
    print(len(results), 'champions,', len(names), 'augments')


if __name__ == '__main__':
    main()
