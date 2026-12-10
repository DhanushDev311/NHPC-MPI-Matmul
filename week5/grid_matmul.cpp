// Educational fixed-P rectangular layered SUMMA, inspired by SC'19 COSMA.
// Not COSMA; analytic payload model, not physical link traffic.
// Usage: grid_matmul M N K Pr Pc Layers PanelWidth
#include <mpi.h>
#include <algorithm>
#include <cstdlib>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <vector>
#include <limits>
using V=std::vector<double>;
static int positive(const char* s) { char* e=nullptr; long x=std::strtol(s,&e,10); return e!=s && !*e && x>0 && x<=8192 ? int(x):0; }
// Integer-valued deterministic entries, independent of grid and rank.
static double av(int i,int k){return (i*17LL+k*13LL+3LL*i*k+7)%11-5;}
static double bv(int k,int j){return (k*19LL+j*7LL+5LL*k*j+2)%13-6;}
static void multiply(const V& a,const V& b,V& c,int m,int n,int k){
    for(int i=0;i<m;++i) for(int t=0;t<k;++t){double x=a[size_t(i)*k+t]; for(int j=0;j<n;++j)c[size_t(i)*n+j]+=x*b[size_t(t)*n+j];}
}
int main(int argc,char** argv){
    MPI_Init(&argc,&argv); int rank,p; MPI_Comm_rank(MPI_COMM_WORLD,&rank); MPI_Comm_size(MPI_COMM_WORLD,&p);
    int m=0,n=0,k=0,pr=0,pc=0,c=0,b=0;
    if(argc==8){m=positive(argv[1]);n=positive(argv[2]);k=positive(argv[3]);pr=positive(argv[4]);pc=positive(argv[5]);c=positive(argv[6]);b=positive(argv[7]);}
    if(!m||!n||!k||!pr||!pc||!c||!b||1LL*pr*pc*c!=p||m%pr||n%pc||k%b||c>k/b){
        if(!rank)std::cerr<<"Usage: M N K Pr Pc Layers PanelWidth; P=Pr*Pc*Layers, M%Pr=N%Pc=K%PanelWidth=0, layers<=K/PanelWidth\n";
        MPI_Finalize();return 1;
    }
    const int mr=m/pr,nc=n/pc,stages=k/b,layer=rank/(pr*pc),tile=rank%(pr*pc),i=tile/pc,j=tile%pc;
    // Buffers used during timed region (excludes MPI internal allocations and later validation).
    V a(size_t(mr)*b),bb(size_t(b)*nc),partial(size_t(mr)*nc,0),merged(layer==0?size_t(mr)*nc:0);
    unsigned long long bytes=8ULL*(a.size()+bb.size()+partial.size()+merged.size()),max_bytes=0,sum_bytes=0;
    MPI_Reduce(&bytes,&max_bytes,1,MPI_UNSIGNED_LONG_LONG,MPI_MAX,0,MPI_COMM_WORLD);
    MPI_Reduce(&bytes,&sum_bytes,1,MPI_UNSIGNED_LONG_LONG,MPI_SUM,0,MPI_COMM_WORLD);
    MPI_Comm row,col,depth; double phase[5]={};
    MPI_Barrier(MPI_COMM_WORLD); double start=MPI_Wtime(),t=start;
    MPI_Comm_split(MPI_COMM_WORLD,layer*pr+i,j,&row);
    MPI_Comm_split(MPI_COMM_WORLD,layer*pc+j,i,&col);
    MPI_Comm_split(MPI_COMM_WORLD,tile,layer,&depth);
    phase[0]=MPI_Wtime()-t;
    for(int s=layer;s<stages;s+=c){
        t=MPI_Wtime();
        if(j==s%pc) for(int x=0;x<mr;++x)for(int z=0;z<b;++z)a[size_t(x)*b+z]=av(i*mr+x,s*b+z);
        if(i==s%pr) for(int z=0;z<b;++z)for(int y=0;y<nc;++y)bb[size_t(z)*nc+y]=bv(s*b+z,j*nc+y);
        phase[1]+=MPI_Wtime()-t;
        t=MPI_Wtime();MPI_Bcast(a.data(),mr*b,MPI_DOUBLE,s%pc,row);MPI_Bcast(bb.data(),b*nc,MPI_DOUBLE,s%pr,col);phase[2]+=MPI_Wtime()-t;
        t=MPI_Wtime();multiply(a,bb,partial,mr,nc,b);phase[3]+=MPI_Wtime()-t;
    }
    t=MPI_Wtime();MPI_Reduce(partial.data(),layer==0?merged.data():nullptr,mr*nc,MPI_DOUBLE,MPI_SUM,0,depth);phase[4]=MPI_Wtime()-t;
    t=MPI_Wtime();MPI_Comm_free(&row);MPI_Comm_free(&col);MPI_Comm_free(&depth);phase[0]+=MPI_Wtime()-t;
    double elapsed=MPI_Wtime()-start,total=0,ph[5]={};
    MPI_Reduce(&elapsed,&total,1,MPI_DOUBLE,MPI_MAX,0,MPI_COMM_WORLD);
    MPI_Reduce(phase,ph,5,MPI_DOUBLE,MPI_MAX,0,MPI_COMM_WORLD);
    // Full reconstruction and independent reference are OUTSIDE timed kernel.
    int pass=1; double maxerr=0;
    if(layer==0){
        if(rank==0){
            V output(size_t(m)*n),buf(size_t(mr)*nc);
            for(int r=0;r<pr*pc;++r){
                const V* src=&merged;
                if(r){MPI_Recv(buf.data(),mr*nc,MPI_DOUBLE,r,31,MPI_COMM_WORLD,MPI_STATUS_IGNORE);src=&buf;}
                for(int x=0;x<mr;++x)std::copy_n(src->data()+size_t(x)*nc,nc,output.data()+size_t((r/pc)*mr+x)*n+(r%pc)*nc);
            }
            // Reference uses independently generated full A,B and the same classical arithmetic.
            V aa(size_t(m)*k),bfull(size_t(k)*n),ref(size_t(m)*n,0);
            for(int x=0;x<m;++x)for(int z=0;z<k;++z)aa[size_t(x)*k+z]=av(x,z);
            for(int z=0;z<k;++z)for(int y=0;y<n;++y)bfull[size_t(z)*n+y]=bv(z,y);
            multiply(aa,bfull,ref,m,n,k);
            for(size_t x=0;x<ref.size();++x){double d=std::abs(ref[x]-output[x]);if(!std::isfinite(d)||d>1e-8)pass=0;maxerr=std::max(maxerr,d);}
        }else MPI_Send(merged.data(),mr*nc,MPI_DOUBLE,0,31,MPI_COMM_WORLD);
    }
    if(rank==0){
        unsigned long long broadcast=8ULL*(1ULL*m*k*(pc-1)+1ULL*k*n*(pr-1));
        unsigned long long reduction=8ULL*m*n*(c-1);
        std::cout<<std::fixed<<std::setprecision(9)<<"Fixed-P grid: "<<pr<<"x"<<pc<<"x"<<c<<"; P="<<p<<"\nCorrectness: "<<(pass?"PASS":"FAIL")<<"; max error="<<maxerr<<"\nKernel total (s): "<<total<<"\nModeled logical broadcast bytes: "<<broadcast<<"\nModeled logical reduction bytes: "<<reduction<<"\nMax / aggregate timed numeric buffer bytes: "<<max_bytes<<" / "<<sum_bytes<<"\n";
        std::cout<<"GRID_CSV,"<<m<<','<<n<<','<<k<<','<<pr<<','<<pc<<','<<c<<','<<b<<','<<p<<','<<pass<<','<<maxerr<<','<<total;
        for(double x:ph)std::cout<<','<<x;
        std::cout<<','<<broadcast<<','<<reduction<<','<<max_bytes<<','<<sum_bytes<<'\n';
    }
    MPI_Bcast(&pass,1,MPI_INT,0,MPI_COMM_WORLD);MPI_Finalize();return pass?0:2;
}
