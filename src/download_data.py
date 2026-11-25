"""Download official immutable local inputs; existing files are never overwritten."""
import hashlib
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
import shutil

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--accept-updated-source', action='store_true',
                        help='Explicitly accept hashes different from the committed source manifest.')
    args = parser.parse_args()
    config = json.loads((ROOT / 'config.json').read_text())
    manifest_path = ROOT / 'reports/source_manifest.json'
    expected = {x['file']: x['sha256'] for x in json.loads(manifest_path.read_text())['files']} if manifest_path.exists() else {}
    raw = ROOT / 'data/raw'
    raw.mkdir(parents=True, exist_ok=True)
    manifests = []
    for year in config['years']:
        name = f'date-hour-soo-dest-{year}.csv.gz'
        path = raw / name
        url = config['source_base'] + name
        if not path.exists():
            temporary = path.with_suffix('.part')
            with urlopen(url, timeout=120) as response, temporary.open('wb') as output:
                shutil.copyfileobj(response, output)
            temporary.replace(path)
        with path.open('rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
        previous = expected.get(f'data/raw/{name}')
        if previous and digest != previous and not args.accept_updated_source:
            raise ValueError(f'{name}: source differs from committed checksum. Review the change; '
                             'use --accept-updated-source only when intentionally regenerating the handoff.')
        manifests.append(dict(year=year, url=url, file=f'data/raw/{name}',
                              bytes=path.stat().st_size, sha256=digest))
        print(f'{year}: {path.stat().st_size:,} bytes, SHA256 {digest}', flush=True)
    # This is a verification time, not a claimed download timestamp for cached inputs.
    manifest = {'verified_at_utc': datetime.now(timezone.utc).isoformat(), 'files': manifests}
    (ROOT / 'reports').mkdir(exist_ok=True)
    (ROOT / 'reports/source_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
