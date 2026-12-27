"""Recheck public creation dates for a reproducible, scope-stratified sample."""
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import quote


def sample(names, n=1500):
    def rank(name):
        return hashlib.sha256(('npm-2025-06-01:' + name).encode()).digest()
    for scoped in (True, False):
        yield from sorted((name for name in names if name.startswith('@') == scoped), key=rank)[:n]


def lookup(name):
    url = 'https://registry.npmjs.org/' + quote(name, safe='@')
    result = subprocess.run(['curl','-sS','--compressed','--max-time','20','--retry','2',
                             '--max-filesize','15000000',url], capture_output=True)
    try:
        doc = json.loads(result.stdout)
        if doc.get('name') == name:
            return doc.get('time', {}).get('created') or ''
    except (ValueError, AttributeError):
        pass
    return ''


if __name__ == '__main__':
    names = Path(sys.argv[1]).read_text().splitlines()
    if len(set(names)) != 102019:
        raise ValueError('Unexpected cohort size')
    with ThreadPoolExecutor(6) as pool, open(sys.argv[2], 'w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['name_sha256','scope','created'])
        groups = list(sample(names))
        for i in range(0, len(groups), 12):
            start = time.monotonic()
            batch = groups[i:i+12]
            for name, stamp in zip(batch, pool.map(lookup,batch)):
                writer.writerow([hashlib.sha256(name.encode()).hexdigest(),
                                 'scoped' if name.startswith('@') else 'unscoped',stamp])
            f.flush()
            time.sleep(max(0, 1-(time.monotonic()-start)))
