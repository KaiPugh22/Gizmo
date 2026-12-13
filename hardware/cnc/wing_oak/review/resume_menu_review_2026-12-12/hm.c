/* Independent height-map kernel for the resume review (machine-safety lens).
   Grid h[i*ny+j], cell centre ((i+.5)px, (j+.5)px). z up, 0 = setup's raw face.
   Tool: radius R; tip radius tr; cot = 1/tan(half angle) (0 = flat); flute = cutting length.
   seg(): one straight move from (x0,y0,z0) to (x1,y1,z1).
     out[0] = min over covered cells of (tool underside - wood) before the cut  (clearance; <0 = meets wood)
     out[1] = number of covered cells that meet wood by more than 0.001
     out[2] = max wood above (tool underside + flute) within R+rubm of the axis (cone tools; shank rub)
     out[3] = max depth into wood (= -min clearance) - same as -out[0] when negative
     out[4] = x of the worst clearance cell, out[5] = y
   if apply: cut the wood down to the tool underside. */
#include <math.h>
static double env_cone(double rho, double tr, double cot){ return rho<=tr?0.0:(rho-tr)*cot; }
void seg(double *h, int nx, int ny, double px,
         double x0, double y0, double z0, double x1, double y1, double z1,
         double R, double tr, double cot, double flute, double rubm, int apply, int skip_start, double *out)
{
    double minc = 1e9, maxrub = -1e9, wx = 0, wy = 0; int nmeet = 0;
    double xa = fmin(x0,x1)-R-rubm, xb = fmax(x0,x1)+R+rubm, ya = fmin(y0,y1)-R-rubm, yb = fmax(y0,y1)+R+rubm;
    int i0 = (int)floor(xa/px-0.5), i1 = (int)ceil(xb/px-0.5), j0 = (int)floor(ya/px-0.5), j1 = (int)ceil(yb/px-0.5);
    if (i0<0) i0=0; if (j0<0) j0=0; if (i1>nx-1) i1=nx-1; if (j1>ny-1) j1=ny-1;
    double dx = x1-x0, dy = y1-y0, dz = z1-z0, a = dx*dx+dy*dy;
    if (cot == 0.0) {
        for (int i=i0;i<=i1;i++){ double cx=(i+0.5)*px; for (int j=j0;j<=j1;j++){ double cy=(j+0.5)*px;
            double fx=x0-cx, fy=y0-cy, c=fx*fx+fy*fy-R*R, zmin;
            if (a < 1e-14){ if (c>0) continue; zmin = fmin(z0,z1); }
            else { double b=fx*dx+fy*dy, disc=b*b-a*c; if (disc<0) continue; double s=sqrt(disc);
                double ta=(-b-s)/a, tb=(-b+s)/a; if (ta<0) ta=0; if (tb>1) tb=1; if (ta>tb) continue;
                zmin = fmin(z0+dz*ta, z0+dz*tb); }
            double *p=&h[i*ny+j]; double cl=zmin-*p;
            int st = skip_start && (fx*fx+fy*fy <= R*R);
            if (!st){ if (cl<minc){minc=cl; wx=cx; wy=cy;} if (cl<-0.001) nmeet++; }
            if (apply && zmin<*p) *p=zmin; }}
    } else {
        double L = sqrt(a); int n = (int)ceil(L/0.01); if (n<1) n=1;
        for (int i=i0;i<=i1;i++){ double cx=(i+0.5)*px; for (int j=j0;j<=j1;j++){ double cy=(j+0.5)*px;
            double best=1e9, rub=-1e9;
            for (int k=0;k<=n;k++){ double t=(double)k/n; double sx=x0+dx*t, sy=y0+dy*t, sz=z0+dz*t;
                double rho=hypot(sx-cx,sy-cy);
                if (rho<=R){ double e=sz+env_cone(rho,tr,cot); if (e<best) best=e; }
                if (rho<=R+rubm){ double r2 = h[i*ny+j]-(sz+flute); if (r2>rub) rub=r2; } }
            if (rub>maxrub) maxrub=rub;
            if (best>=1e9) continue;
            double *p=&h[i*ny+j]; double cl=best-*p;
            int st = skip_start && (hypot(x0-cx,y0-cy) <= R);
            if (!st){ if (cl<minc){minc=cl; wx=cx; wy=cy;} if (cl<-0.001) nmeet++; }
            if (apply && best<*p) *p=best; }}
    }
    out[0]=minc; out[1]=nmeet; out[2]=maxrub; out[3]=minc<0?-minc:0; out[4]=wx; out[5]=wy;
}
