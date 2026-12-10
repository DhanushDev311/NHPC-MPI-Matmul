#!/usr/bin/env python3
"""Recalculate summaries from preserved measured CSVs; model predictions stay separate."""
import csv, statistics as st, math
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'results'; L=R/'local'
def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def write(p, rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def median(rows,k):return st.median(float(r[k]) for r in rows)
def group(rows,keys):
    d=defaultdict(list)
    for r in rows:
        if r['correct']!='1':raise ValueError('Correctness failure in data')
        d[tuple(r[k] for k in keys)].append(r)
    for k,v in d.items():
        if sorted(int(x['trial']) for x in v)!=list(range(1,6)):raise ValueError(f'Expected five unique trials: {k}')
    return d
def main():
    raw=read(L/'week3_raw_benchmarks.csv'); old=read(L/'week3_summary_original.csv'); g=group(raw,['n','algorithm','processes']); output=[]
    assert len(raw)==75 and len(g)==15
    for (n,a,p),v in sorted(g.items(),key=lambda t:(int(t[0][0]),t[0][1],int(t[0][2]))):
        nraw=[r for r in raw if r['n']==n]; t=median(v,'total_s'); baseline=median(nraw,'sequential_s'); one=median(g[n,a,'1'],'total_s'); orig=next(r for r in old if (r['n'],r['algorithm'],r['processes'])==(n,a,p));assert abs(float(orig['mpi_total_median_s'])-t)<1e-9 and abs(float(orig['sequential_baseline_median_s'])-baseline)<1e-9
        output.append(dict(n=n,algorithm=a,processes=p,trials=len(v),median_ms=t*1000,min_ms=min(float(r['total_s']) for r in v)*1000,max_ms=max(float(r['total_s']) for r in v)*1000,seq_baseline_ms=baseline*1000,seq_speedup=baseline/t,mpi_strong_speedup=one/t,mpi_strong_efficiency_pct=100*one/t/int(p),**{f'{x}_ms':median(v,f'max_{x}_s')*1000 for x in ('distribution','broadcast','compute','collection','communicator_setup')}))
    write(L/'week3_final_summary.csv',output)
    raw=read(L/'week4_layered_raw.csv');g=group(raw,['n','q','layers','processes']);assert len(raw)==30 and len(g)==6;output=[]
    for (n,q,c,p),v in sorted(g.items(),key=lambda t:(int(t[0][0]),int(t[0][3]))):
        t=median(v,'mpi_total_s'); output.append(dict(n=n,q=q,layers=c,processes=p,trials=len(v),median_ms=t*1000,min_ms=min(float(r['mpi_total_s']) for r in v)*1000,max_ms=max(float(r['mpi_total_s']) for r in v)*1000,**{f'{x}_ms':median(v,f'max_{x}_s')*1000 for x in ('distribution','panel_broadcasts','compute','interlayer_reduce','collection','communicator_setup')}))
    write(L/'week4_final_summary.csv',output)
    model=[]
    for m,n,k in [(512,512,512),(1024,1024,1024),(1024,512,1024),(512,1024,1024)]:
        b=64
        for pr,pc,c in [(2,2,1),(1,2,2),(2,1,2),(2,4,1),(4,2,1),(2,2,2)]:
            p=pr*pc*c; br=8*(m*k*(pc-1)+k*n*(pr-1));red=8*m*n*(c-1); mr=m//pr;nc=n//pc
            model.append(dict(m=m,n=n,k=k,pr=pr,pc=pc,layers=c,processes=p,panel=b,broadcast_bytes=br,reduction_bytes=red,total_logical_bytes=br+red,max_buffer_bytes=8*(mr*b+b*nc+2*mr*nc),aggregate_buffer_bytes=8*(p*(mr*b+b*nc+mr*nc)+pr*pc*mr*nc)))
    write(R/'week5'/'analytical_predictions.csv',model)
    print('Verified: 75 Week 3 and 30 Week 4 measured trials.')
    print('\nWeek 3: P=4 median ms / MPI strong scaling speedup')
    for r in read(L/'week3_final_summary.csv'):
        if r['processes']=='4': print(r['n'],r['algorithm'],f"{float(r['median_ms']):.3f}",f"{float(r['mpi_strong_speedup']):.2f}x")
    print('\nWeek 4: median ms')
    for r in output:print(r['n'],r['processes'],f"{r['median_ms']:.3f}")
    path=R/'week5'/'local_fixed_p4.csv'
    if not path.exists():
        print('No Week 5 measured CSV found; model predictions remain separate.')
        return
    raw=read(path); keys=['m','n','k','pr','pc','layers','panel','processes']; g=group(raw,keys)
    expected={(m,n,k,pr,pc,c,64,4) for m,n,k in [(512,512,512),(1024,1024,1024),(1024,512,1024),(512,1024,1024)] for pr,pc,c in [(2,2,1),(1,2,2),(2,1,2)]}
    if len(raw)!=60 or {tuple(map(int,key)) for key in g}!=expected:raise ValueError('Unexpected Week 5 configurations')
    model_lookup={tuple(int(r[k]) for k in keys):r for r in model}
    result=[]
    for key,v in sorted(g.items(),key=lambda t:tuple(map(int,t[0]))):
        cfg=dict(zip(keys,map(int,key))); pred=model_lookup[tuple(map(int,key))]
        for r in v:
            if float(r['max_error'])!=0:raise ValueError('Unexpected numerical error')
            for field in ('broadcast_bytes','reduction_bytes','max_buffer_bytes','aggregate_buffer_bytes'):
                if int(r[field])!=pred[field]:raise ValueError('Model counter mismatch: '+field)
            for field in ('kernel_s','setup_s','generation_s','broadcast_s','compute_s','reduction_s'):
                if not math.isfinite(float(r[field])) or float(r[field])<0:raise ValueError('Invalid timing: '+field)
            if float(r['kernel_s'])<=0:raise ValueError('Nonpositive kernel time')
        times=[float(r['kernel_s'])*1000 for r in v]
        result.append(dict(**cfg,trials=len(v),median_ms=st.median(times),min_ms=min(times),max_ms=max(times),**{f'{x}_ms':median(v,f'{x}_s')*1000 for x in ('setup','generation','broadcast','compute','reduction')},broadcast_bytes=pred['broadcast_bytes'],reduction_bytes=pred['reduction_bytes'],total_logical_bytes=pred['total_logical_bytes'],max_buffer_bytes=pred['max_buffer_bytes'],aggregate_buffer_bytes=pred['aggregate_buffer_bytes']))
    write(R/'week5'/'local_fixed_p4_summary.csv',result)
    print('\nWeek 5: 60/60 measured trials correct; max error 0; 12 configurations; P=4, panel=64')
    print('M,N,K | grid | median kernel ms | modeled payload MiB | max buffers MiB')
    for r in result:
        print(f"{r['m']},{r['n']},{r['k']} | {r['pr']}x{r['pc']}x{r['layers']} | {r['median_ms']:.3f} | {r['total_logical_bytes']/2**20:.3f} | {r['max_buffer_bytes']/2**20:.3f}")
    print('Total: 165 measured trials, 33 configurations. Model bytes are not measured network traffic.')
    print('Week 5 kernel timing excludes validation/gather and is not directly comparable with Week 3/4 total MPI timing.')

if __name__=='__main__':main()
