import subprocess as sp,concurrent.futures as cf,json,base64,re
def get(p):
 r=sp.run(['gh','api','repos/'+p],capture_output=True)
 return json.loads(r.stdout) if not r.returncode else {}
def read(o):
 m=get(o+'/readme')
 s=base64.b64decode(m.get('content','')).decode('utf8','replace')
 return o,m.get('sha','')[:8],s
from pathlib import Path
import csv
p=Path(__file__).resolve().parent
repos=set('minhkoytech/it-hackathon-2026-nesting dpvinh30092005/ithackathon2026-fabric-nesting VinhTg/xep-rap-song-song hoangquan91029/Sparrow-IT-Hackathon-2026 quangminh29102007-a11y/it-hackathon-2026-nesting Tranle1509/hackathon-it-2026-nesting the-aris-club/it-hackathon-2026-nesting phcngyn99/sparrow-extend Textiloop/sparrow-custom ChiThanh-07/IT-Hackathon-2026 Vie-is-mee/IT-Hackathon-2026 TruongDogki/IT_Hackathon_2026'.split())
queries=['"IT Hackathon 2026" nesting in:readme','"xếp rập" in:readme','"mảnh rập" sparrow in:readme','"IT Hackathon" "6000" in:readme','"sparrow" "bộ rập" in:readme','"FittedGenes" nesting in:readme']
for q in queries:
 r=sp.run(['gh','api','-X','GET','search/repositories','-f','q='+q,'-f','per_page=100'],capture_output=True)
 results=json.loads(r.stdout).get('items',[])
 print(q,len(results),flush=True)
 repos.update(x['full_name'] for x in results)
with (p/'REPOS.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f)
 w.writerow(['url','README blob','chars','terms','score lines to inspect (unverified)'])
 for o,h,s in cf.ThreadPoolExecutor(6).map(read,sorted(repos)):
  hits=[l[:185] for l in s.splitlines() if re.search(r'\b8[4-9]([.,]\d+)?\s*%|\b19[.,]?\d{3}\b|\b20[.,]?\d{3}\b',l)]
  terms=sorted(set(re.findall(r'\b(?:sparrow|spyrrow|nfp|raster|L-BFGS|jagua|GLS|greedy|beam|genetic|PPO|MIP|tile|Squeeze|knapsack|DP|CP-SAT|ILP|SA|annealing|FFT)\b',s.lower(),re.I)))
  if hits:print(o,' '.join(hits)[:155])
  w.writerow(['https://github.com/'+o,h,len(s),' '.join(terms),' | '.join(hits[:5])])
print(len(repos))
