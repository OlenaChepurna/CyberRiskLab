import csv, collections, datetime, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
P=Path(__file__).parent
r=list(csv.DictReader(open(P.parent/'stage03/03_02_KEV_catalogue_events.csv',encoding='utf-8-sig')))
fig,ax=plt.subplots(figsize=(8,3.0))
for a,b,color in [('2025-02-03','2025-12-28','#526b82'),('2026-01-05','2026-11-29','#226e68')]:
 c=collections.Counter(x['decision_day'] for x in r if x['event']=='added' and a<=x['decision_day']<=b); d=datetime.date.fromisoformat(a)
 w=[sum(c[str(d+datetime.timedelta(days=7*i+j))] for j in range(7)) for i in range(47)]
 ax.plot(range(1,48),w,label=a[:4],color=color,lw=1.5,marker='.',ms=3)
ax.set(xlabel='Номер тижня досліджуваного періоду',ylabel='Нові записи');ax.legend();ax.grid(alpha=.25);fig.tight_layout();fig.savefig(P/'weekly.png',dpi=220);plt.close(fig)
fig,ax=plt.subplots(figsize=(7,3.0))
for p,l,color in [('fifo','FIFO','#788896'),('edf','EDF','#396c9c'),('adaptive_edf','Адаптивна EDF','#238777'),('rolling_optimization','Рухомий горизонт','#894c6b')]:
 r=list(csv.DictReader(open(P.parent/'stage05/primary_test'/f'{p}_daily.csv',encoding='utf-8-sig')))
 print(r[0].keys())
 cum=[];s=0
 for row in r:s+=int(row['backlog']);cum.append(s)
 ax.plot(range(1,len(cum)+1),cum,label=l,color=color,lw=1.6)
ax.set(xlabel='Доба контрольного періоду',ylabel='Експозиція, вразливість-дні');ax.legend(fontsize=8);ax.grid(alpha=.25);fig.tight_layout();fig.savefig(P/'exposure.png',dpi=220)
