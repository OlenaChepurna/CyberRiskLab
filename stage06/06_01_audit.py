from pathlib import Path
import sys,csv,itertools,collections,json,hashlib
from datetime import date,timedelta
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'stage04'/'CyberRiskLab'))
import core
source=Path(core.__file__).parent/'data/03_02_KEV_catalogue_events.csv'
ev=core.load_events(source)
periods={'2025':(date(2025,2,3),date(2025,12,28)),'2026':(date(2026,1,5),date(2026,11,29))}
def save(name,rows):
 with (P/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
orig=core.optimize
cases=[]
def checked(jobs,t,b,k,rmax,limit):
 result=orig(jobs,t,b,k,rmax,limit)
 n=len(jobs); H=7-t.weekday()
 if 0<n<=4:
  ids=sorted(jobs); best=None; allowed=set()
  for assignment in itertools.product(range(H+1),repeat=n):
   c=collections.Counter(assignment)
   z=sum(max(0,c[h]-b) for h in range(H))
   if z>k or any(c[h]>b+(min(rmax,limit) if h==0 else rmax) for h in range(H)):continue
   m=T=E=0
   for ep,h in zip(ids,assignment):
    _,due,missed=jobs[ep]
    late=max(0,h-max(0,(due-t).days))
    m+=int(late>0 and not missed);T+=late;E+=h
   obj=(m,T,E,z)
   first=tuple(ep for ep,h in zip(ids,assignment) if h==0)
   if best is None or obj<best:best=obj;allowed={first}
   elif obj==best:allowed.add(first)
  ok=tuple(result) in allowed
  cases.append(dict(day=str(t),jobs=n,b=b,k=k,rmax=rmax,limit=limit,objective=str(best),status='PASS' if ok else 'FAIL'))
  assert ok,(t,jobs,result,best,allowed)
 return result
core.optimize=checked
rows=[]
for year,(a,b) in periods.items():
 for K in range(15):
  for x in core.compare(ev,a,b,1,K,2,.9):
   rows.append({'period':year,'b':1,'K':K,'rmax':2,'gamma':.9,**{k:v for k,v in x.items() if k not in ('trace','decisions')}})
 print(year,'completed',flush=True)
save('06_02_resource_frontier.csv',rows)
save('06_03_exhaustive_optimizer_checks.csv',cases)
pairs=[]
for year in periods:
 rr=[r for r in rows if r['period']==year]
 for x in rr:
  if x['policy'] not in ('Adaptive EDF','Rolling optimization'):continue
  for y in rr:
   if y['policy']!='EDF' or x['reserve_used']!=y['reserve_used']:continue
   pairs.append(dict(period=year,adaptive_policy=x['policy'],adaptive_K=x['K'],EDF_K=y['K'],reserve=x['reserve_used'],adaptive_missed=x['missed'],EDF_missed=y['missed'],adaptive_overdue=x['overdue_days'],EDF_overdue=y['overdue_days'],adaptive_exposure=x['exposure_days'],EDF_exposure=y['exposure_days'],adaptive_remaining=x['remaining'],EDF_remaining=y['remaining']))
save('06_04_exact_reserve_pairs.csv',pairs)
print('checks',len(cases),'pairs',len(pairs))
