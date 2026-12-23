"""Recreate one frozen BTC baseline in a disposable directory; no default edits."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--verify-only',action='store_true');ap.add_argument('--method',choices=['PS','G2']);ap.add_argument('--input',type=Path);ap.add_argument('--output',type=Path);a=ap.parse_args()
 manifest=json.loads((ROOT/'experiments/g2/manifest.json').read_bytes());freeze=json.loads((ROOT/'results/ps_g2_btc1000/freeze.json').read_bytes())
 for name,info in manifest.items():assert hashlib.sha256((ROOT/info['source']).read_bytes()).hexdigest()==info['sha256']==freeze['hashes'][name],name
 for name in ['native_feasibility.py','paired_batch.py','runner.py']:assert hashlib.sha256((P/name).read_bytes()).hexdigest()==freeze['hashes'][name],name
 if a.verify_only:print('Verified 45 G2 files and three frozen PS/paired harness files');return
 if sys.platform!='linux' or not a.input or not a.output or not a.method:ap.error('Use Linux and supply --method, --input, --output')
 inp=a.input.resolve();out=a.output.resolve()
 if inp==out:ap.error('Output must differ from input')
 cpus=sorted(os.sched_getaffinity(0))[:3]
 if len(cpus)!=3:ap.error('Need at least three available CPUs')
 os.sched_setaffinity(0,cpus);out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='ps-g2-btc-') as tmp:
  w=Path(tmp)
  for name,info in manifest.items():
   dest=w/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/info['source'],dest)
   if '/bin/'in name:dest.chmod(0o755)
  shutil.copy2(P/'native_feasibility.py',w/'native_feasibility.py')
  cmd=[sys.executable,'-B',str(w/'native_feasibility.py'),str(inp),str(out),'42'] if a.method=='PS' else [sys.executable,'-B',str(w/'solver/solve.py'),'--input',str(inp),'--output',str(out),'--seed','42','--budget','120','--early-exit-excess','0.01']
  sys.path.insert(0,str(P));import runner
  env_keys=['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']
  for k in env_keys:os.environ[k]='1'
  result=runner._run_solver(cmd,120,cpus,w,out.with_suffix('.log'));print(json.dumps(result))
  if result['status']!='OK':raise SystemExit(1)
if __name__=='__main__':main()
