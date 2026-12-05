# TB26 impact-point scan on PMT module 510 (e+ 20 GeV, survey geometry)

Request (Ruggero, 2026-12-05): TB26, e+ 20 GeV, survey angles pitch -2.55 deg, yaw -0.12 deg,
roll +0.22 deg; 2D grid of impact points covering module 510 plus half a pitch beyond its edges,
~10k events per point; slim ntuple with S and C of the hit module and its neighbours (above/below)
and the true beam position.

## Geometry
- Build from branch `claude/project-thread-xjj9xo` = `study/hadrons-tb26` (57fe139: TB26 80 modules,
  x mirror fixed, SiPM 4xx = copies 28,33,38,43) + `/tbgeo/rollrot`.
- Rotation of the calorimeter: R = rotY(-horizrot) rotX(-vertrot) rotZ(rollrot).
- Survey angles are taken as right-handed rotations in the Geant4 frame (x left as seen from the
  beam, y up, z along the beam): pitch = rotX, yaw = rotY, roll = rotZ. Check: pitch -2.55 deg
  gives the front face lower than the back, as known for TB26 (= the vertrot +2.55 used so far).
  Hence: `--vertrot 2.55 --horizrot 0.12 --rollrot 0.22`.
  Yaw -0.12 deg (back face slightly to the right seen from the beam) replaces the platform
  -2.5 deg used in tb26var/had26.
- Module 510 = copy 39, centre (-256, -13.864) mm in the calorimeter frame (column 5 is the outer
  column, x edge at -320 mm). Neighbours: 509/511 below/above, 508/512, column 4: 408-411 SiPM
  (copies 28,33,38,43; S/C = sum of the 512 fibres, SiPM p.e. scale), 412 PMT.

## Grid
`make_joblist.py`: 9 x 17 cells, x in -256 +- 128 mm (step 32), y in -13.864 +- 27.728 mm
(step 3.466 = pitch/8). In each cell the beam is uniform over the cell (halfx 16, halfy 1.733 mm),
so the scanned area is covered uniformly and ImpactX/Y can be re-binned. 10k events per cell
(20 jobs x 500), 153 cells, 1.53M events. Seeds: iE 3492, job = global index 0..3059,
seed1 = 1000*iE + job + 1 (iE block 3492-3495).

## Running (ICSC, from proof-11/12)
    python3 make_joblist.py --ie 3492 --joblist joblist.txt --grid grid.tsv
    MACRO_ARGS="--horizrot 0.12 --vertrot 2.55 --rollrot 0.22 --beam square --halfx 16 --halfy 1.733"
Submit with `scan.sub` (registry entry via ~/HidraSim-icsc/condor/registry.py), close with
close_run.sh (hadd of the full ntuple), then `slim.py <rundir>` -> merged/<tag>_slim.root.
