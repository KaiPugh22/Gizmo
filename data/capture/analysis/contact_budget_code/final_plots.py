import json, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cblib as C, core
from core import donors, noise_realisation, measure_floor, case_setup, FS

OUT = C.OUT
S = json.load(open("sweep.json")); R = json.load(open("refine.json"))
SP = json.load(open("supp.json")); SB = json.load(open("subsets.json"))
COL = {"blink": "#1f77b4", "gaze_h": "#c0392b"}
SHORT = {"blink": "Blink burst vs rest", "gaze_h": "Horizontal gaze L/R"}
LONG = {"blink": "Blink burst vs rest\nCH1 forehead, 1-4 Hz band power, 5 s blocks",
        "gaze_h": "Horizontal gaze L/R\nCH7 bipolar canthi, per-block level, 3 s blocks"}

# ============ FIG 1: the budget curves ============
fig, axes = plt.subplots(2, 2, figsize=(13, 9))
for col, key in enumerate(["blink", "gaze_h"]):
    c = COL[key]
    ax = axes[0, col]
    xs = [r["floor_ib"] for r in S[key]["rows"][1:]]
    ys = [r["pdet"] for r in S[key]["rows"][1:]]
    ax.plot(xs, ys, "o-", color=c, alpha=0.25, ms=4, lw=1, label="coarse sweep, 120 trials/pt")
    f = R[key]["fine"]
    xf = np.array([r["floor_ib"] for r in f]); yf = np.array([r["pdet"] for r in f])
    n = np.array([r["n"] for r in f], float); se = np.sqrt(yf * (1 - yf) / n)
    ax.errorbar(xf, yf, yerr=1.96 * se, fmt="s", color=c, ms=5, lw=1.4, capsize=3,
                label="fine sweep, 250 trials/pt (95% CI)")
    yr = np.array([r["pdet_rej"] for r in f])
    ax.plot(xf, yr, "^--", color="#7f7f7f", ms=5, lw=1,
            label="+ fixed absolute 5 mV p-p block rejection")
    ax.axhline(0.8, color="k", ls="--", lw=1)
    ax.axhline(0.05, color="grey", ls=":", lw=1)
    t, lo, hi = R[key]["thr_ib"], R[key]["thr_ib_lo"], R[key]["thr_ib_hi"]
    ax.axvspan(lo, hi, color=c, alpha=0.15); ax.axvline(t, color=c, lw=2)
    safe = SB[key]["161800 only"]["thr"]
    ax.axvline(safe, color="darkorange", lw=1.8, ls="--")
    ax.annotate("typical\n%.0f uV" % t, (t, 0.45), xytext=(t * 1.7, 0.55),
                fontsize=9, color=c, arrowprops=dict(arrowstyle="->", color=c, lw=1))
    ax.annotate("conservative\n%.0f uV" % safe, (safe, 0.70),
                xytext=(safe * 0.14, 0.60), fontsize=9, color="darkorange",
                arrowprops=dict(arrowstyle="->", color="darkorange", lw=1))
    ax.axvline(R[key]["clean_floor_ib"], color="green", lw=1.6, ls="-.")
    ax.text(R[key]["clean_floor_ib"] * 1.08, 0.30, "achieved\n%.0f uV" % R[key]["clean_floor_ib"],
            fontsize=8, color="green")
    ax.text(xf.max() * 0.30, 0.835, "P(detect) = 0.8", fontsize=8)
    ax.text(xf.max() * 0.45, 0.085, "chance (alpha=0.05)", fontsize=8, color="grey")
    ax.set_xscale("log"); ax.set_ylim(-0.03, 1.08)
    ax.set_xlabel("in-band noise floor, uV RMS  (0.5-45 Hz, 50 Hz notched)")
    ax.set_ylabel("P(detect), p<0.05 one-sided")
    ax.set_title(LONG[key], fontsize=10); ax.grid(alpha=0.25, which="both")
    ax.legend(fontsize=7, loc="upper right", framealpha=0.95)

    # bottom row: per-subset limits = how much the CHARACTER of bad contact matters
    ax = axes[1, col]
    nms = list(SB[key].keys())
    vals = [SB[key][k]["thr"] for k in nms]
    err = [[SB[key][k]["thr"] - SB[key][k]["lo"] for k in nms],
           [SB[key][k]["hi"] - SB[key][k]["thr"] for k in nms]]
    cols = [c if "headline" in k else ("darkorange" if "161800" in k else "#999999") for k in nms]
    ax.barh(range(len(nms)), vals, xerr=err, color=cols, alpha=0.85, capsize=4, height=0.6)
    for i, k in enumerate(nms):
        ax.text(vals[i] + err[1][i] + max(vals) * 0.04, i,
                "%.0f uV  (kurtosis %.0f)" % (vals[i], SB[key][k]["kurt"]),
                va="center", fontsize=8)
    ax.set_yticks(range(len(nms))); ax.set_yticklabels(nms, fontsize=8)
    ax.set_xlim(0, max(vals) * 1.7)
    ax.set_xlabel("tolerable in-band floor at P(detect)=0.8, uV RMS")
    ax.set_title("Which degraded electrodes the noise came from moves the limit\n"
                 "%.1fx - RMS alone does not determine harm" % (max(vals) / min(vals)),
                 fontsize=9)
    ax.grid(alpha=0.25, axis="x")
