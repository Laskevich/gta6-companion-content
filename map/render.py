"""Renders map/preview.png from content/map.json the way the app draws it (for review only).

Usage: python map/render.py [width_px]
Colours match LeonidaMapView. Pins from map/pins.json are drawn as in the secrets map.
"""
import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = pathlib.Path(__file__).resolve().parent

NEON = {
    "background": (10, 20, 34),
    "shelf": (13, 32, 52),
    "shallows": (17, 48, 72),
    "land": (30, 44, 38),
    "fields": (38, 58, 44),
    "forest": (26, 56, 38),
    "park": (48, 74, 44),
    "sand": (122, 108, 78),
    "urban": (52, 56, 68),
    "road": (110, 122, 134),
    "street": (92, 98, 116),
    "blocks": (40, 42, 54),
    "rail": (150, 70, 110),
    "river": (40, 110, 140),
    "highway": (214, 220, 230),
    "coast": (64, 214, 232),
    "pin": (255, 64, 160),
    "glow": 0.5,
}
# Daylight game-map look: green land, light towns, dark highways.
GAME = {
    "background": (62, 128, 142),
    "shelf": (74, 142, 154),
    "shallows": (92, 160, 168),
    "land": (118, 168, 78),
    "fields": (134, 182, 90),
    "forest": (78, 138, 62),
    "park": (160, 168, 104),
    "sand": (226, 210, 152),
    "urban": (204, 207, 214),
    "road": (250, 250, 250),
    "street": (244, 245, 248),
    "blocks": (180, 184, 195),
    "rail": (120, 60, 70),
    "river": (92, 160, 168),
    "highway": (38, 40, 48),
    "coast": (70, 112, 72),
    "pin": (255, 64, 160),
    "glow": 0.0,
}
PALETTE = NEON


