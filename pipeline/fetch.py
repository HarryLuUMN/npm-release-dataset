"""Fetch only the pinned public registry archives. Never execute package contents."""
import base64, csv, hashlib, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

def check(path, row):
    digest = base64.b64encode(hashlib.sha512(path.read_bytes()).digest()).decode()
    if 'sha512-' + digest != row['integrity']:
        raise ValueError(f'Invalid archive: {path}')

def fetch(row):
    version = row['version']
    if not re.fullmatch(r'2\.0\.\d+', version):
        raise ValueError(version)
    path = cache / (version + '.tgz')
    if not path.exists():
        url = 'https://registry.npmjs.org/all-the-package-names/-/all-the-package-names-' + version + '.tgz'
        temp = path.with_suffix('.part')
        subprocess.run(['curl','-fsS','--retry','3','--max-time','180',url,'-o',str(temp)],check=True)
        check(temp, row)
        temp.replace(path)
    else:
        check(path, row)
    print(row['boundary'], flush=True)

if __name__ == '__main__':
    cache = pathlib.Path(sys.argv[1])
    cache.mkdir(parents=True, exist_ok=True)
    history = cache / 'npm.parquet'
    if not history.exists():
        url = ('https://huggingface.co/datasets/hyperparam/npm/resolve/'
               'dabd5355dd27783d1e48cc36a60c53bf5e1f435c/npm.parquet')
        temp = cache / 'npm.parquet.part'
        subprocess.run(['curl', '-fsSL', '--retry', '3', url, '-o', str(temp)], check=True)
        temp.replace(history)
    with pathlib.Path(__file__).with_name('snapshots.csv').open() as f, ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, csv.DictReader(f)))
