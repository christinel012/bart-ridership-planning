"""Run the documented analysis workflow from any working directory."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--from-raw',action='store_true',help='Download/check raw archives and regenerate prepared data')
p.add_argument('--saved-predictions',action='store_true',help='Skip model fitting; replay submitted predictions only')
p.add_argument('--node',default='node',help='Node.js executable or absolute path')
a=p.parse_args()
node=shutil.which(a.node)
if not node: p.error('Node.js is required; install Node 24 or pass --node /path/to/node')
def run(args,cwd=ROOT):
    print('+ '+' '.join(map(str,args)),flush=True)
    subprocess.run(args,cwd=cwd,check=True)
if a.from_raw:
    run([sys.executable,'download_data.py']);run([sys.executable,'prepare_data.py'])
run([sys.executable,'-m','unittest','test_data','-v'])
if not a.saved_predictions: run([sys.executable,'run_modeling.py'])
run([sys.executable,'prepare_decision.py'],ROOT/'decision')
for name in ['engine.js','checks.js','audit_behavior.js']: run([node,name],ROOT/'decision')
run([sys.executable,'verify.py'],ROOT/'decision')
run([sys.executable,'build_prototype.py','--node',node])
run([sys.executable,'build_prototype.py','--check','--node',node])
run([sys.executable,'-m','unittest','test_prototype','-v'])
run([sys.executable,'report/build_assets.py'])
print('Completed. Compile report/final_report.tex separately with latexmk -pdf.')
