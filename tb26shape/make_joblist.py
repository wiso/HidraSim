#!/usr/bin/env python3
"""Joblists for the TB26 PMT shower-shape simulations (tb26shape_*), Gaussian beam on PMT 510.

Geometry: TB26, 80 modules, build from study/hadrons-tb26 (x mirror fixed): module 510 = copy 39,
centre (-256, -13.864) mm in the calorimeter frame, 511 = (-256, +13.864), 510/511 boundary at y = 0;
module width 128 mm (510 spans x -320 .. -192), vertical pitch 27.728 mm.

Series (one tag and one iE each; job = global index in the tag, seed1 = 1000*iE + job + 1):
  yscan_v2p55        x = -256, y = 0 + {-14,-12,...,+14} mm (15 points), vertrot 2.55, sigma 1.0, div 0, 20 GeV
  yscan_v0           same, vertrot 0
  xedge              y = -13.864, x = -256 + {-70,-67.5,...,-50} and {+50,...,+70} (18 points), vertrot 2.55
  energy             (-256, -13.864), e+ 10, 20, 40, 80, 120 GeV, vertrot 2.55
  yscan_v2p55_smear  as yscan_v2p55 with impact sigma 1.0 (+) 1.5 = 1.8028 mm and divergence 0.5 mrad/plane
All with horizrot -2.5, rollrot 0. 10k events per point.

Joblist line: energy iE job nev tx ty   (tx, ty: beam target on the front face, calorimeter frame, mm)
Point table (points.tsv): p series energy tx ty sigma div vertrot horizrot job_first job_last nev_per_job njobs
"""
import argparse
import os

X510, Y510 = -256.0, -13.864
SERIES = {
    # name: (iE, vertrot, sigma, div)
    "yscan_v2p55": (3498, 2.55, 1.0, 0.0),
    "yscan_v0": (3499, 0.0, 1.0, 0.0),
    "xedge": (3500, 2.55, 1.0, 0.0),
    "energy": (3501, 2.55, 1.0, 0.0),
    "yscan_v2p55_smear": (3502, 2.55, round((1.0 ** 2 + 1.5 ** 2) ** 0.5, 4), 0.5),
}
HORIZROT = -2.5
# jobs x events per point, chosen to keep a job below ~40 min on the ICSC pods
SPLIT = {10: (20, 500), 20: (20, 500), 40: (40, 250), 80: (80, 125), 120: (100, 100)}


def points(series):
    if series.startswith("yscan"):
        return [(20, X510, float(dy)) for dy in range(-14, 15, 2)]
    if series == "xedge":
        d = [-70 + 2.5 * i for i in range(9)] + [50 + 2.5 * i for i in range(9)]
        return [(20, X510 + dx, Y510) for dx in d]
    if series == "energy":
        return [(e, X510, Y510) for e in (10, 20, 40, 80, 120)]
    raise ValueError(series)


def macro_args(series):
    ie, vr, sg, dv = SERIES[series]
    s = f"--horizrot {HORIZROT} --vertrot {vr} --beam gauss --sigma {sg:g}"
    return s + (f" --div {dv:g}" if dv else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("series", choices=list(SERIES))
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--print-args", action="store_true")
    a = ap.parse_args()
    if a.print_args:
        print(macro_args(a.series)); return
    ie, vr, sg, dv = SERIES[a.series]
    os.makedirs(a.outdir, exist_ok=True)
    g = 0
    with open(os.path.join(a.outdir, "joblist.txt"), "w") as jl, open(os.path.join(a.outdir, "points.tsv"), "w") as pt:
        pt.write("p\tseries\tenergy\ttx\tty\tsigma\tdiv\tvertrot\thorizrot\tjob_first\tjob_last\tnev_per_job\tnjobs\n")
        for p, (e, tx, ty) in enumerate(points(a.series)):
            nj, nev = SPLIT[e]
            pt.write(f"{p}\t{a.series}\t{e}\t{tx:.3f}\t{ty:.3f}\t{sg:g}\t{dv:g}\t{vr:g}\t{HORIZROT:g}\t{g}\t{g+nj-1}\t{nev}\t{nj}\n")
            for _ in range(nj):
                jl.write(f"{e} {ie} {g} {nev} {tx:.3f} {ty:.3f}\n")
                g += 1
    assert g <= 1000, "one iE per series: at most 1000 jobs"
    print(f"{a.series}: {p+1} points, {g} jobs, iE {ie}, seed1 {1000*ie+1}..{1000*ie+g}; macro args: {macro_args(a.series)}")


if __name__ == "__main__":
    main()
