from pathlib import Path
import sys,csv,collections,datetime
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'stage04'/'CyberRiskLab'))
import core
ev=core.load_events(Path(core.__file__).parent/'data/03_02_KEV_catalogue_events.csv')
D=datetime.date; delta=datetime.timedelta
a,b=D(2026,1,5),D(2026,11,29)
cnt=collections.Counter(d for d,_,_,k,_ in ev if k in ('added','reappeared'))
first=min(d for d,*_ in ev); monday=first+delta(days=(-first.weekday())%7)
rows=[]
for t in core.dates(a,b):
 j=t.weekday(); w=t-delta(days=j)
 hist=[]; h=monday
 while h<w:
  hist.append(sum(cnt[h+delta(days=i)] for i in range(j+1,7)));h+=delta(days=7)
 actual=sum(cnt[w+delta(days=i)] for i in range(j+1,7))
 q=core.quantile_upper(hist,.9)
 rows.append(dict(day=str(t),weekday=j+1,history_weeks=len(hist),q90=q,actual_suffix=actual,covered=int(actual<=q),pinball=.9*max(actual-q,0)+.1*max(q-actual,0)))
with (P/'06_06_forecast_validation.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for wd in range(1,8):
 rr=[r for r in rows if r['weekday']==wd]
 print(wd,sum(r['covered'] for r in rr),len(rr),round(sum(r['pinball'] for r in rr)/len(rr),3))
# Alter later observed additions in memory, not empirical files, as a software causality test.
cut=D(2026,6,28)
alter=[e for e in ev if e[0]<=cut or e[0]>b or e[3] not in ('added','reappeared')]
for policy in core.POLICIES:
 x=core.run(ev,a,b,1,3,2,.9,policy)
 y=core.run(alter,a,b,1,3,2,.9,policy)
 assert [r for r in x['trace'] if r['day']<=str(cut)]==[r for r in y['trace'] if r['day']<=str(cut)]
 assert [r for r in x['decisions'] if r['day']<=str(cut)]==[r for r in y['decisions'] if r['day']<=str(cut)]
 print(policy,'prefix PASS')
