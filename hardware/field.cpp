#include <initializer_list>
// Odd-mode half-section. Uniform square cells, distances in micrometers.
// 100 um prepreg, 35 um copper, 10 um mask on copper, 20 um on laminate.
#include <cmath>
#include <cstdio>
const int N=300;
double potential[N+1][N+1],eps[N][N];
double cap(int w,int gap,double dk){
 const int step=5,h=100/step,t=35/step,l=gap/2/step,r=l+w/step;
 auto metal=[&](int x,int y){return x>=l&&x<=r&&y>=h&&y<=h+t;};
 for(int x=0;x<N;x++)for(int y=0;y<N;y++){
   potential[x][y]=metal(x,y);
   eps[x][y]=dk==1?1:y<h?dk:y<h+((x>=l&&x<r)?9:4)?3.6:1;
 }
 for(int k=0;k<2500;k++){
 double error=0;
 for(int x=1;x<N;x++)for(int y=1;y<N;y++)if(!metal(x,y)){
 double a=eps[x-1][y-1],b=eps[x][y-1],c=eps[x-1][y],d=eps[x][y];
 double delta=((a+b)*potential[x][y-1]+(c+d)*potential[x][y+1]+(a+c)*potential[x-1][y]+(b+d)*potential[x+1][y])/(2*(a+b+c+d))-potential[x][y];
 potential[x][y]+=1.96*delta;error=fmax(error,fabs(delta));
 }
 if(error<1e-8)break;
 }
 double energy=0;
 for(int x=0;x<N;x++)for(int y=0;y<N;y++){
 double a=potential[x][y],b=potential[x+1][y],c=potential[x][y+1],d=potential[x+1][y+1];
 energy+=eps[x][y]*.5*((a-b)*(a-b)+(a-c)*(a-c)+(b-d)*(b-d)+(c-d)*(c-d));
 }
 return energy;
}
int main(){for(int w:{140,150,160}){int g=380-w;double air=cap(w,g,1);for(double dk:{4.0,4.4})printf("%d/%d um Dk %.1f Zdiff %.2f ohm\n",w,g,dk,753.46/sqrt(air*cap(w,g,dk)));}}
