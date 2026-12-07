# TB26 PMT shower-shape simulations (tb26shape_*)

Request (Ruggero, 2026-12-07): simulations for the analytic model of the shower shape seen by the PMT modules
(TB2026-analysis `PMT-shower-shape-model.ipynb`): e+, Gaussian beam on PMT module 510, impact-point scans in y
across the 510/511 boundary, x scans over the 510 edges, energy scan, beam smearing/divergence.

## Geometry and conventions
- Build: this branch = `claude/project-thread-xjj9xo` 9bc23f5 (study/hadrons-tb26 57fe139: TB26 80 modules, x mirror
  fixed, SiPM 4xx = copies 28,33,38,43; plus `/tbgeo/rollrot`) + Gaussian beam in `sampling/make_macro.py`.
  Geant4 11.2.2 (LCG_106b), FTFP_BERT, default production cut (as tb26var/tb26scan).
- Module names `<col><row>` (TB convention): column = 3 - x_G4/128, row 1 at the bottom. 510 = copy 39, centre
  (-256, -13.864) mm in the calorimeter frame; 511 = (-256, +13.864); 510/511 boundary at y = 0; module 128 mm wide
  (510: x from -320, outer calorimeter edge, to -192, edge towards the SiPM column 4xx); vertical pitch 27.728 mm.
- Angles: `/tbgeo/horizrot -2.5`, `/tbgeo/vertrot 2.55` (front face lower than the back; same command values as
  tb26sym/tb26var), rollrot 0. Series yscan_v0: vertrot 0.
- Beam target = point on the front face in the calorimeter frame (make_macro `--target-x/--target-y`), gun plane
  z = -3500 mm (world), direction +z. ImpactX/ImpactY in the ntuple = straight-line impact on the front face.

## Gaussian beam (`make_macro.py --beam gauss --sigma S [--sigmax --sigmay] --div D`)
GPS `/gps/pos/type Beam` (sigma_x, sigma_y) in the gun plane and, for D > 0, `/gps/ang/type beam2d` with
sigma_x = sigma_y = D mrad and `/gps/ang/rot1 -1 0 0`, `/gps/ang/rot2 0 1 0` (GPS generates beam2d around -z: the
reference frame flips it to +z). `--sigma` is the sigma of the IMPACT POINT on the face: the gun-plane sigma is
sqrt(S^2 - (D L)^2) with L = gun plane -> face distance (2263 mm at the 510/511 boundary), i.e. a beam waist at the
calorimeter face (position and angle uncorrelated at the face).

## Series (10k events per point; one iE per series, job = global index, seed1 = 1000 iE + job + 1)
| tag | iE | points | beam |
|---|---|---|---|
| tb26shape_yscan_v2p55 | 3498 | x = -256, y = -14..+14 step 2 (15) | sigma 1.0, div 0, 20 GeV, vertrot 2.55 |
| tb26shape_yscan_v0 | 3499 | same | same, vertrot 0 |
| tb26shape_xedge | 3500 | y = -13.864, x = -256 + {-70..-50, +50..+70} step 2.5 (18) | sigma 1.0, 20 GeV |
| tb26shape_energy | 3501 | (-256, -13.864), 10/20/40/80/120 GeV | sigma 1.0 |
| tb26shape_yscan_v2p55_smear | 3502 | as yscan_v2p55 | sigma 1.0 (+) 1.5 = 1.8028 mm, div 0.5 mrad/plane |
`make_joblist.py <series> --outdir DIR` writes joblist.txt (energy iE job nev tx ty) and points.tsv.

## Running (ICSC pods, from proof-11/12)
    tb26shape/submit.sh <series> "<note>"          # registers, chmod o+w, condor_submit icsc_shape.sub
    tb26shape/close_run.sh tb26shape_<series>       # when done: re-own, hadd per energy, registry close
    source build/hidra_env.sh; python3 tb26shape/slim.py <rundir> [--xtalk]   # -> merged/<tag>_slim.root
Frozen kit copies here: icsc_job.sh, registry.py, close_run.sh (from ~/HidraSim-icsc, icsc/hadrons).
`--xtalk` (yscan series) adds C_xt05_/C_xt10_ for 508-512: mean linear optical cross-talk between vertically
adjacent C channels of column 5, C'_i = (1 - n_i k) C_i + k sum_j C_j, no photoelectron fluctuations.
