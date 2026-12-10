#!/usr/bin/env python3
"""Fixed-P experiments: choose equal-product grids, identical inputs and panel width."""
import argparse,csv,datetime,os,random,shlex,socket,subprocess,sys,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIELDS='m n k pr pc layers panel processes correct max_error kernel_s setup_s generation_s broadcast_s compute_s reduction_s broadcast_bytes reduction_bytes max_buffer_bytes aggregate_buffer_bytes'.split()
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--shapes',default='512x512x512,1024x1024x1024,1024x512x1024,512x1024x1024')
    a.add_argument('--grids',default='2x2x1,1x2x2,2x1x2')
    a.add_argument('--panel',type=int,default=64);a.add_argument('--trials',type=int,default=5)
    a.add_argument('--launcher',choices=['mpirun','srun'],default='mpirun');a.add_argument('--launcher-flags',default='')
    a.add_argument('--output',required=True);args=a.parse_args()
    def triples(s):
        out=[tuple(map(int,x.split('x'))) for x in s.split(',')]
        if any(len(x)!=3 or min(x)<1 for x in out) or len(set(out))!=len(out):a.error('Unique positive triples required')
        return out
    shapes=triples(args.shapes);grids=triples(args.grids)
    ps={r*c*l for r,c,l in grids}
    if len(ps)!=1 or args.panel<1 or args.trials<1:a.error('All grids must have same P; panel and trials positive')
    p=ps.pop();cases=[]
    for m,n,k in shapes:
        for r,c,l in grids:
            if m%r or n%c or k%args.panel or l>k//args.panel:a.error('Incompatible shape/grid/panel')
            cases.append((m,n,k,r,c,l,args.panel))
    binary=ROOT/'week5/grid_matmul'
    if not binary.is_file():sys.exit('Build first: bash scripts/build.sh')
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['utc_timestamp','host','launcher','launcher_flags','trial']+FIELDS);writer.writeheader()
        for trial in range(args.trials+1):
            order=cases[:];random.Random(42+trial).shuffle(order)
            for case in order:
                cmd=[args.launcher]+shlex.split(args.launcher_flags)+['-np' if args.launcher=='mpirun' else '-n',str(p),str(binary)]+list(map(str,case))
                print(('warmup' if trial==0 else f'trial={trial}'),case,flush=True)
                proc=subprocess.run(cmd,text=True,capture_output=True,check=False)
                if proc.returncode:sys.exit(f'{cmd}\n{proc.stdout}\n{proc.stderr}')
                lines=[x for x in proc.stdout.splitlines() if x.startswith('GRID_CSV,')]
                if len(lines)!=1:sys.exit('Expected exactly one GRID_CSV row')
                values=lines[0].split(',')[1:]
                if len(values)!=len(FIELDS) or tuple(map(int,values[:7]))!=case or int(values[7])!=p or values[8]!='1':sys.exit('Invalid result or correctness failure')
                if trial:
                    writer.writerow(dict(zip(FIELDS,values),utc_timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),host=socket.gethostname(),launcher=args.launcher,launcher_flags=args.launcher_flags,trial=trial));f.flush()
    print('Saved',out)
    with out.open() as f: rows=list(csv.DictReader(f))
    for case in cases:
        ts=[float(r['kernel_s']) for r in rows if tuple(int(r[x]) for x in FIELDS[:7])==case]
        print(case, 'median kernel ms=',round(1000*statistics.median(ts),3))
if __name__=='__main__':main()
