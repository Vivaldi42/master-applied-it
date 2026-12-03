"""Mark detected assets in a COLMAP sparse model and count them.

Usage:   python code/methods/mark_asset.py <model-txt-dir> <detections.csv> <out-dir>
Example: python code/methods/mark_asset.py runs/exp052-room002-colmap-sparse/sparse/0-txt \
             runs/exp017-room002-sam3/detect/fire_extinguisher/detections.csv runs/exp053-room002-mark

Idea: COLMAP stores for every frame which 3D point each keypoint belongs to. One detector
track (obj_id) = one asset candidate. A 3D point belongs to a track if its keypoints lie inside
the track's box in most frames with a box of that track in which the point is seen. The points
of a track are split into spatial clusters and the largest cluster is the asset: this removes
stray points. Tracks of the same asset (new ID after the asset left the view) are not merged yet.

Output:  model.ply   all sparse points, asset points red, centre and 3D box of each asset green
         assets.csv  one row per asset: centre and box corners in model units (no real-world scale yet), track ID
"""
import csv
import os
import sys

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

MIN_INSIDE = 3      # a point must lie inside a box in at least this many frames
MIN_RATIO = 0.7     # ... and in at least this share of the detection frames that see it
SHRINK = 0.5        # use only the central part of each box (half width, half height): less background
CLUSTER_GAP = 0.1   # points closer than this share of the scene size belong to the same cluster.
                    # 0.05 split the one extinguisher of room002 (exp054) into top and bottom.
MIN_POINTS = 20     # a track needs a cluster of at least this many points (smaller: noise)
MIN_SHARE = 0.2     # an asset needs at least this share of the points of the largest asset in the video.
                    # False detections (small objects, signs) had 0.02 to 0.10, real assets at least 0.34 (decision 47).


def read_images(path):
    """Return {frame number: [(x, y, point3D_id), ...]} for keypoints with a 3D point."""
    lines = [l for l in open(path) if not l.startswith("#")]
    frames = {}
    for header, keypoints in zip(lines[0::2], lines[1::2]):
        frame = int(os.path.splitext(header.split()[-1])[0])  # 00187.jpg -> 187
        v = keypoints.split()
        frames[frame] = [(float(v[i]), float(v[i + 1]), int(v[i + 2]))
                         for i in range(0, len(v), 3) if v[i + 2] != "-1"]
    return frames


def read_points(path):
    """Return {point3D_id: (x, y, z, r, g, b)}."""
    points = {}
    for line in open(path):
        if not line.startswith("#"):
            v = line.split()
            points[int(v[0])] = tuple(float(a) for a in v[1:4]) + tuple(int(a) for a in v[4:7])
    return points


def read_boxes(path, width, height):
    """Return {track: {frame: (x0, y0, x1, y1)}} in pixels, shrunk around the box centre.
    CSV boxes are x, y (top left), w, h relative to the image size."""
    boxes = {}
    for r in csv.DictReader(open(path)):
        x, y, w, h = (float(r[k]) for k in "xywh")
        cx, cy = (x + w / 2) * width, (y + h / 2) * height
        hw, hh = w * width * SHRINK / 2, h * height * SHRINK / 2
        boxes.setdefault(int(r["obj_id"]), {})[int(r["frame"])] = (cx - hw, cy - hh, cx + hw, cy + hh)
    return boxes


def box_edges(lo, hi, n=40):
    """Points along the 12 edges of an axis-aligned box."""
    corners = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])])
    edges = [(i, j) for i in range(8) for j in range(i + 1, 8)
             if np.count_nonzero(corners[i] != corners[j]) == 1]
    t = np.linspace(0, 1, n)[:, None]
    return np.vstack([corners[i] + t * (corners[j] - corners[i]) for i, j in edges])


