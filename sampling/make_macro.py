#!/usr/bin/env python3
"""Write a Geant4 macro for the sampling-fraction study.

Point-like beam along +z, aimed at the centre of the calorimeter front face.
The calorimeter is placed with /tbgeo/xshift = /tbgeo/yshift = 0, so its
geometric centre (centre of the module grid, which is symmetric for the TB25
layout) sits on the z axis at z = 0.  With non-zero tilts the front face
centre moves off-axis; the beam (x0, y0) is computed so that the beam line
goes through it.

Rotation convention (DREMTubesDetectorConstruction::DefineVolumes):
    R = rotY(-horizrot) * rotX(-vertrot) * rotZ(rollrot), applied to the calorimeter.
Survey angles (G4 frame: x left seen from the beam, y up, z along the beam; right-handed
rotations): pitch = rotX angle = -vertrot, yaw = rotY angle = -horizrot, roll = rollrot.
Front-face centre in the calorimeter frame is (0, 0, -L/2), with
L = moduleZ + SiPM thickness = 2500 mm + 0.36 mm.

Usage:
    make_macro.py --energy 40 --nevents 50 --seed 17 [--horizrot 2.5 --vertrot 2.5]
                  [--particle e+] [--target face|centre --target-x 0 --target-y 0] [--beam point|square --halfx 20 --halfy 20] > job.mac
"""
import argparse
import math

CALO_LENGTH_MM = 2500.0 + 0.36


def beam_xy(horizrot_deg, vertrot_deg, target, tx=0.0, ty=0.0, rollrot_deg=0.0):
    """Return (x0, y0) in mm of the beam line.

    With target "face" the beam line goes through the point (tx, ty) of the
    front face, given in the calorimeter frame (tx = ty = 0: face centre).
    """
    if target == "centre":  # 3D centre of the calorimeter box
        return 0.0, 0.0
    r = math.radians(rollrot_deg)  # rotateZ(roll) first (calorimeter long axis)
    tx, ty = math.cos(r) * tx - math.sin(r) * ty, math.sin(r) * tx + math.cos(r) * ty
    h = math.radians(-horizrot_deg)
    v = math.radians(-vertrot_deg)
    c = CALO_LENGTH_MM / 2.0
    # p = (tx, ty, -c); CLHEP rotateX(v): y' = cos(v) y - sin(v) z, z' = sin(v) y + cos(v) z
    #                   then rotateY(h): x' = cos(h) x + sin(h) z
    y = math.cos(v) * ty + math.sin(v) * c
    z = math.sin(v) * ty - math.cos(v) * c
    x = math.cos(h) * tx + math.sin(h) * z
    return x, y


