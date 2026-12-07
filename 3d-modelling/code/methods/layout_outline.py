"""Abstract room model, layout step: rectilinear room outline (walls) from the fused points.

Usage (conda env "moge"):
    python code/methods/layout_outline.py <layout-shell-run> [--out <folder>]
Reads dense.ply and room.json of a layout_shell.py run. Writes a new run folder
runs/exp<NNN>-<room>-layout-outline/ (the input run is not changed).

Steps:
  1. Main wall direction: histogram of the horizontal normal angles modulo 90 degrees (Manhattan room).
  2. Occupancy grid (5 cm) of wall points: horizontal normal, 1.0 m above the floor up to the ceiling.
     Furniture is mostly below 1.0 m, so the upper band shows the walls more cleanly. Cell kept if >= 4 points.
  3. Room region: wall cells closed over gaps up to 40 cm, holes filled, thin outside structures removed,
     component with the camera path kept, eroded by 10 cm to the inner wall surface.
  4. Outline: contour of the region, simplified (20 cm) and snapped to the two wall directions.
  5. Roof slopes: sloped planes (20 to 70 degrees); walls under a slope end at the knee height.
Output: room.json = input room.json + "polygon" (outline, metres), "walls" (one segment per polygon
edge, with height at both ends), "slopes" (3D quads), "floor_area_m2", "manhattan_angle_deg"; layout.png; index.html + lib/ (browser viewer).
"""
import argparse
import json
import re
import shutil
from pathlib import Path

import cv2
import numpy as np
import open3d as o3d

RES = 0.05  # grid cell, m
ROOT = Path(__file__).resolve().parents[2]  # 3d-modelling


def rectilinear(poly):
    """Snap a closed polygon to axis-parallel edges: merge consecutive edges of the same orientation,
    then each vertex takes x from its vertical edge and y from its horizontal edge."""
    p = [np.asarray(v, float) for v in poly]
    for _ in range(len(p)):
        n = len(p)
        if n < 4:
            break
        horiz = [abs(p[(i + 1) % n][0] - p[i][0]) >= abs(p[(i + 1) % n][1] - p[i][1]) for i in range(n)]
        drop = [i for i in range(n) if horiz[i - 1] == horiz[i]]  # vertex between two edges of the same type
        if not drop:
            break
        p.pop(drop[0])
    n = len(p)
    horiz = [abs(p[(i + 1) % n][0] - p[i][0]) >= abs(p[(i + 1) % n][1] - p[i][1]) for i in range(n)]
    # Edge coordinate: mean y of a horizontal edge, mean x of a vertical edge.
    coord = [(p[i][1] + p[(i + 1) % n][1]) / 2 if horiz[i] else (p[i][0] + p[(i + 1) % n][0]) / 2 for i in range(n)]
    out = []
    for i in range(n):
        a, b = i - 1, i  # edge before and after vertex i
        x = coord[a] if not horiz[a] else coord[b]
        y = coord[a] if horiz[a] else coord[b]
        out.append([x, y])
    return np.array(out)


