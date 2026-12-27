"""Extend pinned cutoffs from npm. Replace an unfinished month, never a closed cutoff."""
import csv
import json
from pathlib import Path
import subprocess

MANIFEST = Path(__file__).with_name('snapshots.csv')
URL = 'https://registry.npmjs.org/all-the-package-names'


def extend(rows, metadata):
    pinned = [r for r in rows if len(r['boundary']) == 7]
    latest = None
    for timestamp, version in sorted((t, v) for v, t in metadata['time'].items()
                                     if v in metadata['versions'] and v.startswith('2.0.')):
        if timestamp[:7] < pinned[-1]['boundary']:
            continue
        item = dict(boundary=timestamp[:7], published_utc=timestamp, version=version,
                    integrity=metadata['versions'][version]['dist']['integrity'])
        if item['boundary'] > pinned[-1]['boundary']:
            pinned.append(item)
        latest = item
    if not latest or latest['published_utc'] < rows[-1]['published_utc']:
        raise ValueError('Registry metadata is older than existing pins')
    if latest['published_utc'][:10] > pinned[-1]['published_utc'][:10]:
        pinned.append(dict(latest, boundary=latest['published_utc'][:10]))
    return pinned


if __name__ == '__main__':
    with MANIFEST.open() as f:
        rows = list(csv.DictReader(f))
    metadata = json.loads(subprocess.check_output(['curl','-fsSL','--compressed',URL]))
    updated = extend(rows, metadata)
    with MANIFEST.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(updated)
