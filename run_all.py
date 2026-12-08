from pathlib import Path
import csv,hashlib,tarfile,io,shutil,tempfile,subprocess,sys
from datetime import datetime,timedelta
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(script,cwd):
 subprocess.run([sys.executable,str(script)],cwd=cwd,check=True)
def reconstruct():
 rows=list(csv.DictReader((ROOT/'data/03_03_KEV_snapshot_manifest.csv').open()))
 prev={};ever=set();events=[]
 with tarfile.open(ROOT/'data/KEV_original_csv_snapshots.tar.gz') as tf:
  assert len(tf.getmembers())==len(rows)==340
  for snapshot_index,entry in enumerate(rows):
   commit=entry['commit']; stamp=entry['commit_utc']; raw=tf.extractfile(commit+'.csv').read()
   assert hashlib.sha256(raw).hexdigest()==entry['sha256_csv']
   current={r['cveID']:r for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))}
   assert len(current)==int(entry['records'])
   for cid in sorted(set(prev)|set(current)):
    p,c=prev.get(cid),current.get(cid)
    if p is None: kind='initial' if snapshot_index==0 else ('reappeared' if cid in ever else 'added')
    elif c is None:kind='removed'
    elif (p['dateAdded'],p['dueDate'])!=(c['dateAdded'],c['dueDate']):kind='date_modified'
    else:continue
    events.append(dict(cve_id=cid,event=kind,commit=commit,observed_utc=stamp,decision_day=(datetime.fromisoformat(stamp).date()+timedelta(days=1)).isoformat(),old_date_added=p['dateAdded'] if p else '',new_date_added=c['dateAdded'] if c else '',old_due=p['dueDate'] if p else '',new_due=c['dueDate'] if c else ''))
   prev=current;ever.update(current)
 expected=list(csv.DictReader((ROOT/'stage03/03_02_KEV_catalogue_events.csv').open()))
 assert events==expected and len(events)==1843
 assert sha(ROOT/'stage03/03_02_KEV_catalogue_events.csv')==sha(ROOT/'stage04/CyberRiskLab/data/03_02_KEV_catalogue_events.csv')
 print('340 source snapshots and 1843 reconstructed events: PASS',flush=True)
def main():
 reconstruct()
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)
  for stage in ('stage04','stage05','stage06'):shutil.copytree(ROOT/stage,p/stage)
  core=p/'stage04/CyberRiskLab'
  subprocess.run([sys.executable,'-m','unittest','-v','test_core'],cwd=core,check=True)
  run(p/'stage05/05_02_run_experiment.py',p)
  run(p/'stage06/06_01_audit.py',p)
  run(p/'stage06/06_05_temporal_forecast_audit.py',p)
  files=['stage05/05_03_training_summary.csv','stage05/05_03_test_summary.csv','stage05/05_04_all_daily.csv','stage05/05_05_invariant_checks.csv','stage05/05_06_manifest.json','stage06/06_02_resource_frontier.csv','stage06/06_03_exhaustive_optimizer_checks.csv','stage06/06_04_exact_reserve_pairs.csv','stage06/06_06_forecast_validation.csv']
  for name in files:
   assert sha(ROOT/name)==sha(p/name),name
   print(name,'SHA-256 MATCH',flush=True)
  with (p/'stage06/06_03_exhaustive_optimizer_checks.csv').open(encoding='utf-8-sig') as f: checks=list(csv.DictReader(f))
  assert len(checks)==3737 and all(x['status']=='PASS' for x in checks)
  print('All reference outputs match; 3737 optimizer checks PASS.',flush=True)
if __name__=='__main__':main()