def roof_slopes(pc, X, N, top, poly, walls, th):
    """Sloped ceiling parts (attic): planes with a slope of 20 to 70 degrees above 0.5 m.
    Normal families are found from a histogram of the point normals, then one RANSAC plane per family.
    A wall gets a slope if the plane descends towards it (horizontal plane normal close to the outward
    wall normal) and meets the wall line between 0.1 m and the ceiling. The downhill direction is snapped to the wall directions. The wall then ends at this
    knee height and a sloped quad connects it to the flat ceiling. Changes walls in place."""
    nz = np.abs(N[:, 2])
    cand = (nz > 0.34) & (nz < 0.94) & (X[:, 2] > 0.5) & (X[:, 2] < top - 0.03)
    n_all = N * np.sign(N[:, 2:3])
    signed = 0.5 * (np.dot(poly[:, 0], np.roll(poly[:, 1], -1)) - np.dot(poly[:, 1], np.roll(poly[:, 0], -1)))
    planes, slopes = [], []
    for _ in range(4):
        idx = np.where(cand)[0]
        if len(idx) < 2000:
            break
        n = n_all[idx]
        az = np.arctan2(n[:, 1], n[:, 0])
        sl = np.arccos(np.clip(n[:, 2], -1, 1))
        hist, ae, se = np.histogram2d(az, sl, bins=[36, 10], range=[[-np.pi, np.pi], [0.35, 1.22]])
        i, j = np.unravel_index(np.argmax(hist), hist.shape)
        c = np.array([np.cos(ae[i] + np.pi / 36) * np.sin(se[j] + 0.044),
                      np.sin(ae[i] + np.pi / 36) * np.sin(se[j] + 0.044), np.cos(se[j] + 0.044)])
        fam = idx[n @ c > np.cos(np.radians(15))]
        cand[fam] = False
        if len(fam) < 1500:
            continue
        q = pc.select_by_index(fam)
        (a, b, cc, d), inl = q.segment_plane(0.04, 3, 3000)
        pn = np.array([a, b, cc]) * np.sign(cc)
        if pn @ c < np.cos(np.radians(20)) or len(inl) < 800:
            continue
        # Snap the downhill direction to the nearest wall direction (Manhattan), keep the slope angle,
        # then refit the offset as the median over the inliers.
        az = np.arctan2(pn[1], pn[0])
        az = th + np.round((az - th) / (np.pi / 2)) * np.pi / 2
        sl = np.arccos(pn[2])
        pn = np.array([np.cos(az) * np.sin(sl), np.sin(az) * np.sin(sl), np.cos(sl)])
        d = -np.median(np.asarray(q.points)[inl] @ pn)
        planes.append((pn, d, len(inl)))
    for pn, d, k in planes:
        h = pn[:2] / np.linalg.norm(pn[:2])
        rate = np.linalg.norm(pn[:2]) / pn[2]  # height gain per metre away from the wall
        for w in walls:
            a, b = np.array(w["start"]), np.array(w["end"])
            e = (b - a) / np.linalg.norm(b - a)
            out = np.array([e[1], -e[0]]) * np.sign(signed)  # outward normal of a counter-clockwise polygon
            if h @ out < 0.9:
                continue
            za, zb = [-(pn[0] * p[0] + pn[1] * p[1] + d) / pn[2] for p in (a, b)]
            if not (0.1 < za < top - 0.1 and 0.1 < zb < top - 0.1):
                continue
            w["height_start"], w["height_end"] = round(float(za), 3), round(float(zb), 3)
            ta, tb = a - out * (top - za) / rate, b - out * (top - zb) / rate
            slopes.append({"corners": [[*a.round(3), round(float(za), 3)], [*b.round(3), round(float(zb), 3)],
                                       [*tb.round(3), round(top, 3)], [*ta.round(3), round(top, 3)]],
                           "slope_deg": round(float(np.degrees(np.arctan(rate))), 1), "inliers": k})
    print(f"roof slopes: {len(planes)} planes, {len(slopes)} walls with a slope")
    return slopes


