"""Method 2: YOLOE detection with a text prompt and Ultralytics tracking, count = number of distinct IDs.

Usage:  python yoloe_video.py <frames-dir> <asset-types.csv> <run-dir>     (conda env yoloe)
Output: <run-dir>/counts.csv                         asset,count (empty: detection failed)
        <run-dir>/method-stats.csv                   asset,seconds,peak_gpu_gb per asset type
        <run-dir>/detect/<asset>/detections.csv      one row per object per frame
        <run-dir>/detect/<asset>/overlays/id<NNN>/   every frame in which the object is visible
        <run-dir>/detect/<asset>.log                 output of YOLOE for this asset type

The output files have the same format as method 1 (sam3_video.py).
Each asset type runs in its own process, so that a failure stops only that asset type.
One asset type runs per GPU at a time. Set the GPUs with the variable GPUS, for example GPUS=1.
"""
import csv
import os
import subprocess
import sys
import time

FPS = 10  # frame rate of the extracted frames (run_pipeline.py)
WEIGHTS = "yoloe-11l-seg.pt"
CONF = 0.25  # score limit, Ultralytics default (0.1 in exp020 gave the same IDs on room003)
IMGSZ = 640  # input size of the network in px, Ultralytics default
TRACKER = "botsort.yaml"  # Ultralytics default tracker
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                         "external", "yoloe")  # weights are downloaded here (ignored by git)


def file_name(asset):
    return asset.replace(" ", "_")