fig.suptitle("BC-EYE contact quality budget - detection probability vs REAL degraded-electrode noise", fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.955])
fig.savefig(OUT + "contact_budget_curves.png", dpi=140); plt.close(fig); print("fig1")

# ============ FIG 2: band floor axis + mains ============
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
ax = axes[0]
for key in ["blink", "gaze_h"]:
    b = SP["band"][key]
    ax.plot([r["band_floor"] for r in b["rows"]], [r["pdet"] for r in b["rows"]],
            "o-", color=COL[key], label="%s (%.2f-%g Hz)" % (SHORT[key], *b["band"]))
    ax.axvline(b["thr_band"], color=COL[key], lw=1.6, ls="--")
    ax.text(b["thr_band"] * 1.05, 0.3, "%.0f uV" % b["thr_band"], color=COL[key], fontsize=9)
ax.axhline(0.8, color="k", ls="--", lw=1); ax.set_xscale("log"); ax.set_ylim(-0.03, 1.06)
ax.set_xlabel("floor measured IN THE TEST'S OWN BAND, uV RMS"); ax.set_ylabel("P(detect)")
ax.set_title("Tighter axis: measure the floor in the band\nthe measurement actually uses", fontsize=9)
ax.grid(alpha=0.25, which="both"); ax.legend(fontsize=7.5)

ax = axes[1]
for key in ["blink", "gaze_h"]:
    m = R[key]["mains"]
    ax.plot([r["floor_bb"] for r in m], [r["pdet"] for r in m], "o-",
            color=COL[key], label=SHORT[key])
ax.axhline(0.8, color="k", ls="--", lw=1); ax.set_xscale("log"); ax.set_ylim(-0.03, 1.08)
ax.set_xlabel("broadband floor, uV RMS (pure 50 Hz + harmonics)")
ax.set_ylabel("P(detect)")
ax.set_title("Mains-only degradation: NEVER failed, up to 0.6 V RMS\n(the Q=30 notch absorbs all of it)", fontsize=9)
ax.grid(alpha=0.25, which="both"); ax.legend(fontsize=8)

ax = axes[2]
D = donors()
bbv = [d["rms_bb"] for d in D]; ibv = [d["rms_ib"] for d in D]
ax.loglog(bbv, ibv, "ko", ms=6)
for d in D:
    ax.annotate("%s CH%d" % (d["rec"][-6:], d["ch"]), (d["rms_bb"], d["rms_ib"]),
                fontsize=6, xytext=(4, -2), textcoords="offset points")
