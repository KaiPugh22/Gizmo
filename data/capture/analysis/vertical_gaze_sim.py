import numpy as np, json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
CAP='/Users/kai/Documents/SideProjects/Gizmo/firmware/bc_eye/capture/'
OUT=CAP+'analysis/'
FS=250.0; NBLK=20; BLK=750; SKIP=200; W=3750; N=20*BLK   # 15000 = 60 s
TCYC=1500                                                # 6 s protocol cycle

# ---------------- exact Wilcoxon rank-sum null, 10 vs 10 (all 184756 splits) ----------------
def ranksum_null(n=20,k=10):
    dp=np.zeros((k+1,n*(n+1)//2+1)); dp[0,0]=1
    for v in range(1,n+1):
        for j in range(min(k,v),0,-1): dp[j,v:]+=dp[j-1,:-v]
    return dp[k]
NULL=ranksum_null(); TOT=NULL.sum(); CDF=np.cumsum(NULL); SF=TOT-np.concatenate([[0],CDF[:-1]])
def p2(S):
    S=np.rint(np.asarray(S)).astype(int)
    return np.minimum(1.0,2.0*np.minimum(CDF[S],SF[S])/TOT)
PMIN=float(p2([55])[0])
crit_lo=max(s for s in range(55,105) if p2([s])[0]<0.05)
crit_hi=min(s for s in range(106,156) if p2([s])[0]<0.05)
ALPHA_EXACT=float(p2([crit_lo])[0])

# ---------------- pipeline ----------------
def movavg(x,w=W):
    h=w//2
    xp=np.concatenate([x[h:0:-1],x,x[::-1][1:h+2]])[:len(x)+2*h]
    c=np.cumsum(np.insert(xp,0,0.0)); return (c[w:w+len(x)]-c[:len(x)])/w
def blockmeans(r,n=NBLK):
    return np.array([r[i*BLK+SKIP:min((i+1)*BLK,len(r))].mean() for i in range(n)])
def detrend_bm(y,n=NBLK): return blockmeans(y-movavg(y),n)
PROTO=np.repeat(np.where(np.arange(NBLK)%2==0,-0.5,0.5),BLK)
C=detrend_bm(PROTO)                                   # pipeline's per-block response to unit step A
def load(fn,col): return np.loadtxt(CAP+fn,delimiter=',',skiprows=1)[:,col]

def test_bm(M,signs):
    rk=np.argsort(np.argsort(M,axis=1,kind='stable'),axis=1)+1.0
    Sdn=rk[:,0::2].sum(1); Sup=rk[:,1::2].sum(1); p=p2(Sdn)
    return p,((p<0.05)&(np.sign(Sup-Sdn)==signs))

# ---------------- noise models ----------------
HARM=set()
for k in range(1,61):
    b=int(round(k*(N/TCYC)))                          # protocol harmonics: bins k*10 for a 60 s / 6 s record
    HARM.update([b-1,b,b+1])
def spec_clean(r):
    """magnitude spectrum with protocol-harmonic bins replaced by local non-harmonic median"""
    R=np.abs(np.fft.rfft(r,N)); Rc=R.copy()
    for b in sorted(HARM):
        if 0<b<len(R):
            nb=[j for j in range(max(1,b-12),min(len(R),b+13)) if j not in HARM]
            Rc[b]=np.median(R[nb])
    return R,Rc
def surr_spec(Rc,nrep,rng):
    M=np.empty((nrep,NBLK))
    for i in range(nrep):
        ph=rng.uniform(0,2*np.pi,len(Rc)); ph[0]=0
        M[i]=detrend_bm(np.fft.irfft(Rc*np.exp(1j*ph),N))
    return M
def surr_circ(nz,nrep,rng):
    M=np.empty((nrep,NBLK))
    for i,s in enumerate(rng.integers(0,len(nz),nrep)): M[i]=detrend_bm(np.roll(nz,s))
    return M
def surr_window(x,nrep,rng,lo,hi):
    M=np.empty((nrep,NBLK))
    for i,s in enumerate(rng.integers(lo,hi,nrep)): M[i]=detrend_bm(x[s:s+N])
    return M
def cycavg_remove(x):
    r=x-movavg(x); nc=len(r)//TCYC
    mu=np.mean(np.stack([r[i*TCYC:(i+1)*TCYC] for i in range(nc)]),0)
    out=r.copy()
    for i in range(nc): out[i*TCYC:(i+1)*TCYC]-=mu
    return out

NREP=4000
AS=np.unique(np.concatenate([[0],np.round(np.geomspace(20,1000,34)),[142,265,344,490,500,1048,1289,1534],
                             np.round(np.geomspace(1200,80000,22))]))
rng=np.random.default_rng(7)

def pad(x):  # make 60 s exactly
    return np.concatenate([x,np.full(N-len(x),x[-1])])[:N] if len(x)<N else x[:N]

models={}
# good contact, CH2 from the stable multi file
x_good=pad(load('multi-20261202-160945.csv',2))
R,Rc=spec_clean(x_good-movavg(x_good))
models['good_ch2_spec']=dict(M=surr_spec(Rc,NREP,np.random.default_rng(11)),
   note='CH2 multi-160945, phase-randomised, protocol-harmonic bins replaced by local median',
   harm_suppression=float(R[int(N/TCYC)]/Rc[int(N/TCYC)]))
models['good_ch2_circ']=dict(M=surr_circ(cycavg_remove(x_good),NREP,np.random.default_rng(12)),
   note='CH2 multi-160945, cycle-average removed, circular shift (keeps transients; harmonic bins emptied -> optimistic)')
# good contact, passive CH1 (no protocol at all -> uncontaminated)
x_pass=load('blink-20261202-150417.csv',2)
models['good_passive']=dict(M=surr_window(x_pass,NREP,np.random.default_rng(13),0,len(x_pass)-N),
   note='CH1 blink-150417 passive good contact, random 60 s windows (overlapping)')
# degraded contact, CH2 late file
x_bad=pad(load('multi-20261202-162203.csv',2))
Rb,Rbc=spec_clean(x_bad-movavg(x_bad))
models['degraded_ch2_spec']=dict(M=surr_spec(Rbc,NREP,np.random.default_rng(14)),
   note='CH2 multi-162203, phase-randomised, harmonic bins replaced',
   harm_suppression=float(Rb[int(N/TCYC)]/Rbc[int(N/TCYC)]))
models['degraded_ch2_circ']=dict(M=surr_circ(cycavg_remove(x_bad),NREP,np.random.default_rng(15)),
   note='CH2 multi-162203, cycle-average removed, circular shift')

print('exact 10v10 rank-sum: min two-sided p=%.3e ; reject if S<=%d or S>=%d ; exact alpha=%.4f'%(
      PMIN,crit_lo,crit_hi,ALPHA_EXACT))
print('pipeline retention of injected step: mean|C|=%.4f of 0.5 -> %.1f%%\n'%(np.abs(C).mean(),200*np.abs(C).mean()))

curves={}
for k,v in models.items():
    M=v['M']; signs=np.random.default_rng(99).choice([-1,1],len(M))
    sd=float(M.std()); mad=float(np.median(np.abs(M-np.median(M)))*1.4826)
    det=[];any_=[];medp=[]
    for A in AS:
        p,ok=test_bm(M+(A*signs)[:,None]*C[None,:],signs)
        det.append(ok.mean()); any_.append((p<0.05).mean()); medp.append(np.median(p))
    curves[k]=dict(A=AS.tolist(),det=list(map(float,det)),any=list(map(float,any_)),
                   medp=list(map(float,medp)),bm_sd=sd,bm_mad=mad,note=v['note'],
                   harm_suppression=v.get('harm_suppression'))
    d=np.array(det)
    def thr(q):
        i=np.argmax(d>=q)
        if d.max()<q: return float('nan')
        if i==0: return float(AS[0])
        return float(np.interp(q,[d[i-1],d[i]],[AS[i-1],AS[i]]))
    curves[k].update(A50=thr(.5),A80=thr(.8),A95=thr(.95),fp0=float(d[0]))
    print('%-18s block-mean noise sd=%9.1f uV mad=%8.1f uV | FP(A=0)=%.4f | A50=%8.1f A80=%8.1f A95=%8.1f uV'%(
        k,sd,mad,d[0],curves[k]['A50'],curves[k]['A80'],curves[k]['A95']))
    for q in [142,265,490,1534]:
        i=int(np.argmin(np.abs(AS-q)))
        print('        A=%4d uV -> detection %.3f  (median p=%.2e)'%(AS[i],det[i],medp[i]))

# ---------------- stability requirement: scale the good passive noise ----------------
print('\n--- stability requirement: A needed vs block-mean noise sigma ---')
base=models['good_passive']['M']; signs=np.random.default_rng(99).choice([-1,1],len(base))
scal=[]
for f in [0.25,0.5,1,2,4,8,16,32,64,128,256]:
    M=base*f; sd=M.std()
    d=np.array([test_bm(M+(A*signs)[:,None]*C[None,:],signs)[1].mean() for A in AS])
    def thr(q):
        i=np.argmax(d>=q)
        return float('nan') if d.max()<q else (float(AS[0]) if i==0 else float(np.interp(q,[d[i-1],d[i]],[AS[i-1],AS[i]])))
    scal.append(dict(scale=f,bm_sd=float(sd),A50=thr(.5),A80=thr(.8),A95=thr(.95),
                     det142=float(d[int(np.argmin(np.abs(AS-142)))]),det500=float(d[int(np.argmin(np.abs(AS-500)))])))
    print(' sd=%9.1f uV  A50=%9.1f  A80=%9.1f  A95=%9.1f  P(det|142)=%.3f  P(det|500)=%.3f'%(
        sd,scal[-1]['A50'],scal[-1]['A80'],scal[-1]['A95'],scal[-1]['det142'],scal[-1]['det500']))

# ---------------- plot ----------------
plt.rcParams.update({'font.size':9,'axes.grid':True,'grid.alpha':.3,'figure.dpi':130})
fig,ax=plt.subplots(1,2,figsize=(12.2,4.9))
sty={'good_ch2_spec':('#1b6ca8','-','o','CH2 GOOD state (multi-160945)\nblock-mean $\\sigma$=%.0f $\\mu$V'),
     'good_passive':('#2e9e5b','-','s','CH1 passive, best contact (blink-150417)\nblock-mean $\\sigma$=%.0f $\\mu$V'),
     'good_ch2_circ':('#7fb2d4','--','^','CH2 GOOD, circular-shift surrogate\n$\\sigma$=%.0f $\\mu$V (keeps transients)'),
     'degraded_ch2_spec':('#c1272d','-','o','CH2 DEGRADED state (multi-162203)\nblock-mean $\\sigma$=%.0f $\\mu$V'),
     'degraded_ch2_circ':('#e2807f','--','^','CH2 DEGRADED, circular-shift\n$\\sigma$=%.0f $\\mu$V')}
for a,keys,ttl in [(ax[0],['good_ch2_spec','good_passive','good_ch2_circ'],'Good contact'),
                   (ax[1],['degraded_ch2_spec','degraded_ch2_circ'],'Degraded contact')]:
    for k in keys:
        c=curves[k]; col,ls,mk,lab=sty[k]
        a.semilogx(c['A'][1:],c['det'][1:],ls,color=col,marker=mk,ms=2.6,lw=1.6,label=lab%c['bm_sd'])
    a.axhline(0.8,color='k',lw=.7,ls=':'); a.axhline(ALPHA_EXACT/2,color='k',lw=.7,ls=':')
    a.text(22,0.82,'80% power',fontsize=7.5); a.text(22,ALPHA_EXACT/2+.02,'chance (sign-correct $\\alpha$/2)',fontsize=7.5)
    for xv,lb,cc in [(142,'142 $\\mu$V\nprior estimate','#555'),(490,"490 $\\mu$V\nreal CH2 vertical\nstep (realigned)","#1b6ca8"),
                     (1534,"1534 $\\mu$V\nCH7 horizontal","#8a5a00")]:
        a.axvline(xv,color=cc,lw=1,ls='-.',alpha=.75)
        a.text(xv*1.04,0.30 if xv==142 else (0.33 if xv==490 else 0.45),lb,fontsize=7,color=cc,rotation=90,va='bottom')
    a.set_xlabel('injected vertical step size A (µV, peak-to-peak)'); a.set_ylim(-0.03,1.03)
    a.set_title('%s — detection probability\n10×(3 s DOWN / 3 s UP), 15 s MA detrend, block means, exact rank-sum p<0.05'%ttl,fontsize=9)
    a.legend(fontsize=6.9,loc='upper left' if ttl=='Good contact' else 'lower right')
ax[0].set_ylabel('P(detect, correct sign)'); ax[0].set_xlim(20,2000); ax[1].set_xlim(20,80000)
fig.suptitle('BC-EYE vertical gaze: how big a step must be to be detectable, and how stable the electrode must be  (%d surrogate runs/point)'%NREP,fontsize=10)
fig.tight_layout(rect=[0,0,1,.95]); fig.savefig(OUT+'vertical_gaze_detectability.png',bbox_inches='tight'); plt.close(fig)

fig,a=plt.subplots(figsize=(6.4,4.6))
sd=np.array([s['bm_sd'] for s in scal])
for q,lb,cc in [('A50','50% detection','#7fb2d4'),('A80','80% detection','#1b6ca8'),('A95','95% detection','#0b3954')]:
    a.loglog(sd,[s[q] for s in scal],'-o',ms=3.5,color=cc,label=lb)
a.loglog(sd,1.0*sd,'k:',lw=.9,label='A = $\\sigma$ (80%-power rule of thumb)')
for v,lb,cc in [(490,"real CH2 vertical step (realigned) 490 µV","#1b6ca8"),(142,'prior 142 µV estimate','#555')]:
    a.axhline(v,ls='-.',lw=1,color=cc); a.text(sd.min()*1.1,v*1.06,lb,fontsize=7,color=cc)
for i,(s,lb) in enumerate([(curves['good_passive']['bm_sd'],'best contact\nachieved'),(curves['good_ch2_spec']['bm_sd'],'CH2 good'),
             (curves['degraded_ch2_spec']['bm_sd'],'CH2 degraded')]):
    a.axvline(s,ls='--',lw=.9,color='#999'); a.text(s*1.07,[6e3,2.2e4,2.2e4][i],lb,fontsize=7,rotation=90,va='top',color='#666')
a.set_xlabel('block-mean noise $\\sigma$ (µV)  — the electrode-stability figure of merit')
a.set_ylabel('vertical step A needed (µV p-p)')
a.set_title('Stability requirement for vertical gaze\n(noise = passive good-contact CH1, scaled)',fontsize=9)
a.legend(fontsize=7.5); a.grid(which='both',alpha=.3)
fig.tight_layout(); fig.savefig(OUT+'vertical_gaze_stability_requirement.png',bbox_inches='tight'); plt.close(fig)

json.dump(dict(curves=curves,scaling=scal,exact_test=dict(min_p=PMIN,crit_lo=crit_lo,crit_hi=crit_hi,
          alpha_exact=ALPHA_EXACT),C=C.tolist(),nrep=NREP),open(OUT+'vertical_gaze_simulation.json','w'),indent=1)
with open(OUT+'vertical_gaze_detection_curves.csv','w') as f:
    f.write('A_uV,'+','.join(k+'_det' for k in curves)+'\n')
    for i,A in enumerate(AS):
        f.write('%.0f,'%A+','.join('%.4f'%curves[k]['det'][i] for k in curves)+'\n')
print('\nwrote',OUT+'vertical_gaze_detectability.png',OUT+'vertical_gaze_stability_requirement.png',
      OUT+'vertical_gaze_simulation.json',OUT+'vertical_gaze_detection_curves.csv',sep='\n  ')
