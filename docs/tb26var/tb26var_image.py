#!/usr/bin/env python3
"""TB26 e+ 20 GeV shower image in SiPMs and PMTs vs small variations of the tilt angles and of the beam
position (tb26var study, 2026-12-03).

Runs (see runs.tsv next to this script): tb26var_nom (horizrot -2.5, vertrot 2.55, 4x4 cm beam centred on the
centre of SiPM module 310 = copy 37, (0,-13.864) mm on the front face) and one-at-a-time variations
dh/dv = +-0.25, +-0.5, +-1 deg and dx/dy = +-1, +-3 mm. The beam always hits the same point of the front face
(make_macro.py), so an angle variation changes only the direction of the shower inside the calorimeter.

Image = mean signal (p.e.) per SiPM fibre (VectorSignals / VectorSignalsCher, 10 SiPM modules x 512 fibres) and
per PMT tower (VecSPMT / VecCPMT). Coordinates: calorimeter front-face frame, no rotation (fibers.csv,
towers.csv of the tb26g80 build), x as in Geant4 (4xx column at x = -128 mm).

Metrics per run, S and C separately (errors: per-event spread / sqrt(N), or spread of 10 sub-samples / sqrt(10)):
  bx, by      mean of the per-event SiPM barycentre (mm)
  sx, sy      RMS width of the mean SiPM image (mm)
  f4xx        fraction of the SiPM signal in the 4xx column
  fpmt        PMT signal / (PMT + SiPM) signal
  t_<id>      fraction of the total (SiPM + PMT) signal in tower <id> (SiPM towers summed over fibres)
Outputs (-o): metrics.csv, metrics.json, images.npz, 01_nominal.png, 02_diff_<family>.png, 03_proj_<family>.png,
04_metrics_vs_delta.png, 05_towers.png
Usage (proof, after `source ~/HidraSim-tb26g80/build/hidra_env.sh`): tb26var_image.py [-o outdir]
"""
import argparse, csv, glob, json, os
import numpy as np, uproot, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, TwoSlopeNorm

SIM = "/storage_tmp/atlas/turra/hidra/sim"
HERE = os.path.dirname(os.path.abspath(__file__))
GEO = f"{SIM}/tb26g80sipm_310_vt2p55/geo"
ap = argparse.ArgumentParser(); ap.add_argument("-o", default=f"{HERE}/results"); a = ap.parse_args()
os.makedirs(a.o, exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "savefig.dpi": 130, "font.size": 9, "axes.grid": True, "grid.alpha": .3})

# ---------------------------------------------------------------- geometry
fib = list(csv.DictReader(open(f"{GEO}/fibers.csv")))
FX, FY, FT = {}, {}, {}
for vec in ("VectorSignals", "VectorSignalsCher"):
    r = [q for q in fib if q["output_vector"] == vec]
    n = max(int(q["output_index"]) for q in r) + 1
    x = np.full(n, np.nan); y = np.full(n, np.nan); t = np.zeros(n, int)
    for q in r:
        i = int(q["output_index"]); x[i] = float(q["x"]); y[i] = float(q["y"]); t[i] = int(q["tower_id"])
    FX[vec], FY[vec], FT[vec] = x, y, t
tow = list(csv.DictReader(open(f"{GEO}/towers.csv")))
TID = np.array([int(q["tower_id"]) for q in tow]); TX = np.array([float(q["x"]) for q in tow]); TY = np.array([float(q["y"]) for q in tow])
TSIPM = np.array([q["readout"] == "SiPM" for q in tow]); TDX = float(tow[0]["module_dx"]); PITCH = 27.728
NT = 80
VEC = {"S": ("VectorSignals", "VecSPMT"), "C": ("VectorSignalsCher", "VecCPMT")}

runs = list(csv.DictReader(open(f"{HERE}/runs.tsv"), delimiter="\t"))
H0, V0, X0, Y0 = -2.5, 2.55, 0.0, -13.864


