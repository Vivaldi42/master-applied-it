"""Camera poses from a 360° video (equirectangular MP4) with the COLMAP panorama pipeline.

Usage:   python code/methods/pano_sfm.py <video.mp4> <capture-id> [--fps 10] [--mapper global|incremental] [--out <folder>]     (conda env colmap360)
Example: python code/methods/pano_sfm.py data/scenes/scene001/insta360/video.mp4 scene001-insta360

Steps:
  1. FFmpeg: panoramas at --fps frames per second (panos/00000.jpg, ...).
  2. pycolmap.panorama (BSD-3, example python/examples/panorama_sfm.py): each panorama is rendered
     as 12 overlapping perspective views (4 yaw directions x pitch -35, 0, +35 degrees, 90 x 90 degrees)
     that form one camera rig. SIFT features, sequential matching, global mapping (default).
     The incremental mapper split a 26 s test clip into 17 models (exp286); the global mapper gave one.

Output:  panos/                     extracted panoramas
         images/pano_camera<k>/     rendered views, same file name as the panorama
         sparse/<n>/                COLMAP model of the views (binary), sparse/<n>-txt/ as text
         sparse_equirectangular/<n>/ the same model with one equirectangular camera per frame
         timing.csv, inputs.txt
"""
import argparse
import re
import subprocess
import time
from pathlib import Path

import pycolmap
from pycolmap.panorama import Mapper, Matcher, PanoramaReconstructionOptions, PanoRenderType, reconstruct

ROOT = Path(__file__).resolve().parents[2]  # 3d-modelling


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("capture", help="capture ID used in the run folder name")
    ap.add_argument("--fps", type=float, default=10)
    ap.add_argument("--mapper", choices=["global", "incremental"], default="global")
    ap.add_argument("--out", type=Path, help="output folder for tests (default: next run folder)")
    a = ap.parse_args()
    if a.out:
        run = a.out
    else:
        nums = [int(m.group(1)) for p in (ROOT / "runs").iterdir() if (m := re.match(r"exp(\d{3})", p.name))]
        run = ROOT / "runs" / f"exp{max(nums, default=0) + 1:03d}-{a.capture}-pano-sfm"
    run.mkdir(parents=True)  # runs are never overwritten
    print("Run:", run, flush=True)
    timing = {}

    t0 = time.time()
    (run / "panos").mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(a.video), "-vf", f"fps={a.fps}", "-q:v", "2",
                    "-start_number", "0", str(run / "panos/%05d.jpg")], check=True)
    n = len(list((run / "panos").glob("*.jpg")))
    timing["frames"] = time.time() - t0
    print(f"{n} panoramas", flush=True)

    t0 = time.time()
    recs = reconstruct(run / "panos", run, PanoramaReconstructionOptions(
        matcher=Matcher.SEQUENTIAL, mapper=Mapper(a.mapper), render_type=PanoRenderType.PERSPECTIVE_OVERLAPPING,
        random_seed=0, num_threads=-1, use_gpu=pycolmap.has_cuda))
    timing["reconstruction"] = time.time() - t0

    lines = []
    for idx, rec in recs.items():
        txt = run / "sparse" / f"{idx}-txt"
        txt.mkdir(exist_ok=True)
        rec.write_text(txt)
        frames = {name.split("/")[-1] for name in (im.name for im in rec.images.values())}
        lines.append(f"model {idx}: {len(frames)} of {n} panoramas, {rec.num_reg_images()} views, {rec.num_points3D()} points")
    print("\n".join(lines))
    with open(run / "timing.csv", "w") as fh:
        fh.write("step,seconds\n" + "".join(f"{k},{v:.1f}\n" for k, v in timing.items()))
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    (run / "inputs.txt").write_text(f"video: {a.video.resolve()}\nfps: {a.fps}\npycolmap: {pycolmap.__version__} "
                                    f"(cuda {pycolmap.has_cuda})\nrender: perspective overlapping, 12 views\n"
                                    f"matcher: sequential\nmapper: {a.mapper}\n" + "\n".join(lines) + f"\ngit commit: {git}\n")


if __name__ == "__main__":
    main()
