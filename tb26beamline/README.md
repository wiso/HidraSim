# TB26 SiPM-310 variations (points 3-5), 2026-12-18

Common: e+ 20 GeV, square 50x50 mm on SiPM 310 (target 0,-13.864), horizrot -2.5, vertrot 2.55, 10k events,
same output as tb26g80sipm_310_vt2p55 plus two scalar columns BLVetoE / BLTrigE (MeV in BL_Veto*, BL_T*_scint).

| tag suffix | make_macro / binary options |
|---|---|
| ref        | none (reference with this binary) |
| bl         | --beamline tb26beamline/tb26_beamline.txt --gun-z-face -3940 |
| bl_x2      | same + --beamline-scale 2 |
| emz_cut0p03| -pl FTFP_BERT_EMZ, --regioncut 0.03 |
| emz_cut0p01| -pl FTFP_BERT_EMZ, --regioncut 0.01 (3k events) |
| na0p51     | --clad-index 1.40 |
| clad0      | --air-gap 0.05, /tbgeo/cherCladAttLength 0 (gap only, cladding light not counted) |
| clad10/30/100 | --air-gap 0.05, --clad-att 10/30/100 cm (core, clad, core-in-clad in separate vectors) |

Beam-line z is relative to the calorimeter front face hit by the beam line; see tb26_beamline.txt for the assumptions.

## C-light classes (with --air-gap > 0)

- VectorSignalsCher / VecCPMT: light produced in the core and trapped at core/cladding (as before)
- VectorSignalsCherClad / VecCPMTClad: light produced in the cladding (cladding attenuation length)
- VectorSignalsCherCoreClad / VecCPMTCoreClad: core light outside the core NA, trapped at cladding/air (cladding attenuation length)
Total C = sum of the three; without the gap the two new vectors are zero.

## Tracker truth (from commit after e4499c9)

TR1X/Y, TR2X/Y, TR3X/Y: primary (track 1) position at the entry of BL_TR<k>_SiX, world frame (mm); TR3DirX/Y: its
direction cosines there; NChTR3: charged tracks entering TR3_SiX. -9999 = not crossed (or no beam line).
The tracker planes are centred on the beam line (gps centre x0, y0), so subtract it to get tracker-local coordinates.

## Combined samples (2026-12-19)

comb_vt2p68 (20k), comb_vt2p55 (20k), comb_vt2p55_nobl (10k, no beam line, gun at -3500 like ref), comb_vt2p68_e100 (10k, 100 GeV):
-pl FTFP_BERT_EMZ --regioncut 0.03 --air-gap 0.05 --clad-att 0 [--beamline tb26_beamline.txt --gun-z-face -3940] --vertrot 2.68|2.55
