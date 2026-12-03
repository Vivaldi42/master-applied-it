"""Add the asset markers (box and centre) to a Gaussian splat as small opaque Gaussians.

Usage:   python code/methods/splat_markers.py <splat-run-dir> <assets.csv> <out-dir>
Example: python code/methods/splat_markers.py runs/exp057-room002-splat \
             runs/exp056-room002-mark/assets.csv runs/exp058-room002-splat-marked

The asset coordinates are in COLMAP model units. Nerfstudio re-centred and rescaled the scene
before training, so the same transform (dataparser_transforms.json) is applied to the markers:
p_splat = scale * (R p + t).

Output:  splat-marked.ply   the splat with a green box and a blue centre per asset
"""
import csv
import glob
import json
import os
import sys

import numpy as np

SH_C0 = 0.28209479177387814   # colour = 0.5 + SH_C0 * f_dc (zero-order spherical harmonic)
SIZE = 0.003                  # marker Gaussian radius in splat units
GREEN, BLUE = (0.0, 1.0, 0.0), (0.0, 0.3, 1.0)  # blue centre: visible on a red extinguisher


def read_splat(path):
    """Return the header text, the property names and the data as a float32 array."""
    with open(path, "rb") as f:
        header = b""
        while not header.endswith(b"end_header\n"):
            header += f.readline()
        header = header.decode()
        props = [l.split()[-1] for l in header.splitlines() if l.startswith("property")]
        data = np.frombuffer(f.read(), dtype="<f4").reshape(-1, len(props))
    return header, props, data


def box_edges(lo, hi, n=60):
    """Points along the 12 edges of an axis-aligned box."""
    corners = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])])
    edges = [(i, j) for i in range(8) for j in range(i + 1, 8)
             if np.count_nonzero(corners[i] != corners[j]) == 1]
    t = np.linspace(0, 1, n)[:, None]
    return np.vstack([corners[i] + t * (corners[j] - corners[i]) for i, j in edges])


def markers(xyz, colour, props):
    """One opaque round Gaussian per position, in the property layout of the splat file."""
    m = np.zeros((len(xyz), len(props)), dtype="<f4")
    col = {p: i for i, p in enumerate(props)}
    m[:, [col["x"], col["y"], col["z"]]] = xyz
    for k in range(3):
        m[:, col[f"f_dc_{k}"]] = (colour[k] - 0.5) / SH_C0
    m[:, col["opacity"]] = 6.0                     # stored as logit: sigmoid(6) = 0.998
    for k in range(3):
        m[:, col[f"scale_{k}"]] = np.log(SIZE)     # stored as log
    m[:, col["rot_0"]] = 1.0                       # unit quaternion: no rotation
    return m


def main():
    splat_run, assets_path, out_dir = sys.argv[1:4]
    os.makedirs(out_dir)  # fails if it exists: runs are never overwritten

    tf = json.load(open(glob.glob(os.path.join(splat_run, "outputs/*/splatfacto/*/dataparser_transforms.json"))[0]))
    T, scale = np.array(tf["transform"]), tf["scale"]
    to_splat = lambda p: scale * (np.atleast_2d(p) @ T[:, :3].T + T[:, 3])

    header, props, data = read_splat(os.path.join(splat_run, "export", "splat.ply"))
    extra = []
    for a in csv.DictReader(open(assets_path)):
        lo, hi = (np.array([a[k] for k in keys], float) for keys in (("x0", "y0", "z0"), ("x1", "y1", "z1")))
        centre = np.array([a["cx"], a["cy"], a["cz"]], float)
        # The box is axis-aligned in COLMAP coordinates. Its edges are transformed point by point,
        # so it appears rotated in the splat.
        extra.append(markers(to_splat(box_edges(lo, hi)), GREEN, props))
        ball = centre + 0.02 * np.random.default_rng(0).normal(size=(200, 3))  # small cloud at the centre
        extra.append(markers(to_splat(ball), BLUE, props))
        print(f"asset {a['asset']}: centre in splat units {to_splat(centre)[0].round(3)}")

    out = np.vstack([data] + extra)
    header = header.replace(f"element vertex {len(data)}", f"element vertex {len(out)}")
    with open(os.path.join(out_dir, "splat-marked.ply"), "wb") as f:
        f.write(header.encode())
        f.write(out.astype("<f4").tobytes())
    print(f"{len(data)} Gaussians + {len(out) - len(data)} marker Gaussians -> {out_dir}/splat-marked.ply")


if __name__ == "__main__":
    main()
