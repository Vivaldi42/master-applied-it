"""Add the detected assets to an abstract room model: one point and one photo per asset.

Usage:   python code/methods/layout_assets.py <layout-outline-run> <detection-run> [--types a b ...] [--out <folder>]
Example: python code/methods/layout_assets.py runs/exp282-room001-room-layout runs/exp016-room001-sam3

Steps:
  1. Asset point per detector track: the point closest to the rays through the box centres in all frames
     with a pose (least squares). Needs no feature points, so blank-ceiling assets (lights, grilles) are placed.
     A track is dropped if it has fewer than MIN_FRAMES frames, rays that are nearly parallel (MIN_SPREAD)
     or a median ray distance above MAX_RESIDUAL.
  2. Transform COLMAP -> room frame (metres, z up): similarity fitted to the camera positions,
     which exist in both frames (COLMAP images.txt and room.json "camera_path").
  3. Merging: points of one asset type closer than MERGE (0.5 m) are one asset. Removes second track IDs of the
     same asset and, for a 360° video, the same asset seen in several view directions (pano_detect.sh).
  4. Photo: the frame with the largest detection box of the asset's track, cropped around the box.
  5. Room scan for the viewer: dense.ply of the layout-shell run, thinned to CLOUD_VOXEL cubes.

Output:  room.json   input room.json + "assets" (type, id, position in metres, photo) and "counts"
         photos/     one JPEG per asset, 400 px wide
         models/pano_camera<k>/   COLMAP text model of one view direction (360° only)
         cloud.bin   room scan: int16 x y z in cm + uint8 r g b per point (viewer)
         index.html + lib/ (browser viewer, code/viewer/room.html)
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]  # 3d-modelling
PHOTO_WIDTH = 400
MARGIN = 0.3  # crop margin around the detection box, share of the box size
MERGE = 0.5   # metres: points of one asset type closer than this are one asset (360° views)
MIN_FRAMES = 5         # a track needs a pose in at least this many frames
MAX_RESIDUAL = 0.5     # metres: median distance of the rays from the asset point
CLOUD_VOXEL = 0.05     # metres: voxel size of the room scan in cloud.bin
MIN_SPREAD = 0.002     # smallest eigenvalue of the mean ray projector; ~ sin^2 of the ray angle spread (2.6 deg)


def camera_centres(images_txt):
    """Return [(name, centre)] sorted by name, centre = -R^T t in COLMAP units."""
    lines = [l for l in open(images_txt) if not l.startswith("#")]
    out = []
    for head in lines[0::2]:
        v = head.split()
        w, x, y, z = map(float, v[1:5])
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        out.append((v[9], -R.T @ np.array(list(map(float, v[5:8])))))
    return sorted(out)


def similarity(src, dst):
    """Umeyama: scale c, rotation R, translation t with dst = c R src + t (least squares)."""
    ms, md = src.mean(0), dst.mean(0)
    S, D = src - ms, dst - md
    U, sig, Vt = np.linalg.svd(D.T @ S / len(src))
    E = np.eye(3)
    E[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ E @ Vt
    c = (sig * np.diag(E)).sum() / (S ** 2).sum() * len(src)
    return c, R, md - c * R @ ms


def view_model(model_dir, view, run):
    """COLMAP text model with only the images of one view direction, named like the frames (00012.jpg),
    so that the poses can be matched with the detections of that view."""
    out = run / "models" / view
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(model_dir / "cameras.txt", out)
    if not (out / "points3D.txt").exists():
        (out / "points3D.txt").symlink_to(model_dir / "points3D.txt")
    lines = [l for l in open(model_dir / "images.txt") if not l.startswith("#")]
    with open(out / "images.txt", "w") as fh:
        for head, obs in zip(lines[0::2], lines[1::2]):
            v = head.split()
            if v[9].startswith(view + "/"):
                fh.write(" ".join(v[:9] + [v[9].split("/")[-1]]) + "\n" + obs)
    return out


def read_poses(model_dir):
    """Intrinsics and per-frame pose (R world->camera, centre C) of a COLMAP text model; frame = number in the name."""
    cam = [l.split() for l in open(model_dir / "cameras.txt") if not l.startswith("#")][0]
    w, h, prm = int(cam[2]), int(cam[3]), list(map(float, cam[4:]))
    f, cx, cy = prm[:3]  # SIMPLE_RADIAL (phone) or SIMPLE_PINHOLE (360° views)
    k1 = prm[3] if cam[1] == "SIMPLE_RADIAL" else 0.0
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]])
    poses = {}
    lines = [l for l in open(model_dir / "images.txt") if not l.startswith("#")]
    for head in lines[0::2]:
        v = head.split()
        qw, qx, qy, qz = map(float, v[1:5])
        R = np.array([[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
                      [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
                      [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])
        poses[int(Path(v[9]).stem)] = (R, -R.T @ np.array(list(map(float, v[5:8]))))
    return K, np.array([k1, 0, 0, 0]), (w, h), poses


def closest_point(C, D):
    """Least-squares point closest to the rays C + s D (D unit vectors); also the per-ray distances."""
    P = np.eye(3)[None] - D[:, :, None] * D[:, None, :]
    A, b = P.sum(0), (P @ C[:, :, None]).sum(0)[:, 0]
    X = np.linalg.solve(A, b)
    d = np.linalg.norm(((X - C)[:, None, :] @ P)[:, 0], axis=1)
    return X, d, np.linalg.eigvalsh(A / len(C))[0]


def track_points(det_csv, cams, scale):
    """One 3D point per detector track: the point closest to the rays through the box centres.
    Works without feature points, so also for lights and grilles on blank ceilings. Units: COLMAP."""
    K, dist, (w, h), poses = cams
    tracks = {}
    for r in csv.DictReader(open(det_csv)):
        if int(r["frame"]) in poses:
            u = (float(r["x"]) + float(r["w"]) / 2) * w
            v = (float(r["y"]) + float(r["h"]) / 2) * h
            tracks.setdefault(int(r["obj_id"]), []).append((int(r["frame"]), u, v))
    out = []
    for track, obs in sorted(tracks.items()):
        if len(obs) < MIN_FRAMES:
            continue
        uv = cv2.undistortPoints(np.array([o[1:] for o in obs]).reshape(-1, 1, 2), K, dist).reshape(-1, 2)
        Rs = [poses[o[0]][0] for o in obs]
        C = np.array([poses[o[0]][1] for o in obs])
        D = np.array([R.T @ np.array([x, y, 1.0]) for R, (x, y) in zip(Rs, uv)])
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        X, d, spread = closest_point(C, D)
        keep = d <= max(2 * np.median(d), 0.05 * scale)  # drop rays far from the first estimate
        if keep.sum() >= MIN_FRAMES:
            X, d, spread = closest_point(C[keep], D[keep])
            C, D = C[keep], D[keep]
        in_front = np.mean(((X - C) * D).sum(1) > 0)
        if spread < MIN_SPREAD or in_front < 0.9 or np.median(d) / scale > MAX_RESIDUAL:
            continue
        out.append({"X": X, "track": track, "frames": len(C), "residual_m": float(np.median(d) / scale)})
    return out


def best_box(det_csv, track):
    """Frame and box (normalised x, y, w, h) with the largest area of a track."""
    rows = [r for r in csv.DictReader(open(det_csv)) if int(r["obj_id"]) == track]
    r = max(rows, key=lambda r: float(r["w"]) * float(r["h"]))
    return int(r["frame"]), [float(r[k]) for k in ("x", "y", "w", "h")]


def crop(frame_path, box, out_path):
    img = cv2.imread(str(frame_path))
    H, W = img.shape[:2]
    x, y, w, h = box
    x0, x1 = max(0, int((x - MARGIN * w) * W)), min(W, int((x + w + MARGIN * w) * W))
    y0, y1 = max(0, int((y - MARGIN * h) * H)), min(H, int((y + h + MARGIN * h) * H))
    c = img[y0:y1, x0:x1]
    if c.shape[1] > PHOTO_WIDTH:
        c = cv2.resize(c, (PHOTO_WIDTH, round(c.shape[0] * PHOTO_WIDTH / c.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(out_path), c, [cv2.IMWRITE_JPEG_QUALITY, 85])


def write_cloud(dense_ply, ceiling, out):
    """Thin the coloured room scan to CLOUD_VOXEL cubes and write it as int16 cm + uint8 rgb (about 9 bytes per point)."""
    import open3d as o3d
    pc = o3d.io.read_point_cloud(str(dense_ply)).voxel_down_sample(CLOUD_VOXEL)
    X, C = np.asarray(pc.points), (np.asarray(pc.colors) * 255).round().astype(np.uint8)
    keep = (X[:, 2] > -0.3) & (X[:, 2] < ceiling + 0.3)
    X, C = X[keep], C[keep]
    buf = np.zeros(len(X), dtype=[("x", "<i2"), ("y", "<i2"), ("z", "<i2"), ("r", "u1"), ("g", "u1"), ("b", "u1")])
    buf["x"], buf["y"], buf["z"] = np.round(X * 100).astype(np.int16).T
    buf["r"], buf["g"], buf["b"] = C.T
    buf.tofile(out)
    return {"file": out.name, "points": int(len(X)), "format": "int16 x y z (cm), uint8 r g b"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("outline_run", type=Path)
    ap.add_argument("detection_run", type=Path)
    ap.add_argument("--types", nargs="+", help="asset type folders in <detection-run>/detect (default: all)")
    ap.add_argument("--out", type=Path, help="output folder for tests (default: next run folder)")
    a = ap.parse_args()
    src, det = a.outline_run.resolve(), a.detection_run.resolve()
    room = json.load(open(src / "room.json"))
    shell = json.load(open(ROOT / room["source_shell"] / "room.json")) if "source_shell" in room else room
    colmap = ROOT / room["source"]
    every = int(re.search(r"every n-th registered frame: (\d+)", open(ROOT / room["source_shell"] / "inputs.txt").read()).group(1))

    if a.out:
        run = a.out
    else:
        room_id = re.match(r"exp\d{3}-(.+?)-(room-layout|layout-outline)$", src.name).group(1)
        nums = [int(m.group(1)) for p in (ROOT / "runs").iterdir() if (m := re.match(r"exp(\d{3})", p.name))]
        run = ROOT / "runs" / f"exp{max(nums, default=0) + 1:03d}-{room_id}-layout-assets"
    run.mkdir(parents=True, exist_ok=True)
    (run / "photos").mkdir(exist_ok=True)
    print("Run:", run)

    # 2. COLMAP -> room frame from the camera positions used by layout_shell.py (every n-th, sorted by name).
    model_dir = colmap / "sparse/main-txt" if (colmap / "sparse/main-txt").exists() else colmap / "sparse/0-txt"
    cams = camera_centres(model_dir / "images.txt")[::every]
    path = np.array(shell["camera_path"])
    assert len(cams) == len(path), (len(cams), len(path))
    c, R, t = similarity(np.array([p for _, p in cams]), path)
    res = np.linalg.norm((c * np.array([p for _, p in cams]) @ R.T + t) - path, axis=1)
    print(f"transform: {1 / c:.3f} COLMAP units per metre, camera residual median {np.median(res) * 100:.1f} cm, max {res.max() * 100:.1f} cm")

    # Detection sources: one video (phone) or one video per view direction of a 360° video (pano_detect.sh).
    views = sorted(p for p in det.iterdir() if p.is_dir() and p.name.startswith("pano_camera"))
    if views:
        sources = [(v.name, v / "detect", colmap / "images" / v.name, read_poses(view_model(model_dir, v.name, run)))
                   for v in views]
    else:
        sources = [("", det / "detect", det / "frames", read_poses(model_dir))]
    types = a.types or sorted({p.name for _, d, _, _ in sources for p in d.iterdir() if (p / "detections.csv").exists()})

    assets, counts = [], {}
    for typ in types:
        found = []
        for view, det_dir, frames, model in sources:
            det_csv = det_dir / typ / "detections.csv"
            if not det_csv.exists():
                continue
            for k in track_points(det_csv, model, 1 / c):
                found.append({"pos": c * R @ k["X"] + t, "points": k["frames"], "view": view, "track": k["track"],
                              "residual_m": round(k["residual_m"], 3), "det_csv": det_csv, "frames": frames})
        # 360°: the same asset is seen in several view directions. Points of one type closer than MERGE
        # are one asset; the point seen in the most frames is kept.
        found.sort(key=lambda f: -f["points"])
        kept = []
        for f in found:
            near = [k for k in kept if np.linalg.norm(k["pos"] - f["pos"]) < MERGE]
            if near:
                near[0]["views"].append(f["view"])
            else:
                kept.append({**f, "views": [f["view"]]})
        name = typ.replace("_", " ")
        counts[name] = len(kept)
        for i, k in enumerate(kept, 1):
            frame, box = best_box(k["det_csv"], k["track"])
            photo = f"photos/{typ}-{i}.jpg"
            crop(k["frames"] / f"{frame:05d}.jpg", box, run / photo)
            assets.append({"type": name, "id": i, "position": k["pos"].round(3).tolist(), "frame": frame,
                           "photo": photo, "frames": k["points"], "residual_m": k["residual_m"], **({"views": k["views"]} if views else {})})
        print(f"{typ}: {len(kept)} assets" + (f" ({len(found)} before merging views)" if views else ""))

    room.update({"source_assets": str(det.relative_to(ROOT)) if det.is_relative_to(ROOT) else str(det),
                 "assets": assets, "counts": counts})
    dense = ROOT / room.get("source_shell", "") / "dense.ply"
    if dense.exists():
        room["cloud"] = write_cloud(dense, room["ceiling"], run / "cloud.bin")
        print(f"room scan: {room['cloud']['points']} points")
    json.dump(room, open(run / "room.json", "w"), indent=1)
    shutil.copy(ROOT / "code/viewer/room.html", run / "index.html")
    (run / "lib").mkdir(exist_ok=True)
    for f in (ROOT / "code/viewer/lib").iterdir():
        shutil.copy(f, run / "lib")
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    (run / "inputs.txt").write_text(f"outline run: {src}\ndetection run: {det}\ntypes: {' '.join(types)}\n"
                                    f"camera residual median: {np.median(res) * 100:.1f} cm\ngit commit: {git}\n")


if __name__ == "__main__":
    main()
