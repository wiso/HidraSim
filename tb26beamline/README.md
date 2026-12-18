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
