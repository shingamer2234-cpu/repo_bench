set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pip install -q numpy==2.3.5 scipy==1.16.3 shapely==2.1.2 threadpoolctl==3.6.0
rustc --edition=2021 -O --test kernel.rs -o kt
./kt
rustc --edition=2021 -O --crate-type cdylib kernel.rs -o libfast.so
python -m unittest -v check_analytic check_multi
python - <<'PY'
import analytic, multi, time, os, numpy as np
os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:3])
data=dict(L=52,W=23,pieces=[dict(vertices=[[0,0],[10,0],[10,10],[0,10]],quantity=4)])
placed=[dict(item_id=0,transformation=dict(rotation=0.,translation=[x,3.])) for x in [2.,14.,26.,44.]]
for mod in [analytic,multi]:
 candidate,diag=mod.optimize(data,placed,1,time.perf_counter()+5,0,lambda p:p['vertices'])
 print(mod.__name__,diag)
 assert diag['evaluations']>0 and 'error' not in diag
 assert not any('error' in d for d in diag.get('runs',[]))
 assert candidate and len(candidate)==4
PY
sha256sum libfast.so