def face_z(horizrot_deg, vertrot_deg, tx=0.0, ty=0.0, rollrot_deg=0.0):
    """World z (mm) of the front-face point (tx, ty) hit by the beam line (same algebra as beam_xy)."""
    r = math.radians(rollrot_deg)
    tx, ty = math.cos(r) * tx - math.sin(r) * ty, math.sin(r) * tx + math.cos(r) * ty
    h = math.radians(-horizrot_deg)
    v = math.radians(-vertrot_deg)
    c = CALO_LENGTH_MM / 2.0
    z = math.sin(v) * ty - math.cos(v) * c
    return -math.sin(h) * tx + math.cos(h) * z


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--energy", type=float, required=True, help="GeV")
    ap.add_argument("--nevents", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--particle", default="e+")
    ap.add_argument("--horizrot", type=float, required=True, help="deg (TB26 platform -2.5: -2.34; platform 0: +0.20)")
    ap.add_argument("--vertrot", type=float, required=True, help="deg (TB26: +2.55)")
    ap.add_argument("--rollrot", type=float, default=0.0, help="deg, roll about the calorimeter axis (/tbgeo/rollrot)")
    ap.add_argument("--target", choices=["face", "centre"], default="face")
    ap.add_argument("--target-x", type=float, default=0.0, help="mm, beam-line point on the front face (calorimeter frame)")
    ap.add_argument("--target-y", type=float, default=0.0, help="mm, beam-line point on the front face (calorimeter frame)")
    ap.add_argument("--beam", choices=["point", "square", "gauss"], default="point",
                    help="point-like beam, or uniform rectangle (test-beam trigger 4x4 cm^2)")
    ap.add_argument("--halfx", type=float, default=20.0, help="mm, half side along x for --beam square")
    ap.add_argument("--halfy", type=float, default=20.0, help="mm, half side along y for --beam square")
    ap.add_argument("--sigma-x", type=float, default=6.0, help="mm, --beam gauss sigma along x")
    ap.add_argument("--sigma-y", type=float, default=8.0, help="mm, --beam gauss sigma along y")
    ap.add_argument("--pre", action="append", default=[], help="extra macro line before /run/initialize (repeatable)")
    ap.add_argument("--post", action="append", default=[], help="extra macro line after /run/initialize (repeatable)")
    ap.add_argument("--setcut", type=float, default=None, help="mm, global production cut (/run/setCut); default: 1 mm (G4VUserPhysicsList default, checked with /run/dumpCouples)")
    ap.add_argument("--regioncut", type=float, default=None,
                    help="mm, production cut only in the calorimeter region (/run/setCutForRegion Calorimeter)")
    ap.add_argument("--clad-index", type=float, default=None,
                    help="C-fibre cladding refractive index (/tbgeo/cherCladIndex; default 1.42 -> NA 0.45)")
    ap.add_argument("--air-gap", type=float, default=None,
                    help="mm, air gap between C-fibre cladding and tube (/tbgeo/cherAirGap): collects cladding light")
    ap.add_argument("--clad-att", type=float, default=None,
                    help="cm, attenuation length of cladding light (/tbgeo/cherCladAttLength; 0 = not counted)")
    ap.add_argument("--s-att", type=float, default=None,
                    help="cm, attenuation length in the S fibres (/tbgeo/sAttLength; 0 = no attenuation; default 367)")
    ap.add_argument("--c-att", type=float, default=None,
                    help="cm, attenuation length in the C fibre core (/tbgeo/cAttLength; 0 = no attenuation; default 380.9)")
    ap.add_argument("--beamline", default=None,
                    help="file with beam-line slabs, one per line: name material z thickness halfx halfy [holeradius] (mm); "
                         "z = slab centre along the beam, relative to the calorimeter front face hit by the beam line "
                         "(negative = upstream); slabs are centred on the beam line")
    ap.add_argument("--beamline-scale", type=float, default=1.0,
                    help="multiply all beam-line thicknesses (centres fixed), e.g. 2 for the material x2 check")
    ap.add_argument("--gun-z", type=float, default=-3500.0, help="mm, world z of the beam generation plane")
    ap.add_argument("--gun-z-face", type=float, default=None,
                    help="mm, beam generation plane relative to the front face along the beam (overrides --gun-z)")
    a = ap.parse_args()

    x0, y0 = beam_xy(a.horizrot, a.vertrot, a.target, a.target_x, a.target_y, a.rollrot)
    zf = face_z(a.horizrot, a.vertrot, a.target_x, a.target_y, a.rollrot)
    if a.gun_z_face is not None:
        a.gun_z = zf + a.gun_z_face
    if a.beam == "point":
        beam = f"/gps/pos/type Point\n/gps/position {x0:.3f} {y0:.3f} {a.gun_z:g} mm"
    elif a.beam == "gauss":
        beam = (f"/gps/pos/type Beam\n/gps/pos/centre {x0:.3f} {y0:.3f} {a.gun_z:g} mm\n"
                f"/gps/pos/sigma_x {a.sigma_x:g} mm\n/gps/pos/sigma_y {a.sigma_y:g} mm")
    else:  # uniform rectangle in the plane z = -3500 mm, centred on the same beam line
        beam = (f"/gps/pos/type Plane\n/gps/pos/shape Square\n/gps/pos/centre {x0:.3f} {y0:.3f} {a.gun_z:g} mm\n"
                f"/gps/pos/halfx {a.halfx:g} mm\n/gps/pos/halfy {a.halfy:g} mm")
    roll = f"/tbgeo/rollrot {a.rollrot} deg\n" if a.rollrot else ""
    cut = f"/run/setCut {a.setcut:g} mm\n" if a.setcut is not None else ""
    if a.clad_index is not None:
        roll += f"/tbgeo/cherCladIndex {a.clad_index:g}\n"
    if a.air_gap is not None:
        roll += f"/tbgeo/cherAirGap {a.air_gap:g} mm\n"
    if a.clad_att is not None:
        roll += f"/tbgeo/cherCladAttLength {a.clad_att:g} cm\n"
    if a.s_att is not None:
        roll += f"/tbgeo/sAttLength {a.s_att:g} cm\n"
    if a.c_att is not None:
        roll += f"/tbgeo/cAttLength {a.c_att:g} cm\n"
    if a.beamline:
        for line in open(a.beamline):
            line = line.split("#")[0].strip()
            if line:
                f = line.split()
                name, mat, z, t, hx, hy = f[0], f[1], float(f[2]), float(f[3]), float(f[4]), float(f[5])
                hole = float(f[6]) if len(f) > 6 else 0.0
                roll += (f"/tbgeo/beamline/addSlab {name} {mat} {zf + z:.3f} {t * a.beamline_scale:g} {hx:g} {hy:g} "
                         f"{x0:.3f} {y0:.3f} {hole:g}\n")
    regcut = f"/run/setCutForRegion Calorimeter {a.regioncut:g} mm\n" if a.regioncut is not None else ""
    roll += "".join(l + "\n" for l in a.pre)
    regcut += "".join(l + "\n" for l in a.post)
    print(f"""# Sampling-fraction study: generated by sampling/make_macro.py
# E = {a.energy} GeV, {a.particle}, {a.beam} beam on calorimeter {a.target} at ({a.target_x:g}, {a.target_y:g}) mm
/tbgeo/xshift 0 mm
/tbgeo/yshift 0 mm
/tbgeo/horizrot {a.horizrot} deg
/tbgeo/vertrot {a.vertrot} deg
{roll}{cut}/run/initialize
{regcut}/run/printProgress 10
/gps/particle {a.particle}
/gps/energy {a.energy} GeV
/gps/direction 0 0 1
{beam}
/random/setSeeds {a.seed} {a.seed * 7 + 13}
/run/beamOn {a.nevents}""")


if __name__ == "__main__":
    main()
