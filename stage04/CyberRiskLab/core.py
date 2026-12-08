"""CyberRiskLab: deterministic, offline research kernel; standard library only."""
import csv, hashlib, heapq, json, math
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
DAY=timedelta(days=1)
POLICIES=('FIFO','EDF','Adaptive EDF','Rolling optimization')
def dates(a,b):
    while a<=b:
        yield a; a+=DAY
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load_events(path):
    events=[]; seen=set(); active=set()
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not {'cve_id','event','observed_utc','decision_day','new_due','old_due'}<=set(reader.fieldnames or []):raise ValueError('Invalid KEV event schema')
        for r in reader:
            from datetime import datetime,timezone
            d=date.fromisoformat(r['decision_day'])
            instant=datetime.fromisoformat(r['observed_utc'])
            if instant.tzinfo is None or instant.astimezone(timezone.utc).date()+DAY != d:raise ValueError('Decision day mismatch')
            kind=r['event']; cid=r['cve_id']
            due=date.fromisoformat(r['new_due']) if r['new_due'] else None
            if kind not in ('initial','added','reappeared','date_modified','removed') or not cid or (kind!='removed' and due is None):raise ValueError('Invalid event')
            events.append((d,instant,cid,kind,due))
    events.sort(key=lambda x:(x[0],x[1],x[2]))
    for d,instant,cid,kind,due in events:
        key=(instant,cid,kind)
        if key in seen:raise ValueError('Duplicate event')
        seen.add(key)
        if kind in ('initial','added','reappeared'):
            if cid in active:raise ValueError('Duplicate active ID')
            active.add(cid)
        elif kind=='removed':
            if cid not in active:raise ValueError('Unmatched removal')
            active.remove(cid)
        elif cid not in active:raise ValueError('Unmatched modification')
    return events

def optimize(jobs,t,b,k,rmax,today_limit):
    """Exact lexicographic min-cost flow: new misses, overdue days, exposure, reserve.
    jobs: {episode: (arrival, due, previously_missed)}. Horizon ends Sunday.
    Costs count end-of-day queue checkpoints; no future jobs enter the graph.
    """
    if not jobs:return []
    ids=sorted(jobs); n=len(ids); H=7-t.weekday()
    s=0; j0=1; d0=j0+n; hub=d0+H; sink=hub+1; N=sink+1
    graph=[[] for _ in range(N)]
    def edge(u,v,c,w):
        a=[v,len(graph[v]),c,w]; z=[u,len(graph[u]),0,-w]
        graph[u].append(a);graph[v].append(z);return a
    we=k+1; wt=(n*H+1)*we; wm=(n*H+1)*wt
    first={}
    for a,cid in enumerate(ids):
        _,due,missed=jobs[cid]; node=j0+a;edge(s,node,1,0)
        for h in range(H+1):
            overdue=sum(t+timedelta(days=q)>=due for q in range(h))
            new=int(overdue>0 and not missed)
            cost=new*wm+overdue*wt+h*we
            e=edge(node,d0+h if h<H else sink,1,cost)
            if h==0:first[cid]=e
    for h in range(H):
        edge(d0+h,sink,b,0);edge(d0+h,hub,min(rmax,today_limit) if h==0 else rmax,1)
    edge(hub,sink,k,0)
    pots=[0]*N
    for _ in range(n):
        dist=[math.inf]*N; prev=[None]*N;dist[s]=0;heap=[(0,s)]
        while heap:
            dd,u=heapq.heappop(heap)
            if dd!=dist[u]:continue
            for i,e in enumerate(graph[u]):
                v,_,cap,w=e
                if cap<=0:continue
                nd=dd+w+pots[u]-pots[v]
                if nd<dist[v]:dist[v]=nd;prev[v]=(u,i);heapq.heappush(heap,(nd,v))
        if prev[sink] is None:raise RuntimeError('Flow infeasible')
        for u in range(N):
            if dist[u]!=math.inf:pots[u]+=dist[u]
        v=sink
        while v!=s:
            u,i=prev[v];e=graph[u][i];e[2]-=1;graph[v][e[1]][2]+=1;v=u
    return [cid for cid in ids if first[cid][2]==0]

def quantile_upper(xs,gamma):
    return sorted(xs)[max(0,math.ceil(gamma*len(xs))-1)] if xs else 0

