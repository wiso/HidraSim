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
                  [--beam gauss --sigma 1.0 [--sigmax SX --sigmay SY] --div 0.5]

Gaussian beam (--beam gauss): GPS /gps/pos/type Beam in the gun plane z = GUN_Z_MM, centred on the beam
line through the target, with Gaussian angular divergence /gps/ang/type beam2d (sigma per plane, mrad;
/gps/ang/rot1 -1 0 0, rot2 0 1 0 so that the beam2d direction, which GPS generates around -z, points to +z).
--sigma/--sigmax/--sigmay are the Gaussian sigmas of the IMPACT POINT on the front face: the position sigma
in the gun plane is sqrt(sigma^2 - (div * L)^2), L = distance gun plane -> front-face target along z, so that
the angular spread accumulated over L is included (beam waist effectively at the calorimeter face).
"""
import argparse
import math

CALO_LENGTH_MM = 2500.0 + 0.36
GUN_Z_MM = -3500.0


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
    """World z (mm) of the front-face point (tx, ty) (calorimeter frame), same rotations as beam_xy."""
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
    ap.add_argument("--horizrot", type=float, default=2.5, help="deg")
    ap.add_argument("--vertrot", type=float, default=2.5, help="deg")
    ap.add_argument("--rollrot", type=float, default=0.0, help="deg, roll about the calorimeter axis (/tbgeo/rollrot)")
    ap.add_argument("--target", choices=["face", "centre"], default="face")
    ap.add_argument("--target-x", type=float, default=0.0, help="mm, beam-line point on the front face (calorimeter frame)")
    ap.add_argument("--target-y", type=float, default=0.0, help="mm, beam-line point on the front face (calorimeter frame)")
    ap.add_argument("--beam", choices=["point", "square", "gauss"], default="point",
                    help="point-like beam, uniform rectangle (test-beam trigger 4x4 cm^2) or Gaussian beam")
    ap.add_argument("--sigma", type=float, default=1.0, help="mm, --beam gauss: impact-point sigma on the front face (x and y)")
    ap.add_argument("--sigmax", type=float, default=None, help="mm, --beam gauss: impact sigma in x (default --sigma)")
    ap.add_argument("--sigmay", type=float, default=None, help="mm, --beam gauss: impact sigma in y (default --sigma)")
    ap.add_argument("--div", type=float, default=0.0, help="mrad, --beam gauss: Gaussian angular divergence per plane (sigma)")
    ap.add_argument("--halfx", type=float, default=20.0, help="mm, half side along x for --beam square")
    ap.add_argument("--halfy", type=float, default=20.0, help="mm, half side along y for --beam square")
    ap.add_argument("--setcut", type=float, default=None, help="mm, global production cut (/run/setCut); default: physics-list default 0.7 mm")
    a = ap.parse_args()

    x0, y0 = beam_xy(a.horizrot, a.vertrot, a.target, a.target_x, a.target_y, a.rollrot)
    if a.beam == "point":
        beam = f"/gps/pos/type Point\n/gps/position {x0:.3f} {y0:.3f} -3500 mm"
    elif a.beam == "gauss":
        L = face_z(a.horizrot, a.vertrot, a.target_x, a.target_y, a.rollrot) - GUN_Z_MM
        sg = []
        for s in (a.sigmax if a.sigmax is not None else a.sigma, a.sigmay if a.sigmay is not None else a.sigma):
            s2 = s ** 2 - (a.div * 1e-3 * L) ** 2
            if s2 < 0:
                raise SystemExit(f"impact sigma {s} mm smaller than divergence {a.div} mrad x L {L:.0f} mm")
            sg.append(math.sqrt(s2))
        beam = (f"# Gaussian beam: impact sigma x/y {sg[0]:.4f}/{sg[1]:.4f} mm at the gun ->"
                f" {math.hypot(sg[0], a.div*1e-3*L):.4f}/{math.hypot(sg[1], a.div*1e-3*L):.4f} mm on the face"
                f" (L = {L:.1f} mm), divergence {a.div:g} mrad per plane\n"
                f"/gps/pos/type Beam\n/gps/pos/centre {x0:.3f} {y0:.3f} {GUN_Z_MM:g} mm\n"
                f"/gps/pos/sigma_x {sg[0]:.4f} mm\n/gps/pos/sigma_y {sg[1]:.4f} mm")
        if a.div > 0:
            beam += (f"\n/gps/ang/type beam2d\n/gps/ang/rot1 -1 0 0\n/gps/ang/rot2 0 1 0\n"
                     f"/gps/ang/sigma_x {a.div:g} mrad\n/gps/ang/sigma_y {a.div:g} mrad")
    else:  # uniform rectangle in the plane z = -3500 mm, centred on the same beam line
        beam = (f"/gps/pos/type Plane\n/gps/pos/shape Square\n/gps/pos/centre {x0:.3f} {y0:.3f} -3500 mm\n"
                f"/gps/pos/halfx {a.halfx:g} mm\n/gps/pos/halfy {a.halfy:g} mm")
    roll = f"/tbgeo/rollrot {a.rollrot} deg\n" if a.rollrot else ""
    cut = f"/run/setCut {a.setcut:g} mm\n" if a.setcut is not None else ""
    print(f"""# Sampling-fraction study: generated by sampling/make_macro.py
# E = {a.energy} GeV, {a.particle}, {a.beam} beam on calorimeter {a.target} at ({a.target_x:g}, {a.target_y:g}) mm
/tbgeo/xshift 0 mm
/tbgeo/yshift 0 mm
/tbgeo/horizrot {a.horizrot} deg
/tbgeo/vertrot {a.vertrot} deg
{roll}{cut}/run/initialize
/run/printProgress 10
/gps/particle {a.particle}
/gps/energy {a.energy} GeV
/gps/direction 0 0 1
{beam}
/random/setSeeds {a.seed} {a.seed * 7 + 13}
/run/beamOn {a.nevents}""")


if __name__ == "__main__":
    main()
