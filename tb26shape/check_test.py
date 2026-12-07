#!/usr/bin/env python3
"""Quick check of a test output: impact mean/RMS, direction, module with the largest S/C."""
import sys
import ROOT
from slim import MODFLAG
NAME = {}
for i, c in enumerate(MODFLAG):
    if c >= 0:
        NAME[c] = f"{i % 5 + 1}{i // 5 + 1:02d}"
for f in sys.argv[1:]:
    df = ROOT.RDataFrame("DREMTubesout", f)
    n = df.Count().GetValue()
    s = {v: (df.Mean(v).GetValue(), df.StdDev(v).GetValue()) for v in ("ImpactX", "ImpactY", "VertexX", "VertexY", "EnergyDepCalo")}
    vs = df.Take["ROOT::VecOps::RVec<double>"]("VecSPMT").GetValue()
    vc = df.Take["ROOT::VecOps::RVec<double>"]("VecCPMT").GetValue()
    import numpy as np
    S = np.array([list(v) for v in vs]).mean(0); C = np.array([list(v) for v in vc]).mean(0)
    top = np.argsort(S)[::-1][:4]
    print(f"{f}: {n} ev; " + "; ".join(f"{k} {m:.3f} +- {r:.3f}" for k, (m, r) in s.items()))
    print("   largest mean S: " + ", ".join(f"{NAME[i]}(cp{i}) S={S[i]:.0f} C={C[i]:.0f}" for i in top))
