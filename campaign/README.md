# Campaign c27 (TB26, January 2027)

Code: tag `tb26-campaign-v2` (+ this folder). Nominal: horizrot -2.5, vertrot +2.55, roll 0,
FTFP_BERT_EMZ with 0.03 mm cut in the `Calorimeter` region (1 mm elsewhere), beam line from
`tb26beamline/tb26_beamline.txt` with the gun 3940 mm upstream of the face, no C air gap,
parallel monochromatic beam; e+/e-/gamma: uniform 50x50 mm square; hadrons: gaussian 6x8 mm.
Nominal impact point: border SiPM 310/311 = (0, 0) on the front face.

Generate: `python3 campaign/c27_samples.py --out <dir>` -> `<dir>/<tag>/{jobs.txt,points.tsv,macros/}`
and `<dir>/summary.tsv`. `jobs.txt`: `job_index physics_list n_events macro seed1`.
Run a job: `DREMTubes -m <macro> -t 1 -pl <physics_list>`.
`--list` prints only the summary. `tb26_towers.csv` = `/tbgeo/towermap` of the v2 binary (PMT centres).

Seeds: seed1 = 1000*iE + job + 1, one iE per (tag, point), iE 4000-4360.
`c27_em_noatt` and `c27_had_noatt` reuse the iE and the job split of `c27_e_escan` / `c27_h_pip`
(paired event by event with their first events): never merge them with the nominal samples.

Not in this campaign (no code or geometry in v2): very wide calorimeter, Birks variations, inelastic
cross-section factors, Bertini/FTF transition, max step in the fibres, fibre-only cut, Geant4 11.3.
Muons (M1-M4) are separate runs (tb26mu_*). SiPM equalisation: tb26eq_e20 is still valid (same angles).
FTFP_BERT_HP needs G4NEUTRONHPDATA (set by the LCG view).
