import numpy as np, cblib as C

for rec in ["multi-20261202-161800","multi-20261202-162203"]:
    M = C.load_multi(rec)
    print("\n%s  n=%d dur=%.1f s" % (rec, len(M), len(M)/C.FS))
    for ch in [1,2,3,5,6,7]:
        x = M[:,ch-1] - M[:,ch-1].mean()
        bb = C.bandpass(x,0.5,100.0); ib = C.notch(bb,50.0,30.0)
        f_bb = C.floor_rms_dt(bb); f_ib = C.floor_rms_dt(ib)
        # how much periodic 1/6 Hz (3s/3s protocol) content is in the in-band residual?
        n = len(ib); F = np.fft.rfft(ib*np.hanning(n)); fr = np.fft.rfftfreq(n,1/C.FS)
        k = np.argmin(np.abs(fr-1/6.0))
        prot = np.abs(F[k-1:k+2]).sum()/ (np.abs(F[(fr>0.05)&(fr<2.0)]).sum()+1e-9)
        # impulsiveness of in-band residual
        kurt = float(((ib-ib.mean())**4).mean()/(((ib-ib.mean())**2).mean()**2))
        print("  CH%d  floor_bb=%9.1f  floor_ib=%7.1f  mains_frac=%.4f  prot(1/6Hz)frac=%.4f  kurtosis=%.1f"
              % (ch, f_bb, f_ib, 1-(f_ib/f_bb)**2 if f_bb>f_ib else 0.0, prot, kurt))