def main():
    model_dir, det_path, out_dir = sys.argv[1:4]
    os.makedirs(out_dir)  # fails if it exists: runs are never overwritten

    cam = [l for l in open(os.path.join(model_dir, "cameras.txt")) if not l.startswith("#")]
    width, height = (int(v) for v in cam[0].split()[2:4])
    frames = read_images(os.path.join(model_dir, "images.txt"))
    points = read_points(os.path.join(model_dir, "points3D.txt"))
    boxes = read_boxes(det_path, width, height)

    all_xyz = np.array([v[:3] for v in points.values()])
    scene = np.ptp(np.percentile(all_xyz, [5, 95], axis=0), axis=0).max()
    assets = []
    for track, track_boxes in sorted(boxes.items()):
        # 1. Per 3D point: frames with a box of this track that see it, and frames where it lies inside the box
        seen, inside = {}, {}
        for frame, (x0, y0, x1, y1) in track_boxes.items():
            for x, y, pid in frames.get(frame, []):  # frames outside the model are skipped
                seen[pid] = seen.get(pid, 0) + 1
                if x0 <= x <= x1 and y0 <= y <= y1:
                    inside[pid] = inside.get(pid, 0) + 1
        marked = [p for p, n in inside.items() if n >= MIN_INSIDE and n / seen[p] >= MIN_RATIO]
        n_frames = len(set(track_boxes) & set(frames))
        print(f"track {track}: {n_frames} of {len(track_boxes)} frames in model, {len(marked)} marked points")
        if len(marked) < MIN_POINTS:
            print("  dropped: too few marked points")
            continue

        # 2. Largest cluster of the marked points (single linkage: a chain of close points is one cluster)
        xyz = np.array([points[p][:3] for p in marked])
        labels = fcluster(linkage(xyz, "single"), CLUSTER_GAP * scene, criterion="distance")
        k = np.bincount(labels).argmax()
        c = xyz[labels == k]
        if len(c) < MIN_POINTS:
            print("  dropped: largest cluster too small")
            continue
        lo, hi = np.percentile(c, 5, axis=0), np.percentile(c, 95, axis=0)  # ignore stray points
        assets.append((len(c), np.median(c, axis=0), lo, hi, set(np.array(marked)[labels == k]), track))
    assets.sort(key=lambda a: -a[0])
    largest = assets[0][0] if assets else 0
    for n, *_, track in [a for a in assets if a[0] < MIN_SHARE * largest]:
        print(f"track {track}: dropped, {n} points < {MIN_SHARE:.0%} of the largest asset ({largest})")
    assets = [a for a in assets if a[0] >= MIN_SHARE * largest]
    print(f"assets: {len(assets)}")
    for i, (n, centre, lo, hi, _, track) in enumerate(assets, 1):
        print(f"  {i}: track {track}, {n} points, centre {centre.round(3)}, box size {(hi - lo).round(3)} (model units)")
    if not assets:
        sys.exit("No assets found")

    # 3. Coloured point cloud: original colours, asset points red, boxes and centres green
    red = set().union(*(a[4] for a in assets)) if assets else set()
    rows = [(*v[:3], *((255, 0, 0) if p in red else v[3:])) for p, v in points.items()]
    size = scene / 200
    for _, centre, lo, hi, _, _ in assets:
        rows += [(*m, 0, 255, 0) for m in np.vstack([box_edges(lo, hi), box_edges(centre - size, centre + size, 10)])]
    with open(os.path.join(out_dir, "model.ply"), "w") as f:
        f.write("ply\nformat ascii 1.0\n"
                f"element vertex {len(rows)}\n"
                "property float x\nproperty float y\nproperty float z\n"
                "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
        f.writelines(f"{x:.5f} {y:.5f} {z:.5f} {r} {g} {b}\n" for x, y, z, r, g, b in rows)

    with open(os.path.join(out_dir, "assets.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["asset", "points", "cx", "cy", "cz", "x0", "y0", "z0", "x1", "y1", "z1", "track"])
        for i, (n, centre, lo, hi, _, track) in enumerate(assets, 1):
            w.writerow([i, n, *centre.round(4), *lo.round(4), *hi.round(4), track])


if __name__ == "__main__":
    main()