def layout(src, run):
    room = json.load(open(src / "room.json"))
    room["source_shell"] = str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src)
    room.pop("walls", None)
    top = room["ceiling"]
    cams = np.array(room["camera_path"])
    pc = o3d.io.read_point_cloud(str(src / "dense.ply"))
    pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=0.08, max_nn=30))
    X, N = np.asarray(pc.points), np.asarray(pc.normals)

    vert = np.abs(N[:, 2]) < 0.2
    ang = np.mod(np.arctan2(N[vert, 1], N[vert, 0]), np.pi / 2)
    hist, edges = np.histogram(ang, 90, range=(0, np.pi / 2))
    th = (edges[np.argmax(hist)] + edges[np.argmax(hist) + 1]) / 2
    rot = np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]])  # world -> aligned
    XY, C = X[:, :2] @ rot.T, cams[:, :2] @ rot.T

    band = vert & (X[:, 2] > 1.0) & (X[:, 2] < top - 0.05)
    lo = np.minimum(XY.min(0), C.min(0)) - 0.5
    shape = (np.ceil((np.maximum(XY.max(0), C.max(0)) + 0.5 - lo) / RES).astype(int))[::-1]  # rows = y
    occ = np.zeros(shape, np.uint16)
    ij = ((XY[band] - lo) / RES).astype(int)
    np.add.at(occ, (ij[:, 1], ij[:, 0]), 1)
    occ = (occ >= 4).astype(np.uint8)
    # Room region: wall cells closed over gaps up to 40 cm, holes filled (furniture and noise inside),
    # thin structures outside the walls (reflections, single lines) removed by an opening.
    closed = cv2.morphologyEx(occ, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)))
    inv = (1 - closed).astype(np.uint8)
    border = np.zeros((shape[0] + 2, shape[1] + 2), np.uint8)
    cv2.floodFill(inv, border, (0, 0), 2)  # outside = 2, holes stay 1
    region = ((inv == 1) | (closed == 1)).astype(np.uint8)
    region = cv2.morphologyEx(region, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (13, 13)))
    # Keep the component that contains the camera path.
    nlab, lab = cv2.connectedComponents(region)
    cij = ((C - lo) / RES).astype(int)
    ids, counts = np.unique([lab[y, x] for x, y in cij if lab[y, x] > 0], return_counts=True)
    region = (lab == ids[np.argmax(counts)]).astype(np.uint8)
    # The outer face of the wall band is about 10 cm outside the wall surface.
    region = cv2.erode(region, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))
    cnts, _ = cv2.findContours(region, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnt = max(cnts, key=cv2.contourArea)
    approx = cv2.approxPolyDP(cnt, 4, True).reshape(-1, 2).astype(float)  # 20 cm tolerance
    poly_a = rectilinear(approx * RES + lo)  # aligned frame, metres
    poly = poly_a @ rot  # back to world (rot is orthonormal)

    walls = [{"start": poly[i].round(3).tolist(), "end": poly[(i + 1) % len(poly)].round(3).tolist(),
              "height_start": round(top, 3), "height_end": round(top, 3)} for i in range(len(poly))]
    slopes = roof_slopes(pc, X, N, top, poly, walls, th)
    area = 0.5 * abs(np.dot(poly[:, 0], np.roll(poly[:, 1], 1)) - np.dot(poly[:, 1], np.roll(poly[:, 0], 1)))
    room.update({"manhattan_angle_deg": round(float(np.degrees(th)), 2), "polygon": poly.round(3).tolist(),
                 "floor_area_m2": round(float(area), 2), "walls": walls, "slopes": slopes})
    json.dump(room, open(run / "room.json", "w"), indent=1)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ext = [lo[0], lo[0] + shape[1] * RES, lo[1], lo[1] + shape[0] * RES]
    fig, ax = plt.subplots(1, 2, figsize=(14, 7))
    ax[0].imshow(occ, origin="lower", cmap="Greys", extent=ext)
    ax[0].set_title("Wall points 1.0 m to ceiling, 5 cm cells (aligned)")
    ax[1].imshow(region * 0.3 + occ, origin="lower", cmap="Greys", extent=ext, vmax=1.3)
    ax[1].plot(*np.vstack([poly_a, poly_a[:1]]).T, "b-", lw=2.5, label="outline")
    ax[1].plot(C[:, 0], C[:, 1], "r-", lw=0.7, label="camera path")
    ax[1].legend(loc="upper right")
    ax[1].set_title(f"Room region and outline: {len(walls)} walls, {area:.1f} m2")
    for a in ax:
        a.set_xlabel("m")
    fig.tight_layout()
    fig.savefig(run / "layout.png", dpi=90)
    print(f"layout: angle {np.degrees(th):.1f} deg, {len(walls)} walls, floor area {area:.1f} m2")
    return room


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shell_run", type=Path)
    ap.add_argument("--out", type=Path, help="output folder for tests (default: next run folder)")
    a = ap.parse_args()
    src = a.shell_run.resolve()
    if a.out:
        run = a.out
    else:
        room_id = re.match(r"exp\d{3}-(.+?)-(room-shell|layout-shell)$", src.name).group(1)
        nums = [int(m.group(1)) for p in (ROOT / "runs").iterdir() if (m := re.match(r"exp(\d{3})", p.name))]
        run = ROOT / "runs" / f"exp{max(nums, default=0) + 1:03d}-{room_id}-layout-outline"
    run.mkdir(parents=True, exist_ok=True)
    print("Run:", run)
    layout(src, run)
    shutil.copy(ROOT / "code/viewer/room.html", run / "index.html")
    (run / "lib").mkdir(exist_ok=True)
    shutil.copy(ROOT / "code/viewer/lib/three.module.js", run / "lib")
    shutil.copy(ROOT / "code/viewer/lib/LICENSE-three", run / "lib")


if __name__ == "__main__":
    main()
