"""Abstract room model, step 1: room shell (floor, ceiling, walls) from a COLMAP run.

Usage (conda env "moge"):
    python code/methods/layout_shell.py <colmap-run> [--every 4]
Example:
    python code/methods/layout_shell.py runs/exp097-room001-colmap-sparse

Steps:
  1. Camera poses and intrinsics from the COLMAP text model: sparse/main-txt (phone, colmap_sparse.sh)
     or sparse/0-txt with the perspective views in images/ (360° video, pano_sfm.py).
  2. Metric depth per frame with MoGe-2 (Ruicheng/moge-2-vitl-normal, revision cb0e8bbd, MIT;
     the weights are CC BY-NC-SA 4.0 since 11-12-2026, decision 92) on undistorted frames.
  3. Scale: per frame, median of COLMAP depth / MoGe depth over the COLMAP points seen in it
     (brings each depth map into COLMAP units). The median over all frames converts to metres.
  4. Fusion: back-projection of every frame, 2 cm voxel grid, outlier removal.
  5. Up direction: normal of the largest plane below the cameras (floor), started from the mean
     camera up. Floor and ceiling: strongest peaks of the point height histogram.
Walls: next step, code/methods/layout_outline.py <this run>.

Output: runs/exp<NNN>-<room>-layout-shell/
  dense.ply     fused point cloud in metres (z up, floor at z = 0)
  room.json     floor height, ceiling height, camera path
  shell.png     top view and side view of the points
  timing.csv    step,seconds
"""
import argparse
import json
import re
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np
import open3d as o3d
import torch

ROOT = Path(__file__).resolve().parents[2]  # 3d-modelling


