"""Rebuild both standalone HTML copies from current forecasts, engine and template.

Run from any directory: python build_prototype.py [--check] [--node /path/to/node]
No training, commit, push, or deployment occurs. Requires Python analysis packages
and Node.js for JavaScript syntax validation.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
OUTPUTS = ('BART_Team6.html', 'docs/index.html')


def assemble(template, engine, data):
    for token in ('{{ENGINE}}', '{{DATA}}'):
        if template.count(token) != 1:
            raise ValueError(f'Template must contain exactly one {token} token')
    # Prevent embedded JSON strings from terminating the surrounding script tag.
    payload = json.dumps(data, allow_nan=False).replace('<', '\\u003c')
    if '</script' in engine.lower():
        raise ValueError('Engine contains an unsafe closing script tag')
    return template.replace('{{ENGINE}}', engine.strip()).replace('{{DATA}}', payload)


def build(root=ROOT, check=False, node='node'):
    node_path = shutil.which(node)
    if not node_path:
        raise RuntimeError('Node.js is required. Install Node.js 24 or pass --node /path/to/node.')
    template = (root/'decision/prototype.template.html').read_text(encoding='utf-8')
    engine = (root/'decision/engine.js').read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='bart-prototype-build-') as folder:
        staging = Path(folder)
        (staging/'decision').mkdir()
        # Copy only required inputs. This avoids depending on stale generated JSON
        # or modifying the user's saved decision results during an HTML rebuild.
        for name in ('data/hourly.csv', 'data/folds.csv',
                     'modeling_outputs/test_predictions_for_planning.csv',
                     'modeling_outputs/test_predictions.csv',
                     'decision/prepare_decision.py'):
            target = staging/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root/name, target)
        subprocess.run([sys.executable, 'prepare_decision.py'],
                       cwd=staging/'decision', check=True)
        data = json.loads((staging/'decision/data.json').read_text())
        html = assemble(template, engine, data)
        script = html.split('<script>', 1)[1].split('</script>', 1)[0]
        script_path = staging/'prototype.js'
        script_path.write_text(script, encoding='utf-8')
        subprocess.run([node_path, '--check', str(script_path)], check=True)
        if check:
            stale = [name for name in OUTPUTS
                     if not (root/name).exists() or (root/name).read_text(encoding='utf-8') != html]
            if stale:
                raise ValueError('Outdated prototype files: '+', '.join(stale)+'. Run python build_prototype.py.')
            print('Both HTML copies match current forecasts, engine and template.')
        else:
            for name in OUTPUTS:
                target = root/name
                target.parent.mkdir(parents=True, exist_ok=True)
                temporary = target.with_suffix('.html.tmp')
                temporary.write_text(html, encoding='utf-8')
                temporary.replace(target)
            print('Rebuilt BART_Team6.html and docs/index.html; nothing published.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if generated HTML is missing or stale; write nothing.')
    parser.add_argument('--node', default='node', help='Node.js executable name or absolute path.')
    args = parser.parse_args()
    build(check=args.check, node=args.node)
