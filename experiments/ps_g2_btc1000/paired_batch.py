from pathlib import Path
import json,sys,os,hashlib,platform,subprocess,shutil,tempfile
import psutil
import runner
root=Path.cwd();sys.path[:0]=[str(root/'checker'),str(root/'solver')]
from checker import check_files,load_json_text
from safety import margin_audit
for k,h in json.loads((root/'hashes.json').read_bytes()).items():assert hashlib.sha256((root/k).read_bytes()).hexdigest()==h,k
cpus=sorted(os.sched_getaffinity(0))[:3];assert len(cpus)==3;os.sched_setaffinity(0,cpus)
for p in (root/'solver').rglob('bin/*'):
 if p.is_file():p.chmod(0o755)
machine=dict(platform=platform.platform(),ram_bytes=psutil.virtual_memory().total,cpuinfo=Path('/proc/cpuinfo').read_text(),affinity=cpus)
(root/'out/machine.json').write_text(json.dumps(machine))
batch=sys.argv[1];plan=json.loads((root/'plan.json').read_bytes())[batch]
with (root/'out/rows.jsonl').open('w') as f:
 for m in plan:
  inp=root/'in'/(m['case_id']+'.json');assert hashlib.sha256(inp.read_bytes()).hexdigest()==m['sha256'];data=load_json_text(inp.read_text())
  for order,arm in enumerate(m['order']):
   sol=root/'out'/(m['case_id']+'_'+arm+'.json')
   if arm=='PS':cmd=[sys.executable,'-B',str(root/'native_feasibility.py'),str(inp),str(sol),'42']
   else:cmd=[sys.executable,'-B',str(root/'solver/solve.py'),'--input',str(inp),'--output',str(sol),'--seed','42','--budget','120','--early-exit-excess','0.01']
   z=runner._run_solver(cmd,120,cpus,root,sol.with_suffix('.log'))
   g=runner._grade(inp,data,sol,z,check_files,margin_audit)
   meta=sol.with_suffix('.metrics.json');details=json.loads(meta.read_bytes()) if meta.exists() else {}
   row=dict(**m,method=arm,order_position=order,**z,**g,cpus=cpus,budget=120,batch=batch,run=os.environ['GITHUB_RUN_ID'],layout=sol.name if sol.exists() else None,details=details)
   f.write(json.dumps(row,default=str)+'\n');f.flush();print(m['case_id'],arm,g['n'],z['status'],flush=True)