def qvec2rot(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def read_model(txt):
    cam = [l.split() for l in open(txt / "cameras.txt") if not l.startswith("#")][0]
    model, w, h = cam[1], int(cam[2]), int(cam[3])
    if model == "SIMPLE_RADIAL":  # phone video (colmap_sparse.sh)
        f, cx, cy, k1 = map(float, cam[4:8])
    elif model == "SIMPLE_PINHOLE":  # perspective views of a 360° video (pano_sfm.py)
        f, cx, cy = map(float, cam[4:7])
        k1 = 0.0
    else:
        raise ValueError(f"camera model {model} not supported")
    pts = {}
    for l in open(txt / "points3D.txt"):
        if l.startswith("#"):
            continue
        v = l.split()
        pts[int(v[0])] = np.array([float(x) for x in v[1:4]])
    lines = [l for l in open(txt / "images.txt") if not l.startswith("#")]
    images = []
    for head, obs in zip(lines[0::2], lines[1::2]):
        v = head.split()
        o = np.array(obs.split(), dtype=float).reshape(-1, 3)
        o = o[o[:, 2] >= 0]
        images.append({"name": v[9], "R": qvec2rot([float(x) for x in v[1:5]]),
                       "t": np.array([float(x) for x in v[5:8]]),
                       "uv": o[:, :2], "pid": o[:, 2].astype(int)})
    images.sort(key=lambda d: d["name"])
    return (w, h, f, cx, cy, k1), pts, images


def next_run(room):
    nums = [int(m.group(1)) for p in (ROOT / "runs").iterdir() if (m := re.match(r"exp(\d{3})", p.name))]
    run = ROOT / "runs" / f"exp{max(nums, default=0) + 1:03d}-{room}-layout-shell"
    run.mkdir()
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("colmap_run", type=Path)
    ap.add_argument("--every", type=int, default=4, help="use every n-th registered frame")
    ap.add_argument("--out", type=Path, help="output folder for tests (default: next run folder)")
    a = ap.parse_args()
    src = a.colmap_run.resolve()
    room = re.match(r"exp\d{3}-(.+?)-(colmap-sparse|pano-sfm)$", src.name).group(1)
    model_dir = src / "sparse/main-txt" if (src / "sparse/main-txt").exists() else src / "sparse/0-txt"
    image_dir = src / "frames" if (src / "frames").exists() else src / "images"
    run = a.out or next_run(room)
    run.mkdir(parents=True, exist_ok=True)
    print("Run:", run)
    timing = {}

    t0 = time.time()
    (w, h, f, cx, cy, k1), pts, images = read_model(model_dir)
    images = images[::a.every]
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]])
    dist = np.array([k1, 0, 0, 0])
    mapx, mapy = cv2.initUndistortRectifyMap(K, dist, None, K, (w, h), cv2.CV_32FC1)
    fov_x = np.degrees(2 * np.arctan(w / (2 * f)))
    timing["read"] = time.time() - t0

    from moge.model.v2 import MoGeModel
    t0 = time.time()
    dev = torch.device("cuda")
    # Pinned revision: the repo's main branch no longer has model.pt (404 since 17-12-2026).
    model = MoGeModel.from_pretrained("Ruicheng/moge-2-vitl-normal",
                                      revision="cb0e8bbd6b1e243589717c78e750b1ba4c093acf").to(dev).eval()
    step = 4  # pixel stride for back-projection
    ys, xs = np.mgrid[0:h:step, 0:w:step]
    rays = np.stack([(xs - cx) / f, (ys - cy) / f, np.ones_like(xs, float)], -1)
    clouds, colors, ratios = [], [], []
    for i, im in enumerate(images):
        img = cv2.imread(str(image_dir / im["name"]))[:, :, ::-1]
        img = cv2.remap(img, mapx, mapy, cv2.INTER_LINEAR)
        x = torch.tensor(img / 255.0, dtype=torch.float32, device=dev).permute(2, 0, 1)
        with torch.no_grad():
            out = model.infer(x, fov_x=fov_x)
        depth = out["depth"].cpu().numpy()
        mask = out["mask"].cpu().numpy().astype(bool) & np.isfinite(depth)
        # Scale: COLMAP depth / MoGe depth at the COLMAP observations of this frame.
        uv = cv2.undistortPoints(im["uv"].reshape(-1, 1, 2), K, dist, P=K).reshape(-1, 2) if len(im["uv"]) else np.zeros((0, 2))
        P = np.array([pts[p] for p in im["pid"] if p in pts]).reshape(-1, 3)  # views without points: empty
        uv = uv[[p in pts for p in im["pid"]]].reshape(-1, 2)
        zc = (P @ im["R"].T + im["t"])[:, 2]
        u, v = np.round(uv).astype(int).T
        ok = (u >= 0) & (u < w) & (v >= 0) & (v < h) & (zc > 0)
        u, v, zc = u[ok], v[ok], zc[ok]
        ok = mask[v, u]
        r = zc[ok] / depth[v[ok], u[ok]]
        ratios.append(r)
        d = depth[::step, ::step]
        m = mask[::step, ::step] & (d < 8.0)
        # Per-frame scale: MoGe depth brought into COLMAP units for this frame.
        clouds.append((im["R"], im["t"], rays[m] * d[m][:, None], np.median(r) if len(r) >= 30 else np.nan))
        colors.append(img[::step, ::step][m] / 255.0)
        if i % 10 == 0:
            print(f"frame {i + 1}/{len(images)} {im['name']}", flush=True)
    timing["depth"] = time.time() - t0

    t0 = time.time()
    s = np.median(np.concatenate(ratios))  # COLMAP units per metre
    world, kept_colors, cams, ups, skipped = [], [], [], [], 0
    for (R, t, Xc, ri), c in zip(clouds, colors):
        C = -R.T @ t / s
        cams.append(C)
        ups.append(-R.T @ np.array([0, 1, 0]))
        # Skip the depth of frames whose own scale disagrees with the global one by more than 25 %
        # (few or wrong COLMAP points in the frame). The camera position is kept.
        if not abs(np.log(ri / s)) < np.log(1.25):
            skipped += 1
            continue
        world.append((Xc * ri) @ R / s + C)  # R^T X_c + C, X_c scaled to COLMAP units, then to metres
        kept_colors.append(c)
    X = np.concatenate(world)
    col = np.concatenate(kept_colors)
    cams = np.array(cams)
    up = np.mean(ups, 0)
    up /= np.linalg.norm(up)
    # Floor plane: largest plane below the cameras with a normal close to the camera up.
    below = X[(X - cams.mean(0)) @ up < -0.5]
    cand = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(below[::5]))
    for _ in range(6):
        (a_, b_, c_, d_), inl = cand.segment_plane(0.03, 3, 2000)
        n = np.array([a_, b_, c_])
        if abs(n @ up) > 0.9:
            up = n * np.sign(n @ up)
            break
        cand = cand.select_by_index(inl, invert=True)
    # Rotate so that z is up.
    e1 = np.cross(up, [1, 0, 0]) if abs(up[0]) < 0.9 else np.cross(up, [0, 1, 0])
    e1 /= np.linalg.norm(e1)
    Rw = np.stack([e1, np.cross(up, e1), up])
    X, cams = X @ Rw.T, cams @ Rw.T
    pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(X))
    pc.colors = o3d.utility.Vector3dVector(col)
    pc = pc.voxel_down_sample(0.02)
    pc, _ = pc.remove_statistical_outlier(20, 2.0)
    X = np.asarray(pc.points)
    timing["fusion"] = time.time() - t0

    t0 = time.time()
    # Floor and ceiling: height histogram peaks below and above the cameras.
    z = X[:, 2]
    zc = np.median(cams[:, 2])
    bins = np.arange(z.min(), z.max() + 0.02, 0.02)
    hist, edges = np.histogram(z, bins)
    mid = (edges[:-1] + edges[1:]) / 2
    floor = mid[mid < zc][np.argmax(hist[mid < zc])]
    ceil_ok = mid > zc
    ceiling = mid[ceil_ok][np.argmax(hist[ceil_ok])] if hist[ceil_ok].max() > 0.2 * hist.max() else None
    X[:, 2] -= floor
    cams[:, 2] -= floor
    pc.points = o3d.utility.Vector3dVector(X)
    top = (ceiling - floor) if ceiling is not None else float(np.percentile(X[:, 2], 99))
    timing["floor_ceiling"] = time.time() - t0

    o3d.io.write_point_cloud(str(run / "dense.ply"), pc)
    json.dump({"units": "m", "source": str(src.relative_to(ROOT)), "frames": len(images), "frames_skipped": skipped,
               "colmap_units_per_metre": round(float(s), 4),
               "floor": 0.0, "ceiling": round(float(top), 3), "ceiling_found": ceiling is not None,
               "camera_path": cams.round(3).tolist()},
              open(run / "room.json", "w"), indent=1)
    with open(run / "timing.csv", "w") as fh:
        fh.write("step,seconds\n" + "".join(f"{k},{v:.1f}\n" for k, v in timing.items()))
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    (run / "inputs.txt").write_text(f"colmap run: {src}\nevery n-th registered frame: {a.every}\n"
                                    f"frames used: {len(images)}\ndepth model: Ruicheng/moge-2-vitl-normal\n"
                                    f"git commit: {git}\n")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sub = X[np.random.default_rng(0).choice(len(X), min(len(X), 200000), replace=False)]
    fig, ax = plt.subplots(1, 2, figsize=(16, 7))
    ax[0].scatter(sub[:, 0], sub[:, 1], s=0.2, c=sub[:, 2], cmap="viridis", vmin=0, vmax=top)
    ax[0].plot(cams[:, 0], cams[:, 1], "k--", lw=0.8)
    ax[0].set_aspect("equal")
    ax[0].set_title("Top view: dense points (colour = height), camera path")
    ax[1].scatter(sub[:, 0], sub[:, 2], s=0.2, c="0.5")
    ax[1].axhline(0, color="b")
    ax[1].axhline(top, color="b", ls="--")
    ax[1].set_aspect("equal")
    ax[1].set_title(f"Side view: floor 0 m, ceiling {top:.2f} m")
    fig.tight_layout()
    fig.savefig(run / "shell.png", dpi=90)
    print(f"scale {s:.3f} colmap units/m, skipped frames {skipped}, ceiling {top:.2f} m, points {len(X)}")
    print("timing", {k: round(v, 1) for k, v in timing.items()})


if __name__ == "__main__":
    main()
