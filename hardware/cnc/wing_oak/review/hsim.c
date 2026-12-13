/* Review height-map simulator (independent of the builder's). Cuts from above into H, wood exists where H > L.
   Tool: radius R, profile h(r) = 0 for r <= tipr, (r - tipr) * k beyond (k = 1/tan(half angle); flat: tipr = R).
   lcf: flute length; above tip + lcf the shank (radius SH) cannot cut: wood there is a rub.
   Per move outputs: removed volume, max penetration of wood below the tool's surface (for rapids),
   max wood excess above tip+lcf within the shank radius (rub), min clearance from tip+stick to wood within rc. */
#include <math.h>
typedef struct { int nx, ny; double x0, y0, d; float *H; float *L; } Grid;

static double prof(double r, double tipr, double k) { return r <= tipr ? 0.0 : (r - tipr) * k; }

void run(int nx, int ny, double x0, double y0, double d, float *H, float *L,
         int nm, const double *mv, /* per move: x0 y0 z0 x1 y1 z1 */
         double R, double tipr, double k, double lcf, double stick, double rc,
         double step, double *vol, double *pen, double *rub, double *coll, int cut)
{
    double SH = 1.5875;
    int ri = (int)ceil(R / d) + 1, rci = (int)ceil(rc / d) + 1;
    for (int m = 0; m < nm; m++) {
        const double *p = mv + 6 * m;
        double dx = p[3] - p[0], dy = p[4] - p[1], dz = p[5] - p[2];
        double len = sqrt(dx * dx + dy * dy + dz * dz);
        int ns = (int)ceil(len / step); if (ns < 1) ns = 1;
        double v = 0, pmax = 0, rmax = 0, cmin = 1e9;
        for (int s = 0; s <= ns; s++) {
            double t = (double)s / ns;
            double x = p[0] + dx * t, y = p[1] + dy * t, z = p[2] + dz * t;
            int ci = (int)floor((x - x0) / d), cj = (int)floor((y - y0) / d);
            /* collet clearance */
            if (rc > 0 && (s == 0 || s == ns || s % 25 == 0)) {
                for (int j = cj - rci; j <= cj + rci; j++) {
                    if (j < 0 || j >= ny) continue;
                    for (int i = ci - rci; i <= ci + rci; i++) {
                        if (i < 0 || i >= nx) continue;
                        double cx = x0 + (i + 0.5) * d - x, cy = y0 + (j + 0.5) * d - y;
                        if (cx * cx + cy * cy > rc * rc) continue;
                        long q = (long)j * nx + i;
                        if (H[q] > L[q] + 1e-4) { double c = z + stick - H[q]; if (c < cmin) cmin = c; }
                    }
                }
            }
            for (int j = cj - ri; j <= cj + ri; j++) {
                if (j < 0 || j >= ny) continue;
                for (int i = ci - ri; i <= ci + ri; i++) {
                    if (i < 0 || i >= nx) continue;
                    double cx = x0 + (i + 0.5) * d - x, cy = y0 + (j + 0.5) * d - y;
                    double r = sqrt(cx * cx + cy * cy);
                    if (r > SH) continue;
                    long q = (long)j * nx + i;
                    double h = H[q], l = L[q];
                    if (h <= l + 1e-4) continue;           /* no wood */
                    if (h > z + lcf + 1e-3) { double e = h - (z + lcf); if (e > rmax) rmax = e; }
                    if (r > R) continue;
                    double ts = z + prof(r, tipr, k);
                    if (ts < h - 1e-4) {
                        double lo = ts > l ? ts : l;
                        double dd = h - lo;
                        if (dd > pmax && r <= R - 0.1) pmax = dd;
                        v += dd * d * d;
                        if (cut) H[q] = (float)ts;
                    }
                }
            }
        }
        vol[m] = v; pen[m] = pmax; rub[m] = rmax; coll[m] = cmin;
    }
}

/* rasterise triangles: per cell centre, max and min z of the surface (vertical faces skipped) */
void raster(int nx, int ny, double x0, double y0, double d, int nt, const double *tri, float *zmax, float *zmin)
{
    for (int t = 0; t < nt; t++) {
        const double *a = tri + 9 * t, *b = a + 3, *c = a + 6;
        double det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
        if (fabs(det) < 1e-12) continue;
        double mnx = fmin(a[0], fmin(b[0], c[0])), mxx = fmax(a[0], fmax(b[0], c[0]));
        double mny = fmin(a[1], fmin(b[1], c[1])), mxy = fmax(a[1], fmax(b[1], c[1]));
        int i0 = (int)floor((mnx - x0) / d - 0.5), i1 = (int)ceil((mxx - x0) / d - 0.5);
        int j0 = (int)floor((mny - y0) / d - 0.5), j1 = (int)ceil((mxy - y0) / d - 0.5);
        for (int j = j0; j <= j1; j++) {
            if (j < 0 || j >= ny) continue;
            double py = y0 + (j + 0.5) * d;
            for (int i = i0; i <= i1; i++) {
                if (i < 0 || i >= nx) continue;
                double px = x0 + (i + 0.5) * d;
                double l1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / det;
                double l2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / det;
                double l3 = 1 - l1 - l2;
                if (l1 < -1e-9 || l2 < -1e-9 || l3 < -1e-9) continue;
                double z = l1 * a[2] + l2 * b[2] + l3 * c[2];
                long q = (long)j * nx + i;
                if (z > zmax[q]) zmax[q] = (float)z;
                if (z < zmin[q]) zmin[q] = (float)z;
            }
        }
    }
}