def detect(frames_dir, prompt, detect_dir):
    """Run YOLOE with one text prompt and the tracker on all frames. Runs in its own process."""
    import cv2
    import torch
    from ultralytics import YOLOE

    asset_dir = os.path.join(detect_dir, file_name(prompt))
    overlay_dir = os.path.join(asset_dir, "overlays")
    os.makedirs(overlay_dir)

    def save_overlays(frame_idx, img, obj_ids, boxes):
        """Save the frame once per visible object, in one folder per ID, with a box."""
        height, width = img.shape[:2]
        for obj_id, box in zip(obj_ids, boxes):
            color = ((obj_id * 70) % 256, (obj_id * 150) % 256, 255 - (obj_id * 40) % 256)
            x, y, w, h = (int(v * s) for v, s in zip(box, (width, height, width, height)))
            out = img.copy()
            cv2.rectangle(out, (x, y), (x + w, y + h), color, 4)
            cv2.putText(out, f"{prompt} ID {obj_id}  {frame_idx / FPS:.1f} s", (20, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.8, (0, 255, 255), 4)
            id_dir = os.path.join(overlay_dir, f"id{obj_id:03d}")
            os.makedirs(id_dir, exist_ok=True)
            cv2.imwrite(os.path.join(id_dir, f"{frame_idx:05d}.jpg"),
                        cv2.resize(out, (1280, int(height * 1280 / width))))

    print(f"weights {WEIGHTS}, conf {CONF}, imgsz {IMGSZ}, tracker {TRACKER}", flush=True)
    os.makedirs(MODEL_DIR, exist_ok=True)
    os.chdir(MODEL_DIR)  # Ultralytics downloads the weights and the text encoder to the working directory
    model = YOLOE(WEIGHTS)
    model.set_classes([prompt], model.get_text_pe([prompt]))

    seen_ids = set()
    frames = sorted(f for f in os.listdir(frames_dir) if f.endswith(".jpg"))
    with open(os.path.join(asset_dir, "detections.csv"), "w", newline="") as f:
        det = csv.writer(f)
        det.writerow(["prompt", "frame", "obj_id", "prob", "x", "y", "w", "h"])
        for name in frames:
            frame_idx = int(name[:-4])
            # persist=True keeps the tracker state from one call to the next
            r = model.track(os.path.join(frames_dir, name), persist=True, conf=CONF, imgsz=IMGSZ,
                            tracker=TRACKER, verbose=False)[0]
            if r.boxes.id is None:  # no tracked object in this frame
                continue
            obj_ids = r.boxes.id.int().tolist()
            probs = r.boxes.conf.tolist()
            # x, y = top-left corner, all values relative to the image size (as in method 1)
            boxes = [[x1, y1, x2 - x1, y2 - y1] for x1, y1, x2, y2 in r.boxes.xyxyn.tolist()]
            for obj_id, p, b in zip(obj_ids, probs, boxes):
                det.writerow([prompt, frame_idx, obj_id, f"{p:.3f}"] + [f"{v:.4f}" for v in b])
            if frame_idx % 100 == 0:
                gb = torch.cuda.memory_allocated() / 1e9
                print(f"frame {frame_idx}: GPU memory allocated {gb:.1f} GB", flush=True)
            seen_ids |= set(obj_ids)
            save_overlays(frame_idx, r.orig_img, obj_ids, boxes)

    peak = torch.cuda.max_memory_allocated() / 1e9
    print(f"=== {prompt}: {len(seen_ids)} distinct IDs, peak GPU memory {peak:.1f} GB", flush=True)
    with open(os.path.join(asset_dir, "peak_gpu_gb.txt"), "w") as f:
        f.write(f"{peak:.1f}\n")


def main(frames_dir, assets_path, run_dir):
    with open(assets_path, newline="") as f:
        assets = [row[0].strip() for row in list(csv.reader(f))[1:] if row and row[0].strip()]
    detect_dir = os.path.join(run_dir, "detect")
    os.makedirs(detect_dir)
    gpus = os.environ.get("GPUS", "0 1").split()
    frames_dir, detect_dir = os.path.abspath(frames_dir), os.path.abspath(detect_dir)

    # Start one process per asset type, one per GPU at a time
    waiting, running, completed, seconds = list(assets), {}, set(), {}
    while waiting or running:
        for gpu in gpus:
            if gpu not in running and waiting:
                asset = waiting.pop(0)
                log = open(os.path.join(detect_dir, file_name(asset) + ".log"), "w")
                env = dict(os.environ, CUDA_VISIBLE_DEVICES=gpu)
                proc = subprocess.Popen(
                    [sys.executable, os.path.abspath(__file__), "--detect", frames_dir, asset, detect_dir],
                    stdout=log, stderr=subprocess.STDOUT, env=env)
                running[gpu] = (asset, proc, log, time.time())
                print(f"{asset}: started on GPU {gpu}", flush=True)
        for gpu, (asset, proc, log, started) in list(running.items()):
            if proc.poll() is not None:
                log.close()
                del running[gpu]
                seconds[asset] = time.time() - started
                if proc.returncode == 0:
                    completed.add(asset)
                    print(f"{asset}: finished in {seconds[asset] / 60:.1f} min", flush=True)
                else:
                    print(f"{asset}: FAILED, see {log.name}", flush=True)
        time.sleep(1)

    # Time and peak GPU memory per asset type (time includes loading the model)
    with open(os.path.join(run_dir, "method-stats.csv"), "x", newline="") as f:
        out = csv.writer(f)
        out.writerow(["asset", "seconds", "peak_gpu_gb"])
        for asset in assets:
            peak_file = os.path.join(detect_dir, file_name(asset), "peak_gpu_gb.txt")
            peak = open(peak_file).read().strip() if os.path.exists(peak_file) else ""
            out.writerow([asset, f"{seconds[asset]:.1f}", peak])

    # Asset list: number of distinct IDs per asset type, empty if detection failed
    with open(os.path.join(run_dir, "counts.csv"), "x", newline="") as f:
        out = csv.writer(f)
        out.writerow(["asset", "count"])
        for asset in assets:
            if asset not in completed:
                out.writerow([asset, ""])
                continue
            with open(os.path.join(detect_dir, file_name(asset), "detections.csv"), newline="") as d:
                out.writerow([asset, len({row["obj_id"] for row in csv.DictReader(d)})])


if __name__ == "__main__":
    if sys.argv[1] == "--detect":
        detect(*sys.argv[2:5])
    else:
        main(*sys.argv[1:4])
