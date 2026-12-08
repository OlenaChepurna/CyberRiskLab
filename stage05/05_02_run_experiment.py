import csv,json,sys,hashlib
from pathlib import Path
from datetime import date
from collections import Counter
root=Path(__file__).resolve().parent
core_dir=Path(sys.argv[1]) if len(sys.argv)>1 else root.parent/'stage04'/'CyberRiskLab'
sys.path.insert(0,str(core_dir))
from core import *
source=core_dir/'data'/'03_02_KEV_catalogue_events.csv'
protocol=json.loads((root/'05_01_experiment_protocol.json').read_text())
ev=load_events(source)
def write(p,rows):
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary=[];daily=[];checks=[]
grid=[(b,k,r,.9) for b,k,r in protocol['grid']]
grid+= [(b,k,r,g) for b,k,r in protocol['gamma_sensitivity_scenarios'] for g in protocol['gamma_sensitivity'] if g!=.9]
for split in ('training','test'):
 a,b=[date.fromisoformat(v) for v in protocol[split]]
 for base,k,rmax,g in grid:
  case=f'b{base}_k{k}_r{rmax}_g{g}'
  rs=compare(ev,a,b,base,k,rmax,g)
  for x in rs:
   prefix={'period':split,'scenario':case,'b':base,'k':k,'rmax':rmax,'gamma':g,'weekly_capacity':7*base+k}
   s={**prefix,**{key:val for key,val in x.items() if key not in ('trace','decisions')}}
   summary.append(s)
   assert x['arrivals']==x['completed']+x['remaining']+x['cancelled']
   assert x['exposure_days']==sum(t['backlog'] for t in x['trace'])
   assert x['overdue_days']==sum(t['overdue'] for t in x['trace'])
   assert len({t['episode'] for t in x['decisions']})==x['completed']
   assert all(t['arrival']<=t['day'] for t in x['decisions'])
   assert all(sum(t['reserve_used'] for t in x['trace'][j:j+7])<=k for j in range(0,len(x['trace']),7))
   assert all(t['completed']<=base+rmax for t in x['trace'])
   checks.append({'period':split,'scenario':case,'policy':x['policy'],'status':'PASS'})
   daily.extend({**prefix,'policy':x['policy'],**t} for t in x['trace'])
  if (base,k,rmax,g)==(1,3,2,.9):export_results(root/('primary_'+split),rs,{'start':str(a),'end':str(b),'b':base,'k':k,'rmax':rmax,'gamma':g},source)
 write(root/f'05_03_{split}_summary.csv',[x for x in summary if x['period']==split])
 print(split,'done',len([x for x in summary if x['period']==split]),flush=True)
write(root/'05_04_all_daily.csv',daily);write(root/'05_05_invariant_checks.csv',checks)
(root/'05_06_manifest.json').write_text(json.dumps({'source_sha256':digest(source),'core_sha256':digest(core_dir/'core.py'),'protocol_sha256':digest(root/'05_01_experiment_protocol.json'),'scenarios_per_period':len(grid),'runs':len(summary),'daily_rows':len(daily)},indent=2),encoding='utf8')
