"""Compare asset counts of layout-assets runs with the hand-counted ground truth.

Usage: python code/score_counts.py
Reads runs/exp*-scene*-layout-assets[-12views]/room.json and data/scenes/<scene>/ground-truth.csv.
Types with an empty ground truth (for example ceiling light, decision 76) are skipped.
Writes results/scenes-counts.csv (one row per run and type) and
results/scenes-scores.csv (one row per run). TP = min(detected, ground truth) per type,
so precision and recall are upper bounds (no one-to-one matching).
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = re.compile(r"exp\d{3}-(scene\d{3})-(\w+?)-layout-assets(-12views)?$")

counts_rows, score_rows = [], []
for run in sorted(ROOT.glob("runs/exp*-scene*-layout-assets*")):
    m = RUN.match(run.name)
    if not m or not (run / "room.json").exists():
        continue
    scene, device, variant = m.group(1), m.group(2), (m.group(3) or "")[1:] or "default"
    truth = {r["prompt"]: r["count"] for r in csv.DictReader(open(ROOT / "data/scenes" / scene / "ground-truth.csv"))}
    detected = json.load(open(run / "room.json")).get("counts", {})
    tp = det_sum = gt_sum = exact = n = 0
    for asset, gt in truth.items():
        if gt.strip() == "":
            continue
        gt, det = int(gt), int(detected.get(asset, 0))
        counts_rows.append([scene, device, variant, run.name, asset, gt, det, det - gt])
        tp += min(det, gt)
        det_sum += det
        gt_sum += gt
        exact += det == gt
        n += 1
    score_rows.append([scene, device, variant, run.name, n, exact, gt_sum, det_sum, tp,
                       f"{tp / det_sum:.2f}" if det_sum else "", f"{tp / gt_sum:.2f}" if gt_sum else ""])

out = ROOT / "results"
with open(out / "scenes-counts.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["scene", "device", "variant", "run", "asset", "ground_truth", "detected", "error"])
    w.writerows(counts_rows)
with open(out / "scenes-scores.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["scene", "device", "variant", "run", "types", "exact", "ground_truth", "detected",
                "tp_upper", "precision_upper", "recall_upper"])
    w.writerows(score_rows)
print(open(out / "scenes-scores.csv").read())
