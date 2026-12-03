"""Traces terrain (forest, fields, towns, beaches, shallow water) and roads from the reference map
into our own simplified shapes and lines.

Usage: python map/terrain.py <reference.png> -> map/terrain.json
Like trace.py, the reference is only read here and never shipped. Each colour class is
smoothed into broad patches and simplified, and roads become centre lines, so the result
is our own drawing in map units (0..1000 wide).
"""
import json
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

from trace import FRAME, IGNORE

HERE = pathlib.Path(__file__).resolve().parent

# Colour classes of the reference (RGB centres from k-means). Several centres can share a kind.
CENTRES = [
    ("deep", (1, 174, 202)), ("deep", (4, 162, 187)),
    ("shallows", (34, 182, 206)), ("shallows", (64, 188, 209)), ("shallows", (102, 195, 210)),
    ("forest", (61, 134, 109)), ("forest", (83, 151, 134)),
    ("fields", (102, 161, 151)), ("fields", (136, 166, 161)),
    ("urban", (162, 177, 184)), ("urban", (198, 212, 213)),
    ("road", (244, 248, 248)),
    ("sand", (193, 185, 156)),
    ("park", (114, 142, 116)),
]
# Drawing order, bottom to top; minimum patch area (reference px) and smoothing per kind.
LAYERS = [
    ("shallows", 900, 9),
    ("fields", 500, 7),
    ("forest", 500, 7),
    ("park", 400, 5),
    ("sand", 150, 3),
    ("urban", 300, 5),
]


def zhang_suen(mask):
    """Thins a 0/1 mask to one-pixel centre lines (Zhang-Suen), vectorised."""
    img = np.pad(mask.astype(np.uint8), 1)
    while True:
        changed = False
        for step in (0, 1):
            p2, p3, p4 = img[:-2, 1:-1], img[:-2, 2:], img[1:-1, 2:]
            p5, p6, p7 = img[2:, 2:], img[2:, 1:-1], img[2:, :-2]
            p8, p9 = img[1:-1, :-2], img[:-2, :-2]
            ring = [p2, p3, p4, p5, p6, p7, p8, p9, p2]
            b = sum(ring[:8])
            a = sum(((ring[i] == 0) & (ring[i + 1] == 1)).astype(np.uint8) for i in range(8))
            c = img[1:-1, 1:-1] == 1
            if step == 0:
                cond = (p2 * p4 * p6 == 0) & (p4 * p6 * p8 == 0)
            else:
                cond = (p2 * p4 * p8 == 0) & (p2 * p6 * p8 == 0)
            kill = c & (b >= 2) & (b <= 6) & (a == 1) & cond
            if kill.any():
                img[1:-1, 1:-1][kill] = 0
                changed = True
        if not changed:
            return img[1:-1, 1:-1]


def skeleton_lines(skel):
    """Splits a one-pixel skeleton into polylines between end points and real junctions."""
    on = set(zip(*(a.tolist() for a in np.nonzero(skel))))
    ring = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]

    def around(p):
        return [(p[0] + dy, p[1] + dx) for dy, dx in ring if (p[0] + dy, p[1] + dx) in on]

    def crossings(p):
        v = [(p[0] + dy, p[1] + dx) in on for dy, dx in ring]
        return sum(1 for i in range(8) if not v[i] and v[(i + 1) % 8])

    nodes = {p for p in on if crossings(p) != 2}
    used = set()
    lines = []

    def walk(start, nxt):
        line = [start]
        prev, cur = start, nxt
        while True:
            line.append(cur)
            if cur in nodes:
                break
            used.add(cur)
            step = [q for q in around(cur) if q != prev and q not in used and q not in line[-4:]]
            if not step:
                break
            # Prefer straight (4-connected) steps so staircases are not split.
            step.sort(key=lambda q: abs(q[0] - cur[0]) + abs(q[1] - cur[1]))
            prev, cur = cur, step[0]
        return line

    for n in nodes:
        for q in around(n):
            if q in used or q in nodes and frozenset((n, q)) in used:
                continue
            if q in nodes:
                used.add(frozenset((n, q)))
                continue
            lines.append(walk(n, q))
    for p in list(on):
        if p in used or p in nodes:
            continue
        nb = around(p)
        if nb:
            used.add(p)
            lines.append(walk(p, nb[0]))
    return lines


