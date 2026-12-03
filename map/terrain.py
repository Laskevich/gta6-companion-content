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

from trace import FRAME, IGNORE, factor, odd, scaled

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


def long_thin(mask, min_span, f):
    """Keeps connected pieces that are long, or long and thin; letters and signs are compact blobs."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    w, h, area = stats[:, cv2.CC_STAT_WIDTH], stats[:, cv2.CC_STAT_HEIGHT], stats[:, cv2.CC_STAT_AREA]
    span = np.maximum(w, h)
    ok = (span >= 150 * f) | ((span >= min_span * f) & (area / np.maximum(w * h, 1) < 0.4))
    ok[0] = False
    return ok[lab]


def prune(skel, n):
    """Removes short spurs: strips end points n times, so lines join up between real junctions."""
    skel = skel.astype(np.uint8).copy()
    kernel = np.ones((3, 3), np.float32)
    kernel[1, 1] = 0
    for _ in range(n):
        count = cv2.filter2D(skel, -1, kernel, borderType=cv2.BORDER_CONSTANT)
        ends = (skel == 1) & (count <= 1)
        if not ends.any():
            break
        skel[ends] = 0
    return skel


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


def polygons(mask, min_area, scale, eps=2.2):
    contours, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    shapes = []
    for i, c in enumerate(contours):
        is_hole = hier[0][i][3] != -1
        if cv2.contourArea(c) < min_area:
            continue
        approx = cv2.approxPolyDP(c, eps, True)
        if len(approx) < 3:
            continue
        shapes.append({"hole": bool(is_hole),
                       "points": [[round(float(p[0][0]) * scale, 1), round(float(p[0][1]) * scale, 1)] for p in approx]})
    return shapes


def main():
    raw = np.array(Image.open(sys.argv[1]).convert("RGB"))
    f = factor(raw.shape[1])
    K = lambda n: odd(n, f)  # kernel of n base pixels
    A = lambda n: n * f * f  # area of n base pixels
    x0, y0, x1, y1 = scaled(FRAME, f)
    raw = raw[y0:y1, x0:x1]
    H, W = raw.shape[:2]
    scale = 1000 / W
    ignore = np.zeros((H, W), bool)
    pad = int(16 * f)
    for ax0, ay0, ax1, ay1 in (scaled(bx, f) for bx in IGNORE):
        ignore[max(ay0 - y0 - pad, 0):ay1 - y0 + pad, max(ax0 - x0 - pad, 0):ax1 - x0 + pad] = True

    # Place names are white text too: blank a box around every label before finding roads.
    text = ignore.copy()
    big_text = ignore.copy()
    # Half box per kind, in base pixels; long names get wider boxes.
    for lab in json.loads((HERE / "labels.json").read_text(encoding="utf-8")):
        per_char, bh = {"county": (12, 38), "city": (7, 14), "route": (5, 14)}.get(lab["kind"], (3, 9))
        bw, bh = int(max(min(len(lab["name"]), 18) * per_char, 14) * f), int(bh * f)
        cx, cy = int(lab["x"] / scale), int(lab["y"] / scale)
        text[max(cy - bh, 0):cy + bh, max(cx - bw, 0):cx + bw] = True
        if lab["kind"] in ("county", "city"):
            big_text[max(cy - bh, 0):cy + bh, max(cx - bw, 0):cx + bw] = True

    # Roads: pure white lines are highways and main roads; minor roads are faint light lines,
    # found as pixels brighter than their surroundings. Letters and signs are compact blobs
    # and are dropped; roads are long and thin.
    r, g, b = (raw[..., i].astype(int) for i in range(3))
    lum = (r + g + b) / 3
    bg = cv2.medianBlur(lum.astype(np.uint8), K(21)).astype(int)
    # Thin bright lines stand out in a top-hat of the luminance (large bright areas drop out).
    tophat = cv2.morphologyEx(cv2.medianBlur(lum.astype(np.uint8), 3), cv2.MORPH_TOPHAT,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(7), K(7)))).astype(int)
    darkest = np.min(raw, -1).astype(int)
    # Towns: grey (low saturation) once thin lines are blurred away.
    blur = cv2.medianBlur(raw, K(15)).astype(int)
    blur_lum = blur.mean(-1)
    town = ((blur.max(-1) - blur.min(-1) < 30) & (blur_lum > 130) & (blur_lum < 228)).astype(np.uint8)
    town = cv2.morphologyEx(town, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(15), K(15))))
    town = cv2.dilate(town, np.ones((K(7), K(7)), np.uint8)) > 0
    # Highways and main roads: pure white lines (minor roads are a softer, greener white).
    # In towns every street is white, so there they count as streets.
    white = (darkest > 212) & ~big_text & ~town
    # In towns, highways are the wide white bands (streets are narrower).
    wide_white = ((darkest > 225) & town & ~big_text).astype(np.uint8)
    wide_white = cv2.morphologyEx(wide_white, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(4), K(4))))
    white |= cv2.dilate(wide_white, np.ones((K(3), K(3)), np.uint8)) > 0
    # The poster's grid: long straight light lines across the whole sheet. Find and drop them.
    thin = tophat > 10
    grid = np.zeros_like(thin)
    for axis in (0, 1):
        share = thin.mean(axis=axis)
        for i in np.nonzero(share > 0.7)[0]:
            lo, hi = max(i - int(2 * f), 0), i + int(2 * f) + 1
            if axis == 0:
                grid[:, lo:hi] = True
            else:
                grid[lo:hi, :] = True
    white &= ~grid
    # Towns are grey (low saturation): their streets are fainter, so use a lower threshold there.
    sat = np.max(raw, -1).astype(int) - np.min(raw, -1).astype(int)
    # Bridge the gaps left by route shields and overpasses, then keep only long pieces.
    white = long_thin(cv2.morphologyEx(white.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((K(5), K(5)), np.uint8)), 60, f)
    near_white = cv2.dilate(white.astype(np.uint8), np.ones((K(5), K(5)), np.uint8)) > 0
    # Minor roads: thin light lines that are close to white (rivers are thin too, but blue).
    faint = (tophat > 20) & (darkest > 150) & ~near_white & ~text & ~town & ~grid
    street = (tophat > 9) & (darkest > 172) & ~near_white & ~text & town & ~grid
    if "-v" in sys.argv:
        print("town", town.mean(), "text", text.mean(), "near_white", near_white.mean(), "grid", grid.mean(),
              "tophat>20&light", ((tophat > 20) & (darkest > 150)).mean())
        dbg = np.zeros(town.shape + (3,), np.uint8)
        dbg[town] = (120, 120, 120)
        dbg[text] = (0, 0, 200)
        dbg[faint] = (255, 255, 0)
        dbg[(tophat > 20) & (darkest > 150) & ~faint] = (255, 0, 0)
        Image.fromarray(dbg).resize((dbg.shape[1] // 3, dbg.shape[0] // 3)).save(HERE / "debug_masks.png")
    # Rail lines are thin dark red; rivers and canals are thin water inside land.
    rail = (r - g > 15) & (r < 170) & (r - b > 0) & ~text
    water = (b - r > 70) & (g - r > 40)
    wide = cv2.morphologyEx(water.astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(9), K(9)))) > 0
    river = water & ~wide & ~text
    roads = []
    for kind, mask, min_len, min_span in (("highway", white, 4, 60), ("road", faint, 6, 60),
                                          ("street", street, 4, 24), ("rail", rail, 6, 40),
                                          ("river", river, 8, 40)):
        mask = mask.astype(np.uint8)
        if kind == "rail":
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((K(5), K(5)), np.uint8))
        keep = long_thin(mask, min_span, f).astype(np.uint8)
        keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        found = skeleton_lines(prune(zhang_suen(keep), int(8 * f)))
        if "-v" in sys.argv:
            lens = sorted(len(x) for x in found)
            print(kind, "mask", int(mask.sum()), "kept", int(keep.sum()), "lines", len(found), "longest", lens[-5:])
        for line in found:
            if len(line) < min_len * f:
                continue
            pts = np.array([[p[1], p[0]] for p in line], np.int32).reshape(-1, 1, 2)
            approx = cv2.approxPolyDP(pts, 1.1 * f, False)
            roads.append({"kind": kind,
                          "points": [[round(float(p[0][0]) * scale, 1), round(float(p[0][1]) * scale, 1)] for p in approx]})

    # Terrain classes: nearest colour centre on a smoothed image, roads filled in by the median.
    smooth = cv2.medianBlur(raw, K(7)).astype(np.float32)
    centres = np.array([c for _, c in CENTRES], np.float32)
    kinds = [k for k, _ in CENTRES]
    dist = ((smooth[:, :, None, :] - centres[None, None]) ** 2).sum(-1)
    cls = dist.argmin(-1)
    # Under roads and white place names, use the colour around them (wide median, roads excluded).
    road_ids = [i for i, kk in enumerate(kinds) if kk == "road"]
    covered = np.isin(cls, road_ids) | text
    wide = cv2.medianBlur(raw, K(31)).astype(np.float32)
    d2 = ((wide[:, :, None, :] - centres[None, None]) ** 2).sum(-1)
    d2[..., road_ids] = np.inf
    cls[covered] = d2.argmin(-1)[covered]
    layers = []
    for kind, min_area, k in LAYERS:
        ids = [i for i, kk in enumerate(kinds) if kk == kind]
        mask = (np.isin(cls, ids) & ~ignore).astype(np.uint8) * 255
        k = K(k)
        ell = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, ell)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, ell)
        mask = ((cv2.GaussianBlur(mask, (0, 0), k / 3) > 127) * 255).astype(np.uint8)
        shapes = polygons(mask, A(min_area), scale, 1.6 * f)
        layers.append({"kind": kind, "shapes": shapes})
        print(kind, len(shapes), "shapes", sum(len(s["points"]) for s in shapes), "points")
    # Relief: hillshade of the reference (brighter or darker than the surroundings) on green land,
    # as soft light and shadow patches.
    green = np.isin(cls, [i for i, kk in enumerate(kinds) if kk in ("forest", "fields", "park")])
    green = cv2.erode(green.astype(np.uint8), np.ones((K(9), K(9)), np.uint8)) > 0
    lum_s = cv2.GaussianBlur(cv2.medianBlur(lum.astype(np.uint8), K(9)).astype(np.float32), (0, 0), 3 * f)
    shade = lum_s - cv2.GaussianBlur(lum_s, (0, 0), 25 * f)
    for kind, sel in (("light", shade > 7), ("shadow", shade < -7)):
        mask = ((sel & green & ~ignore).astype(np.uint8)) * 255
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((K(5), K(5)), np.uint8))
        shapes = polygons(mask, A(250), scale, 2 * f)
        layers.append({"kind": kind, "shapes": shapes})
        print(kind, len(shapes), "shapes", sum(len(s["points"]) for s in shapes), "points")
    # City blocks: in towns, building blocks are darker than the streets around them.
    blocks = ((bg - lum > 6) & town & ~text & ~water).astype(np.uint8) * 255
    blocks = cv2.morphologyEx(blocks, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(3), K(3))))
    shapes = [sh for sh in polygons(blocks, A(40), scale, 1.4 * f) if not sh["hole"]]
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
