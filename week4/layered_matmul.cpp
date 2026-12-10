// Educational 2.5D-inspired layered matrix multiplication, NOT COSMA.
// Usage: mpirun -np (q*q*c) ./week4/layered_matmul N q c
// Constraints: N % q == 0, q % c == 0, 1 <= c <= q.
// Each layer computes only k-panels where k % c == layer, then layer-reduces C.
#include <mpi.h>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <vector>

using Matrix=std::vector<double>;

static void block_multiply(const Matrix &a,const Matrix &b,Matrix &out,int s) {
    for(int i=0;i<s;++i) for(int k=0;k<s;++k){
        const double v=a[(size_t)i*s+k];
        for(int j=0;j<s;++j) out[(size_t)i*s+j]+=v*b[(size_t)k*s+j];
    }
}
static void reference_multiply(const Matrix &a,const Matrix &b,Matrix &out,int n){
    for(int i=0;i<n;++i)for(int k=0;k<n;++k){
        const double v=a[(size_t)i*n+k];
        for(int j=0;j<n;++j)out[(size_t)i*n+j]+=v*b[(size_t)k*n+j];
    }
}
static void extract(const Matrix &m, Matrix &tile,int n,int s,int row,int col){
    for(int i=0;i<s;++i)
        std::copy_n(m.begin()+(size_t)(row*s+i)*n+col*s,s,tile.begin()+(size_t)i*s);
}
static void insert(Matrix &m,const Matrix &tile,int n,int s,int row,int col){
    for(int i=0;i<s;++i)
        std::copy_n(tile.begin()+(size_t)i*s,s,m.begin()+(size_t)(row*s+i)*n+col*s);
}
static bool read_positive(const char *str,int &v){
    char *end=nullptr;
    long t=std::strtol(str,&end,10);
    if(end==str || *end!='\0'||t<=0||t>10000)return false;
    v=(int)t;return true;
}
int main(int argc,char **argv){
    MPI_Init(&argc,&argv);
    int world_rank=0,p=0;
    MPI_Comm_rank(MPI_COMM_WORLD,&world_rank);
    MPI_Comm_size(MPI_COMM_WORLD,&p);
    int n=0,q=0,c=0;
    bool valid=argc==4 && read_positive(argv[1],n) && read_positive(argv[2],q)
        && read_positive(argv[3],c) && n%q==0 && c<=q && q%c==0
        && (long long)q*q*c==p && (long long)n*n<=std::numeric_limits<int>::max();
    if(!valid){
        if(world_rank==0)std::cerr<<"Usage: mpirun -np P ./week4/layered_matmul N q c\n"
            <<"Requires P=q*q*c, N divisible by q, q divisible by c, 1<=c<=q.\n"
            <<"Examples: -np 4 ... 512 2 1, -np 8 ... 512 2 2.\n";
        MPI_Finalize();return 1;
    }
    const int layer=world_rank/(q*q),in_layer=world_rank%(q*q);
    const int r=in_layer/q, col=in_layer%q;
    const int s=n/q, tile_count=s*s;
    // Each process owns one partial C block, plus up to one A/B block and two panels.
    Matrix a_tile(tile_count,0.0),b_tile(tile_count,0.0),partial(tile_count,0.0);
    Matrix a_panel(tile_count),b_panel(tile_count),merged(tile_count);
    Matrix A,B,reference,output;
    double seq_time=0;
    if(world_rank==0){
        A.resize((size_t)n*n);B.resize((size_t)n*n);
        reference.assign((size_t)n*n,0.0);output.resize((size_t)n*n);
        std::mt19937 rng(42);std::uniform_int_distribution<int>dist(0,9);
        for(double &x:A)x=dist(rng);
        for(double &x:B)x=dist(rng);
        double t=MPI_Wtime();reference_multiply(A,B,reference,n);seq_time=MPI_Wtime()-t;
    }
    // root distributes each unique A(i,k) to layer k%c and B(k,j) to layer k%c.
    // Unlike the original square-grid SUMMA, every layer holds partial C tiles.
    MPI_Barrier(MPI_COMM_WORLD);
    double total_start=MPI_Wtime();
    double distribution=0,setup=0,bcast=0,compute=0,reduce=0,collection=0;
    double t=MPI_Wtime();
    if(world_rank==0){
        Matrix scratch(tile_count);
        for(int recipient=0;recipient<p;++recipient){
            int layer_r=recipient/(q*q), idx=recipient%(q*q);
            int rr=idx/q,cc=idx%q;
            if(cc%c==layer_r){
                extract(A,scratch,n,s,rr,cc);
                if(recipient==0)a_tile=scratch;
                else MPI_Send(scratch.data(),tile_count,MPI_DOUBLE,recipient,101,MPI_COMM_WORLD);
            }
            if(rr%c==layer_r){
                extract(B,scratch,n,s,rr,cc);
                if(recipient==0)b_tile=scratch;
                else MPI_Send(scratch.data(),tile_count,MPI_DOUBLE,recipient,102,MPI_COMM_WORLD);
            }
        }
    } else {
        if(col%c==layer)MPI_Recv(a_tile.data(),tile_count,MPI_DOUBLE,0,101,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
        if(r%c==layer)MPI_Recv(b_tile.data(),tile_count,MPI_DOUBLE,0,102,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
    }
    distribution=MPI_Wtime()-t;
    MPI_Comm row_comm=MPI_COMM_NULL,col_comm=MPI_COMM_NULL,layer_comm=MPI_COMM_NULL;
    t=MPI_Wtime();
    MPI_Comm_split(MPI_COMM_WORLD,layer*q+r,col,&row_comm);
    MPI_Comm_split(MPI_COMM_WORLD,layer*q+col,r,&col_comm);
    MPI_Comm_split(MPI_COMM_WORLD,in_layer,layer,&layer_comm);
    setup=MPI_Wtime()-t;
    for(int k=layer;k<q;k+=c){
        if(col==k)a_panel=a_tile;
        t=MPI_Wtime();
        MPI_Bcast(a_panel.data(),tile_count,MPI_DOUBLE,k,row_comm);
        bcast+=MPI_Wtime()-t;
        if(r==k)b_panel=b_tile;
        t=MPI_Wtime();
        MPI_Bcast(b_panel.data(),tile_count,MPI_DOUBLE,k,col_comm);
        bcast+=MPI_Wtime()-t;
        t=MPI_Wtime();block_multiply(a_panel,b_panel,partial,s);compute+=MPI_Wtime()-t;
    }
    t=MPI_Wtime();
    // Rank 0 inside each layer communicator is the same (row,col) tile at layer 0.
    MPI_Reduce(partial.data(),merged.data(),tile_count,MPI_DOUBLE,MPI_SUM,0,layer_comm);
    reduce=MPI_Wtime()-t;
    t=MPI_Wtime();
    if(layer==0){
        if(world_rank==0){
            insert(output,merged,n,s,0,0);
            Matrix received(tile_count);
            for(int dest=1;dest<q*q;++dest){
                MPI_Recv(received.data(),tile_count,MPI_DOUBLE,dest,103,MPI_COMM_WORLD,MPI_STATUS_IGNORE);
                insert(output,received,n,s,dest/q,dest%q);
            }
        } else {
            MPI_Send(merged.data(),tile_count,MPI_DOUBLE,0,103,MPI_COMM_WORLD);
        }
    }
    collection=MPI_Wtime()-t;
    t=MPI_Wtime();
    MPI_Comm_free(&row_comm);MPI_Comm_free(&col_comm);MPI_Comm_free(&layer_comm);
    setup+=MPI_Wtime()-t;
    double elapsed=MPI_Wtime()-total_start;
    double local_phases[6]={distribution,bcast,compute,reduce,collection,setup};
    double maximum[6]={};double total=0;
    MPI_Reduce(&elapsed,&total,1,MPI_DOUBLE,MPI_MAX,0,MPI_COMM_WORLD);
    MPI_Reduce(local_phases,maximum,6,MPI_DOUBLE,MPI_MAX,0,MPI_COMM_WORLD);
    int pass=1;
    if(world_rank==0){
        for(size_t i=0;i<reference.size();++i)
            if(std::abs(reference[i]-output[i])>1e-8){pass=0;break;}
        std::cout<<std::fixed<<std::setprecision(9)
           <<"Algorithm: layered-2.5D-inspired\nMatrix: "<<n<<" x "<<n
           <<"\nGrid: "<<q<<"x"<<q<<"x"<<c<<"; processes: "<<p
           <<"\nCorrectness: "<<(pass?"PASS":"FAIL")
           <<"\nSequential time (s): "<<seq_time
           <<"\nMPI total time (s): "<<total
           <<"\nSpeedup (single-run estimate): "<<(total>0?seq_time/total:0)
           <<"\nEfficiency % (single-run estimate): "<<(total>0?100*seq_time/(p*total):0)
           <<"\nMax distribution (s): "<<maximum[0]
           <<"\nMax panel broadcasts (s): "<<maximum[1]
           <<"\nMax compute (s): "<<maximum[2]
           <<"\nMax inter-layer reduction (s): "<<maximum[3]
           <<"\nMax collection (s): "<<maximum[4]
           <<"\nMax communicator setup (s): "<<maximum[5]<<'\n'
           <<"LAYERED_CSV,"<<n<<','<<q<<','<<c<<','<<p<<','<<pass<<','<<seq_time<<','<<total;
        for(double value:maximum)std::cout<<','<<value;
        std::cout<<'\n';
    }
    MPI_Bcast(&pass,1,MPI_INT,0,MPI_COMM_WORLD);
    MPI_Finalize();return pass?0:2;
}
