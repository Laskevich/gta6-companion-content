"""Traces land, terrain and roads from a reference raster that is already on the map grid.

Usage: python map/trace_units.py <units.png> [px_per_unit] [-v]   -> map/land.json + map/terrain.json
The reference (e.g. store/promo/src/leonida-units-4.png, warped from the gta6map.io mosaic with
its affine) is only read here and never shipped. Like trace.py / terrain.py, every class is
smoothed and simplified into our own shapes and centre lines in map units (0..1000 wide), and
the app draws them in our own colours. Then run build_map.py.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

from terrain import long_thin, polygons, prune, skeleton_lines, zhang_suen

HERE = pathlib.Path(__file__).resolve().parent
Image.MAX_IMAGE_PIXELS = None
BASE_PX_PER_UNIT = 1.746     # the poster scale the kernel sizes below were tuned at

# Colour classes of the reference (RGB centres from k-means on the warped mosaic).
CENTRES = [
    ("deep", (49, 138, 158)), ("deep", (57, 144, 165)),
    ("shelf", (62, 152, 175)), ("shelf", (66, 158, 181)),
    ("shallows", (79, 167, 184)), ("shallows", (92, 173, 188)),
    ("lake", (105, 167, 182)), ("lake", (124, 176, 188)), ("lake", (118, 170, 181)),
    ("forest", (80, 120, 95)), ("forest", (90, 134, 115)), ("forest", (100, 142, 113)),
    ("fields", (112, 153, 133)), ("fields", (115, 152, 136)), ("fields", (122, 158, 144)),
    ("park", (124, 148, 112)), ("park", (137, 166, 153)), ("park", (153, 179, 165)),
    ("urban", (157, 165, 177)), ("urban", (170, 176, 186)), ("urban", (182, 187, 197)),
    ("urban", (169, 178, 183)), ("urban", (180, 187, 194)), ("urban", (201, 203, 207)),
    ("urban", (205, 207, 215)),
    ("road", (238, 239, 241)),
    ("sand", (189, 183, 154)),
]
LAYERS = [
    ("shelf", 1500, 11),
    ("shallows", 900, 9),
    ("fields", 400, 7),
    ("forest", 400, 7),
    ("park", 250, 5),
    ("sand", 120, 3),
    ("urban", 250, 5),
]


def highway_mask(raw, lum, text, allowed, f, K, A):
    """Cream highway lines as a 0/1 mask: strong cream pixels, grown into weak cream connected to
    them, dashes and label gaps joined end to end, short stray pieces dropped."""
    r, g, b = (raw[..., i].astype(int) for i in range(3))
    warm, darkest = (r + g) / 2 - b, np.min(raw, -1).astype(int)
    strong = (lum > 195) & (warm > 6) & (darkest > 165) & allowed & ~text
    weak = (lum > 182) & (warm > 3) & (darkest > 150) & allowed & ~text
    weak = cv2.morphologyEx((weak | strong).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((K(3), K(3)), np.uint8))
    n, lab = cv2.connectedComponents(weak, connectivity=8)
    hit = np.zeros(n, bool)
    hit[np.unique(lab[strong])] = True
    hit[0] = False
    m = hit[lab].astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(7), K(7))))
    # drop short specks; a straight double carriageway closes into a solid band, so judge by span only
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.maximum(st[:, cv2.CC_STAT_WIDTH], st[:, cv2.CC_STAT_HEIGHT]) >= 20 * f
    keep[0] = False
    m = keep[lab].astype(np.uint8)
    # join pieces whose ends point at each other
    near_strong = cv2.dilate(strong.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    near_wide = cv2.dilate(strong.astype(np.uint8), np.ones((K(5), K(5)), np.uint8)) > 0
    band = cv2.distanceTransform(m, cv2.DIST_L2, 3)     # half-width of the closed highway band

    def creamy(l):          # share of a piece that runs on strong cream: golf paths are mostly weak
        ys, xs = np.array([q[0] for q in l]), np.array([q[1] for q in l])
        # a double carriageway closes into a wide band whose centre runs between the two cream lines
        near = near_wide if np.median(band[ys, xs]) >= 4 else near_strong
        return near[ys, xs].mean()

    def smooth_long(l):     # a long piece that hardly bends is a highway even where its cream is faint
        a, b, c = np.array(l[0], float), np.array(l[len(l) // 2], float), np.array(l[-1], float)
        return len(l) >= 30 * f and np.linalg.norm(c - a) >= 0.85 * len(l) and             np.linalg.norm(b - a) + np.linalg.norm(c - b) <= 1.08 * np.linalg.norm(c - a)
    lines = [l for l in skeleton_lines(prune(zhang_suen(m), int(4 * f))) if len(l) >= 4 * f and (creamy(l) >= 0.4 or creamy(l) >= 0.15 and smooth_long(l))]
    joined = np.zeros_like(m)
    for l in lines:
        cv2.polylines(joined, [np.array([[q[1], q[0]] for q in l], np.int32)], False, 1, 3)
    for (y1, x1), (y2, x2) in join_ends(lines, 50 * f, 4 * f):
        cv2.line(joined, (int(x1), int(y1)), (int(x2), int(y2)), 1, 3)
    # keep networks that are long (a lone cream dash is a car park or a sign) and mostly strong cream;
    # a weak, winding tangle is golf-course or quarry paths, not a highway
    n, lab, st, _ = cv2.connectedComponentsWithStats(joined, 8)
    span = np.maximum(st[:, cv2.CC_STAT_WIDTH], st[:, cv2.CC_STAT_HEIGHT]).astype(float)
    area = np.bincount(lab.ravel(), minlength=n).astype(float)
    frac = np.bincount(lab.ravel(), weights=near_strong.ravel().astype(float), minlength=n) / np.maximum(area, 1)
    length = np.bincount(lab[zhang_suen(joined) > 0], minlength=n)
    winding = length / np.maximum(span, 1)
    ok = (span >= 45 * f) & ((frac >= 0.45) | ((frac >= 0.3) & (winding <= 1.6)))
    ok[0] = False
    return ok[lab].astype(np.uint8)


def join_ends(lines, max_gap, min_gap):
    """Pairs of line ends that face each other across a gap (both directions within ~35 degrees)."""
    ends = []
    for i, l in enumerate(lines):
        k = min(len(l) - 1, 12)
        for e, p in ((l[-1], l[-1 - k]), (l[0], l[k])):
            d = np.array(e, float) - np.array(p, float)
            nrm = np.linalg.norm(d)
            if nrm > 0:
                ends.append((i, np.array(e, float), d / nrm))
    if not ends:
        return []
    pts = np.array([e[1] for e in ends])
    cands = []
    for a in range(len(ends)):
        dist = np.linalg.norm(pts - pts[a], axis=1)
        for bi in np.nonzero((dist <= max_gap) & (dist >= 1))[0]:
            if bi <= a or ends[bi][0] == ends[a][0] and dist[bi] < 20 * min_gap:
                continue
            v = (pts[bi] - pts[a]) / dist[bi]
            ca, cb = ends[a][2] @ v, ends[bi][2] @ -v
            limit = 0.82 if dist[bi] > min_gap else 0.3
            if ca > limit and cb > limit:
                cands.append((dist[bi] * (2 - ca - cb + 0.2), a, bi))
    used, out = set(), []
    for _, a, bi in sorted(cands):
        if a in used or bi in used:
            continue
        used |= {a, bi}
        out.append((pts[a], pts[bi]))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    verbose = "-v" in sys.argv
    raw = np.array(Image.open(args[0]).convert("RGB"))
    s = float(args[1]) if len(args) > 1 else 4.0
    f = s / BASE_PX_PER_UNIT
    K = lambda n: max(1, int(round(n * f))) | 1   # odd kernel of n base pixels
    A = lambda n: n * f * f                       # area of n base pixels
    H, W = raw.shape[:2]
    scale = 1000 / W
    r, g, b = (raw[..., i].astype(int) for i in range(3))
    outside = raw.sum(-1) < 40                    # black border of the warp = open sea

    # ---- land and lakes
    water = ((b - r > 45) & (g - r > 30)) | outside
    white = (np.min(raw, -1) > 212)
    land = (~water & ~white).astype(np.uint8) * 255
    disk = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(n), K(n)))   # round: no boxy shores
    near = cv2.dilate(land, disk(25)) > 0
    land[white & near] = 255
    land = cv2.morphologyEx(land, cv2.MORPH_CLOSE, disk(5))
    land = cv2.morphologyEx(land, cv2.MORPH_OPEN, disk(3))
    land = ((cv2.GaussianBlur(land, (0, 0), 1.8 * f) > 127) * 255).astype(np.uint8)   # no stair-step shores
    n, lab, stats, _ = cv2.connectedComponentsWithStats(land, 8)
    keep = np.zeros_like(land)
    big = np.nonzero((stats[:, cv2.CC_STAT_AREA] >= A(120))            # drop specks and thin streaks
                     & (np.minimum(stats[:, cv2.CC_STAT_WIDTH], stats[:, cv2.CC_STAT_HEIGHT]) >= 1.5 * s))[0]
    keep[np.isin(lab, big[big > 0])] = 255
    contours, hier = cv2.findContours(keep, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    shapes = []
    for i, c in enumerate(contours):
        is_hole = hier[0][i][3] != -1
        if cv2.contourArea(c) < A(250 if is_hole else 120):
            continue
        approx = cv2.approxPolyDP(c, 0.9 * f, True)
        if len(approx) >= 3:
            shapes.append({"hole": bool(is_hole), "points": [[round(float(p[0][0]) * scale, 1),
                                                              round(float(p[0][1]) * scale, 1)] for p in approx]})
    land_out = {"width": 1000, "height": round(H * scale, 1), "shapes": shapes}
    (HERE / "land.json").write_text(json.dumps(land_out, separators=(",", ":")), encoding="utf-8")
    print("land", len(shapes), "shapes", sum(len(x["points"]) for x in shapes), "points")
    on_land = keep > 0

    # ---- place names (white text with a dark halo): the white letters inside label boxes, plus compact
    # white blobs; only the letters are masked, so roads running under a label survive
    boxes = np.zeros((H, W), bool)
    for lb in json.loads((HERE / "labels.json").read_text(encoding="utf-8")):
        per_char, bh = {"county": (7, 12), "city": (5, 9), "route": (4, 9)}.get(lb["kind"], (3, 6))
        bw, bh = int(max(min(len(lb["name"]), 22) * per_char, 14) * f), int(bh * f)
        cx, cy = int(lb["x"] / scale), int(lb["y"] / scale)
        boxes[max(cy - bh, 0):cy + bh, max(cx - bw, 0):cx + bw] = True
    pure = (np.min(raw, -1) > 228).astype(np.uint8)
    pure = cv2.dilate(pure, np.ones((K(3), K(3)), np.uint8))
    blob = pure.astype(bool) & ~long_thin(pure, 40, f)
    text = boxes & (cv2.dilate(pure, np.ones((K(3), K(3)), np.uint8)) > 0)
    text |= cv2.dilate(blob.astype(np.uint8), np.ones((K(5), K(5)), np.uint8)) > 0

    # ---- towns: grey-lavender (blue above green) once thin lines are blurred away
    blur = cv2.medianBlur(raw, K(15)).astype(int)
    town = ((blur[..., 2] >= blur[..., 0] + 4) & (blur[..., 2] >= blur[..., 1] + 3)
            & (blur.max(-1) - blur.min(-1) < 40) & (blur.mean(-1) > 145) & (blur.mean(-1) < 225)
            & ~cv2.dilate(water.astype(np.uint8), None).astype(bool))
    town = cv2.morphologyEx(town.astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(11), K(11))))
    town = cv2.dilate(town, np.ones((K(5), K(5)), np.uint8)) > 0

    # ---- roads: every thin line brighter than its surroundings, typed afterwards by its colour
    lum = ((r + g + b) / 3).astype(np.uint8)
    tophat = cv2.morphologyEx(cv2.medianBlur(lum, 3), cv2.MORPH_TOPHAT,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(7), K(7)))).astype(int)
    darkest = np.min(raw, -1).astype(int)
    warmth = cv2.GaussianBlur(((r + g) / 2 - b).astype(np.float32), (0, 0), 1.5)   # cream > 0 > bluish
    bridge = ~on_land & ~outside & (darkest > 190) & ~text
    near_water = cv2.dilate(water.astype(np.uint8), np.ones((K(2), K(2)), np.uint8)) > 0
    lines = ((tophat > 14) & ~near_water & on_land & ~text) | bridge   # faint white roads on green count
    lines = cv2.morphologyEx(lines.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    lines = long_thin(lines, 22, f).astype(np.uint8)
    river = water & on_land
    river = river & ~(cv2.morphologyEx(river.astype(np.uint8), cv2.MORPH_OPEN,
                                       cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(9), K(9)))) > 0)
    if verbose:
        dbg = np.zeros((H, W, 3), np.uint8)
        dbg[town] = (90, 90, 90)
        dbg[text] = (0, 0, 160)
        dbg[lines > 0] = (255, 255, 255)
        dbg[(lines > 0) & (warmth > 5)] = (255, 120, 0)
        dbg[river] = (0, 200, 255)
        Image.fromarray(dbg).resize((W // 2, H // 2)).save(HERE / "debug_masks.png")
    roads = []
    counts = {}

    def add(kind, line, min_len):
        if len(line) < min_len * f:
            return
        pts = np.array([[q[1], q[0]] for q in line], np.int32).reshape(-1, 1, 2)
        approx = cv2.approxPolyDP(pts, 0.8 * f, False)
        roads.append({"kind": kind, "points": [[round(float(q[0][0]) * scale, 1),
                                                round(float(q[0][1]) * scale, 1)] for q in approx]})
        counts[kind] = counts.get(kind, 0) + 1

    # highways: the cream lines themselves (pixel colour, not the blurred surroundings, so olive golf
    # courses and sandy coasts do not count), grown into fainter cream next to them, gaps joined
    hw = highway_mask(raw, lum, text, on_land | bridge, f, K, A)
    hw_lines = skeleton_lines(prune(zhang_suen(hw), int(10 * f)))
    for line in hw_lines:
        add("highway", line, 6)
    near_hw = cv2.dilate(hw, np.ones((K(7), K(7)), np.uint8)) > 0
    lines = (lines.astype(bool) & ~near_hw).astype(np.uint8)
    lines = long_thin(lines, 22, f).astype(np.uint8)
    for line in skeleton_lines(prune(zhang_suen(lines), int(8 * f))):
        ys = np.array([q[0] for q in line]); xs = np.array([q[1] for q in line])
        if bridge[ys, xs].mean() > 0.5:
            add("highway", line, 4)
        elif town[ys, xs].mean() > 0.5:
            add("street", line, 4)
        else:
            add("road", line, 6)
    rmask = long_thin(river.astype(np.uint8), 40, f).astype(np.uint8)
    for line in skeleton_lines(prune(zhang_suen(rmask), int(8 * f))):
        add("river", line, 8)
    print("lines", counts)

    # ---- terrain classes: nearest colour centre on a smoothed image; under roads/text use a wide median
    smooth = cv2.medianBlur(raw, K(7)).astype(np.float32)
    centres = np.array([c for _, c in CENTRES], np.float32)
    kinds = [k for k, _ in CENTRES]
    cls = np.empty((H, W), np.int16)
    wide = cv2.medianBlur(raw, K(31)).astype(np.float32)
    road_ids = [i for i, kk in enumerate(kinds) if kk == "road"]
    for y0 in range(0, H, 128):                       # in bands: the distance cube is large
        sl = slice(y0, y0 + 128)
        d = ((smooth[sl, :, None, :] - centres[None, None]) ** 2).sum(-1)
        c = d.argmin(-1)
        d2 = ((wide[sl, :, None, :] - centres[None, None]) ** 2).sum(-1)
        d2[..., road_ids] = np.inf
        cov = np.isin(c, road_ids) | text[sl]
        c[cov] = d2.argmin(-1)[cov]
        cls[sl] = c
    layers = []
    for kind, min_area, k in LAYERS:
        ids = [i for i, kk in enumerate(kinds) if kk == kind]
        mask = np.isin(cls, ids)
        mask = (mask & (on_land if kind not in ("shelf", "shallows") else ~on_land)).astype(np.uint8) * 255
        if kind == "urban":
            mask |= (town & on_land).astype(np.uint8) * 255
        ell = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(k), K(k)))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, ell)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, ell)
        mask = ((cv2.GaussianBlur(mask, (0, 0), K(k) / 3) > 127) * 255).astype(np.uint8)
        sh = polygons(mask, A(min_area), scale, 1.1 * f)
        layers.append({"kind": kind, "shapes": sh})
        print(kind, len(sh), "shapes", sum(len(x["points"]) for x in sh), "points")
    # relief: soft light/shadow patches from the reference's hillshade, on green land only
    green = np.isin(cls, [i for i, kk in enumerate(kinds) if kk in ("forest", "fields", "park")]) & on_land
    green = cv2.erode(green.astype(np.uint8), np.ones((K(9), K(9)), np.uint8)) > 0
    lum_s = cv2.GaussianBlur(cv2.medianBlur(lum, K(9)).astype(np.float32), (0, 0), 3 * f)
    shade = lum_s - cv2.GaussianBlur(lum_s, (0, 0), 25 * f)
    for kind, sel in (("light", shade > 6), ("shadow", shade < -6)):
        mask = (sel & green).astype(np.uint8) * 255
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((K(5), K(5)), np.uint8))
        sh = polygons(mask, A(250), scale, 1.6 * f)
        layers.append({"kind": kind, "shapes": sh})
        print(kind, len(sh), "shapes", sum(len(x["points"]) for x in sh), "points")
    # city blocks: darker than the streets around them
    bg = cv2.medianBlur(lum, K(21)).astype(int)
    blocks = ((bg - lum.astype(int) > 5) & town & ~text & ~water).astype(np.uint8) * 255
    blocks = cv2.morphologyEx(blocks, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K(3), K(3))))
    sh = [x for x in polygons(blocks, A(30), scale, 1.0 * f) if not x["hole"]]
    layers.append({"kind": "blocks", "shapes": sh})
    print("blocks", len(sh), "shapes", sum(len(x["points"]) for x in sh), "points")
    (HERE / "terrain.json").write_text(json.dumps({"layers": layers, "roads": roads}, separators=(",", ":")),
                                       encoding="utf-8")
    print("terrain.json", (HERE / "terrain.json").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
