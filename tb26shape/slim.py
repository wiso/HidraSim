#!/usr/bin/env python3
"""Slim ntuple for the TB26 PMT shower-shape runs tb26shape_<series> (PyROOT RDataFrame).

Usage (proof, after `source build/hidra_env.sh`): slim.py <rundir> [--out merged/<tag>_slim.root]
Reads <rundir>/points.tsv and <rundir>/out/sf_E<E>_<job>.root. Tree "shape", one entry per event:
  configuration: Series (string), SeriesId, Point, Energy [GeV], TargetX, TargetY (beam target on the
                 front face, calorimeter frame, mm), Sigma (impact-point sigma on the face, mm, x = y),
                 Div (angular divergence sigma per plane, mrad), VertRot, HorizRot [deg]
  ImpactX, ImpactY   true straight-line impact of the primary on the front face, calorimeter frame [mm]
  VertexX, VertexY   primary vertex in the gun plane (z = -3500 mm), world frame [mm]
  S_<m>, C_<m>, E_<m>  modules 408-412 and 508-512 (same names/content as tb26scan/slim.py): PMT modules
                 S/C in p.e. (VecSPMT/VecCPMT); SiPM modules 408-411: sum of the 512 SiPM fibres (SiPM p.e.
                 scale!); E = deposited energy [MeV] (VecTowerE)
  S_tot, C_tot (PMT modules), SiPM_S_tot, SiPM_C_tot, E_tot, EnergyDepCalo
  with --xtalk (series yscan_*): C_xt05_<m>, C_xt10_<m> for the PMT modules 508-512 of column 5:
                 C'_i = (1 - n_i k) C_i + k * sum_{j = vertical neighbours of i in column 5} C_j, k = 0.05 / 0.10,
                 n_i = number of existing vertical neighbours. Mean linear optical cross-talk model only:
                 no photoelectron fluctuations of the transferred light.
Module names <col><row> (TB convention: column = 3 - x_G4/128, row 1 at the bottom); 510 = copy 39.
"""
import argparse
import csv
import glob
import os
import subprocess

MODFLAG = [-1, -1, 0, -1, -1, -1, 1, 2, 3, -1, -1, 4, 5, 6, -1, -1, 7, 8, 9, -1,
           10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29,
           30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49,
           50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69,
           -1, 70, 71, 72, -1, -1, 73, 74, 75, -1, -1, 76, 77, 78, -1, -1, -1, 79, -1, -1]
SIPM_MOD = [27, 32, 37, 42, 47, 52, 28, 33, 38, 43]   # DREMTubesGeoPar.hh TB26 (7ae4b7c)
NFIB = 512
MODULES = ["408", "409", "410", "411", "412", "508", "509", "510", "511", "512"]
XT_MODULES = ["508", "509", "510", "511", "512"]
SERIES_ID = {"yscan_v2p55": 1, "yscan_v0": 2, "xedge": 3, "energy": 4, "yscan_v2p55_smear": 5}


def cpn(name):
    col, row = int(name[0]), int(name[1:])
    return MODFLAG[5 * (row - 1) + col - 1] if 1 <= row <= 20 else -1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rundir")
    ap.add_argument("--out", default=None)
    ap.add_argument("--xtalk", action="store_true", help="add C_xt05_/C_xt10_ branches (column-5 vertical cross-talk)")
    a = ap.parse_args()
    import ROOT
    ROOT.EnableImplicitMT(8)
    tag = os.path.basename(os.path.normpath(a.rundir))
    out = a.out or os.path.join(a.rundir, "merged", f"{tag}_slim.root")
    os.makedirs(os.path.join(a.rundir, "slim"), exist_ok=True)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    parts, nev = [], {}
    for row in csv.DictReader(open(os.path.join(a.rundir, "points.tsv")), delimiter="\t"):
        p, E = int(row["p"]), row["energy"]
        files = [f for j in range(int(row["job_first"]), int(row["job_last"]) + 1)
                 for f in glob.glob(os.path.join(a.rundir, "out", f"sf_E{E}_{j}.root"))]
        if not files:
            print(f"point {p}: no files"); continue
        df = ROOT.RDataFrame("DREMTubesout", files)
        cfg = dict(Point=f"(int){p}", SeriesId=f"(int){SERIES_ID[row['series']]}", Energy=f"(double){E}",
                   TargetX=f"(double){row['tx']}", TargetY=f"(double){row['ty']}", Sigma=f"(double){row['sigma']}",
                   Div=f"(double){row['div']}", VertRot=f"(double){row['vertrot']}", HorizRot=f"(double){row['horizrot']}")
        df = df.Define("Series", f'std::string("{row["series"]}")')
        for k, v in cfg.items():
            df = df.Define(k, v)
        cols = ["Series"] + list(cfg) + ["ImpactX", "ImpactY", "VertexX", "VertexY"]
        for m in MODULES:
            cp = cpn(m)
            if cp in SIPM_MOD:
                t = SIPM_MOD.index(cp)
                df = (df.Define(f"S_{m}", f"std::accumulate(VectorSignals.begin()+{t*NFIB}, VectorSignals.begin()+{(t+1)*NFIB}, 0.)")
                        .Define(f"C_{m}", f"std::accumulate(VectorSignalsCher.begin()+{t*NFIB}, VectorSignalsCher.begin()+{(t+1)*NFIB}, 0.)"))
            else:
                df = df.Define(f"S_{m}", f"(double)VecSPMT[{cp}]").Define(f"C_{m}", f"(double)VecCPMT[{cp}]")
            df = df.Define(f"E_{m}", f"(double)VecTowerE[{cp}]")
            cols += [f"S_{m}", f"C_{m}", f"E_{m}"]
        if a.xtalk:
            for m in XT_MODULES:
                r = int(m[1:])
                nb = [cpn(f"5{rr:02d}") for rr in (r - 1, r + 1)]
                nb = [c for c in nb if c >= 0 and c not in SIPM_MOD]
                for k, lab in ((0.05, "05"), (0.10, "10")):
                    expr = f"(1. - {len(nb) * k}) * VecCPMT[{cpn(m)}]" + "".join(f" + {k} * VecCPMT[{c}]" for c in nb)
                    df = df.Define(f"C_xt{lab}_{m}", expr)
                    cols.append(f"C_xt{lab}_{m}")
        df = (df.Define("S_tot", "Sum(VecSPMT)").Define("C_tot", "Sum(VecCPMT)")
                .Define("SiPM_S_tot", "Sum(VectorSignals)").Define("SiPM_C_tot", "Sum(VectorSignalsCher)")
                .Define("E_tot", "Sum(VecTowerE)"))
        cols += ["S_tot", "C_tot", "SiPM_S_tot", "SiPM_C_tot", "E_tot", "EnergyDepCalo"]
        f = os.path.join(a.rundir, "slim", f"shape_p{p:03d}.root")
        df.Snapshot("shape", f, cols)
        n = ROOT.RDataFrame("shape", f).Count().GetValue()
        nev[p] = (n, int(row["nev_per_job"]) * int(row["njobs"]), len(files), int(row["njobs"]))
        parts.append(f)
    subprocess.run(["hadd", "-f", out] + parts, check=True, stdout=subprocess.DEVNULL)
    print(f"wrote {out} from {len(parts)} points")
    for p, (n, exp, nf, nj) in nev.items():
        print(f"  point {p}: {n} events (expected {exp}), {nf}/{nj} job files" + ("" if n == exp else "  <-- MISSING"))


if __name__ == "__main__":
    main()