def run(events,start,end,b,k,rmax,gamma=.9,policy='Rolling optimization'):
    if not (start<=end and start.weekday()==0 and end.weekday()==6):raise ValueError('Select full weeks (Monday–Sunday)')
    if any(type(v) is not int or v<0 for v in (b,k,rmax)) or k>7*rmax or not 0<gamma<=1:raise ValueError('Invalid resource limits')
    if policy not in POLICIES:raise ValueError('Unknown policy')
    by=defaultdict(list); count=defaultdict(int)
    for d,stamp,cid,kind,due in events:
        by[d].append((cid,kind,due))
        if kind in ('added','reappeared'):count[d]+=1
    earliest=min(by); first_mon=earliest+timedelta(days=(-earliest.weekday())%7)
    if start<first_mon or end>max(by):raise ValueError('Range outside fully observed catalogue history')
    queue={}; episodes={}; active={}; done=set(); missed=set(); completed=cancelled=removed_after_complete=0; trace=[]; decisions=[]; reserve=0; E=T=0; total=0
    for d in dates(start,end):
        if d.weekday()==0:reserve=k
        nadd=0;nremove=0
        for cid,kind,due in by[d]:
            if kind in ('added','reappeared'):
                episodes[cid]=episodes.get(cid,0)+1; ep=f'{cid}#{episodes[cid]}';active[cid]=ep;queue[ep]=(d,due,False);nadd+=1;total+=1
            elif kind=='removed' and cid in active:
                ep=active.pop(cid)
                if ep in queue:queue.pop(ep);cancelled+=1;nremove+=1
                elif ep in done:removed_after_complete+=1
            elif kind=='date_modified' and cid in active and active[cid] in queue:
                ep=active[cid];a,_,m=queue[ep];queue[ep]=(a,due,m)
        wd=d.weekday();week=d-timedelta(days=wd)
        past=[];w=first_mon
        while w+timedelta(days=6)<week:
            past.append(sum(count[w+timedelta(days=j)] for j in range(wd+1,7)));w+=timedelta(days=7)
        q=min(reserve,max(0,quantile_upper(past,gamma)-b*(6-wd)))
        urgent=sum(v[1]<=d for v in queue.values())
        limit=min(rmax,reserve,max(reserve-q,urgent-b,0))
        if policy in ('FIFO','EDF'):
            extra=k//7+int(wd<k%7);limit=min(extra,reserve,rmax)
        if policy=='Rolling optimization':selected=optimize(queue,d,b,reserve,rmax,limit)
        else:
            key=(lambda ep:(queue[ep][0],ep)) if policy=='FIFO' else (lambda ep:(queue[ep][1],queue[ep][0],ep))
            selected=sorted(queue,key=key)[:b+limit]
        used=max(0,len(selected)-b)
        assert used<=limit and used<=reserve and len(selected)<=b+limit
        reserve-=used
        for ep in selected:
            a,due,m=queue.pop(ep);assert a<=d and ep not in done
            done.add(ep);completed+=1;decisions.append({'day':str(d),'episode':ep,'arrival':str(a),'due_at_decision':str(due),'previously_missed':m})
        late=[ep for ep,v in queue.items() if d>=v[1]]
        for ep in late:
            a,due,_=queue[ep];queue[ep]=(a,due,True);missed.add(ep)
        E+=len(queue);T+=len(late)
        trace.append({'day':str(d),'arrivals':nadd,'cancelled':nremove,'completed':len(selected),'backlog':len(queue),'overdue':len(late),'ever_missed':len(missed),'reserve_used':used,'reserve_remaining':reserve,'allowed_extra':limit,'forecast_reserved':q})
        assert total==completed+cancelled+len(queue)
    weeks=len(trace)//7;used=sum(r['reserve_used'] for r in trace)
    return {'policy':policy,'arrivals':total,'completed':completed,'cancelled':cancelled,'removed_after_completion':removed_after_complete,'remaining':len(queue),'missed':len(missed),'overdue_days':T,'exposure_days':E,'reserve_used':used,'reserve_budget':weeks*k,'trace':trace,'decisions':decisions}
def compare(events,start,end,b,k,rmax,gamma=.9):
    return [run(events,start,end,b,k,rmax,gamma,p) for p in POLICIES]
def export_results(folder,results,params,source):
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    def write(name,rows):
        if not rows:return
        with (p/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=[{k:v for k,v in r.items() if k not in ('trace','decisions')} for r in results]
    write('summary.csv',summary)
    for r in results:
        slug=r['policy'].lower().replace(' ','_')
        write(slug+'_daily.csv',r['trace']);write(slug+'_decisions.csv',r['decisions'])
    (p/'manifest.json').write_text(json.dumps({'version':'1.0.0','parameters':params,'source_sha256':digest(source),'source_filename':Path(source).name,'metrics':'End-of-day counterfactual scheduling; not actual remediation or financial losses','summary':summary},ensure_ascii=False,indent=2),encoding='utf-8')
