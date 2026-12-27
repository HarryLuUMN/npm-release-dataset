"""Build registry-wide first-publication proxies without using download counts."""
import csv
import hashlib
import json
import sys
import tarfile
from pathlib import Path

from fetch import check
from quarterly import build_quarters
from reconstruct import rebuild

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'data'
ARCHIVE = 'e3160c054925c5a50e11d7614e780cd1bf29ed039609ed9c81bc8f1021432232'
CUT = '2022-05'
FIELDS = ['new_packages', 'scoped', 'unscoped']


def save(name, columns, rows):
    with (OUT / name).open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(rows)


def historical(path):
    import duckdb
    with path.open('rb') as f:
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1024**2), b''):
            digest.update(block)
    if digest.hexdigest() != ARCHIVE:
        raise ValueError('Unexpected historical snapshot')
    db = duckdb.connect()
    db.execute("SET TimeZone='UTC'")
    db.execute("""CREATE TABLE history AS
        SELECT name, strftime(min(created), '%Y-%m') AS month
        FROM read_parquet(?) WHERE name <> '' AND created > to_timestamp(0)
        GROUP BY name""", [str(path)])
    rows = db.execute("""SELECT month, count(*),
        count(*) FILTER (WHERE starts_with(name,'@')),
        count(*) FILTER (WHERE NOT starts_with(name,'@'))
        FROM history WHERE month < '2023-07' GROUP BY month ORDER BY month""").fetchall()
    prior = {name for name, in db.execute('SELECT name FROM history WHERE month < ?', [CUT]).fetchall()}
    db.close()
    return rows, prior


def names(cache, row):
    path = cache / (row['version'] + '.tgz')
    check(path, row)
    with tarfile.open(path, 'r|gz') as archive:
        for item in archive:
            if item.name == 'package/names.json' and item.isfile():
                values = json.load(archive.extractfile(item))
                if not isinstance(values, list) or not values:
                    raise ValueError(path)
                return set(values) - {'', None}
    raise ValueError(path)


def counts(values):
    scoped = sum(x.startswith('@') for x in values)
    return [len(values), scoped, len(values) - scoped]


def month_index(key):
    return int(key[:4]) * 12 + int(key[5:7]) - 1


def process(snapshots, prior):
    start, previous = next(snapshots)
    absent = prior - previous
    prior.clear()
    for end, current in snapshots:
        added = current - previous
        removed = previous - current
        first = added - absent
        absent.update(removed)
        gap = month_index(end) - month_index(start)
        if gap < 0 or (gap == 0 and len(end) == 7):
            raise ValueError('Invalid boundaries')
        if gap > 1:
            status = 'missing_boundary'
        elif len(end) > 7:
            status = 'provisional'
        elif '2023-03' in (start, end) or '2025-07' in (start, end):
            status = 'late_boundary'
        else:
            status = 'observed'
        yield [start, end, len(previous), len(current), *counts(first),
               len(added) - len(first), len(removed), status]
        start, previous = end, current


def build(cache):
    history, prior = historical(cache / 'npm.parquet')
    save('creation_month.csv', ['month', *FIELDS], history)
    rows = [[m, n, s, u, 'creation', 'partial_start' if m == history[0][0] else 'survivors']
            for m, n, s, u in history if m < CUT]
    with (ROOT / 'snapshots.csv').open() as f:
        manifest = list(csv.DictReader(f))
    if manifest[0]['boundary'] != CUT:
        raise ValueError('Historical cutoff differs from baseline')
    series = ((r['boundary'], names(cache, r)) for r in manifest)
    intervals = []
    for result in process(series, prior):
        print(*result, flush=True)
        intervals.append(result)
        start, end = result[:2]
        if result[-1] == 'missing_boundary':
            for i in range(month_index(start), month_index(end)):
                rows.append([f'{i//12}-{i%12+1:02d}', None, None, None, 'snapshot', result[-1]])
        else:
            rows.append([start, *result[4:7], 'snapshot', result[-1]])
    save('intervals.csv', ['start','end','opening','closing',*FIELDS,
                           'returning','disappeared','status'], intervals)
    save('new_packages_observed.csv', ['month', *FIELDS, 'method', 'status'], rows)
    build_quarters()
    rebuild()


if __name__ == '__main__':
    build(Path(sys.argv[1]))
