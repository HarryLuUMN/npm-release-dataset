"""Match the audited cohort to public creation timestamps and summarize the remainder."""
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import subprocess
import sys
from sample_dates import sample

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
URL = 'https://huggingface.co/datasets/open-index/open-npm/resolve/6b38c006d1c54317fdf3baa0b968483525aa450a/'
CLOSE = datetime.fromisoformat('2025-07-01T18:28:58.525+00:00')


def bucket(stamp):
    if not stamp:
        return 'missing'
    if isinstance(stamp, str):
        stamp = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    stamp = stamp.astimezone(timezone.utc)
    if stamp > CLOSE or stamp.year < 2010:
        return 'invalid'
    month = stamp.strftime('%Y-%m')
    if month < '2025-05':
        return 'prior'
    return {'2025-05':'may', '2025-06':'june', '2025-07':'july'}[month]


def match(cache, names):
    import duckdb
    found = {}
    with (EVIDENCE / 'archive.csv').open() as f:
        for row in csv.DictReader(f):
            path = cache / ('si-gap-' + Path(row['path']).name)
            if not path.exists():
                subprocess.run(['curl','-fsSL','--retry','2',URL+row['path'],'-o',str(path)],check=True)
            if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
                raise ValueError(path)
            results = duckdb.execute('SELECT name, created_at FROM read_parquet(?)', [str(path)])
            for name, stamp in results.fetchall():
                if name in names and stamp and (name not in found or stamp < found[name]):
                    found[name] = stamp
    return {n:bucket(t) for n,t in found.items() if bucket(t) not in ('invalid','missing')}


def summarize(names, found, records):
    selection = list(sample(names))
    if len(records) != len(selection):
        raise ValueError('Incomplete registry sample')
    categories = ('prior','may','june','july','missing','invalid')
    for scope in ('scoped','unscoped'):
        group = {n for n in names if n.startswith('@') == (scope == 'scoped')}
        known = Counter(found[n] for n in group if n in found)
        yield [scope, 'archive', *(known[k] for k in categories)]
        remainder = Counter()
        for n, row in zip(selection, records):
            if hashlib.sha256(n.encode()).hexdigest() != row['name_sha256']:
                raise ValueError('Sample does not match the cohort')
            if n in group and n not in found:
                remainder[bucket(row['created'])] += 1
        yield [scope, 'registry_sample', *(remainder[k] for k in categories)]


if __name__ == '__main__':
    names = set(Path(sys.argv[1]).read_text().splitlines())
    found = match(Path(sys.argv[2]), names)
    with (EVIDENCE/'sample.csv').open() as f:
        stats = list(summarize(names,found,list(csv.DictReader(f))))
    with (EVIDENCE/'counts.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['scope','source','prior','may','june','july','missing','invalid'])
        writer.writerows(stats)
