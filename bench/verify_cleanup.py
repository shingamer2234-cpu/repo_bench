"""Bounded relocation verification: five DEV BTC pairs only, no locked/quality sweep."""
import argparse,base64,hashlib,importlib.util,json,os,subprocess,sys,tempfile,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'checker'),str(ROOT/'bench'),str(ROOT/'solver')]
from checker import check_files
from benchmark_fair import run_process
from safety import margin_audit
import psutil

def read(p):return json.loads(p.read_text())
def old_runtime(folder,plan):
    for name,info in plan['source_closure'].items():
        request=urllib.request.Request('https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY']+'/git/blobs/'+info['oid'],headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
        with urllib.request.urlopen(request,timeout=60) as response:entry=json.load(response)
        raw=base64.b64decode(entry['content']);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==info['oid']
        path=folder/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        if '/bin/' in name:path.chmod(0o755)
    return folder/'_research/IT_Hackathon_2026_FINAL_20261213/solve.py'

def pair(index):
    plan=read(ROOT/'bench/cleanup_plan.json');case=plan['cases'][index];assert case['split']=='dev' and case['id'] not in plan['locked_ids']
    inp=ROOT/case['file'];assert hashlib.sha256(inp.read_bytes()).hexdigest()==case['input_sha256']
    folder=ROOT/'bench/work/cleanup'/str(index);folder.mkdir(parents=True,exist_ok=True)
    old=Path(tempfile.mkdtemp(prefix='old-main-',dir=os.environ['RUNNER_TEMP']));old_entry=old_runtime(old,plan)
    assert hashlib.sha256(old_entry.read_bytes()).hexdigest()==plan['default_original_sha256']==hashlib.sha256((ROOT/'solver/solve.py').read_bytes()).hexdigest()
    for new,edit in plan['path_edits'].items():
        source=old/edit['source']
        if not source.exists():continue  # historical tuning module is outside the production closure
        expected=source.read_text()
        for a,b in edit['substitutions']:expected=expected.replace(a,b)
        assert expected==(ROOT/new).read_text(),new
    checker_path=old/'_research/IT_Hackathon_2026_CHECKER_20261210/checker.py'
    assert checker_path.read_bytes()==(ROOT/'checker/checker.py').read_bytes()
    spec=importlib.util.spec_from_file_location('old_main_checker',checker_path);module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    corpus=[]
    if index==0:
        for output in sorted((ROOT/'checker/corpus/files').glob('*/output.json'))[:12]:
            source=output.parent/'input.json';a=check_files(source,output);b=module.check_files(source,output);assert a==b
            corpus.append(dict(case=output.parent.name,valid=a['valid'],n=a['n'],errors=[e['code'] for e in a['errors']]))
        assert len(corpus)==12
    cpus=sorted(psutil.Process().cpu_affinity())[:3];assert len(cpus)>=1
    results=[];methods=['old','new'] if index%2==0 else ['new','old']
    for method in methods:
        output=folder/(method+'.json');entry=old_entry if method=='old' else ROOT/'solver/solve.py'
        command=[sys.executable,str(entry),'--input',str(inp),'--output',str(output),'--seed','42','--budget','120','--threads','3']
        # Match the original solver's environment; do not inherit a relocated native override.
        previous={k:v for k,v in os.environ.items() if k.startswith(('PS_','SPARROW_'))}
        for key in previous:os.environ.pop(key)
        try:execution=run_process(command,120,cpus,folder/(method+'.log'))
        finally:os.environ.update(previous)
        a=check_files(inp,output);b=module.check_files(inp,output);assert a==b
        margin=margin_audit(read(inp),read(output))
        results.append(dict(method=method,execution=execution,n=a['n'],valid=a['valid'],margin=margin,output_sha256=hashlib.sha256(output.read_bytes()).hexdigest()))
    passed=all(x['execution']['status']=='OK' and x['valid'] and x['margin']['margin_ok'] and x['margin']['minimum_gap_lower_bound_mm']>=1.0001 for x in results) and results[0]['n']==results[1]['n']
    receipt=dict(case_id=case['id'],seed=42,budget_seconds=120,cpus=cpus,base_commit=plan['base_commit'],results=results,old_corpus_outputs=corpus,checker_equal=True,path_only_source_verified=True,locked_opened=False,passed=passed)
    (folder/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(dict(case_id=case['id'],n=[x['n'] for x in results],passed=passed)))
    assert passed,'Relocation equivalence gate failed; do not merge.'

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--case',type=int,choices=range(5),required=True);a=p.parse_args();pair(a.case)
