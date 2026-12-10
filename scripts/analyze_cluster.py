#!/usr/bin/env python3
"""Validate source data and summarize cluster/local timings using Python 3.6+ stdlib."""
import csv, io, math, statistics as st
from collections import defaultdict
from pathlib import Path
from plan_grid import candidates
ROOT=Path(__file__).resolve().parent.parent
RAW=ROOT/'results/cluster/final_35244'
OUT=ROOT/'results/cluster/analysis'
OUT.mkdir(parents=True, exist_ok=True)
SPECS=[('baselines','results/local/week3_raw_benchmarks.csv',('algorithm','n','processes'),'total_s',15),('layered','results/local/week4_layered_raw.csv',('n','q','layers','processes'),'mpi_total_s',6),('fixed_p4','results/week5/local_fixed_p4.csv',('m','n','k','pr','pc','layers','panel','processes'),'kernel_s',12),('fixed_p8',None,('m','n','k','pr','pc','layers','panel','processes'),'kernel_s',9)]

def require(ok,msg):
    if not ok: raise ValueError(msg)

def groups(rows,keys,t,count,tag):
    g=defaultdict(list)
    for r in rows:
        require(r['correct']=='1',tag+' incorrect trial')
        require(math.isfinite(float(r[t])) and float(r[t])>0,tag+' invalid time')
        for k,v in r.items():
            if k.endswith('_s'):
                require(math.isfinite(float(v)) and float(v)>=0,tag+' invalid phase')
        if 'max_error' in r:
            require(float(r['max_error'])==0,tag+' nonzero error')
            m,n,k,pr,pc,c,b,p=(int(r[x]) for x in ('m','n','k','pr','pc','layers','panel','processes'))
            model=next((a for a in candidates(m,n,k,p,b,None) if (a['pr'],a['pc'],a['layers'])==(pr,pc,c)),None)
            require(model is not None,tag+' invalid grid')
            for field in ('broadcast_bytes','reduction_bytes','max_buffer_bytes'):
                require(int(r[field])==model[field],tag+' model mismatch '+field)
        g[tuple(r[k] for k in keys)].append(r)
    require(len(g)==count and len(rows)==count*5,tag+' count mismatch')
    for key,rs in g.items(): require(sorted(int(r['trial']) for r in rs)==list(range(1,6)),tag+' trial mismatch '+str(key))
    return g

def med(rs,t): return st.median(float(r[t]) for r in rs)
def summarize(g,keys,t,local):
    result=[]
    for key,rs in sorted(g.items()):
        vals=[float(r[t])*1000 for r in rs]
        a=dict(zip(keys,key)); a.update(trials=len(vals),median_ms=st.median(vals),min_ms=min(vals),max_ms=max(vals),mean_ms=st.mean(vals),sample_sd_ms=st.stdev(vals),cv_percent=100*st.stdev(vals)/st.mean(vals))
        if 'algorithm' in keys:
            base=g[(key[0],key[1],'1')]; a['mpi_strong_scaling_speedup']=med(base,t)/med(rs,t); a['mpi_strong_scaling_efficiency_percent']=100*a['mpi_strong_scaling_speedup']/int(a['processes'])
        if local is not None:
            a['local_median_ms']=1000*med(local[key],t); a['local_over_cluster_ratio']=a['local_median_ms']/a['median_ms']
        for col in rs[0]:
            if col.endswith('_s') and col!=t: a['median_'+col]=med(rs,col)
        if 'broadcast_bytes' in rs[0]:
            for col in ('broadcast_bytes','reduction_bytes','max_buffer_bytes','aggregate_buffer_bytes'):
                require(len(set(r[col] for r in rs))==1,'nondeterministic model '+col); a[col]=int(rs[0][col])
            a['modeled_payload_mib']=(a['broadcast_bytes']+a['reduction_bytes'])/2**20
            a['max_buffer_mib']=a['max_buffer_bytes']/2**20
        result.append(a)
    return result

def main():
    log=(RAW/'benchmark_output.log').read_text(); require('===== BENCHMARK EXIT STATUS: 0 =====' in log and '===== ALL 210 BENCHMARK TRIALS COMPLETED =====' in log,'missing completion markers'); require(not (RAW/'benchmark_errors.log').read_bytes(),'nonempty stderr')
    counts=[0,0]; lines=[]
    for name,localpath,keys,t,count in SPECS:
        text=(RAW/(name+'.csv')).read_text(); start='===BEGIN_CSV:'+name+'.csv===\n'; end='===END_CSV:'+name+'.csv==='
        require(log.count(start)==1 and log.count(end)==1 and log.split(start)[1].split(end)[0]==text,'CSV/log mismatch '+name)
        rows=list(csv.DictReader(io.StringIO(text))); g=groups(rows,keys,t,count,name); counts[0]+=len(rows)
        local=None
        if localpath:
            with (ROOT/localpath).open(newline='') as f: lr=list(csv.DictReader(f))
            local=groups(lr,keys,t,count,'local '+name); require(set(local)==set(g),'local/cluster config mismatch'); counts[1]+=len(lr)
        results=summarize(g,keys,t,local)
        with (OUT/(name+'_summary.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
        lines.append('\n'+name+': '+str(len(rows))+' trials, '+str(count)+' configurations')
        for a in results:
            line=' '.join(k+'='+str(a[k]) for k in keys)+' median={:.3f} ms; range={:.3f}..{:.3f} ms; CV={:.2f}%'.format(a['median_ms'],a['min_ms'],a['max_ms'],a['cv_percent'])
            if 'local_over_cluster_ratio' in a: line+='; local/cluster={:.3f}x'.format(a['local_over_cluster_ratio'])
            if 'mpi_strong_scaling_speedup' in a: line+='; MPI strong scaling={:.3f}x'.format(a['mpi_strong_scaling_speedup'])
            if 'modeled_payload_mib' in a: line+='; payload={:.3f} MiB; buffers={:.3f} MiB'.format(a['modeled_payload_mib'],a['max_buffer_mib'])
            lines.append(line)
    require(counts==[210,165],'overall count mismatch')
    output='Verified: 210 cluster + 165 local = 375 trials; 75 configurations; all correct.\nCSV sections exactly match PBS log. Week 5 errors all zero; payload/buffer values match analytical planner.\n'+'\n'.join(lines)+'\n\nPhase maxima can overlap and are not additive. Payload is a model, not measured network bytes. All cluster runs single node.\n'
    (OUT/'analysis_output.txt').write_text(output); print(output)
if __name__=='__main__':main()
