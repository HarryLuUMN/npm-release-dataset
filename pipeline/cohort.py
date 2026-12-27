"""Recover the exact names behind the May–June 2025 combined observation."""
import csv
from pathlib import Path
import sys
from build import historical, names, ROOT, counts


def cohort(cache):
    with (ROOT/'snapshots.csv').open() as f:
        records = {row['boundary']: row for row in csv.DictReader(f)}
    candidates = names(cache, records['2025-07'])
    for month in sorted(records, reverse=True):
        if month <= '2025-05':
            candidates.difference_update(names(cache, records[month]))
    _, history = historical(cache / 'npm.parquet')
    candidates.difference_update(history)
    if counts(candidates) != [102019, 47726, 54293]:
        raise ValueError('Cohort does not match pinned interval')
    return sorted(candidates)


if __name__ == '__main__':
    for name in cohort(Path(sys.argv[1])):
        print(name)
