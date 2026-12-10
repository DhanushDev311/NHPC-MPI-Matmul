#!/usr/bin/env python3
"""Validate official-library output, compare CSV exactly, and summarize reported timings.
Python 3.6+ standard library; no MPI runs required. Run from any directory.
"""
import csv
import re
import statistics as st
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'results/paper/final_35247'
OUT = ROOT / 'results/paper/analysis'
FIELDS = ['matrix_size','processes','process_grid','algorithm','reported_index','time_ms']
ALGOS = ('COSMA','SCALAPACK')
SIZES = (512,1024,2048,4096)

def require(ok, msg):
    if not ok: raise ValueError(msg)

def main():
    log = (RAW/'benchmark_output.log').read_text()
    require(not (RAW/'benchmark_errors.log').read_bytes(), 'nonempty stderr')
    require('===== ALL 80 PERFORMANCE TIMINGS COMPLETED =====' in log and '===== COSMA JOB EXIT STATUS: 0 =====' in log, 'missing completion markers')
    require('PBS JOB: 35247.master.local' in log, 'unexpected job')
    require('not found' not in log and 'INCORRECT' not in log, 'unexpected error marker')
    require((RAW/'commit.txt').read_text().strip() == 'ff73093d2f6c83710f0473724c436d3a8c0d70be', 'unexpected commit')
    require((RAW/'source_patch.diff').read_bytes() == (RAW/'evidence/startup_fix/startup_fix.patch').read_bytes(), 'patch mismatch')
    native = log.split('===== NATIVE COSMA CORRECTNESS =====')[1].split('===== COSMA VS SCALAPACK =====')[0]
    require(native.count('Result is CORRECT!') == 2, 'native correctness count')
    require(re.findall(r'Number of processors: (\d+)',native) == ['1','1'], 'unexpected native strategy')
    require(log.count('Result is CORRECT!') == 10, 'total correctness count')
    pattern = r'^===== BEGIN CONFIG N=(\d+) P=(\d+) GRID=(\d+,\d+) =====\n(.*?)^===== END CONFIG N=\1 P=\2 =====$'
    rows, data = [], {}
    configs = set()
    for ns,ps,grid,body in re.findall(pattern,log,re.M|re.S):
        n,p = int(ns),int(ps)
        require((n,p) not in configs and n in SIZES and p in (4,8), 'unexpected configuration')
        require(grid == ('2,2' if p==4 else '2,4'), 'unexpected grid')
        configs.add((n,p))
        check,perf=body.split('===== FIVE PERFORMANCE REPETITIONS =====')
        require(check.count('Result is CORRECT!') == 1, 'configuration correctness missing')
        for part,count in ((check,1),(perf,5)):
            found=re.findall(r'^(COSMA|SCALAPACK) TIMES \[ms\] =\s*([0-9 ]+)[ \t]*$',part,re.M)
            require([a for a,v in found] == list(ALGOS), 'algorithm output mismatch')
            for a,v in found:
                values=list(map(int,v.split()))
                require(len(values)==count and min(values)>0,'invalid timings')
                if count==5:
                    require(values == sorted(values,reverse=True),'unexpected reported ordering')
                    data[n,p,a]=values
                    rows.extend([ns,ps,grid,a,str(i),str(t)] for i,t in enumerate(values,1))
    require(configs == {(n,p) for n in SIZES for p in (4,8)}, 'configuration coverage')
    require(len(rows)==80 and log.count('===== END CONFIG')==8,'count mismatch')
    with (RAW/'official_benchmarks.csv').open(newline='') as f:
        reader=csv.reader(f)
        require(next(reader)==FIELDS and list(reader)==rows,'CSV/log mismatch')
    OUT.mkdir(parents=True,exist_ok=True)
    summaries=[]
    for p in (4,8):
        for n in SIZES:
            for a in ALGOS:
                v=data[n,p,a]; median=st.median(v)
                summaries.append(dict(matrix_size=n,processes=p,algorithm=a,trials=len(v),median_ms=median,min_ms=min(v),max_ms=max(v),mean_ms=st.mean(v),sample_sd_ms=st.stdev(v),cv_percent=100*st.stdev(v)/st.mean(v),nominal_gflops=2*n**3/(median*1e6),speedup_relative_p4=st.median(data[n,4,a])/median))
    def write(name,rs):
        with (OUT/name).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
    write('official_summary.csv',summaries)
    pairs=[]
    lines=['Verified: 80/80 performance timings match original log; 8 configurations; 10 correctness messages; empty stderr; job exit 0.', 'Native 256x256 tests launched P=4 and P=8 but selected one internal processor in both cases.', 'Performance counts exclude correctness-run timings. Reported indices are descending timing order, not trial chronology.', 'N P COSMA(ms) ScaLAPACK(ms) ScaLAPACK/COSMA median ratio']
    for p in (4,8):
        for n in SIZES:
            c,s=(st.median(data[n,p,a]) for a in ALGOS)
            pairs.append(dict(matrix_size=n,processes=p,cosma_median_ms=c,scalapack_median_ms=s,scalapack_over_cosma=s/c,cosma_runtime_reduction_percent=100*(s-c)/s,cosma_p4_to_p8_speedup=st.median(data[n,4,'COSMA'])/st.median(data[n,8,'COSMA']),scalapack_p4_to_p8_speedup=st.median(data[n,4,'SCALAPACK'])/st.median(data[n,8,'SCALAPACK'])))
            lines.append('{} {} {} {} {:.4f}'.format(n,p,c,s,s/c))
    write('official_comparison.csv',pairs)
    lines += ['','Nominal throughput uses 2*N^3 operations divided by reported median time; not measured hardware FLOP counters. P=4 to P=8 speedup is not a one-rank baseline and also changes the process grid.', 'Single compute node; millisecond quantization; five ordered reported values per algorithm; no separate warmup or randomized ordering in this job; no statistical superiority claim.']
    output='\n'.join(lines)+'\n'; (OUT/'analysis_output.txt').write_text(output);print(output)
if __name__=='__main__': main()
