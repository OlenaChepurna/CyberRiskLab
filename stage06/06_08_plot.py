import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(__file__).resolve().parent
r=list(csv.DictReader(open(p/'06_02_resource_frontier.csv',encoding='utf-8-sig')))
fig,ax=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
for policy,label,color,marker in [('EDF','EDF','#444444','o'),('Adaptive EDF','Адаптивна EDF','#007c83','s'),('Rolling optimization','Рухомий горизонт','#28578e','^')]:
 x=[z for z in r if z['policy']==policy and z['period']=='2026']
 for j,key in enumerate(['K','reserve_used']):
  ax[j].plot([int(z[key]) for z in x],[int(z['missed']) for z in x],label=label,color=color,marker=marker,markersize=4)
for a,l in zip(ax,['Ліміт тижневого резерву K','Використаний резерв Z за період']):
 a.set(xlabel=l,ylabel='Кількість прострочених завдань');a.grid(alpha=.25);a.legend(fontsize=8)
fig.savefig(p/'06_09_resource_frontier.png',dpi=300)
fig.savefig(p/'06_09_resource_frontier.svg')
