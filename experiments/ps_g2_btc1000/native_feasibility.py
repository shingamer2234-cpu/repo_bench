"""Upstream feasibility engine + explicit complete-set target adapter.

No custom geometric search, blocks, rotation portfolio, warm starts or jitter.
Failed time-limited targets are search decisions, not infeasibility proofs.
"""
from pathlib import Path
import sys,json,math,time,subprocess,os,signal
P=Path.cwd();inp=Path(sys.argv[1]);out=Path(sys.argv[2]);seed=int(sys.argv[3])
t0=time.monotonic();d=json.loads(inp.read_text(encoding='utf-8-sig'))
sys.path[:0]=[str(P/'checker'),str(P/'solver')]
from checker import check
from safety import margin_audit
def area(p):
 if 'radius'in p:return math.pi*p['radius']**2
 a=p['vertices'];return abs(sum(x*v-u*y for (x,y),(u,v) in zip(a,a[1:]+a[:1])))/2
U=math.floor(d['L']*d['W']/sum(area(p)*p['quantity'] for p in d['pieces']))
work=out.parent/(out.stem+'_native');work.mkdir()
exe=P/'solver/PS_WARM/bin/rebuilt_irregular';exe.chmod(0o755)
def decode(certificate):
 groups={p['id']:[] for p in d['pieces']}
 for b in (certificate or {}).get('bins',[]):
  for q in b.get('items',[]):
   if q.get('mirror',False):raise ValueError('mirrored item')
   p=d['pieces'][q['id']];x,y=q['x'],q['y'];a=math.radians(q['angle']);c,s=math.cos(a),math.sin(a);z={'piece_id':p['id']}
   if 'radius'in p:z['center']=[x,y]
   else:z['vertices']=[[u*c-v*s+x,u*s+v*c+y] for u,v in p['vertices']]
   groups[p['id']].append(z)
 n=min(len(groups[p['id']])//p['quantity'] for p in d['pieces']);placed=[]
 for p in d['pieces']:
  for i,z in enumerate(groups[p['id']][:n*p['quantity']]):z['set_id']=i//p['quantity']+1;placed.append(z)
 return {'placements':placed}
best={'placements':[]};best_n=0;lo=1;hi=U;events=[]
def save():
 tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(best,allow_nan=False));tmp.replace(out)
save()
for k in range(8):
 rem=112-(time.monotonic()-t0)
 if lo>hi or rem<1:break
 target=(lo+hi)//2;seconds=max(.1,rem/(8-k))
 folder=work/str(k);folder.mkdir();spec=folder/'instance.json';cert=folder/'certificate.json'
 instance={'objective':'feasibility','parameters':{'item_item_minimum_spacing':1.0002,'item_bin_minimum_spacing':0},'bin_types':[{'type':'rectangle','width':d['L'],'height':d['W'],'copies':1}],'item_types':[]}
 for p in d['pieces']:
  q={'copies':target*p['quantity'],'allowed_rotations':[{'start':0,'end':360,'mirror':False}]}
  if 'radius'in p:q.update(type='circle',radius=p['radius'])
  else:q.update(type='polygon',vertices=[{'x':x,'y':y} for x,y in p['vertices']])
  instance['item_types'].append(q)
 spec.write_text(json.dumps(instance))
 cmd=[str(exe),'--input',str(spec),'--certificate',str(cert),'--time-limit',str(seconds),'--seed',str(seed),'--verbosity-level','1']
 (folder/'command.json').write_text(json.dumps(cmd));event=dict(target=target,seconds=seconds)
 with (folder/'native.log').open('w') as log:
  proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:rc=proc.wait(timeout=min(seconds+1,max(.1,114-(time.monotonic()-t0))))
  except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait();rc=-9
 event['rc']=rc;candidate=decode(json.loads(cert.read_text())) if cert.exists() and rc==0 else {'placements':[]}
 v=check(d,candidate);event['valid']=v['valid'];event['n']=v['n'];event['margin_ok']=False
 if v['valid'] and v['n']>best_n:
  event['margin_ok']=bool(margin_audit(d,candidate,required=1.0001)['margin_ok'])
  if event['margin_ok']:best=candidate;best_n=v['n'];save()
 if best_n>=target:lo=target+1
 else:hi=target-1
 events.append(event)
out.with_suffix('.metrics.json').write_text(json.dumps(dict(engine='PackingSolver upstream b8653b9db56aaf2193118f9ca7dedf0b52f0399c',adapter='bounded_binary_complete_set_feasibility_8_calls',U=U,n=best_n,seed=seed,spacing=1.0002,native_total_limit_s=112,outer_budget_s=120,elapsed_s=time.monotonic()-t0,attempts=events)))
print(best_n,flush=True)