lim = np.array([100, 6e4]); ax.loglog(lim, lim, "grey", ls=":", label="1:1")
ax.set_xlabel("broadband floor, uV RMS"); ax.set_ylabel("in-band floor, uV RMS")
ax.set_title("Real degraded channels: broadband floor is 3-85x the in-band\nfloor, so broadband RMS cannot be the go/no-go metric", fontsize=9)
ax.grid(alpha=0.25, which="both"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(OUT + "contact_budget_axes.png", dpi=140); plt.close(fig); print("fig2")

# ============ FIG 3: what it looks like ============
rng = np.random.default_rng(42)
fig, axes = plt.subplots(3, 2, figsize=(13.5, 8.4))
for col, key in enumerate(["blink", "gaze_h"]):
    clean, rmask, cs = case_setup(key)
    dur = (20, 45) if key == "blink" else (0, 24)
    blk = cs["blk"]
    # pick added levels from the fine sweep whose floor lands near 1x and 3x the limit
    f = R[key]["fine"]; t = R[key]["thr_ib"]
    lev1 = min(f, key=lambda r: abs(r["floor_ib"] - t))["added"]
    lev3 = min(f, key=lambda r: abs(r["floor_ib"] - 3 * t))["added"]
    for row, (tag, lev) in enumerate([("achieved contact", 0.0),
                                      ("at the limit", lev1),
                                      ("3x past the limit", lev3)]):
        a = axes[row, col]
        y = clean if lev == 0.0 else clean + lev * noise_realisation(len(clean), rng)
        fl = measure_floor(y, rmask)
        p, _ = cs["stat"](y, rng, 20000)
        yv = C.notch(C.bandpass(y, 0.5 if key == "blink" else 0.05, 45.0), 50.0, 30.0)
        tt = np.arange(len(yv)) / FS; m = (tt >= dur[0]) & (tt < dur[1])
        a.plot(tt[m], yv[m], lw=0.5, color=COL[key])
        for i in range(int(dur[0] / blk), int(dur[1] / blk)):
            if i % 2 == 1:
                a.axvspan(i * blk, (i + 1) * blk, color="k", alpha=0.08)
        a.set_title("%s - %s:  in-band floor %.0f uV,  p = %s%s"
                    % (SHORT[key], tag, fl[1],
                       ("%.1e" % p) if p < 1e-3 else ("%.3f" % p),
                       "" if lev == 0.0 else "   (ONE noise realisation)"), fontsize=9)
        # robust y-limits: isolated movement/contact spikes reach tens of mV and
        # would otherwise flatten the signal out of sight. Spikes are CLIPPED for
        # display only; every number in the title uses the unclipped data.
        v = yv[m]
        q = np.percentile(v, [1.0, 99.0]); pad = 0.35 * (q[1] - q[0]) + 1e-9
        a.set_ylim(q[0] - pad, q[1] + pad)
        if np.any((v < q[0] - pad) | (v > q[1] + pad)):
            a.text(0.995, 0.04, "spikes clipped for display", ha="right",
                   transform=a.transAxes, fontsize=7, color="grey")
        a.set_ylabel("uV"); a.grid(alpha=0.2)
        if row == 2:
            a.set_xlabel("time, s   (shaded = %s cue)"
                         % ("blink burst" if key == "blink" else "RIGHT"))
fig.suptitle("The same definitive recordings at the achieved floor, at the derived limit, and past it", fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.955])
fig.savefig(OUT + "contact_budget_examples.png", dpi=140); plt.close(fig); print("fig3")

# ============ FIG 4: donor spectra ============
fig, ax = plt.subplots(figsize=(8.5, 4.8))
def psd(x, nps=2000):
    n = (len(x) // nps) * nps; w = np.hanning(nps)
    sc = 2.0 / (FS * (w ** 2).sum())
    s = x[:n].reshape(-1, nps); s = s - s.mean(axis=1, keepdims=True)
    return np.fft.rfftfreq(nps, 1 / FS), (sc * np.abs(np.fft.rfft(s * w, axis=1)) ** 2).mean(axis=0)
for d in D:
    if d["ch"] in (1, 7):
        f_, P = psd(d["x"])
        ax.loglog(f_[1:], P[1:], lw=0.9, label="%s CH%d (donor)" % (d["rec"][-6:], d["ch"]))
f_, P = psd(C.load_single("blocks-20261202-153301"))
ax.loglog(f_[1:], P[1:], "k", lw=1.8, label="clean blocks-153301 (for scale)")
ax.axvspan(1, 4, color="b", alpha=0.08); ax.text(1.1, 3e-3, "blink band", fontsize=8)
ax.set_xlabel("Hz"); ax.set_ylabel("PSD, uV^2/Hz")
ax.set_title("Noise donors: real failing-electrode spectra, 50 Hz dominated,\nin-band residual kurtosis 15-45 (highly impulsive)", fontsize=10)
ax.grid(alpha=0.25, which="both"); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(OUT + "contact_budget_noise_donors.png", dpi=140); plt.close(fig); print("fig4")
