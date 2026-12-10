#!/usr/bin/env python3
"""Offline mathematical decomposition check; does not execute MPI or measure time."""
from itertools import product

def av(i,k):return (i*17+k*13+3*i*k+7)%11-5
def bv(k,j):return (k*19+j*7+5*k*j+2)%13-6

def check(m,n,k,pr,pc,l,b):
    mr,nc=m//pr,n//pc
    ref=[[sum(av(i,t)*bv(t,j) for t in range(k)) for j in range(n)] for i in range(m)]
    result=[[0]*n for _ in range(m)]; br=red=0
    for i,j in product(range(pr),range(pc)):
        partials=[]
        for layer in range(l):
            tile=[[0]*nc for _ in range(mr)]
            for s in range(layer,k//b,l):
                for x,y in product(range(mr),range(nc)):
                    tile[x][y]+=sum(av(i*mr+x,s*b+t)*bv(s*b+t,j*nc+y) for t in range(b))
                if j!=s%pc:br+=mr*b*8
                if i!=s%pr:br+=b*nc*8
            partials.append(tile)
        for x,y in product(range(mr),range(nc)):
            result[i*mr+x][j*nc+y]=sum(t[x][y] for t in partials)
        red+=mr*nc*(l-1)*8
    assert result==ref
    assert br==8*(m*k*(pc-1)+k*n*(pr-1))
    assert red==8*m*n*(l-1)
    print(f'Offline model PASS: shape={m}x{n}x{k}, grid={pr}x{pc}x{l}, panel={b}')
for shape in [(8,12,16),(12,8,12),(16,16,16)]:
    for grid in [(1,1,1),(2,2,1),(1,2,2),(2,1,2),(2,4,1),(2,2,2),(4,4,1),(2,2,4)]:
        check(*shape,*grid,4)
