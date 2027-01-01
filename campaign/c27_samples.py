#!/usr/bin/env python3
"""TB26 simulation campaign c27 (January 2027): sample definitions and job generator.

Writes, for every sample (tag), <out>/<tag>/macros/job_NNNN.mac and <out>/<tag>/jobs.txt
(one line per job: job_index physics_list n_events macro_path seed1), plus <out>/summary.tsv
with the estimated CPU cost.  Macros are produced with sampling/make_macro.py.

Nominal configuration (decided with Ruggero, 2026-12-31 / 2027-01-01):
  horizrot -2.5, vertrot +2.55, rollrot 0 (as in the runs so far); FTFP_BERT_EMZ with a
  0.03 mm cut in the "Calorimeter" region (1 mm elsewhere); beam-line material from
  tb26beamline/tb26_beamline.txt with the gun 3940 mm upstream of the face; parallel,
  monochromatic beam; no C-fibre air gap; e+/e-/gamma/mu: uniform 50x50 mm square,
  hadrons: gaussian spot sigma 6 x 8 mm (data profiles, T1*T2 selection is offline).
Nominal impact point: border between SiPM 310 and 311 = (0, 0) on the front face.

Seeds: seed1 = 1000*iE + job + 1, one iE per (tag, point); iE from --ie0 (default 4000).
Paired samples (no attenuation) reuse the iE and the job split of their nominal partner:
never merge them with it.

Usage: python3 campaign/c27_samples.py --out DIR [--towers towers.csv] [--ie0 4000]
       [--only TAG ...] [--list]
"""
import argparse
import csv
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MAKE_MACRO = os.path.join(REPO, "sampling", "make_macro.py")
BEAMLINE = os.path.join(REPO, "tb26beamline", "tb26_beamline.txt")

H, V, R = -2.5, 2.55, 0.0
PL = "FTFP_BERT_EMZ"
JOB_SECONDS = 7200.0          # target wall time per job on the ICSC pods

# points on the front face, calorimeter frame (mm)
C0 = (0.0, 0.0)               # border SiPM 310/311 (nominal)
S310 = (0.0, -13.864)
P510 = (-256.0, -13.864)
B510 = (-256.0, 0.0)
P511 = (-256.0, 13.864)

HAD_E = [10, 20, 30, 40, 60, 80, 100, 120, 150, 200]
EM_E = [6, 10, 20, 40, 60, 80, 100, 120, 160, 200, 300]


def cost_per_event(particle, energy, pl):
    """Seconds per event on the ICSC pods (measured in December with FTFP_BERT 1 mm,
    scaled by a guessed EMZ + 0.03 mm factor: to be replaced by the test jobs)."""
    emz = "EMZ" in pl
    if particle in ("e+", "e-", "gamma"):
        return 0.225 * energy * (1.5 if emz else 1.0)
    if particle in ("mu+", "mu-"):
        return 1.0
    return 0.2 * energy * (1.2 if emz else 1.0)


def base(**kw):
    d = dict(particle="e+", pl=PL, h=H, v=V, r=R, beam="square", half=25.0,
             regioncut=0.03, beamline=True, extra=[])
    d.update(kw)
    return d


