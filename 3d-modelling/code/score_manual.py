"""Score the manually labelled asset points.

Usage: python code/score_manual.py
Reads results/manual-check.csv (one row per point, label correct | duplicate | false_positive)
and data/scenes/<scene>/ground-truth.csv. Types with an empty ground truth are skipped.
correct is capped at the ground truth per type; missed = ground truth - correct.
Writes results/manual-scores.csv with one row per run and asset type plus one "all" row per run
and one per device (all scenes pooled).
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEVICES = ["s25", "glasses", "insta360"]

truth = {}
for gt_file in sorted(ROOT.glob("data/scenes/scene*/ground-truth.csv")):
    for r in csv.DictReader(open(gt_file)):
        if r["count"].strip():
            truth[(gt_file.parent.name, r["prompt"])] = int(r["count"])

labels = defaultdict(lambda: defaultdict(int))  # (scene, device, asset) -> label -> n
runs = {}
for r in csv.DictReader(open(ROOT / "results/manual-check.csv")):
    labels[(r["scene"], r["device"], r["asset"])][r["label"]] += 1
    runs[(r["scene"], r["device"])] = r["run"]


def score(gt, correct, duplicate, false_positive):
    capped = min(correct, gt)
    detected = correct + duplicate + false_positive
    return [gt, detected, capped, duplicate, false_positive + correct - capped, gt - capped,
            f"{capped / detected:.2f}" if detected else "", f"{capped / gt:.2f}" if gt else ""]


rows = []
pooled = defaultdict(lambda: [0, 0, 0, 0])
for (scene, device), run in sorted(runs.items(), key=lambda k: (k[0][0], DEVICES.index(k[0][1]))):
    total = [0, 0, 0, 0]
    for (s, asset), gt in sorted(truth.items()):
        if s != scene:
            continue
        lab = labels[(scene, device, asset)]
        c = min(lab["correct"], gt)
        vals = [gt, c, lab["duplicate"], lab["false_positive"] + lab["correct"] - c]
        rows.append([scene, device, run, asset] + score(*vals))
        total = [a + b for a, b in zip(total, vals)]
    rows.append([scene, device, run, "all"] + score(*total))
    pooled[device] = [a + b for a, b in zip(pooled[device], total)]
for device in DEVICES:
    rows.append(["all", device, "", "all"] + score(*pooled[device]))

with open(ROOT / "results/manual-scores.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["scene", "device", "run", "asset", "ground_truth", "detected", "correct", "duplicate",
                "false_positive", "missed", "precision", "recall"])
    w.writerows(rows)
for r in rows:
    if r[3] == "all":
        print(",".join(map(str, r)))