def polygons(mask, min_area, scale):
    contours, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    shapes = []
    for i, c in enumerate(contours):
        is_hole = hier[0][i][3] != -1
        if cv2.contourArea(c) < min_area:
            continue
        approx = cv2.approxPolyDP(c, 2.2, True)
        if len(approx) < 3:
            continue
        shapes.append({"hole": bool(is_hole),
                       "points": [[round(float(p[0][0]) * scale, 1), round(float(p[0][1]) * scale, 1)] for p in approx]})
    return shapes


def main():
    raw = np.array(Image.open(sys.argv[1]).convert("RGB"))
    x0, y0, x1, y1 = FRAME
    raw = raw[y0:y1, x0:x1]
    H, W = raw.shape[:2]
    scale = 1000 / W
    ignore = np.zeros((H, W), bool)
    for ax0, ay0, ax1, ay1 in IGNORE:
        ignore[max(ay0 - y0 - 16, 0):ay1 - y0 + 16, max(ax0 - x0 - 16, 0):ax1 - x0 + 16] = True

    # Place names are white text too: blank a box around every label before finding roads.
    text = ignore.copy()
    big_text = ignore.copy()
    boxes = {"county": (150, 26), "city": (75, 20), "area": (60, 16), "water": (60, 16)}
    for lab in json.loads((HERE / "labels.json").read_text(encoding="utf-8")):
        bw, bh = boxes.get(lab["kind"], (50, 14))
        cx, cy = int(lab["x"] / scale), int(lab["y"] / scale)
        text[max(cy - bh, 0):cy + bh, max(cx - bw, 0):cx + bw] = True
        if lab["kind"] == "county":
            big_text[max(cy - bh, 0):cy + bh, max(cx - bw, 0):cx + bw] = True

    # Roads: pure white lines are highways and main roads; minor roads are faint light lines,
    # found as pixels brighter than their surroundings. Letters and signs are compact blobs
    # and are dropped; roads are long and thin.
    r, g, b = (raw[..., i].astype(int) for i in range(3))
    lum = (r + g + b) / 3
    bg = cv2.medianBlur(lum.astype(np.uint8), 21).astype(int)
    white = (r > 215) & (g > 215) & (b > 215) & ~big_text
    # Towns are grey (low saturation): their streets are fainter, so use a lower threshold there.
    sat = np.max(raw, -1).astype(int) - np.min(raw, -1).astype(int)
    town = cv2.dilate(((sat < 32) & (lum > 130) & (lum < 225)).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    town = cv2.morphologyEx(town.astype(np.uint8), cv2.MORPH_OPEN, np.ones((25, 25), np.uint8)) > 0
    faint = (lum - bg > 16) & ~white & ~text & ~town
    street = (lum - bg > 7) & ~white & ~text & town
    # Rail lines are thin dark red; rivers and canals are thin water inside land.
    rail = (r - g > 15) & (r < 170) & (r - b > 0) & ~text
    water = (b - r > 70) & (g - r > 40)
    wide = cv2.morphologyEx(water.astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
    river = water & ~wide & ~text
    roads = []
    for kind, mask, min_len, min_span in (("highway", white, 30, 60), ("road", faint, 30, 60),
                                          ("street", street, 10, 24), ("rail", rail, 20, 40),
                                          ("river", river, 20, 40)):
        mask = mask.astype(np.uint8)
        if kind in ("highway", "rail"):
            # Bridge the gaps left by route shields, overpasses and labels.
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
        keep = np.zeros_like(mask)
        for i in range(1, n):
            w, h, area = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT], stats[i, cv2.CC_STAT_AREA]
            if max(w, h) >= 150 or (max(w, h) >= min_span and area / (w * h) < 0.4):
                keep[lab == i] = 1
        keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        for line in skeleton_lines(zhang_suen(keep)):
            if len(line) < min_len:
                continue
            pts = np.array([[p[1], p[0]] for p in line], np.int32).reshape(-1, 1, 2)
            approx = cv2.approxPolyDP(pts, 1.4, False)
            roads.append({"kind": kind,
                          "points": [[round(float(p[0][0]) * scale, 1), round(float(p[0][1]) * scale, 1)] for p in approx]})

    # Terrain classes: nearest colour centre on a smoothed image, roads filled in by the median.
    smooth = cv2.medianBlur(raw, 7).astype(np.float32)
    centres = np.array([c for _, c in CENTRES], np.float32)
    kinds = [k for k, _ in CENTRES]
    dist = ((smooth[:, :, None, :] - centres[None, None]) ** 2).sum(-1)
    cls = dist.argmin(-1)
    # Under roads and white place names, use the colour around them (wide median, roads excluded).
    road_ids = [i for i, kk in enumerate(kinds) if kk == "road"]
    covered = np.isin(cls, road_ids) | text
    wide = cv2.medianBlur(raw, 31).astype(np.float32)
    d2 = ((wide[:, :, None, :] - centres[None, None]) ** 2).sum(-1)
    d2[..., road_ids] = np.inf
    cls[covered] = d2.argmin(-1)[covered]
    layers = []
    for kind, min_area, k in LAYERS:
        ids = [i for i, kk in enumerate(kinds) if kk == kind]
        mask = (np.isin(cls, ids) & ~ignore).astype(np.uint8) * 255
        ell = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, ell)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, ell)
        mask = ((cv2.GaussianBlur(mask, (0, 0), k / 3) > 127) * 255).astype(np.uint8)
        shapes = polygons(mask, min_area, scale)
        layers.append({"kind": kind, "shapes": shapes})
        print(kind, len(shapes), "shapes", sum(len(s["points"]) for s in shapes), "points")
    # Relief: hillshade of the reference (brighter or darker than the surroundings) on green land,
    # as soft light and shadow patches.
    green = np.isin(cls, [i for i, kk in enumerate(kinds) if kk in ("forest", "fields", "park")])
    green = cv2.erode(green.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    lum_s = cv2.GaussianBlur(cv2.medianBlur(lum.astype(np.uint8), 9).astype(np.float32), (0, 0), 3)
    shade = lum_s - cv2.GaussianBlur(lum_s, (0, 0), 25)
    for kind, sel in (("light", shade > 7), ("shadow", shade < -7)):
        mask = ((sel & green & ~ignore).astype(np.uint8)) * 255
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        shapes = polygons(mask, 250, scale)
        layers.append({"kind": kind, "shapes": shapes})
        print(kind, len(shapes), "shapes", sum(len(s["points"]) for s in shapes), "points")
    # City blocks: in towns, building blocks are darker than the streets around them.
    blocks = ((bg - lum > 6) & town & ~text & ~water).astype(np.uint8) * 255
    blocks = cv2.morphologyEx(blocks, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    shapes = [sh for sh in polygons(blocks, 40, scale) if not sh["hole"]]
    layers.append({"kind": "blocks", "shapes": shapes})
    print("blocks", len(shapes), "shapes", sum(len(sh["points"]) for sh in shapes), "points")
    out = {"layers": layers, "roads": roads}
    for kind in ("highway", "road", "street", "rail", "river"):
        rs = [r for r in roads if r["kind"] == kind]
        print(kind, len(rs), "lines", sum(len(r["points"]) for r in rs), "points")
    (HERE / "terrain.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print("terrain.json", (HERE / "terrain.json").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
