"""Add a Gaussian splat (splat.sh) to a layout-assets run, so the viewer can show the room photorealistically.

Usage:   python code/methods/layout_splat.py <layout-assets-run> <splat-run>
Example: python code/methods/layout_splat.py runs/exp309-glasses001b-layout-assets runs/exp311-glasses001-splat

The splat must be trained on the same COLMAP model as the layout run (phone or glasses video, sparse/main-txt).
Transform splat -> room frame:
  room frame:  p_r = c R p_c + t        (similarity fitted to the camera positions, as in layout_assets.py)
  splat frame: p_s = s (T3 p_c + T_t)   (Nerfstudio dataparser_transforms.json)
  =>           p_r = (c/s) R T3^T p_s + t - c R T3^T T_t

Output (in the layout-assets run): splat.ply (symbolic link to the splat run) and room.json "splat"
(file, position, quaternion x y z w, scale, source).
"""
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from layout_assets import ROOT, camera_centres, similarity


def main():
    run, splat_run = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    room = json.load(open(run / "room.json"))
    shell_dir = ROOT / room["source_shell"]
    shell = json.load(open(shell_dir / "room.json"))
    every = int(re.search(r"every n-th registered frame: (\d+)", open(shell_dir / "inputs.txt").read()).group(1))
    cams = camera_centres(ROOT / room["source"] / "sparse/main-txt/images.txt")[::every]
    c, R, t = similarity(np.array([p for _, p in cams]), np.array(shell["camera_path"]))

    tf = json.load(open(glob.glob(str(splat_run / "outputs/*/splatfacto/*/dataparser_transforms.json"))[0]))
    T, s = np.array(tf["transform"]), tf["scale"]
    T3, Tt = T[:, :3], T[:, 3]
    assert np.allclose(T3 @ T3.T, np.eye(3), atol=1e-5), "dataparser rotation is not orthonormal"

    dst = run / "splat.ply"
    dst.unlink(missing_ok=True)
    dst.symlink_to(splat_run / "export/splat.ply")
    room["splat"] = {"file": dst.name,
                     "position": (t - c * R @ T3.T @ Tt).round(5).tolist(),
                     "quaternion": Rotation.from_matrix(R @ T3.T).as_quat().round(6).tolist(),
                     "scale": round(float(c / s), 6),
                     "source": str(splat_run.relative_to(ROOT))}
    json.dump(room, open(run / "room.json", "w"), indent=1)
    print(f"splat added: scale {c / s:.3f}, {dst.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