def render(out_w=1400, style="neon", draw_pins=True, save=True, label_scale=1.0):
    """Draws the map; returns the image. draw_pins=False gives a clean base (promo slides)."""
    global PALETTE
    PALETTE = GAME if style == "game" else NEON
    m = json.loads((HERE.parent / "content" / "map.json").read_text(encoding="utf-8"))
    ss = 2
    k = out_w / m["width"] * ss
    W, H = int(m["width"] * k), int(m["height"] * k)
    im = Image.new("RGB", (W, H), PALETTE["background"])

    def pts(points):
        return [(x * k, y * k) for x, y in points]

    def fill_shapes(draw, shapes, colour):
        for s in shapes:
            if not s["hole"] and len(s["points"]) > 2:
                draw.polygon(pts(s["points"]), fill=colour)
        for s in shapes:
            if s["hole"] and len(s["points"]) > 2:
                draw.polygon(pts(s["points"]), fill=None)

    layers = {l["kind"]: l["shapes"] for l in m.get("layers", [])}
    d = ImageDraw.Draw(im)
    # Shallow water first, then land (lakes cut out by drawing holes in water colour).
    for kind in ("shelf", "shallows"):
        for s in layers.get(kind, []):
            if not s["hole"]:
                d.polygon(pts(s["points"]), fill=PALETTE[kind])
    land = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(land)
    for s in m["shapes"]:
        if not s["hole"]:
            ld.polygon(pts(s["points"]), fill=255)
    for s in m["shapes"]:
        if s["hole"]:
            ld.polygon(pts(s["points"]), fill=0)
    terrain = Image.new("RGB", (W, H), PALETTE["land"])
    td = ImageDraw.Draw(terrain)
    for kind in ("fields", "forest", "park", "sand", "urban", "blocks"):
        for s in layers.get(kind, []):
            if not s["hole"]:
                td.polygon(pts(s["points"]), fill=PALETTE[kind])
        for s in layers.get(kind, []):
            if s["hole"]:
                td.polygon(pts(s["points"]), fill=PALETTE["land"])
    for kind, colour in (("light", (255, 255, 255, 26)), ("shadow", (0, 0, 0, 70))):
        over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(over)
        for s in layers.get(kind, []):
            od.polygon(pts(s["points"]), fill=(0, 0, 0, 0) if s["hole"] else colour)
        over = over.filter(ImageFilter.GaussianBlur(1.5 * ss))
        terrain.paste(over, (0, 0), over)
    td = ImageDraw.Draw(terrain)
    for kind, wd in (("river", 1.4), ("street", 1.1), ("road", 1.1), ("rail", 0.9)):
        for r in m.get("roads", []):
            if r["kind"] == kind:
                td.line(pts(r["points"]), fill=PALETTE[kind], width=max(1, int(wd * ss)), joint="curve")
    im.paste(terrain, (0, 0), land)
    d = ImageDraw.Draw(im)
    for r in m.get("roads", []):
        if r["kind"] == "highway":
            if PALETTE is GAME:
                d.line(pts(r["points"]), fill=(250, 250, 250), width=int(3.6 * ss), joint="curve")
    for r in m.get("roads", []):
        if r["kind"] == "highway":
            d.line(pts(r["points"]), fill=PALETTE["highway"], width=int(2.2 * ss), joint="curve")
    # Neon coastline with glow.
    edge = land.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)
    glow = edge.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(4 * ss))
    im = Image.composite(Image.new("RGB", (W, H), PALETTE["coast"]), im, glow.point(lambda v: int(v * PALETTE["glow"])))
    im = Image.composite(Image.new("RGB", (W, H), PALETTE["coast"]), im, edge.filter(ImageFilter.MaxFilter(3)))

    d = ImageDraw.Draw(im)
    fs = ss * out_w / 1000 * label_scale
    try:
        big = ImageFont.truetype("arialbd.ttf", int(15 * fs))
        mid = ImageFont.truetype("arialbd.ttf", int(12 * fs))
        small = ImageFont.truetype("arial.ttf", int(9 * fs))
        water = ImageFont.truetype("georgiai.ttf", int(12 * fs))
    except OSError:
        big = mid = small = water = ImageFont.load_default()
    styles = {"county": (big, (190, 200, 215)), "city": (mid, (255, 255, 255)),
              "area": (small, (225, 230, 236)), "poi": (small, (235, 225, 200)),
              "water": (water, (110, 200, 225))}
    # Same rules as the app: pins first, then names by importance; a name never covers a pin
    # (it moves below, above or beside it) or another name (then it is left out).
    pin_r = 6 * ss * out_w / 1000
    spots = []
    pins_file = HERE / "pins.json"
    if draw_pins and pins_file.exists():
        seen = set()
        for pin in json.loads(pins_file.read_text(encoding="utf-8")):
            if pin["guide"] not in seen:
                seen.add(pin["guide"])
                spots.append((pin["x"] * k, pin["y"] * k))
    pin_boxes = [(x - pin_r * 1.3, y - pin_r * 1.3, x + pin_r * 1.3, y + pin_r * 1.3) for x, y in spots]
    taken = list(pin_boxes)

    def hits(box, boxes):
        return any(box[0] < o[2] and o[0] < box[2] and box[1] < o[3] and o[1] < box[3] for o in boxes)

    order = ["city", "county", "route", "water", "area", "poi"]
    for kind in order:
        for lab in (l for l in m["labels"] if l["kind"] == kind):
            x, y = lab["x"] * k, lab["y"] * k
            if kind == "route":
                w = (len(lab["name"]) * 6 + 8) * fs
                h = 11 * fs
                box = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                if hits(box, taken):
                    continue
                taken.append(box)
                d.rounded_rectangle(box, radius=h / 3, fill=(250, 250, 250), outline=(40, 40, 48), width=ss)
                d.text((x, y), lab["name"], font=small, fill=(30, 30, 36), anchor="mm")
                continue
            if kind not in styles:
                continue
            font, colour = styles[kind]
            text = lab["name"].upper() if kind == "county" else lab["name"]
            l, t, r, bt = d.textbbox((0, 0), text, font=font, anchor="mm")
            w, h = r - l, bt - t
            own = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            gap = pin_r * 1.4
            shifts = [(0, gap + h / 2), (0, -gap - h / 2), (gap + w / 2, 0), (-gap - w / 2, 0)] if hits(own, pin_boxes) else [(0, 0)]
            for dx, dy in shifts:
                box = (x + dx - w / 2, y + dy - h / 2, x + dx + w / 2, y + dy + h / 2)
                if hits(box, taken):
                    continue
                taken.append(box)
                d.text((x + dx, y + dy), text, font=font, fill=colour, anchor="mm",
                       stroke_width=max(1, int(2 * ss * label_scale ** 0.5)), stroke_fill=(8, 14, 22))
                break
    for x, y in spots:
        d.ellipse((x - pin_r, y - pin_r, x + pin_r, y + pin_r), fill=PALETTE["pin"], outline=(255, 255, 255), width=ss * 2)
    im = im.resize((W // ss, H // ss), Image.LANCZOS)
    if save:
        im.save(HERE / ("preview.png" if style == "neon" else f"preview-{style}.png"))
        print("preview.png", im.size)
    return im


def main():
    render(int(sys.argv[1]) if len(sys.argv) > 1 else 1400, sys.argv[2] if len(sys.argv) > 2 else "neon")


if __name__ == "__main__":
    main()
