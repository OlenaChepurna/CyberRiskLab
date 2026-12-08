"""Reconstruct observable KEV catalogue changes from the official Git mirror.
Run: python 03_01_KEV_history.py path/to/bare.git output_dir
Only listing metadata (no exploitation or remediation predictions).
"""
import subprocess,sys,csv,io,json,hashlib
from pathlib import Path
from datetime import datetime,timezone,timedelta
repo=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
path='known_exploited_vulnerabilities.csv'
def git(*args):return subprocess.check_output(['git','--git-dir='+str(repo),*args])
# The cutoff is the Stage 02 snapshot, avoid incorporating later commits.
logs=git('log','--first-parent','--reverse','--format=%H|%cI','--until=2026-12-07T23:59:59Z','develop','--',path).decode().splitlines()
previous={};events=[];snapshots=[];ever=set();initial=set()
for l in logs:
    sha,stamp=l.split('|')
    moment=datetime.fromisoformat(stamp).astimezone(timezone.utc)
    raw=git('show',f'{sha}:{path}')
    rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    current={r['cveID']:r for r in rows}
    assert len(current)==len(rows)
    assert all(r.get('dateAdded') and r.get('dueDate') for r in rows)
    snapshots.append({'commit':sha,'commit_utc':moment.isoformat(),'records':len(current),'sha256_csv':hashlib.sha256(raw).hexdigest()})
    if not previous and len(snapshots)==1: initial=set(current)
    for cid in sorted(set(previous)|set(current)):
        p=previous.get(cid);c=current.get(cid)
        if p is None:kind='initial' if len(snapshots)==1 else ('reappeared' if cid in ever else 'added')
        elif c is None:kind='removed'
        elif (p['dateAdded'],p['dueDate'])!=(c['dateAdded'],c['dueDate']):kind='date_modified'
        else:continue
        events.append({'cve_id':cid,'event':kind,'commit':sha,'observed_utc':moment.isoformat(),'decision_day':(moment.date()+timedelta(days=1)).isoformat(),
        'old_date_added':p['dateAdded'] if p else '', 'new_date_added':c['dateAdded'] if c else '',
        'old_due':p['dueDate'] if p else '', 'new_due':c['dueDate'] if c else ''})
    ever.update(current);previous=current
def write(name,rows):
    with (out/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
write('03_02_KEV_catalogue_events.csv',events);write('03_03_KEV_snapshot_manifest.csv',snapshots)
from collections import Counter
summary={'snapshots':len(snapshots),'first':snapshots[0],'last':snapshots[-1],'counts':dict(Counter(e['event'] for e in events)),
         'changed_due_date_events':sum(e['event']=='date_modified' and e['old_due']!=e['new_due'] for e in events),
         'changed_date_added_events':sum(e['event']=='date_modified' and e['old_date_added']!=e['new_date_added'] for e in events),
         'initial_stock':len(initial),'unique_observed':len(ever),'last_records':len(previous)}
(out/'03_04_KEV_history_audit.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
