// Optional identical Fourier matvec for the sheet model. FFTW 3 single precision.
#include <cstddef>
#include <cmath>
#include <algorithm>
#include <vector>
extern "C" {
using plan=void*;
plan fftwf_plan_many_dft_r2c(int,const int*,int,float*,const int*,int,int,float*,const int*,int,int,unsigned);
plan fftwf_plan_many_dft_c2r(int,const int*,int,float*,const int*,int,int,float*,const int*,int,int,unsigned);
void fftwf_execute(plan);
void fftwf_destroy_plan(plan);
struct Field {
 int P,S;
 std::vector<float> x,f,k;
 plan fw,bw;
 Field(int n,const float *kern):P(n*n),S(n*(n+2)),x(4*P),f(4*S),k(6*S){
  int a[2]={n,n};
  for(int j=0;j<6*S;j++) k[j]=kern[j/2]/P;
  fw=fftwf_plan_many_dft_r2c(2,a,4,x.data(),nullptr,1,P,f.data(),nullptr,1,S/2,64);
  bw=fftwf_plan_many_dft_c2r(2,a,4,f.data(),nullptr,1,S/2,x.data(),nullptr,1,P,64);
 }
 ~Field(){fftwf_destroy_plan(fw);fftwf_destroy_plan(bw);}
};
Field* init(int n,float *k){return new Field(n,k);}
void clearField(Field* b){delete b;}
void op(Field* b, int len, long long *idx, float *v, float *result){
 float *x=b->x.data();int S=b->S;
 std::fill(x,x+4*b->P,0);
 for(int i=0;i<len;i++) x[idx[i]]=v[i];
 fftwf_execute(b->fw);
 float * __restrict g=b->f.data(), * __restrict k=b->k.data();
 #pragma omp simd
 for(int j=0;j<S;j++){
  float s=g[j]+g[j+3*S],t=g[j+S]+g[j+2*S],h=g[j]-g[j+3*S],u=g[j+S]-g[j+2*S];
  float a=k[j]*s+k[j+S]*t,c=k[j+S]*s+k[j+2*S]*t;
  float d=k[j+3*S]*h+k[j+4*S]*u,e=k[j+4*S]*h+k[j+5*S]*u;
  g[j]=a+d;g[j+S]=c+e;g[j+2*S]=c-e;g[j+3*S]=a-d;
 }
 fftwf_execute(b->bw);
 double sum=0;
 for(int i=0;i<len;i++){result[i]=x[idx[i]];sum+=result[i];}
 float avg=sum/len;
 for(int i=0;i<len;i++)result[i]-=avg;
}
}
