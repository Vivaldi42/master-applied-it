"""Rebuild the viewer of every room with the current code and link them on one overview page.

Usage:   python code/viewer/gallery.py [gallery.csv]     (default: code/viewer/gallery.csv)
View:    python3 -m http.server 8000 --bind 127.0.0.1 --directory runs/exp<NNN>-all-gallery

gallery.csv: room, asset, colmap_run, splat_run, detection_run (existing runs, not repeated).
Per room the marking (mark_asset.py), the metres (locate.py, only if data/<room>/reference.csv has
rows for the COLMAP run) and the viewer (make_viewer.py) are repeated. Each gets its own run folder.
The gallery folder holds index.html and one link per room viewer.
"""
import csv
import html
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNS = os.path.join(ROOT, "runs")


def next_run(room, suffix):
    numbers = [int(m.group(1)) for n in os.listdir(RUNS) if (m := re.match(r"exp(\d{3})", n))]
    return os.path.join(RUNS, f"exp{max(numbers, default=0) + 1:03d}-{room}-{suffix}")


def run(*cmd):
    print("$", " ".join(cmd), flush=True)
    subprocess.run([sys.executable, *cmd], check=True)


def main():
    table = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "code", "viewer", "gallery.csv")
    rows = []
    for r in csv.DictReader(open(table)):
        room, colmap, splat = r["room"], os.path.join(RUNS, r["colmap_run"]), os.path.join(RUNS, r["splat_run"])
        det = os.path.join(RUNS, r["detection_run"], "detect", r["asset"].replace(" ", "_"), "detections.csv")
        mark = next_run(room, "mark")
        run(os.path.join(ROOT, "code", "methods", "mark_asset.py"), os.path.join(colmap, "sparse", "main-txt"), det, mark)
        extra = []
        ref = os.path.join(ROOT, "data", room, "reference.csv")
        if os.path.isfile(ref) and any(x["colmap_run"] == r["colmap_run"] for x in csv.DictReader(open(ref))):
            locate = next_run(room, "locate")
            run(os.path.join(ROOT, "code", "methods", "locate.py"), colmap, mark, ref, locate)
            extra = [locate]
        viewer = next_run(room, "viewer")
        run(os.path.join(ROOT, "code", "viewer", "make_viewer.py"), colmap, splat, mark, det, viewer, *extra)
        found = sum(1 for _ in open(os.path.join(mark, "assets.csv"))) - 1
        truth = next((x["count"] for x in csv.DictReader(open(os.path.join(ROOT, "data", room, "ground-truth.csv")))
                      if x["prompt"] == r["asset"]), "")
        rows.append((room, r["asset"], found, truth, "metres" if extra else "model units", viewer))

    gallery = next_run("all", "gallery")
    os.makedirs(gallery)
    for room, *_, viewer in rows:
        os.symlink(os.path.relpath(viewer, gallery), os.path.join(gallery, room))
    items = "".join(f'<tr><td><a href="{room}/">{room}</a></td><td>{html.escape(asset)}</td><td>{found}</td>'
                    f'<td>{truth}</td><td>{unit}</td><td>{os.path.basename(viewer)}</td></tr>'
                    for room, asset, found, truth, unit, viewer in rows)
    with open(os.path.join(gallery, "index.html"), "w") as f:
        f.write(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>3D models</title>
<style>body{{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:32px}}
td,th{{padding:4px 14px 4px 0;text-align:left}}a{{color:#0ff}}</style></head><body>
<h1>3D models from video</h1><table><tr><th>Room</th><th>Asset</th><th>Found</th><th>Truth</th>
<th>Coordinates</th><th>Viewer run</th></tr>{items}</table></body></html>
""")
    print(f"\ngallery: {gallery}")
    print(f"  python3 -m http.server 8000 --bind 127.0.0.1 --directory {os.path.relpath(gallery, ROOT)}")


if __name__ == "__main__":
    main()
