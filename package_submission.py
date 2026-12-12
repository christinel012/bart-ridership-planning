"""Create a supplementary ZIP and per-file SHA-256 manifest; never push to GitHub."""
from pathlib import Path
import hashlib,json,subprocess,zipfile
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'submission';OUT.mkdir(exist_ok=True)
root_files=['README.md','SUBMISSION.md','.gitignore','requirements.txt','requirements-modeling.txt','config.json','download_data.py','prepare_data.py','run_modeling.py','build_prototype.py','reproduce.py','package_submission.py','test_data.py','test_prototype.py','BART_Team6.html']
files=[ROOT/f for f in root_files]
allowed={'.py','.js','.html','.md','.txt','.csv','.json','.png','.pdf','.tex','.bib','.nojekyll'}
for directory in ['data','notes','modeling_outputs','decision','docs','reports','report']:
    for path in (ROOT/directory).rglob('*'):
        if not path.is_file() or 'raw' in path.relative_to(ROOT).parts or '__pycache__' in path.parts: continue
        if path.name in ['data.json','plans.json','locked_plans.json']: continue
        if path.suffix in allowed or path.name=='.nojekyll': files.append(path)
for f in files:
    if not f.is_file(): raise FileNotFoundError(f)
files=sorted(set(files))
try:
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True,stderr=subprocess.DEVNULL).strip()
except (subprocess.CalledProcessError, FileNotFoundError):
    old=ROOT/'SUBMISSION_MANIFEST.json'
    commit=json.loads(old.read_text()).get('base_commit') if old.exists() else None
manifest={'base_commit':commit,
          'note':'Working-tree snapshot, including local final-report changes; hashes identify exact supplied files.',
          'sha256':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
encoded=json.dumps(manifest,indent=2)+'\n'
(OUT/'MANIFEST.json').write_text(encoded)
with zipfile.ZipFile(OUT/'Team6_code_and_prototype.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in files: z.write(f,'bart-ridership-planning/'+str(f.relative_to(ROOT)))
    z.writestr('bart-ridership-planning/SUBMISSION_MANIFEST.json',encoded)
print(f'Packaged {len(files)} files; raw cache, environments, Git history and credentials excluded.')
