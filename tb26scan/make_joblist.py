#!/usr/bin/env python3
"""Joblist and grid table for the TB26 impact-point scan on a PMT module (default 510).

Grid in the calorimeter frame (front face, mm): module centre +- (half module + half pitch)
in x and y. Each grid point is the centre of a cell; the beam is uniform over the cell
(halfx = step_x/2, halfy = step_y/2) so that the union of the cells covers the scanned area
uniformly and ImpactX/ImpactY can be re-binned freely.

Seeds: one iE (base) for the whole scan, job = global index g = npj*p + k (p grid point,
k job of the point), seed1 = 1000*iE + g + 1: unique, and it uses the iE block
base .. base + (njobs-1)//1000.

Joblist line: energy iE job nev tx ty   (tx, ty = cell centre on the front face, calo frame).
Grid table (grid.tsv): p ix iy tx ty job_first job_last.
"""
import argparse

MODFLAG = [-1, -1, 0, -1, -1, -1, 1, 2, 3, -1, -1, 4, 5, 6, -1, -1, 7, 8, 9, -1,
           10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29,
           30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49,
           50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69,
           -1, 70, 71, 72, -1, -1, 73, 74, 75, -1, -1, 76, 77, 78, -1, -1, -1, 79, -1, -1]
PITCH_X, PITCH_Y = 128.0, 27.728


def module_centre(name):
    """TB name <col><row> -> (copy number, x, y). Column = 3 - x_G4/128 (fixed mirror, 7ae4b7c)."""
    col, row = int(name[0]), int(name[1:])
    c, r = col - 1, row - 1
    return MODFLAG[5 * r + c], -PITCH_X * (c - 2), PITCH_Y * (r - 9.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", default="510")
    ap.add_argument("--nx", type=int, default=9)
    ap.add_argument("--ny", type=int, default=17)
    ap.add_argument("--energy", default="20")
    ap.add_argument("--ie", type=int, required=True)
    ap.add_argument("--jobs-per-point", type=int, default=20)
    ap.add_argument("--nev", type=int, default=500)
    ap.add_argument("--joblist", required=True)
    ap.add_argument("--grid", required=True)
    a = ap.parse_args()
    cpn, x0, y0 = module_centre(a.module)
    hx, hy = PITCH_X, PITCH_Y  # half module + half pitch = one pitch
    sx, sy = 2 * hx / (a.nx - 1), 2 * hy / (a.ny - 1)
    print(f"module {a.module}: copy {cpn}, centre ({x0:.3f}, {y0:.3f}) mm; grid {a.nx}x{a.ny}, "
          f"step {sx:.3f} x {sy:.3f} mm, cell beam halfx {sx/2:.3f} halfy {sy/2:.3f}")
    g = 0
    with open(a.joblist, "w") as jl, open(a.grid, "w") as gt:
        gt.write("p\tix\tiy\ttx\tty\tjob_first\tjob_last\n")
        p = 0
        for iy in range(a.ny):
            for ix in range(a.nx):
                tx, ty = x0 - hx + ix * sx, y0 - hy + iy * sy
                gt.write(f"{p}\t{ix}\t{iy}\t{tx:.3f}\t{ty:.3f}\t{g}\t{g + a.jobs_per_point - 1}\n")
                for _ in range(a.jobs_per_point):
                    jl.write(f"{a.energy} {a.ie} {g} {a.nev} {tx:.3f} {ty:.3f}\n")
                    g += 1
                p += 1
    print(f"{p} points, {g} jobs, {g * a.nev} events; seed1 {1000*a.ie+1}..{1000*a.ie+g}, "
          f"iE block {a.ie}..{a.ie + (g - 1)//1000}; halfx={sx/2:.3f} halfy={sy/2:.3f}")


if __name__ == "__main__":
    main()