def family(r):
    t = r["tag"]
    if t.endswith("_nom"): return "nom", 0.0
    fam = t.split("_")[1]
    d = {"dh": float(r["horizrot"]) - H0, "dv": float(r["vertrot"]) - V0, "dx": float(r["target_x"]) - X0, "dy": float(r["target_y"]) - Y0}[fam]
    return fam, round(d, 3)


def files(tag):
    m = f"{SIM}/{tag}/merged/sf_E20.root"
    return [m] if os.path.exists(m) else sorted(glob.glob(f"{SIM}/{tag}/out/sf_E20_*.root"))


def analyse(tag):
    fl = files(tag)
    if not fl: return None
    K = 10
    acc = {}
    for s, (vs, vp) in VEC.items():
        acc[s] = dict(img=np.zeros(len(FX[vs])), pmt=np.zeros(NT), sub=[np.zeros(len(FX[vs])) for _ in range(K)],
                      subp=[np.zeros(NT) for _ in range(K)], nsub=np.zeros(K), bx=[], by=[], f4=[], fp=[])
    n = 0
    for d in uproot.iterate([f + ":DREMTubesout" for f in fl], [v for p in VEC.values() for v in p], step_size=2000, library="np"):
        for s, (vs, vp) in VEC.items():
            S = np.stack(d[vs]); P = np.stack(d[vp]); A = acc[s]
            A["img"] += S.sum(0); A["pmt"] += P.sum(0)
            k = (n + np.arange(len(S))) % K
            for j in range(K):
                A["sub"][j] += S[k == j].sum(0); A["subp"][j] += P[k == j].sum(0); A["nsub"][j] += (k == j).sum()
            tot = S.sum(1); ok = tot > 0
            A["bx"].append((S @ FX[vs])[ok] / tot[ok]); A["by"].append((S @ FY[vs])[ok] / tot[ok])
            A["f4"].append(np.where(ok, S[:, FX[vs] < -64].sum(1) / np.maximum(tot, 1e-9), np.nan))
            pt = P.sum(1); A["fp"].append(pt / np.maximum(pt + tot, 1e-9))
        n += len(d[VEC["S"][0]])
    out = dict(tag=tag, n=n)
    for s, (vs, vp) in VEC.items():
        A = acc[s]; img = A["img"] / n; pmt = A["pmt"] / n
        bx, by = np.concatenate(A["bx"]), np.concatenate(A["by"])
        f4, fp = np.concatenate(A["f4"]), np.concatenate(A["fp"])
        out[s] = dict(img=img, pmt=pmt)
        m = out[s]
        for key, v in (("bx", bx), ("by", by), ("f4xx", f4), ("fpmt", fp)):
            v = v[np.isfinite(v)]; m[key] = (float(v.mean()), float(v.std() / np.sqrt(len(v))))

        def widths(im):
            w = im / im.sum(); mx = w @ FX[vs]; my = w @ FY[vs]
            return np.sqrt(w @ (FX[vs] - mx) ** 2), np.sqrt(w @ (FY[vs] - my) ** 2)

        def towers(im, pm):
            t = pm.copy()
            for i in range(NT):
                if TSIPM[i]: t[TID[i]] = im[FT[vs] == TID[i]].sum()
            return t / t.sum()

        sx, sy = widths(img); subs = [widths(A["sub"][j] / A["nsub"][j]) for j in range(K)]
        m["sx"] = (float(sx), float(np.std([q[0] for q in subs]) / np.sqrt(K)))
        m["sy"] = (float(sy), float(np.std([q[1] for q in subs]) / np.sqrt(K)))
        tf = towers(img, pmt); tsub = np.array([towers(A["sub"][j], A["subp"][j]) for j in range(K)])
        m["tfrac"] = tf; m["tfrac_err"] = tsub.std(0) / np.sqrt(K)
    return out


