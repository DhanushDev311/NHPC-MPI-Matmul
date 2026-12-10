#!/usr/bin/env python3
"""Regenerate report plots from verified summaries (requires matplotlib)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
root=Path(__file__).resolve().parents[1]; plot=root/'plots';plot.mkdir(exist_ok=True)
def read(name):
    with (root/name).open() as f:return list(csv.DictReader(f))
w3=read('results/local/week3_final_summary.csv');w4=read('results/local/week4_final_summary.csv');model=read('results/week5/analytical_predictions.csv')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#283a4d','axes.titleweight':'bold','figure.facecolor':'white','axes.facecolor':'white','axes.edgecolor':'#9faab5','xtick.color':'#34485b','ytick.color':'#34485b','axes.grid':True,'grid.alpha':.2,'axes.axisbelow':True})
colors=['#235e89','#d68b38','#18877b']
ns=[256,512,1024]
def save(fig,name):fig.tight_layout(pad=1.5);fig.savefig(plot/name,dpi=170,bbox_inches='tight');plt.close(fig)
def series_group(rows,groups,filterfn,legend,filename,title):
    fig,ax=plt.subplots(figsize=(7.7,3.5));x=np.arange(3);width=.34
    for g,col,offset in zip(groups,colors,[-width/2,width/2]):
        rr=[next(r for r in rows if int(r['n'])==n and filterfn(r,g)) for n in ns];v=np.array([float(r['median_ms']) for r in rr]);lo=v-np.array([float(r['min_ms']) for r in rr]);hi=np.array([float(r['max_ms']) for r in rr])-v
        ax.bar(x+offset,v,width,color=col,label=legend[g],yerr=[lo,hi],capsize=3,error_kw={'lw':1,'ecolor':'#536170'})
        for xx,yy,hh in zip(x+offset,v,hi):ax.text(xx,yy+hh+max(v)*.025,f'{yy:.1f}',ha='center',fontsize=8)
    ax.set_xticks(x,[str(n) for n in ns]);ax.set_xlabel('Square matrix dimension N');ax.set_ylabel('Median runtime (ms)');ax.set_title(title,loc='left');ax.legend(frameon=False,loc='upper left');ax.set_ylim(0,ax.get_ylim()[1]*1.13);save(fig,filename)
series_group(w3,['row','block'],lambda r,g:r['algorithm']==g and r['processes']=='4',{'row':'Row-wise','block':'2D block'},'week3_runtime.png','Week 3 | 4 ranks, local WSL')
series_group(w4,['4','8'],lambda r,g:r['processes']==g,{'4':'1 layer / 4 ranks','8':'2 layers / 8 ranks'},'week4_runtime.png','Week 4 | Local exploratory runs')
fig,ax=plt.subplots(figsize=(7.7,3.5))
for a,col in zip(['row','block'],colors):
    rr=[r for r in w3 if r['n']=='1024' and r['algorithm']==a];ax.plot([int(r['processes']) for r in rr],[float(r['mpi_strong_speedup']) for r in rr],marker='o',color=col,label=a)
ax.plot([1,2,4],[1,2,4],ls='--',color='#8996a2',label='Ideal');ax.set_xticks([1,2,4]);ax.set_ylabel('Speedup vs same algorithm at P=1');ax.set_xlabel('MPI ranks');ax.set_title('Strong scaling | N=1024',loc='left');ax.legend(frameon=False);save(fig,'strong_scaling.png')
fig,ax=plt.subplots(figsize=(7.7,3.5)); phases=['distribution_ms','panel_broadcasts_ms','compute_ms','interlayer_reduce_ms','collection_ms','communicator_setup_ms'];rr=[r for r in w4 if r['n']=='1024'];x=np.arange(len(phases));width=.34
for r,col,off in zip(rr,colors,[-width/2,width/2]):ax.bar(x+off,[float(r[k]) for k in phases],width,label=f"{r['layers']} layer(s) / {r['processes']} ranks",color=col)
ax.set_yscale('log');ax.set_ylabel('Median rank-max phase time (ms, log)');ax.set_xticks(x,['Distribute','Broadcast','Compute','Reduce','Collect','Setup']);ax.set_title('Week 4 | Phase maxima are not additive',loc='left');ax.legend(frameon=False);save(fig,'week4_phases.png')
fig,ax=plt.subplots(figsize=(7.7,3.5)); rr=[r for r in model if r['m']==r['n']==r['k']=='1024' and r['processes']=='8'];xx=np.arange(len(rr)); br=[int(r['broadcast_bytes'])/2**20 for r in rr];rd=[int(r['reduction_bytes'])/2**20 for r in rr];ax.bar(xx,br,.56,color=colors[0],label='Broadcast payload');ax.bar(xx,rd,.56,bottom=br,color=colors[2],label='Reduction payload')
for x,a,b in zip(xx,br,rd):ax.text(x,a+b+1,f'{a+b:.0f} MiB',ha='center')
ax.set_xticks(xx,[f"{r['pr']}×{r['pc']}×{r['layers']}" for r in rr]);ax.set_ylim(0,40);ax.set_ylabel('Modeled logical payload (MiB)');ax.set_xlabel('Grid (Pr × Pc × layers), all P=8');ax.set_title('Week 5 | Analytical prediction, not measured',loc='left');ax.legend(frameon=False,loc='upper right');save(fig,'model_payload.png')
# Measured Week 5 data: kernel timings are a separate metric.
if (root/'results/week5/local_fixed_p4_summary.csv').exists():
    w5=read('results/week5/local_fixed_p4_summary.csv')
    shapes=[(512,512,512),(1024,1024,1024),(1024,512,1024),(512,1024,1024)]
    grids=[(2,2,1),(1,2,2),(2,1,2)]
    fig,ax=plt.subplots(figsize=(8.6,3.8)); x=np.arange(len(shapes)); width=.24
    for j,(grid,col) in enumerate(zip(grids,colors)):
        rr=[next(r for r in w5 if tuple(int(r[k]) for k in ['m','n','k','pr','pc','layers'])==shape+grid) for shape in shapes]
        v=np.array([float(r['median_ms']) for r in rr]);lo=v-np.array([float(r['min_ms']) for r in rr]);hi=np.array([float(r['max_ms']) for r in rr])-v
        ax.bar(x+(j-1)*width,v,width,color=col,label='×'.join(map(str,grid)),yerr=[lo,hi],capsize=2,error_kw={'lw':.8,'ecolor':'#536170'})
    ax.set_xticks(x,['×'.join(map(str,s)) for s in shapes],fontsize=9);ax.set_ylabel('Median kernel time (ms)');ax.set_xlabel('Matrix dimensions (M, N, K)');ax.set_title('Week 5 | Same four ranks, five trials per grid',loc='left');ax.legend(frameon=False,loc='upper left');save(fig,'week5_fixed_p4_runtime.png')
    fig,ax=plt.subplots(figsize=(8.6,3.8));x=np.arange(2);width=.24
    for j,(grid,col) in enumerate(zip(grids,colors)):
        rr=[next(r for r in w5 if tuple(int(r[k]) for k in ['m','n','k','pr','pc','layers'])==shape+grid) for shape in shapes[2:]]
        ax.bar(x+(j-1)*width,[int(r['total_logical_bytes'])/2**20 for r in rr],width,color=col,label='×'.join(map(str,grid)))
    ax.set_xticks(x,['×'.join(map(str,s)) for s in shapes[2:]]);ax.set_ylabel('Modeled payload (MiB)');ax.set_xlabel('Matrix dimensions (M, N, K)');ax.set_title('Week 5 | Rectangular grids: analytical payload, P=4',loc='left');ax.legend(frameon=False);save(fig,'week5_rect_payload.png')
