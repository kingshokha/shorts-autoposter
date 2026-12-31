#include <math.h>
#include <stdint.h>
// dst RGB u8; src premultiplied RGBA u8; inverse map: sx=a*x+b*y+c, sy=d*x+e*y+f ; mul rgb; sat
void blit(uint8_t*dst,int W,int H,const uint8_t*src,int sw,int sh,float a,float b,float c,float d,float e,float f,float al,float mr,float mg,float mb,float sat,int x0,int y0,int x1,int y1){
 if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W)x1=W;if(y1>H)y1=H;
 for(int y=y0;y<y1;y++){uint8_t*o=dst+3*(y*W+x0);
  float px=a*(x0+.5f)+b*(y+.5f)+c-.5f,py=d*(x0+.5f)+e*(y+.5f)+f-.5f;
  for(int x=x0;x<x1;x++,o+=3,px+=a,py+=d){
   if(px<=-1||py<=-1||px>=sw||py>=sh)continue;
   int ix=(int)floorf(px),iy=(int)floorf(py);float u=px-ix,v=py-iy;float s[4]={0,0,0,0};
   for(int j=0;j<2;j++){int yy=iy+j;if(yy<0||yy>=sh)continue;float wy=j?v:1-v;for(int i=0;i<2;i++){int xx=ix+i;if(xx<0||xx>=sw)continue;float w=wy*(i?u:1-u);const uint8_t*p=src+4*(yy*sw+xx);s[0]+=w*p[0];s[1]+=w*p[1];s[2]+=w*p[2];s[3]+=w*p[3];}}
   if(s[3]<.5f)continue;
   if(sat<.999f){float l=.3f*s[0]+.59f*s[1]+.11f*s[2];for(int k=0;k<3;k++)s[k]=l+(s[k]-l)*sat;}
   float k=1-al*s[3]/255.f;
   float r=o[0]*k+al*s[0]*mr,g=o[1]*k+al*s[1]*mg,bb=o[2]*k+al*s[2]*mb;
   o[0]=r>255?255:r+.5f;o[1]=g>255?255:g+.5f;o[2]=bb>255?255:bb+.5f;}}}