res = {}
for r in runs:
    o = analyse(r["tag"])
    if o is None: print("missing", r["tag"]); continue
    o["fam"], o["delta"] = family(r); res[r["tag"]] = o
    print(f'{r["tag"]:18s} n={o["n"]:6d} S bx={o["S"]["bx"][0]:7.2f} by={o["S"]["by"][0]:7.2f} sx={o["S"]["sx"][0]:5.2f} '
          f'sy={o["S"]["sy"][0]:5.2f} f4xx={o["S"]["f4xx"][0]:.4f} fpmt={o["S"]["fpmt"][0]:.4f}', flush=True)
nom = res.get("tb26var_nom")
assert nom is not None, "nominal run missing"
np.savez_compressed(f"{a.o}/images.npz", **{f"{t}_{s}_{k}": res[t][s][k] for t in res for s in "SC" for k in ("img", "pmt")})

# main neighbour towers of 310 (copy 37): 309 (32), 311 (42), 410 (38), PMT 36 (x=+128, same row)
NB = {37: "310 (SiPM)", 32: "309 (SiPM)", 42: "311 (SiPM)", 38: "410 (SiPM)", 36: "PMT x=+128", 41: "PMT x=+128 up", 31: "PMT x=+128 down"}
rows = []
for t, o in res.items():
    row = dict(tag=t, family=o["fam"], delta=o["delta"], n=o["n"])
    for s in "SC":
        for k in ("bx", "by", "sx", "sy", "f4xx", "fpmt"):
            row[f"{s}_{k}"], row[f"{s}_{k}_err"] = o[s][k]
        for tid in NB:
            row[f"{s}_t{tid}"] = float(o[s]["tfrac"][tid]); row[f"{s}_t{tid}_err"] = float(o[s]["tfrac_err"][tid])
    rows.append(row)
with open(f"{a.o}/metrics.csv", "w") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(rows, open(f"{a.o}/metrics.json", "w"), indent=1)

FAM = {"dh": ("horizrot", "deg"), "dv": ("vertrot", "deg"), "dx": ("beam x", "mm"), "dy": ("beam y", "mm")}


def sipm_scatter(ax, vals, vec, norm, cmap, title):
    sc = ax.scatter(FX[vec], FY[vec], c=vals, s=3.2, marker="s", norm=norm, cmap=cmap, linewidths=0)
    for i in np.where(TSIPM)[0]:
        ax.add_patch(plt.Rectangle((TX[i] - TDX / 2, TY[i] - PITCH / 2), TDX, PITCH, fill=False, lw=.4, color="k"))
    ax.plot(X0, Y0, "k+", ms=8); ax.add_patch(plt.Rectangle((X0 - 20, Y0 - 20), 40, 40, fill=False, ls="--", lw=.6, color="m"))
    ax.set_aspect("equal"); ax.set_xlim(-200, 70); ax.set_ylim(-90, 90); ax.set_title(title); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
    return sc


# 01 nominal image
fig, axs = plt.subplots(2, 2, figsize=(11, 8.5))
for j, s in enumerate("SC"):
    vec = VEC[s][0]; im = nom[s]["img"]
    sc = sipm_scatter(axs[0, j], np.where(im > 0, im, np.nan), vec, LogNorm(vmin=max(im.max() * 1e-4, 1e-3), vmax=im.max()), "viridis",
                      f"nominal, SiPM {s}: mean p.e./fibre")
    fig.colorbar(sc, ax=axs[0, j], shrink=.8)
    tf = nom[s]["tfrac"]; ax = axs[1, j]
    for i in range(NT):
        v = tf[TID[i]]
        ax.add_patch(plt.Rectangle((TX[i] - TDX / 2, TY[i] - PITCH / 2), TDX, PITCH, color=plt.cm.magma(LogNorm(1e-5, 1)(max(v, 1e-5))), ec="w", lw=.3))
        if v > 3e-4: ax.text(TX[i], TY[i], f"{100 * v:.2g}", ha="center", va="center", fontsize=5.5, color="w" if v < .1 else "k")
        if TSIPM[i]: ax.add_patch(plt.Rectangle((TX[i] - TDX / 2, TY[i] - PITCH / 2), TDX, PITCH, fill=False, ec="c", lw=.8))
    ax.set_xlim(-330, 330); ax.set_ylim(-290, 290); ax.set_aspect("equal")
    ax.set_title(f"nominal, {s}: % of total signal per tower (cyan = SiPM)"); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