def samples(towers):
    """List of (tag, list of points); a point = dict(energy, nevents, target, opts...)."""
    S = []

    def add(tag, pts, pair=None):
        S.append(dict(tag=tag, points=pts, pair=pair))

    # ---- A. electromagnetic, nominal
    add("c27_e_escan", [base(energy=e, n=40000, target=C0) for e in EM_E])
    tmpl = []
    for pt in (C0, S310, P510, B510, P511):
        tmpl.append(base(energy=20, n=20000, target=pt))
    add("c27_e_tmpl", tmpl)
    add("c27_e_tmpl_gap", [dict(p, extra=["--air-gap", "0.05", "--clad-att", "0"]) for p in tmpl])
    pmt = []
    if towers:
        grid = {(int(t["global_row"]), int(t["global_col"])) for t in towers}
        for t in towers:
            if t["readout"] != "PMT":
                continue
            r, c = int(t["global_row"]), int(t["global_col"])
            edge = any((r + dr, c + dc) not in grid for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            p = base(energy=20, n=20000 if edge else 10000, target=(float(t["x"]), float(t["y"])), half=20.0)
            p["label"] = f"tower{int(t['tower_id'])}{'_edge' if edge else ''}"
            pmt.append(p)
    add("c27_e_eqpmt", pmt)
    grid510 = []
    for ix in range(2, 9):                 # cells inside the calorimeter (ix 0,1 are outside)
        for iy in range(17):
            cx = -256.0 + (ix - 4) * 32.0
            cy = -13.864 + (iy - 8) * 3.466
            p = base(energy=20, n=5000, target=(cx, cy))
            p["halfx"], p["halfy"] = 16.0, 1.733
            p["label"] = f"ix{ix}_iy{iy}"
            grid510.append(p)
    add("c27_e_scan510", grid510)
    add("c27_e_escan510", [base(energy=e, n=20000, target=P510) for e in (10, 20, 40, 80, 120)])

    # ---- B. hadrons, nominal
    for part, n in (("pi+", 20000), ("proton", 20000), ("pi-", 20000), ("kaon+", 20000)):
        name = {"pi+": "pip", "proton": "p", "pi-": "pim", "kaon+": "kp"}[part]
        add(f"c27_h_{name}", [base(particle=part, energy=e, n=n, target=C0, beam="gauss") for e in HAD_E])
    for e in (80, 40):
        add(f"c27_h_pip{e}scan", [base(particle="pi+", energy=e, n=20000, target=(float(x), 5.0), beam="gauss")
                                  for x in range(30, 301, 30)])

    # ---- D. systematics on c27_e_tmpl at C0
    t0 = base(energy=20, n=20000, target=C0)
    variants = {
        "ang_survey": dict(h=-2.34, v=2.55, r=0.22),
        "ang_sipmfit": dict(h=-2.69, v=2.82),
        "nobl": dict(beamline=False),
        "bl_x2": dict(extra=["--beamline-scale", "2"]),
        "ftfpbert1mm": dict(pl="FTFP_BERT", regioncut=None),
        "gap": dict(extra=["--air-gap", "0.05", "--clad-att", "0"]),
        "na0p51": dict(extra=["--clad-index", "1.40"]),
    }
    add("c27_sys_e20", [dict(t0, **v, label=k) for k, v in variants.items()])
    ang = []
    for d in (-0.2, -0.1, 0.1, 0.2):
        ang.append(dict(t0, h=H + d, label=f"h{d:+.1f}"))
        ang.append(dict(t0, v=V + d, label=f"v{d:+.1f}"))
    add("c27_sys_angscan", ang)
    optc = []
    for pt, lab in ((P510, "510"), (S310, "310")):
        optc.append(dict(t0, target=pt, n=10000, extra=["--clad-index", "1.40"], label=f"na0p51_{lab}"))
        optc.append(dict(t0, target=pt, n=10000, extra=["--air-gap", "0.05", "--clad-att", "30"], label=f"clad30_{lab}"))
    add("c27_sys_optC", optc)
    hphys = []
    for pl in ("FTFP_BERT", "QGSP_BERT_EMZ"):
        for part in ("pi+", "proton"):
            for e in (20, 60, 120):
                hphys.append(base(particle=part, energy=e, n=20000, target=C0, beam="gauss", pl=pl,
                                  regioncut=None if pl == "FTFP_BERT" else 0.03, label=f"{pl}_{part}"))
    add("c27_sys_hphys", hphys)

    # ---- E. other species
    add("c27_e_species", [base(particle=p, energy=20, n=20000, target=C0) for p in ("e-", "gamma")])

    # ---- F. EM physics and Geant4 parameters (e+ at C0, 3 and 20 GeV 20k, 200 GeV 5k)
    def emset(**kw):
        return [dict(base(energy=e, n=n, target=C0), **kw) for e, n in ((3, 20000), (20, 20000), (200, 5000))]
    for c in (1.0, 0.3, 0.1, 0.01, 0.001):
        add(f"c27_em_cut{str(c).replace('.', 'p')}", emset(regioncut=c))
    for pl in ("FTFP_BERT", "FTFP_BERT_EMY", "FTFP_BERT_EMV"):
        add(f"c27_em_{pl.lower()}", emset(pl=pl, regioncut=None if pl == "FTFP_BERT" else 0.03))
    add("c27_em_msc_dtb", emset(extra=["--pre", "/process/msc/StepLimit UseDistanceToBoundary"]))
    for rf in ("0.04", "0.01"):
        add(f"c27_em_msc_rf{rf.replace('.', 'p')}", emset(extra=["--pre", f"/process/msc/RangeFactor {rf}"]))
    # no attenuation, paired with c27_e_escan (same iE, same job split, first 10k events)
    add("c27_em_noatt", [base(energy=e, n=10000, target=C0, extra=["--s-att", "0", "--c-att", "0"]) for e in EM_E],
        pair="c27_e_escan")

    # ---- G. hadronic physics (pi+ at C0, 10/20/60/120 GeV, 20k)
    for pl in ("FTFP_BERT_ATL_EMZ", "QBBC_EMZ", "FTFP_INCLXX_EMZ", "QGSP_BIC_EMZ", "FTFP_BERT_HP_EMZ"):
        add(f"c27_had_{pl.lower().replace('_emz', '')}",
            [base(particle="pi+", energy=e, n=20000, target=C0, beam="gauss", pl=pl) for e in (10, 20, 60, 120)])
    add("c27_had_noatt", [base(particle="pi+", energy=e, n=10000, target=C0, beam="gauss",
                               extra=["--s-att", "0", "--c-att", "0"]) for e in HAD_E], pair="c27_h_pip")
    return S


def macro_args(p, seed, nev):
    a = [sys.executable, MAKE_MACRO, "--energy", str(p["energy"]), "--nevents", str(nev), "--seed", str(seed),
         "--particle", p["particle"], "--horizrot", f"{p['h']:g}", "--vertrot", f"{p['v']:g}",
         "--rollrot", f"{p['r']:g}", "--target", "face", "--target-x", f"{p['target'][0]:g}",
         "--target-y", f"{p['target'][1]:g}", "--beam", p["beam"]]
    if p["beam"] == "square":
        a += ["--halfx", f"{p.get('halfx', p['half']):g}", "--halfy", f"{p.get('halfy', p['half']):g}"]
    if p["regioncut"] is not None:
        a += ["--regioncut", f"{p['regioncut']:g}"]
    if p["beamline"]:
        a += ["--beamline", BEAMLINE, "--gun-z-face", "-3940"]
    a += p["extra"]
    return a


def split(p):
    c = cost_per_event(p["particle"], p["energy"], p["pl"])
    njobs = max(1, math.ceil(p["n"] * c / JOB_SECONDS))
    nev = math.ceil(p["n"] / njobs)
    return njobs, nev, c


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--towers", default=os.path.join(HERE, "tb26_towers.csv"))
    ap.add_argument("--ie0", type=int, default=4000)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--list", action="store_true", help="only print the summary")
    a = ap.parse_args()
    towers = list(csv.DictReader(open(a.towers))) if os.path.exists(a.towers) else []
    S = samples(towers)
    ie = a.ie0
    ie_of = {}
    rows = []
    for s in S:
        first = ie
        pts = []
        for k, p in enumerate(s["points"]):
            if s["pair"]:
                ie_p = ie_of[s["pair"]][k]
                # same job split as the partner: events per job of the partner
                partner = next(x for x in S if x["tag"] == s["pair"])["points"][k]
                _, nev, c = split(partner)
                njobs = math.ceil(p["n"] / nev)
            else:
                ie_p = ie
                ie += 1
                njobs, nev, c = split(p)
            pts.append((ie_p, njobs, nev, c))
        ie_of[s["tag"]] = [x[0] for x in pts]
        nev_tot = sum(p["n"] for p in s["points"])
        cpu = sum(p["n"] * x[3] for p, x in zip(s["points"], pts)) / 3600.
        njobs_tot = sum(x[1] for x in pts)
        rows.append((s["tag"], len(s["points"]), nev_tot, njobs_tot, cpu,
                     f"{min(x[0] for x in pts)}-{max(x[0] for x in pts)}", s["pair"] or ""))
        if a.list or (a.only and s["tag"] not in a.only):
            continue
        d = os.path.join(a.out, s["tag"])
        os.makedirs(os.path.join(d, "macros"), exist_ok=True)
        g = 0
        with open(os.path.join(d, "jobs.txt"), "w") as jf, open(os.path.join(d, "points.tsv"), "w") as pf:
            pf.write("point\tlabel\tparticle\tenergy\tn\ttarget_x\ttarget_y\tphysics_list\tiE\tnjobs\tnev_per_job\textra\n")
            for k, (p, (ie_p, njobs, nev, c)) in enumerate(zip(s["points"], pts)):
                pf.write(f"{k}\t{p.get('label', '')}\t{p['particle']}\t{p['energy']}\t{p['n']}\t{p['target'][0]:g}\t"
                         f"{p['target'][1]:g}\t{p['pl']}\t{ie_p}\t{njobs}\t{nev}\t{' '.join(p['extra'])}\n")
                left = p["n"]
                for j in range(njobs):
                    n = min(nev, left)
                    left -= n
                    seed = 1000 * ie_p + j + 1
                    mac = os.path.join("macros", f"job_{g:05d}.mac")
                    txt = subprocess.run(macro_args(p, seed, n), check=True, capture_output=True, text=True).stdout
                    open(os.path.join(d, mac), "w").write(txt)
                    jf.write(f"{g} {p['pl']} {n} {mac} {seed}\n")
                    g += 1
    tot = sum(r[4] for r in rows)
    with (open(os.path.join(a.out, "summary.tsv"), "w") if not a.list else sys.stdout) as f:
        f.write("tag\tpoints\tevents\tjobs\tcpu_h\tiE\tpaired_with\n")
        for r in rows:
            f.write(f"{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]:.0f}\t{r[5]}\t{r[6]}\n")
        f.write(f"TOTAL\t\t{sum(r[2] for r in rows)}\t{sum(r[3] for r in rows)}\t{tot:.0f}\t{a.ie0}-{ie - 1}\t\n")


if __name__ == "__main__":
    main()
