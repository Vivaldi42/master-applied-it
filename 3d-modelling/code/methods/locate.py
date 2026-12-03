"""Convert asset centres from COLMAP model units to metres relative to a reference point.

Usage:   python code/methods/locate.py <colmap-run> <mark-run> <reference.csv> <out-dir>
Example: python code/methods/locate.py runs/exp090-room013-colmap-sparse runs/exp092-room013-mark \
             data/room013/reference.csv runs/exp096-room013-locate

reference.csv (points clicked in the viewer with Shift+click, distances measured with a tape):
    colmap_run,name,x,y,z,distance_m
    exp090-room013-colmap-sparse,origin,<x>,<y>,<z>,
    exp090-room013-colmap-sparse,axis,<x>,<y>,<z>,<tape distance origin to axis point in m>
    exp090-room013-colmap-sparse,<other>,<x>,<y>,<z>,<tape distance origin to this point in m>  (optional)
    x, y, z: model units of the COLMAP run. Each COLMAP run has its own units, so the rows must
    belong to <colmap-run>.

Frame in metres:
    z   up, normal of the floor. The floor is the largest plane perpendicular to the mean camera up
        direction, below the cameras (RANSAC on the sparse points).
    x   from the origin towards the axis point, parallel to the floor.
    y   z cross x (right-handed).
    origin: the origin point projected onto the floor.
    scale: mean of (tape distance / model distance) over all points with a distance.

Output:  assets.csv    asset, track, x_m, y_m, z_m (centre in metres)
         frame.json    model-to-metres transform (metres = scale * R (p - origin)), floor fit, scale per point
"""
import csv
import json
import os
import sys

import numpy as np

FLOOR_TOL = 0.01      # plane inlier distance, share of the scene size
MAX_TILT = 20         # floor normal within this angle (degrees) of the camera up direction
ITERATIONS = 2000
RNG = np.random.default_rng(0)


def quat_to_matrix(w, x, y, z):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def read_model(model_dir):
    """Return camera centres, camera up vectors (world) and 3D points."""
    centres, ups = [], []
    for line in open(os.path.join(model_dir, "images.txt")):
        v = line.split()
        if v and not line.startswith("#") and v[-1].endswith(".jpg"):
            R = quat_to_matrix(*map(float, v[1:5]))
            centres.append(-R.T @ np.array(v[5:8], float))
            ups.append(-R.T @ np.array([0, 1, 0]))  # image y points down
    points = np.array([[float(a) for a in l.split()[1:4]]
                       for l in open(os.path.join(model_dir, "points3D.txt")) if not l.startswith("#")])
    return np.array(centres), np.array(ups), points


def fit_floor(points, centres, up):
    """RANSAC plane with normal close to up and below the cameras. Returns unit normal n (pointing up) and d with n.p + d = 0."""
    scene = np.ptp(np.percentile(points, [5, 95], axis=0), axis=0).max()
    tol = FLOOR_TOL * scene
    cam_height = np.median(centres @ up)
    best = (0, None, None)
    for _ in range(ITERATIONS):
        p = points[RNG.choice(len(points), 3, replace=False)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) == 0:
            continue
        n /= np.linalg.norm(n)
        if n @ up < 0:
            n = -n
        if np.degrees(np.arccos(np.clip(n @ up, -1, 1))) > MAX_TILT:
            continue
        d = -n @ p[0]
        if -d >= cam_height:  # plane must lie below the cameras
            continue
        inliers = np.abs(points @ n + d) < tol
        if inliers.sum() > best[0]:
            best = (inliers.sum(), n, inliers)
    count, n, inliers = best
    if n is None:
        sys.exit("No floor plane found")
    # Refine with least squares on the inliers
    q = points[inliers]
    c = q.mean(axis=0)
    n = np.linalg.svd(q - c)[2][-1]
    if n @ up < 0:
        n = -n
    return n, -n @ c, int(count), tol


def main():
    colmap_run, mark_run, ref_path, out_dir = sys.argv[1:5]
    os.makedirs(out_dir)  # fails if it exists: runs are never overwritten
    run_name = os.path.basename(os.path.normpath(colmap_run))

    refs = {r["name"]: r for r in csv.DictReader(open(ref_path)) if r["colmap_run"] == run_name}
    for name in ("origin", "axis"):
        if name not in refs:
            sys.exit(f"{ref_path}: no row '{name}' for {run_name}")
    P = {k: np.array([float(r[a]) for a in "xyz"]) for k, r in refs.items()}

    centres, ups, points = read_model(os.path.join(colmap_run, "sparse", "main-txt"))
    up = ups.mean(axis=0)
    up /= np.linalg.norm(up)
    n, d, count, tol = fit_floor(points, centres, up)

    origin = P["origin"] - (n @ P["origin"] + d) * n          # origin projected onto the floor
    x = P["axis"] - origin
    x -= (x @ n) * n
    x /= np.linalg.norm(x)
    y = np.cross(n, x)
    R = np.array([x, y, n])                                    # rows: metre axes in model coordinates

    scales = {k: float(r["distance_m"]) / np.linalg.norm(P[k] - P["origin"])
              for k, r in refs.items() if k != "origin" and r["distance_m"].strip()}
    if not scales:
        sys.exit(f"{ref_path}: no tape distance")
    scale = float(np.mean(list(scales.values())))

    to_m = lambda p: scale * R @ (np.asarray(p, float) - origin)
    print(f"floor: {count} of {len(points)} points within {tol:.3f} model units, tilt to camera up "
          f"{np.degrees(np.arccos(np.clip(n @ up, -1, 1))):.1f} deg")
    print(f"scale: {scale:.4f} m per model unit " + ", ".join(f"{k} {s:.4f}" for k, s in scales.items()))
    print(f"camera height above floor (median): {np.median([to_m(c)[2] for c in centres]):.2f} m")

    with open(os.path.join(out_dir, "assets.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["asset", "track", "x_m", "y_m", "z_m"])
        for a in csv.DictReader(open(os.path.join(mark_run, "assets.csv"))):
            m = to_m([a["cx"], a["cy"], a["cz"]])
            w.writerow([a["asset"], a.get("track", ""), *m.round(3)])
            print(f"  asset {a['asset']}: x {m[0]:.2f} m, y {m[1]:.2f} m, z {m[2]:.2f} m")

    json.dump({"colmap_run": run_name, "scale": scale, "rotation": R.tolist(), "origin": origin.tolist(),
               "floor_normal": n.tolist(), "floor_d": float(d), "floor_inliers": count,
               "scale_per_point": scales}, open(os.path.join(out_dir, "frame.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