fig.suptitle("TB26 e$^+$ 20 GeV, horizrot -2.5°, vertrot 2.55°, 4x4 cm beam on SiPM 310 (front-face frame, G4 x)")
fig.tight_layout(); fig.savefig(f"{a.o}/01_nominal.png"); plt.close(fig)

# 02 difference images, largest variation of each family (+ and -)
for fam in FAM:
    tags = sorted([t for t in res if res[t]["fam"] == fam], key=lambda t: res[t]["delta"])
    if not tags: continue
    sel = [tags[0], tags[-1]]
    fig, axs = plt.subplots(2, 2, figsize=(11, 8))
    for i, t in enumerate(sel):
        for j, s in enumerate("SC"):
            vec = VEC[s][0]; dn = (res[t][s]["img"] - nom[s]["img"]) / nom[s]["img"].max()
            lim = max(np.nanmax(np.abs(dn)), 1e-6)
            sc = sipm_scatter(axs[i, j], dn, vec, TwoSlopeNorm(0, -lim, lim), "RdBu_r",
                              f"{s}: ({t.replace('tb26var_', '')} - nom) / max(nom)  [{FAM[fam][0]} {res[t]['delta']:+g} {FAM[fam][1]}]")
            fig.colorbar(sc, ax=axs[i, j], shrink=.8)
    fig.tight_layout(); fig.savefig(f"{a.o}/02_diff_{fam}.png"); plt.close(fig)

# 03 projections of the SiPM image (3xx column only for y, rows of 310 +- 1 for x), ratio to nominal
def proj(im, vec, axis):
    x, y = FX[vec], FY[vec]
    if axis == "y":
        sel = x > -64; v = y[sel]; b = np.arange(-84, 85, 2.0)
    else:
        sel = np.abs(y - Y0) < 1.5 * PITCH; v = x[sel]; b = np.arange(-192, 65, 2.0)
    h, _ = np.histogram(v, b, weights=im[sel]); return 0.5 * (b[1:] + b[:-1]), h


for fam in FAM:
    tags = sorted([t for t in res if res[t]["fam"] == fam], key=lambda t: res[t]["delta"])
    if not tags: continue
    fig, axs = plt.subplots(2, 2, figsize=(11, 7), sharex="col", gridspec_kw=dict(height_ratios=[2, 1]))
    cm = plt.cm.coolwarm(np.linspace(0, 1, len(tags)))
    for j, axis in enumerate("xy"):
        c0, h0 = proj(nom["S"]["img"], "VectorSignals", axis)
        axs[0, j].semilogy(c0, h0, "k-", lw=1.5, label="nominal")
        for t, col in zip(tags, cm):
            c, h = proj(res[t]["S"]["img"], "VectorSignals", axis)
            axs[0, j].semilogy(c, h, "-", color=col, lw=.9, label=f"{res[t]['delta']:+g} {FAM[fam][1]}")
            with np.errstate(divide="ignore", invalid="ignore"):
                axs[1, j].plot(c, h / h0, "-", color=col, lw=.9)
        axs[1, j].axhline(1, color="k", lw=.8); axs[1, j].set_ylim(0.5, 1.5)
        axs[0, j].set_ylabel("mean S p.e. per 2 mm"); axs[1, j].set_ylabel("ratio to nominal"); axs[1, j].set_xlabel(f"{axis} [mm]")
        axs[0, j].set_title(f"SiPM S projection on {axis}" + (" (3xx column)" if axis == "y" else " (rows 309-311)"))
    axs[0, 0].legend(fontsize=7, title=FAM[fam][0])
    fig.tight_layout(); fig.savefig(f"{a.o}/03_proj_{fam}.png"); plt.close(fig)

