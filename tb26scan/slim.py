#!/usr/bin/env python3
"""Slim ntuple for the TB26 impact-point scan (PyROOT RDataFrame).

Usage: slim.py <rundir> [--out merged/<tag>_slim.root]
Reads <rundir>/grid.tsv and <rundir>/out/sf_E<E>_<job>.root; one slim file per grid point in
<rundir>/slim/, then hadd into the output. Tree "scan", one entry per event:
  GridP, GridIX, GridIY, TargetX, TargetY   grid cell (centre on the front face, calo frame, mm)
  ImpactX, ImpactY   true straight-line impact of the primary on the front face, calo frame [mm]
  VertexX, VertexY   primary vertex in the gun plane (z = -3500 mm), world frame [mm]
  S_<m>, C_<m>, E_<m>  for the modules around the scanned one: PMT modules S/C in p.e. (VecSPMT/VecCPMT);
                       SiPM modules S/C = sum of the 512 SiPM fibres in p.e. (VectorSignals/Cher, SiPM scale!);
                       E = energy deposited in the module [MeV] (VecTowerE)
  S_tot, C_tot (PMT modules only), SiPM_S_tot, SiPM_C_tot, E_tot, EnergyDepCalo
Module names <col><row> (TB convention, column = 3 - x_G4/128, row 1 at the bottom).
"""
import argparse
import csv
import glob
import os
import subprocess

from make_joblist import MODFLAG

SIPM_MOD = [27, 32, 37, 42, 47, 52, 28, 33, 38, 43]   # DREMTubesGeoPar.hh TB26 (7ae4b7c)
NFIB = 512


def modules_around(name, dcol=1, drow=2):
    col, row = int(name[0]), int(name[1:])
    out = []
    for c in range(col - dcol, col + dcol + 1):
        for r in range(row - drow, row + drow + 1):
            if 1 <= c <= 5 and 1 <= r <= 20 and MODFLAG[5 * (r - 1) + c - 1] >= 0:
                out.append(f"{c}{r:02d}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rundir")
    ap.add_argument("--module", default="510")
    ap.add_argument("--energy", default="20")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    import ROOT
    ROOT.EnableImplicitMT(4)
    tag = os.path.basename(os.path.normpath(a.rundir))
    out = a.out or os.path.join(a.rundir, "merged", f"{tag}_slim.root")
    os.makedirs(os.path.join(a.rundir, "slim"), exist_ok=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    mods = modules_around(a.module)
    print("modules:", mods)
    parts = []
    for row in csv.DictReader(open(os.path.join(a.rundir, "grid.tsv")), delimiter="\t"):
        p = int(row["p"])
        files = [f for j in range(int(row["job_first"]), int(row["job_last"]) + 1)
                 for f in glob.glob(os.path.join(a.rundir, "out", f"sf_E{a.energy}_{j}.root"))]
        if not files:
            print(f"point {p}: no files"); continue
        df = ROOT.RDataFrame("DREMTubesout", files)
        df = (df.Define("GridP", f"(int){p}").Define("GridIX", f"(int){row['ix']}").Define("GridIY", f"(int){row['iy']}")
                .Define("TargetX", f"(double){row['tx']}").Define("TargetY", f"(double){row['ty']}"))
        cols = ["GridP", "GridIX", "GridIY", "TargetX", "TargetY", "ImpactX", "ImpactY", "VertexX", "VertexY"]
        for m in mods:
            col, r = int(m[0]), int(m[1:])
            cp = MODFLAG[5 * (r - 1) + col - 1]
            if cp in SIPM_MOD:
                t = SIPM_MOD.index(cp)
                df = (df.Define(f"S_{m}", f"std::accumulate(VectorSignals.begin()+{t*NFIB}, VectorSignals.begin()+{(t+1)*NFIB}, 0.)")
                        .Define(f"C_{m}", f"std::accumulate(VectorSignalsCher.begin()+{t*NFIB}, VectorSignalsCher.begin()+{(t+1)*NFIB}, 0.)"))
            else:
                df = df.Define(f"S_{m}", f"VecSPMT[{cp}]").Define(f"C_{m}", f"VecCPMT[{cp}]")
            df = df.Define(f"E_{m}", f"VecTowerE[{cp}]")
            cols += [f"S_{m}", f"C_{m}", f"E_{m}"]
        df = (df.Define("S_tot", "Sum(VecSPMT)").Define("C_tot", "Sum(VecCPMT)")
                .Define("SiPM_S_tot", "Sum(VectorSignals)").Define("SiPM_C_tot", "Sum(VectorSignalsCher)")
                .Define("E_tot", "Sum(VecTowerE)"))
        cols += ["S_tot", "C_tot", "SiPM_S_tot", "SiPM_C_tot", "E_tot", "EnergyDepCalo"]
        f = os.path.join(a.rundir, "slim", f"scan_p{p:03d}.root")
        df.Snapshot("scan", f, cols)
        parts.append(f)
    subprocess.run(["hadd", "-f", out] + parts, check=True, stdout=subprocess.DEVNULL)
    print(f"wrote {out} from {len(parts)} grid points")


if __name__ == "__main__":
    main()
