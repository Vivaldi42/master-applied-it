"""Build a browser viewer for a Gaussian splat with the detected assets.

Usage:   python code/viewer/make_viewer.py <colmap-run> <splat-run> <mark-run> <detections.csv> <out-dir> [locate-run]
         locate-run (code/methods/locate.py): show the centres and clicked points in metres

Output:  <out-dir>/index.html, lib/, scene.json and splat.ply (hard link, no extra disk space).
         The viewer draws a numbered dot at the centre of each asset, always on top of the splat.
View:    python3 -m http.server 8000 --bind 127.0.0.1 --directory <out-dir>
         then forward port 8000 (VS Code Ports panel) and open http://localhost:8000

The start view is the camera of the video frame with the median detection box size,
looking at the centre of asset 1. Coordinates are converted to the splat frame
with Nerfstudio's dataparser_transforms.json.
"""
import csv
import glob
import json
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def quat_to_matrix(w, x, y, z):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def main():
    colmap_run, splat_run, mark_run, det_path, out_dir = sys.argv[1:6]
    locate_run = sys.argv[6] if len(sys.argv) > 6 else None
    os.makedirs(out_dir)  # fails if it exists: runs are never overwritten

    tf = json.load(open(glob.glob(os.path.join(splat_run, "outputs/*/splatfacto/*/dataparser_transforms.json"))[0]))
    T, scale = np.array(tf["transform"]), tf["scale"]
    to_splat = lambda p: scale * (T[:, :3] @ np.asarray(p, float) + T[:, 3])

    assets = list(csv.DictReader(open(os.path.join(mark_run, "assets.csv"))))
    centres = [to_splat([a["cx"], a["cy"], a["cz"]]) for a in assets]

    # Camera centres of the registered frames (COLMAP: x_cam = R x_world + t, centre = -R^T t)
    # Main model: sparse/main-txt, or for older runs the model with the most registered frames
    model = os.path.join(colmap_run, "sparse", "main-txt")
    if not os.path.isdir(model):
        model = max(glob.glob(os.path.join(colmap_run, "sparse", "[0-9]*-txt")),
                    key=lambda d: sum(l.rstrip().endswith(".jpg") for l in open(os.path.join(d, "images.txt"))))
    cams = {}
    for line in open(os.path.join(model, "images.txt")):
        v = line.split()
        if v and not line.startswith("#") and v[-1].endswith(".jpg"):
            R = quat_to_matrix(*map(float, v[1:5]))
            cams[int(v[-1][:-4])] = -R.T @ np.array(v[5:8], float)

    # Start view: camera of the frame whose detection box has the median size among the frames in
    # the model, looking at asset 1. A median box shows the asset and its surroundings. The camera
    # stays at a real camera position: a position away from the camera path can be inside a wall.
    sizes = sorted((float(r["w"]) * float(r["h"]), int(r["frame"])) for r in csv.DictReader(open(det_path))
                   if int(r["frame"]) in cams)
    best = sizes[len(sizes) // 2][1]
    position = to_splat(cams[best])
    look_at = centres[0] if centres else position + np.array([1.0, 0, 0])

    for name in ("index.html", "lib"):
        src = os.path.join(HERE, name)
        (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, os.path.join(out_dir, name))
    src, dst = os.path.join(splat_run, "export", "splat.ply"), os.path.join(out_dir, "splat.ply")
    try:
        os.link(src, dst)
    except OSError:  # other file system: copy
        shutil.copy(src, dst)

    room = os.path.basename(os.path.normpath(colmap_run)).split("-")[1]
    asset_type = next(csv.DictReader(open(det_path)))["prompt"]
    scene = {
        "title": f"{room}: 3D model from video",
        "asset_type": asset_type,
        "splat": "splat.ply",
        "up": [0, 0, 1],  # Nerfstudio orients the scene so that z points up
        "camera_position": [round(float(c), 4) for c in position],
        "camera_look_at": [round(float(c), 4) for c in look_at],
        # cx, cy, cz: model units (COLMAP), shown in the panel. position: splat frame, for the dot.
        "assets": [{"asset": int(a["asset"]), "cx": float(a["cx"]), "cy": float(a["cy"]), "cz": float(a["cz"]),
                    "position": [round(float(c), 4) for c in centre]}
                   for a, centre in zip(assets, centres)],
        "start_frame": best,
        # Shift+click in the viewer: splat frame -> COLMAP model units (p = R^T (q / scale - t))
        "splat_to_model": np.vstack([np.hstack([T[:, :3].T / scale, (-T[:, :3].T @ T[:, 3])[:, None]]),
                                     [0, 0, 0, 1]]).round(8).tolist(),
        "colmap_run": os.path.basename(os.path.normpath(colmap_run)),
    }
    if locate_run:  # metres: m = s R_f (p - o)
        f = json.load(open(os.path.join(locate_run, "frame.json")))
        if f["colmap_run"] != scene["colmap_run"]:
            sys.exit(f"{locate_run} belongs to {f['colmap_run']}, not {scene['colmap_run']}")
        Rf, o, s = np.array(f["rotation"]), np.array(f["origin"]), f["scale"]
        scene["model_to_metres"] = np.vstack([np.hstack([s * Rf, (-s * Rf @ o)[:, None]]), [0, 0, 0, 1]]).round(8).tolist()
        metres = {r["asset"]: r for r in csv.DictReader(open(os.path.join(locate_run, "assets.csv")))}
        for a in scene["assets"]:
            m = metres[str(a["asset"])]
            a["metres"] = [float(m["x_m"]), float(m["y_m"]), float(m["z_m"])]
    json.dump(scene, open(os.path.join(out_dir, "scene.json"), "w"), indent=2)
    print(f"viewer: {out_dir} (start view from frame {best})")


if __name__ == "__main__":
    main()
