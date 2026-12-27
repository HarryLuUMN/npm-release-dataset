"""Estimate the missing 2025 split from dates, constraining each group to its measured total."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / 'data'
SCOPES = ('scoped', 'unscoped')


def split(total, archive, sample):
    # The archive is incomplete and ordered by name. Only expand the part it missed.
    remaining = total - sum(archive[k] for k in ('prior', 'may', 'june', 'july'))
    n = sum(sample[k] for k in ('prior', 'may', 'june', 'july'))
    if not 0 < n <= remaining or sample['may'] + sample['june'] == 0:
        raise ValueError('Insufficient dates to estimate the split')
    # Use integer weights proportional to archive[m] + remaining * sample[m] / n.
    may = archive['may'] * n + remaining * sample['may']
    june = archive['june'] * n + remaining * sample['june']
    estimate = round(total * may / (may + june))
    return estimate, total - estimate


def rebuild():
    with (ROOT/'evidence/counts.csv').open() as f:
        evidence = {}
        for row in csv.DictReader(f):
            key = row.pop('scope'), row.pop('source')
            evidence[key] = {k: int(v) for k, v in row.items()}
    with (DATA/'intervals.csv').open() as f:
        gap = next(r for r in csv.DictReader(f) if r['start'] == '2025-05')
    with (DATA/'new_packages_observed.csv').open() as f:
        rows = list(csv.DictReader(f))
    if gap['end'] == '2025-07':
        totals = [int(gap[k]) for k in SCOPES]
        if totals != [47726, 54293]:
            raise ValueError('Recheck cohort before applying the estimated split')
        parts = [split(t, evidence[k,'archive'], evidence[k,'registry_sample'])
                 for k,t in zip(SCOPES,totals)]
        for r in rows:
            if r['month'] in ('2025-05', '2025-06'):
                if r['status'] != 'missing_boundary' or r['new_packages']:
                    raise ValueError('Cannot overwrite an observation')
                i = int(r['month'] == '2025-06')
                scoped, unscoped = (p[i] for p in parts)
                r.update(new_packages=scoped+unscoped, scoped=scoped, unscoped=unscoped,
                         method='creation_date_split', status='estimated')
    with (DATA/'new_packages_monthly.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    rebuild()
