"""Aggregate observed intervals without assigning counts to missing months."""
import csv
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
FIELDS = ('new_packages', 'scoped', 'unscoped')


def quarter(month):
    return f'{month[:4]}-Q{(int(month[5:7]) - 1) // 3 + 1}'


def aggregate(monthly, intervals):
    grouped = defaultdict(list)
    missing = {}
    for row in monthly:
        row = dict(row)
        grouped[quarter(row['month'])].append(row)
        if row['status'] == 'missing_boundary':
            missing[row['month']] = row
    for interval in intervals:
        if interval['status'] != 'missing_boundary':
            continue
        affected = [m for m in missing if interval['start'] <= m < interval['end']]
        if affected and len({quarter(m) for m in affected}) == 1:
            missing[affected[0]].update({k: interval[k] for k in FIELDS})
            for m in affected:
                missing.pop(m)
    for label, group in grouped.items():
        flags = []
        if len(group) < 3 or any(r['status'] in ('partial_start','provisional') for r in group):
            flags.append('partial')
        if len({r['method'] for r in group}) > 1:
            flags.append('method_change')
        if any(r['status'] == 'late_boundary' for r in group):
            flags.append('late_boundary')
        if any(r['month'] in missing for r in group):
            yield [label, None, None, None, 'unresolved']
            continue
        if any(r['status'] == 'missing_boundary' for r in group):
            flags.append('combined_interval')
        counts = [sum(int(r[k]) for r in group if r[k] != '') for k in FIELDS]
        yield [label, *counts, '+'.join(flags) or 'observed']


def build_quarters():
    with (DATA/'new_packages_observed.csv').open() as f, (DATA/'intervals.csv').open() as g:
        rows = list(aggregate(csv.DictReader(f), csv.DictReader(g)))
    with (DATA/'new_packages_quarterly.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['quarter', *FIELDS, 'status'])
        writer.writerows(rows)


if __name__ == '__main__':
    build_quarters()