# 04 metrics vs delta
MET = [("bx", "barycentre x [mm]", 1), ("by", "barycentre y [mm]", 1), ("sx", "RMS width x [mm]", 1), ("sy", "RMS width y [mm]", 1),
       ("f4xx", "SiPM fraction in 4xx [%]", 100), ("fpmt", "PMT / (PMT+SiPM) [%]", 100)]
fig, axs = plt.subplots(len(MET), 4, figsize=(14, 15), sharex="col")
for c, fam in enumerate(FAM):
    tags = sorted([t for t in res if res[t]["fam"] in (fam, "nom")], key=lambda t: res[t]["delta"])
    d = np.array([res[t]["delta"] for t in tags])
    for r, (k, lab, sc) in enumerate(MET):
        ax = axs[r, c]
        for s, col in (("S", "C0"), ("C", "C3")):
            v = np.array([res[t][s][k][0] for t in tags]) * sc; e = np.array([res[t][s][k][1] for t in tags]) * sc
            v0 = nom[s][k][0] * sc
            ax.errorbar(d, v - v0, e, fmt="o-", color=col, ms=3, lw=.8, capsize=2, label=f"{s} (nom {v0:.3g})")
            if len(d) > 2:
                p = np.polyfit(d, v - v0, 1, w=1 / np.maximum(e, 1e-9)); ax.text(.03, .9 - .1 * (s == "C"), f"{s}: slope {p[0]:+.3g}/{FAM[fam][1]}",
                                                                              transform=ax.transAxes, fontsize=7, color=col)
        ax.axhline(0, color="k", lw=.5)
        if c == 0: ax.set_ylabel("Δ " + lab)
        if r == 0: ax.set_title(f"vary {FAM[fam][0]}")
        if r == len(MET) - 1: ax.set_xlabel(f"Δ {FAM[fam][0]} [{FAM[fam][1]}]")
        ax.legend(fontsize=6, loc="lower right")
fig.suptitle("TB26 e$^+$ 20 GeV: change of SiPM image metrics w.r.t. nominal (horizrot -2.5°, vertrot 2.55°, beam on 310)")
fig.tight_layout(); fig.savefig(f"{a.o}/04_metrics_vs_delta.png"); plt.close(fig)

# 05 tower fractions of the main neighbours vs delta
fig, axs = plt.subplots(2, 4, figsize=(14, 7), sharex="col")
for c, fam in enumerate(FAM):
    tags = sorted([t for t in res if res[t]["fam"] in (fam, "nom")], key=lambda t: res[t]["delta"])
    d = np.array([res[t]["delta"] for t in tags])
    for r, s in enumerate("SC"):
        ax = axs[r, c]
        for tid, lab in NB.items():
            v = np.array([res[t][s]["tfrac"][tid] for t in tags]); e = np.array([res[t][s]["tfrac_err"][tid] for t in tags])
            v0 = nom[s]["tfrac"][tid]
            ax.errorbar(d, 100 * (v / v0 - 1), 100 * e / v0, fmt="o-", ms=3, lw=.8, capsize=2, label=f"{lab} ({100 * v0:.2g}%)")
        ax.axhline(0, color="k", lw=.5); ax.set_ylabel(f"{s}: tower fraction / nominal - 1 [%]")
        if r == 0: ax.set_title(f"vary {FAM[fam][0]}")
        if r == 1: ax.set_xlabel(f"Δ {FAM[fam][0]} [{FAM[fam][1]}]")
        if c == 0: ax.legend(fontsize=6)
fig.tight_layout(); fig.savefig(f"{a.o}/05_towers.png"); plt.close(fig)
print("written", a.o)
