#!/usr/bin/env python3
"""Educational grid selector: minimize modeled logical bytes under explicit buffer cap.
Not COSMA, not a measured performance predictor; ignores MPI/internal and validation memory.
"""
import argparse,csv,sys
from pathlib import Path

def candidates(m,n,k,p,b,cap):
    rows=[]
    for pr in range(1,p+1):
        if p%pr or m%pr:continue
        for pc in range(1,p//pr+1):
            if p%(pr*pc) or n%pc:continue
            l=p//(pr*pc)
            if k%b or k//b%l:continue # require balanced work
            mr,nc=m//pr,n//pc
            broadcast=8*(m*k*(pc-1)+k*n*(pr-1));reduction=8*m*n*(l-1)
            maxbuf=8*(mr*b+b*nc+2*mr*nc)
            if cap is not None and maxbuf>cap:continue
            rows.append(dict(m=m,n=n,k=k,p=p,panel=b,pr=pr,pc=pc,layers=l,broadcast_bytes=broadcast,reduction_bytes=reduction,total_bytes=broadcast+reduction,max_buffer_bytes=maxbuf))
    return sorted(rows,key=lambda r:(r['total_bytes'],r['max_buffer_bytes'],r['layers'],r['pr'],r['pc']))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for x in ['m','n','k','p']:ap.add_argument(x,type=int)
    ap.add_argument('--panel',type=int,default=64);ap.add_argument('--max-buffer-mib',type=float);ap.add_argument('--csv',type=Path);args=ap.parse_args()
    if min(args.m,args.n,args.k,args.p,args.panel)<=0 or (args.max_buffer_mib is not None and args.max_buffer_mib<=0):ap.error('Positive dimensions, P, panel and memory cap required')
    if args.k%args.panel:ap.error('K must be divisible by panel width')
    rs=candidates(args.m,args.n,args.k,args.p,args.panel,None if args.max_buffer_mib is None else args.max_buffer_mib*2**20)
    if not rs:sys.exit('No feasible balanced grid under this modeled buffer cap.')
    print('Analytical candidates, not measured timings:')
    for r in rs:print(f"{r['pr']}x{r['pc']}x{r['layers']}: payload={r['total_bytes']/2**20:.3f} MiB; max buffers={r['max_buffer_bytes']/2**20:.3f} MiB")
    r=rs[0];print(f"Selected grid: {r['pr']}x{r['pc']}x{r['layers']} (min modeled payload; tie-break by max buffers and layers)")
    if args.csv:
        args.csv.parent.mkdir(parents=True,exist_ok=True)
        with args.csv.open('x',newline='') as f:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader();w.writerows(rs)
if __name__=='__main__':main()
