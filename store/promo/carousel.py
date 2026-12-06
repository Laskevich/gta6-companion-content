"""Instagram / TikTok carousel slides (1080x1350) for a guide: cover, one slide per pin, CTA.

Usage: python store/promo/carousel.py <guide-id> [lang] [pin numbers, e.g. 1,9]
Output: store/promo/out/carousel/<guide-id>/<lang>/NN.png
Map: our own Leonida map (map/render.py, game palette), never other sites' tiles.
"""
import math
import json
import pathlib
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[2]          # content/
APP = ROOT.parent / "app"
sys.path.insert(0, str(ROOT / "map"))
import render  # noqa: E402

W, H = 1080, 1350
BASE_W = 4000                       # base map width in px (map is 1000 units wide)
PINK, ORANGE, CYAN = (255, 64, 160), (255, 150, 60), (64, 214, 232)
OUT = ROOT / "store" / "promo" / "out" / "carousel"
CACHE = ROOT / "store" / "promo" / "out" / f"basemap-game-{BASE_W}-l42.png"

FONTS = pathlib.Path("C:/Windows/Fonts")
PRICEDOWN = APP / "design" / "icon" / "pricedown.otf"


def font(name, size):
    return ImageFont.truetype(str(PRICEDOWN if name == "pricedown" else FONTS / name), size)


TEXT = {
    "en": {"cover_kicker": "ALL LOCATIONS", "swipe": "SWIPE  →", "app": "Cheat Codes and Map for GTA 6",
           "store": "Free on the App Store", "cta1": "Every secret", "cta2": "on one map",
           "cta_body": "{n} guides with map pins, step by step.\nNew secrets every day.",
           "search": "Search the App Store:", "query": "GTA 6 cheats map",
           "share": "Save this & send it to your GTA squad"},
    "ru": {"cover_kicker": "ВСЕ МЕСТА", "swipe": "ЛИСТАЙ  →", "app": "Читы, коды и карта для GTA 6",
           "store": "Бесплатно в App Store", "cta1": "Все секреты", "cta2": "на одной карте",
           "cta_body": "{n} гайдов с точками на карте и пошагово.\nНовые секреты каждый день.",
           "search": "Ищи в App Store:", "query": "читы гта 6",
           "share": "Сохрани и скинь своей банде в GTA"},
}


MAP_H = 1395.6                      # map height in units


class Base:
    """A map picture plus the transform from map units to its pixels."""
    def __init__(self, img, kx, ky, ox=0.0, oy=0.0, sxy=0.0, syx=0.0):
        self.img, self.kx, self.ky, self.ox, self.oy, self.sxy, self.syx = img, kx, ky, ox, oy, sxy, syx

    def px(self, x, y):
        return x * self.kx + y * self.sxy + self.ox, x * self.syx + y * self.ky + self.oy

    def whole(self, width):
        """The whole island (map units 0..1000 x 0..MAP_H) resized to width."""
        x0, y0 = self.px(0, 0)
        x1, y1 = self.px(1000, MAP_H)
        im = self.img.crop((int(x0), int(y0), int(x1), int(y1)))
        return im.resize((width, int(width * MAP_H / 1000)), Image.LANCZOS)


def base_map(kind="ours"):
    if kind == "detail":
        # Stitched from the user's screen recording of an interactive map (store/promo/src, not in git).
        Image.MAX_IMAGE_PIXELS = None
        src = ROOT / "store" / "promo" / "src"
        img = Image.open(src / "leonida-detail.png").convert("RGB")
        (a, b, c), (d, e, f) = json.loads((src / "leonida-detail-affine.json").read_text())
        base = Base(img, a, e, c, f, b, d)
        base.span = 230
        return base
    if kind == "orig":
        # User-supplied official "Visit Leonida" poster; affine fitted on 19 place names (store/promo/src).
        up = 3
        img = Image.open(ROOT / "store" / "promo" / "src" / "leonida-orig.png").convert("RGB")
        img = img.resize((img.width * up, img.height * up), Image.LANCZOS)
        (a, _, c), (_, e, f) = json.loads((ROOT / "store" / "promo" / "src" / "leonida-orig-affine.json").read_text())
        base = Base(img, a * up, e * up, c * up, f * up)
        base.span = 300
        return base
    if CACHE.exists():
        img = Image.open(CACHE).convert("RGB")
    else:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        img = render.render(BASE_W, "game", draw_pins=False, save=False, label_scale=0.42)
        img.save(CACHE)
    return Base(img, BASE_W / 1000, BASE_W / 1000)


def background():
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        c = (int(34 - 26 * t), int(12 - 6 * t), int(56 - 40 * t))
        d.line([(0, y), (W, y)], fill=c)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-200, -520, W + 200, 380), fill=(120, 30, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    return ImageChops.add(bg, glow)


def rounded(im, radius):
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *im.size), radius=radius, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def neon_frame(slide, box, radius, colour=PINK, width=5):
    glow = Image.new("RGBA", slide.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(box, radius=radius, outline=colour + (255,), width=width * 3)
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    slide.alpha_composite(glow)
    ImageDraw.Draw(slide).rounded_rectangle(box, radius=radius, outline=colour + (255,), width=width)


def watermark(slide, box, icon, text="Cheat Codes and Map for GTA 6", alpha=0.42):
    """Small, faint app mark in the bottom-right corner of a map card."""
    layer = Image.new("RGBA", slide.size, (0, 0, 0, 0))
    ic = icon.resize((40, 40), Image.LANCZOS)
    m = Image.new("L", ic.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 39, 39), 9, fill=255)
    ic.putalpha(ImageChops.multiply(ic.getchannel("A"), m))
    d = ImageDraw.Draw(layer)
    f = font("segoeuib.ttf", 21)
    tw = d.textlength(text, font=f)
    x1, y1 = box[2] - 22, box[3] - 20
    d.text((x1 - tw, y1 - 20), text, font=f, fill=(255, 255, 255, 255), anchor="lm",
           stroke_width=2, stroke_fill=(20, 6, 30, 255))
    layer.alpha_composite(ic, (int(x1 - tw - 50), y1 - 40))
    a = layer.getchannel("A").point(lambda v: int(v * alpha))
    layer.putalpha(a)
    slide.alpha_composite(layer)


def gradient_text(slide, xy, text, fnt, anchor="la", colours=(PINK, ORANGE), stroke=0):
    d = ImageDraw.Draw(slide)
    box = d.textbbox(xy, text, font=fnt, anchor=anchor, stroke_width=stroke)
    w, h = box[2] - box[0], box[3] - box[1]
    grad = Image.new("RGBA", (w, h))
    gd = ImageDraw.Draw(grad)
    for x in range(w):
        t = x / max(1, w - 1)
        c = tuple(int(colours[0][i] + (colours[1][i] - colours[0][i]) * t) for i in range(3))
        gd.line([(x, 0), (x, h)], fill=c + (255,))
    mask = Image.new("L", slide.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, anchor=anchor, fill=255)
    if stroke:
        d.text(xy, text, font=fnt, anchor=anchor, fill=(20, 6, 30), stroke_width=stroke, stroke_fill=(20, 6, 30))
    layer = Image.new("RGBA", slide.size, (0, 0, 0, 0))
    layer.paste(grad, (box[0], box[1]))
    slide.paste(layer, (0, 0), ImageChops.multiply(mask, layer.split()[3]))


def wrap(d, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_pin(d, x, y, r, label=None, big=True, rings=True):
    rr = r * (1.0 if big else 0.6)
    for k, a in (((2.6, 110), (1.9, 190)) if rings and big else ()):
        d.ellipse((x - rr * k, y - rr * k, x + rr * k, y + rr * k), outline=PINK + (a,), width=5)
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=PINK + (255,), outline=(255, 255, 255, 255), width=max(3, int(rr / 5)))
    if label == "★":                     # Segoe Black has no star glyph: draw it
        pts = [(x + rr * (0.62 if k % 2 == 0 else 0.26) * math.sin(math.pi * k / 5),
                y - rr * (0.62 if k % 2 == 0 else 0.26) * math.cos(math.pi * k / 5)) for k in range(10)]
        d.polygon(pts, fill=(255, 255, 255, 255))
    elif label:
        f = font("seguibl.ttf", int(rr * 1.1))
        d.text((x, y + 1), label, font=f, fill=(255, 255, 255, 255), anchor="mm")


def map_crop(base, cx, cy, span_units, size):
    """Crop around (cx, cy) map units; span_units = width shown. Returns image and a map->crop mapper."""
    w_u = span_units
    h_u = span_units * size[1] / size[0]
    x0, y0 = base.px(cx - w_u / 2, cy - h_u / 2)
    x1, y1 = base.px(cx + w_u / 2, cy + h_u / 2)
    crop = base.img.crop((int(x0), int(y0), int(x1), int(y1))).resize(size, Image.LANCZOS)
    sx, sy = size[0] / (x1 - x0), size[1] / (y1 - y0)

    def to_px(x, y):
        bx, by = base.px(x, y)
        return (bx - x0) * sx, (by - y0) * sy
    return crop, to_px


def footer(slide, t, icon):
    d = ImageDraw.Draw(slide)
    ic = rounded(icon.resize((84, 84), Image.LANCZOS), 19)
    slide.alpha_composite(ic, (56, H - 120))
    d.text((158, H - 112), t["app"], font=font("segoeuib.ttf", 30), fill=(255, 255, 255))
    d.text((158, H - 72), t["store"], font=font("segoeui.ttf", 26), fill=(210, 190, 230))


def header(slide, kicker, title, counter=None):
    d = ImageDraw.Draw(slide)
    chip = None
    m = re.match(r"(.+?)\s*\(([^)]+)\)\s*$", title)
    if m:
        title, chip = m.group(1), m.group(2)
    cw0 = d.textlength(counter, font=font("pricedown", 84)) + 30 if counter else 0
    ks = 26
    kf = font("seguibl.ttf", ks)
    while d.textlength(kicker, font=kf) > W - 152 - cw0 and ks > 16:   # keep the chip clear of the counter
        ks -= 1
        kf = font("seguibl.ttf", ks)
    kw = d.textlength(kicker, font=kf)
    d.rounded_rectangle((56, 56, 56 + kw + 40, 102), radius=23, fill=PINK)
    d.text((76, 79), kicker, font=kf, fill=(255, 255, 255), anchor="lm")
    if counter:
        gradient_text(slide, (W - 56, 50), counter, font("pricedown", 84), anchor="ra")
    tf = font("pricedown", 74)
    lines = wrap(d, title, tf, W - 112)[:2]
    y = 122
    for ln in lines:
        d.text((56, y), ln, font=tf, fill=(255, 255, 255), stroke_width=3, stroke_fill=(30, 8, 40))
        y += 78
    if chip:
        cf = font("seguibl.ttf", 28)
        cw = d.textlength(chip, font=cf)
        d.rounded_rectangle((56, y + 4, 56 + cw + 36, y + 50), radius=23, outline=CYAN, width=3)
        d.text((74, y + 27), chip, font=cf, fill=CYAN, anchor="lm")
        y += 56
    return y


def split_step(step):
    m = re.match(r"(.+?):\s*(.+)", step)
    if not m:
        first, _, rest = step.partition(". ")
        where, _, how = rest.partition(". ")
        return first.rstrip("."), where.rstrip("."), how
    head, rest = m.group(1), m.group(2)
    where, _, how = rest.partition(". ")
    return head, where.rstrip("."), how


def minimap(base, pins, focus, box_units, size=230):
    mm = base.whole(size).convert("RGBA")
    s = size / 1000
    d = ImageDraw.Draw(mm)
    if box_units:
        x0, y0, x1, y1 = box_units
        d.rectangle((x0 * s, y0 * s, x1 * s, y1 * s), outline=(255, 255, 255, 255), width=2)
    for p in pins:
        r = 6 if p is focus else 3
        d.ellipse((p["x"] * s - r, p["y"] * s - r, p["x"] * s + r, p["y"] * s + r),
                  fill=PINK if p is focus else (255, 255, 255), outline=(20, 6, 30), width=1)
    return rounded(mm, 16)


ART = ROOT / "store" / "promo" / "src" / "art"
# Hero cover per guide: game art (user-supplied, promo only), title lines, highlighted line, inset pin.
HERO = {
    "movie-eggs": {"art": "rockstar/Lucia_Caminos_13.jpg", "focus": (0.4, 0.5),
                   "lines": {"en": ["10 HIDDEN EASTER EGGS", "FROM MOVIES & GAMES", "IN GTA 6"],
                             "ru": ["10 СКРЫТЫХ ПАСХАЛОК", "ИЗ ФИЛЬМОВ И ИГР", "В GTA 6"]}, "hl": 1, "pin": 0},
    "secret-cars": {"art": "rockstar/Jason_and_Lucia_20.jpg", "focus": (0.5, 0.5),
                    "lines": {"en": ["8 SECRET CARS", "YOU CAN STEAL", "IN GTA 6"],
                              "ru": ["8 СЕКРЕТНЫХ МАШИН", "КОТОРЫЕ МОЖНО УГНАТЬ", "В GTA 6"]}, "hl": 1, "pin": 0},
    "secret-cars-2": {"art": "rockstar/Vice_City_22.jpg", "focus": (0.4, 0.6),
                      "lines": {"en": ["10 MORE SECRET CARS", "FREE TO TAKE", "IN GTA 6"],
                                "ru": ["ЕЩЁ 10 СЕКРЕТНЫХ", "МАШИН БЕСПЛАТНО", "В GTA 6"]}, "hl": 1, "pin": 0},
    "presidents-bunker": {"art": "rockstar/Jason_Duval_16.jpg", "focus": (0.45, 0.5),
                          "lines": {"en": ["SECRET BUNKER", "FREE ARMORED CAR", "IN GTA 6"],
                                    "ru": ["СЕКРЕТНЫЙ БУНКЕР", "БЕСПЛАТНЫЙ БРОНЕВИК", "В GTA 6"]}, "hl": 1, "pin": 3},
    "crowex-watches": {"art": "rockstar/Jason_Duval_17.jpg", "focus": (0.47, 0.5),
                       "lines": {"en": ["LOCATION OF EVERY", "CROWEX WATCH", "IN GTA 6"],
                                 "ru": ["ГДЕ НАЙТИ ВСЕ", "ЧАСЫ CROWEX", "В GTA 6"]}, "hl": 1, "pin": 0},
    "vice-city-portal": {"art": "items/portal/tommy-7.jpg", "focus": (0.47, 0.5),
                         "lines": {"en": ["SECRET PORTAL", "TO 2002 VICE CITY", "IN GTA 6"],
                                   "ru": ["СЕКРЕТНЫЙ ПОРТАЛ", "В VICE CITY 2002", "В GTA 6"]}, "hl": 1, "pin": 13},
    "paranormal": {"art": "items/ufo/ufo.jpg", "focus": (0.4, 0.5),
                   "lines": {"en": ["8 CREEPY SECRETS", "UFOS, GHOSTS & MONSTERS", "IN GTA 6"],
                             "ru": ["8 ЖУТКИХ СЕКРЕТОВ", "НЛО, ПРИЗРАКИ И МОНСТРЫ", "В GTA 6"]}, "hl": 1, "pin": 0},
    "weird-secrets": {"art": "items/weird/crab.jpg", "focus": (0.4, 0.5),
                      "lines": {"en": ["7 WEIRDEST SECRETS", "YOU PROBABLY MISSED", "IN GTA 6"],
                                "ru": ["7 САМЫХ СТРАННЫХ СЕКРЕТОВ", "КОТОРЫЕ ТЫ ПРОПУСТИЛ", "В GTA 6"]}, "hl": 1, "pin": 0},
    "secret-codes": {"art": "items/codes/cabin-keypad.jpg", "focus": (0.63, 0.4),
                     "lines": {"en": ["8 SECRET CODES", "THAT OPEN HIDDEN LOOT", "IN GTA 6"],
                               "ru": ["8 СЕКРЕТНЫХ КОДОВ", "ОТ ТАЙНИКОВ С ДОБЫЧЕЙ", "В GTA 6"]}, "hl": 1, "pin": 0},
    "1010-murals": {"art": "rockstar/Vice_City_24.jpg", "focus": (0.36, 0.5),
                    "lines": {"en": ["5 SECRET MURALS", "FREE CHEETAH", "IN GTA 6"],
                              "ru": ["5 СЕКРЕТНЫХ МУРАЛОВ", "БЕСПЛАТНЫЙ CHEETAH", "В GTA 6"]}, "hl": 1, "pin": 5},
}


def condensed(size):
    f = ImageFont.truetype(str(FONTS / "bahnschrift.ttf"), size)
    f.set_variation_by_name("Bold Condensed")
    return f


def cover_fit(img, size, focus=(0.5, 0.5)):
    w, h = size
    k = max(w / img.width, h / img.height)
    im = img.resize((int(img.width * k + 1), int(img.height * k + 1)), Image.LANCZOS)
    x = int(min(max(im.width * focus[0] - w / 2, 0), im.width - w))
    y = int(min(max(im.height * focus[1] - h / 2, 0), im.height - h))
    return im.crop((x, y, x + w, y + h))


def slide_hero(base, guide, pins, t, icon, lang):
    cfg = HERO.get(guide["id"], {})
    slide = Image.new("RGBA", (W, H), (8, 6, 14, 255))
    art_h = 1010
    if cfg.get("art") and (ART / cfg["art"]).exists():
        art = cover_fit(Image.open(ART / cfg["art"]).convert("RGB"), (W, art_h), cfg.get("focus", (0.5, 0.5)))
        slide.paste(art, (0, 0))
    fade = Image.new("L", (1, H), 0)
    for y in range(H):
        fade.putpixel((0, y), int(255 * min(1, max(0, (y - 560) / 420)) ** 1.4))
    slide.alpha_composite(Image.composite(Image.new("RGBA", (W, H), (8, 6, 14, 255)),
                                          Image.new("RGBA", (W, H), (0, 0, 0, 0)), fade.resize((W, H))))
    # inset circle: map around one pin
    p = pins[cfg.get("pin", 0)]
    d0 = 380
    crop, to_px = map_crop(base, p["x"], p["y"], 150, (d0, d0))
    crop = crop.convert("RGBA")
    over = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    x, y = to_px(p["x"], p["y"])
    draw_pin(ImageDraw.Draw(over), x, y, 22, p.get("n"))
    crop.alpha_composite(over)
    mask = Image.new("L", (d0, d0), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, d0, d0), fill=255)
    cx, cy = W - d0 - 50, 70
    glow = Image.new("RGBA", slide.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((cx - 10, cy - 10, cx + d0 + 10, cy + d0 + 10), outline=PINK + (255,), width=26)
    slide.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    slide.paste(crop, (cx, cy), mask)
    ImageDraw.Draw(slide).ellipse((cx - 4, cy - 4, cx + d0 + 4, cy + d0 + 4), outline=(255, 255, 255, 255), width=8)
    ImageDraw.Draw(slide).ellipse((cx - 12, cy - 12, cx + d0 + 12, cy + d0 + 12), outline=PINK + (255,), width=6)
    # separator with our icon (the ad), then the big title
    d = ImageDraw.Draw(slide)
    sy = 890
    ic = rounded(icon.resize((96, 96), Image.LANCZOS), 22)
    for x0, x1, c0, c1 in ((90, W // 2 - 70, (60, 30, 90), PINK), (W // 2 + 70, W - 90, PINK, (60, 30, 90))):
        for x in range(x0, x1):
            tt = (x - x0) / (x1 - x0)
            c = tuple(int(c0[i] + (c1[i] - c0[i]) * tt) for i in range(3))
            d.line([(x, sy), (x, sy + 3)], fill=c + (255,))
    slide.alpha_composite(ic, (W // 2 - 48, sy - 46))
    lines = cfg.get("lines", {}).get(lang) or [guide["title"][lang].upper()]
    hl = cfg.get("hl", -1)
    y = 958
    for i, ln in enumerate(lines):
        size = 132
        f = condensed(size)
        while d.textlength(ln, font=f) > W - 90 and size > 60:
            size -= 4
            f = condensed(size)
        if i == hl:
            gradient_text(slide, (W // 2, y), ln, f, anchor="ma", colours=((205, 70, 255), (255, 120, 150)))
        else:
            d.text((W // 2, y), ln, font=f, fill=(255, 255, 255), anchor="ma")
        y += int(size * 1.0)
    return slide


def slide_cover(base, guide, pins, t, icon, lang):
    slide = background().convert("RGBA")
    y = header(slide, t["cover_kicker"], guide["title"][lang])
    xs, ys = [p["x"] for p in pins], [p["y"] for p in pins]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    card = (56, y + 24, W - 56, H - 170)
    size = (card[2] - card[0], card[3] - card[1])
    span = max((max(xs) - min(xs)) * 1.25, (max(ys) - min(ys)) * 1.25 * size[0] / size[1], 160)
    crop, to_px = map_crop(base, cx, cy, span, size)
    crop = crop.convert("RGBA")
    over = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for p in pins:
        x, y2 = to_px(p["x"], p["y"])
        draw_pin(d, x, y2, 22, p.get("n"), big=True, rings=False)
    crop.alpha_composite(over)
    slide.alpha_composite(rounded(crop, 34), card[:2])
    neon_frame(slide, card, 34)
    # watermark(slide, card, icon)  # off for now (user, 2026-12-06)
    footer(slide, t, icon)
    return slide


# Which step describes each pin, when steps and pins are not 1:1.
STEP_FOR_PIN = {"1010-murals": [3, 4, 5, 6, 7, 8],
                "presidents-bunker": [0, 1, [2, 3, 4], [5, 6, 7]]}

# Item photo per pin (promo only, store/promo/src/art/items, gitignored). Names/looks cross-checked:
# Crowex = Beebom wardrobe shots (in-game labels) + @grandtheftauto6 location carousel.
_CW = "items/crowex/crop/crowex-"
ITEMS = {
    "crowex-watches": [_CW + n + ".jpg" for n in (
        "octane-kaleidoscope", "ambassador-gold-and-diamond", "submerge-ratface", "ambassador-rose-gold",
        "ambassador-breakfast", "ambassador-gold-and-white", "submerge-yellow-gold-and-green",
        "octane-midas-gold-and-diamond", "octane-plutus", "octane-orca", "octane-elite",
        "ambassador-sprunk", "ambassador-platinum-and-diamond")],
    # 1010: mural shots Beebom (names/order match GamesRadar, PowerPyx); Cheetah livery GTABase + VICE text.
    "1010-murals": ["items/1010/crop/" + n + ".jpg" for n in (
        "Loophole-Architecture-mural-location-GTA-6", "Compliance-Theater-mural-GTA-6",
        "Extraction-Service-1010-mural-GTA-6", "You-Signed-the-Terms-Conditions-1010-mural-GTA-6",
        "Privatized-Pains-Socialized-Gains-1010-mural-GTA-6")] + ["items/1010/cheetah-1010.jpg"],
    # Bunker: games.gg shots (memorial with the veteran, Sharktooth bunker door); Ridgway = Dexerto vehicle shot.
    "presidents-bunker": ["items/bunker/memorial.webp", None, "items/bunker/entrance.webp",
                          ("items/bunker/ridgway-dexerto.png", (0.5, 0.55), 1.2)],
}


# Slide title when the step's first sentence makes a poor headline.
HEAD_OVERRIDE = {
    "1010-murals": {5: {"en": "Free Cheetah: Southside Storage", "ru": "Cheetah: гараж Southside Storage"}},
    "presidents-bunker": {0: {"en": "Friends of Freedom memorial", "ru": "Мемориал Friends of Freedom"},
                          1: {"en": "The Little Cuba apartment", "ru": "Квартира в Little Cuba"},
                          2: {"en": "Bunker on Sharktooth Island", "ru": "Бункер на Sharktooth Island"},
                          3: {"en": "Hidden hatch at Big Pine", "ru": "Тайный люк в Big Pine"}},
}

# Compilations: one slide per guide (its first pin). name = item name shown as the slide title.
_CAR = "items/cars/"
_EGG = "items/eggs/"
_CAR2 = "items/cars2/"
COMPILATIONS = {
    "secret-cars": {
        "title": {"en": "8 secret cars in GTA 6", "ru": "8 секретных машин в GTA 6"},
        "items": [
            ("big-cat-furia", "Big Cat Furia", (_CAR + "big-cat-furia.jpg", (0.42, 0.62), 1.6)),
            ("gold-bourbon-windsor", "Gold Bourbon Windsor", (_CAR + "bourbon-windsor.jpg", (0.36, 0.45), 1.5)),
            ("charred-toros", "Charred Toros", (_CAR + "charred-toros.jpg", (0.36, 0.5), 1.5)),
            ("gold-rush-tempesta", "Gold Rush Tempesta", (_CAR + "gold-rush-tempesta.jpg", (0.6, 0.6), 1.8)),
            ("infernus-police-garage", "'96 Pegassi Infernus", (_CAR + "infernus-96.png", (0.48, 0.62), 2.0)),
            ("nightlight-schafter", "Nightlight Schafter", (_CAR + "nightlight-schafter.png", (0.22, 0.66), 2.2)),
            ("purple-drank-emerus", "Purple Drank Emerus", (_CAR + "purple-drank-emerus.jpg", (0.46, 0.56), 2.2)),
            ("tsunami-zorrusso", "Tsunami Zorrusso", (_CAR + "tsunami-zorrusso.jpg", (0.6, 0.66), 1.8)),
        ],
    },
    # Photos: GTA Boom guide shots (Pixel Elegy, Charger, Akane) and Dexerto wiki studio renders.
    "secret-cars-2": {
        "title": {"en": "10 more secret cars in GTA 6", "ru": "Ещё 10 секретных машин в GTA 6"},
        "items": [
            ("pixel-elegy-container", "Free Skyline: Pixel Elegy", (_CAR2 + "pixel-elegy.jpg", (0.33, 0.62), 2.0)),
            ("dom-charger-grayson", "Dom Toretto's Charger", (_CAR2 + "dom-charger.jpg", (0.6, 0.55), 2.2)),
            ("anime-akane-key-lento", "Anime car: Declasse Akane", (_CAR2 + "akane.jpg", (0.5, 0.58), 1.4)),
            ("cuban-hermes", "Cuban Hermes", (_CAR2 + "cuban-hermes.png", (0.48, 0.55), 1.6)),
            ("turbo-ruiner-key-lento", "Turbo Ruiner", (_CAR2 + "turbo-ruiner.png", (0.5, 0.55), 1.6)),
            ("gravekeeper-walton", "Gravekeeper Walton", (_CAR2 + "gravekeeper-walton.png", (0.5, 0.48), 1.5)),
            ("beer-monster-marshall", "Beer Monster Marshall", (_CAR2 + "beer-monster-marshall.png", (0.48, 0.52), 1.5)),
            ("blue-drake-penumbra", "Blue Drake Penumbra", (_CAR2 + "blue-drake-penumbra.png", (0.5, 0.55), 1.6)),
            ("rampant-stallion", "Rampant Stallion", (_CAR2 + "rampant-stallion.png", (0.5, 0.55), 1.6)),
            ("darkling-dominator", "Darkling Dominator", (_CAR2 + "darkling-dominator.png", (0.48, 0.58), 1.6)),
        ],
    },
    # Photos: Dexerto Easter egg wiki; each matches our guide (itself checked against 2+ sources).
    "movie-eggs": {
        "title": {"en": "10 movie & game Easter eggs in GTA 6", "ru": "10 пасхалок из фильмов и игр в GTA 6"},
        "items": [
            ("killer-clown-elevator", "Pennywise in the elevator", (_EGG + "clown.jpg", (0.5, 0.4), 1.3)),
            ("dexter-apartment", "Dexter's apartment", (_EGG + "dexter.jpg", (0.4, 0.5), 1.4)),
            ("marbelle-hotel", "Silent Hill's Marbelle Hotel", (_EGG + "marbelle.jpg", (0.5, 0.4), 1.2)),
            ("scarface-motel", "Scarface's Little Friend", (_EGG + "scarface.jpg", (0.6, 0.4), 1.3)),
            ("christine-car", "Christine, the killer car", (_EGG + "christine.jpg", (0.5, 0.5), 1.3)),
            ("fast-furious-car", "Paul Walker's Eclipse", (_EGG + "eclipse.jpg", (0.45, 0.55), 1.2)),
            ("dom-vamos", "Dom Toretto's muscle car", (_EGG + "dom.jpg", (0.72, 0.55), 1.6)),
            ("arthur-morgan-hat", "Arthur Morgan's hat", (_EGG + "arthur.jpg", (0.45, 0.35), 1.6)),
            ("mario-luigi-hats", "Mario & Luigi caps", (_EGG + "mario.jpg", (0.5, 0.4), 1.4)),
            ("ninja-turtles", "Ninja Turtles", (_EGG + "turtles.jpg", (0.5, 0.55), 1.3)),
        ],
    },
    # Photos: Dexerto wiki (UFO, UFO house, Skunk Ape, ghost ship, haunted car = La Llorona, Satan, Hyde Island);
    # alien = Gfinity guide shot (matches guided.news / VICE descriptions of the lab).
    "paranormal": {
        "title": {"en": "UFOs, ghosts & monsters in GTA 6", "ru": "НЛО, призраки и монстры в GTA 6"},
        "items": [
            ("ufo-encounter", "UFO abduction", ("items/ufo/ufo.jpg", (0.33, 0.45), 1.3)),
            ("alien-rescue", "Rescue the alien", ("items/ufo/alien.webp", (0.35, 0.45), 1.6)),
            ("ufo-house", "The UFO watcher's house", ("items/ufo/ufo-house.jpg", (0.5, 0.5), 1.2)),
            ("skunk-ape-kirk", "Skunk Ape, Leonida's Bigfoot", ("items/ufo/skunk-ape.jpg", (0.45, 0.5), 1.2)),
            ("ghost-ship", "Lighthouse ghosts & ghost ship", ("items/ufo/ghost-ship.jpg", (0.45, 0.5), 1.6)),
            ("la-llorona", "La Llorona, the weeping ghost", ("items/ufo/haunted-car.jpg", (0.5, 0.45), 1.1)),
            ("satan-hell", "A night trip to Hell", ("items/ufo/satan.jpg", (0.5, 0.4), 1.2)),
            ("hyde-island-hunt", "Hyde Island manhunt", ("items/ufo/hyde.jpg", (0.4, 0.5), 1.2)),
        ],
    },
    # Photos: Dexerto wiki pages, each checked against our guide (crab = Gullet Marsh outpost, nest = Bluegrass tower).
    "weird-secrets": {
        "title": {"en": "7 weirdest secrets in GTA 6", "ru": "7 самых странных секретов GTA 6"},
        "items": [
            ("crab-lab", "The giant crab lab", ("items/weird/crab.jpg", (0.35, 0.4), 1.3)),
            ("cool-dog", "Cool Dog on a jet ski", ("items/weird/dog.jpg", (0.72, 0.4), 1.6)),
            ("red-hulk", "Kyle turns into Red Hulk", ("items/weird/hulk.jpg", (0.7, 0.4), 1.4)),
            ("mushroom-trip", "The mushroom trip", ("items/weird/mushroom.jpg", (0.4, 0.45), 1.3)),
            ("final-flush", "Don't Flush secret mission", ("items/weird/flush.jpg", (0.35, 0.5), 1.4), 0),
            ("tv-tower-easter-egg", "Easter eggs on a radio tower", ("items/weird/nest.jpg", (0.7, 0.45), 1.4)),
            ("simulation-garage", "The NPC who knows it's a game", ("items/weird/npc.jpg", (0.4, 0.45), 1.3)),
        ],
    },
# Codes: Beebom (cabin keypad 7304), Gfinity (Stone Hills logbook), GTA Boom (pink Growler); rest reused.
    "secret-codes": {
        "title": {"en": "8 secret codes in GTA 6", "ru": "8 секретных кодов в GTA 6"},
        "items": [
            ("four-horsemen-room", "Code 7304 · Four Horsemen room", ("items/codes/cabin-keypad.jpg", (0.55, 0.4), 1.4), None, [5, 6]),
            ("kalaga-firewatch-shed", "Code 69185 · Firewatch shed", ("items/codes/gliding.webp", (0.55, 0.5), 1.5), None, [2, 3, 4]),
            ("marbelle-hotel", "Code 955214 · Silent Hill safe", ("items/eggs/marbelle.jpg", (0.5, 0.4), 1.2), None, [3, 4]),
            ("crab-lab", "Codes 0072 & 0212 · Crab lab", ("items/weird/crab.jpg", (0.35, 0.4), 1.3), None, [1, 2, 3]),
            ("pink-growler-garage", "Code 92665 · Pink Growler garage", ("items/codes/growler.jpg", (0.45, 0.62), 1.5), -1, [1, 2]),
            ("infernus-police-garage", "Code 5270 · Police garage", (_CAR + "infernus-96.png", (0.48, 0.62), 2.0), None, [1, 2]),
            ("purple-drank-emerus", "Code 5800 · Storage yard safe", (_CAR + "purple-drank-emerus.jpg", (0.46, 0.56), 2.2), None, [5, 3]),
            ("final-flush", "Code 00-00-02 · No Flushers", ("items/weird/flush.jpg", (0.35, 0.5), 1.4), 0, [1]),
        ],
    },
}

# Russian item names for compilations (car names stay as in the game).
RU_NAME = {
    "killer-clown-elevator": "Пеннивайз в лифте", "dexter-apartment": "Квартира Декстера",
    "marbelle-hotel": "Отель Marbelle из Silent Hill", "scarface-motel": "«Маленький друг» Тони Монтаны",
    "christine-car": "Кристина, машина-убийца", "fast-furious-car": "Eclipse Пола Уокера",
    "dom-vamos": "Маслкар Доминика Торетто", "arthur-morgan-hat": "Шляпа Артура Моргана",
    "mario-luigi-hats": "Кепки Марио и Луиджи", "ninja-turtles": "Черепашки-ниндзя",
    "ufo-encounter": "Похищение НЛО", "alien-rescue": "Спаси пришельца",
    "ufo-house": "Дом охотника за НЛО", "skunk-ape-kirk": "Скунсовая обезьяна, бигфут Леониды",
    "ghost-ship": "Призраки маяка и корабль-призрак", "la-llorona": "Ла Йорона, плачущий призрак",
    "satan-hell": "Ночная поездка в ад", "hyde-island-hunt": "Охота на острове Hyde",
    "crab-lab": "Лаборатория гигантского краба", "cool-dog": "Cool Dog на гидроцикле",
    "red-hulk": "Кайл становится Красным Халком", "mushroom-trip": "Грибной трип",
    "final-flush": "Секретная миссия «Не смывай»", "tv-tower-easter-egg": "Пасхальные яйца на радиовышке",
    "simulation-garage": "NPC, который знает, что он в игре",
    "pixel-elegy-container": "Бесплатный Skyline: Pixel Elegy", "dom-charger-grayson": "Charger Доминика Торетто",
    "anime-akane-key-lento": "Аниме-машина Declasse Akane",
}
RU_NAME_BY = {"secret-codes": {
    "four-horsemen-room": "Код 7304 · Комната Четырёх всадников", "kalaga-firewatch-shed": "Код 69185 · Сарай у вышки",
    "marbelle-hotel": "Код 955214 · Сейф Silent Hill", "crab-lab": "Коды 0072 и 0212 · Лаборатория краба",
    "pink-growler-garage": "Код 92665 · Гараж розового Growler", "infernus-police-garage": "Код 5270 · Полицейский гараж",
    "purple-drank-emerus": "Код 5800 · Сейф на складе", "final-flush": "Код 00-00-02 · Общество «Не смывай»"}}


def compilation_guide(cid, guides, lang_list=("en", "ru")):
    c = COMPILATIONS[cid]
    by = {g["id"]: g for g in guides}
    steps = {L: [] for L in lang_list}
    pins, items = [], []
    for n, (gid, name, photo, *extra) in enumerate(c["items"], 1):  # optional: pin index, step indexes
        g = by[gid]
        pin = extra[0] if extra and extra[0] is not None else -1
        sel = extra[1] if len(extra) > 1 else [0]
        p = dict(g["map"][pin]); p["n"] = str(n)
        pins.append(p); items.append(photo)
        for L in lang_list:
            loc = g["location"][L].rstrip(".")
            first = " ".join(g["steps"][L][i] for i in sel)
            nm = name if L == "en" else RU_NAME_BY.get(cid, {}).get(gid) or RU_NAME.get(gid, name)
            txt = re.sub(r" \((see|см\.) [^)]*\)", "", f"{nm}: {loc}. {first}")
            txt = re.sub(r"\b(St|Mt|Dr)\. ", r"\1. ", txt)   # keep "St. Lucia" in one sentence
            steps[L].append(txt)
    ITEMS[cid] = items
    return {"id": cid, "title": c["title"], "steps": steps, "map": pins}


# Portal: one slide per substation, parsed from the guide's "N Place: action." steps.
PORTAL_TIP = {
    "en": "No fast travel and no switching characters, or the chain resets. Buttons: D = Circle/B, A = Square/X, W = Triangle/Y, dot = L1/LB.",
    "ru": "Без быстрого перемещения и смены персонажа, иначе цепочка сбросится. Кнопки: D = Круг/B, A = Квадрат/X, W = Треугольник/Y, точка = L1/LB.",
}
PORTAL_HEAD = {"en": ("Start: Badger R&D tower", "Substation {n} of 12", "Portal at Reactor 2"),
               "ru": ("Старт: вышка Badger R&D", "Подстанция {n} из 12", "Портал у Reactor 2")}
ITEMS["vice-city-portal"] = [None, ("items/portal/tommy-5.jpg", (0.5, 0.3), 1.3)] + [None] * 11 + [
    ("items/portal/tommy.jpg", (0.5, 0.4), 1.2)]


def portal_guide(g, lang_list=("en", "ru")):
    steps, heads = {}, {}
    for L in lang_list:
        st = g["steps"][L]
        h0, hn, hz = PORTAL_HEAD[L]
        out = [st[1] + " " + st[0]]
        heads[0] = {**heads.get(0, {}), L: h0}
        subs = re.findall(r"(\d+) ([^:]+): ([^.]+)\.", " ".join(st[3:6]))
        for n, place, act in subs:
            i = int(n)
            heads[i] = {**heads.get(i, {}), L: hn.format(n=n) + " · " + place.split(",")[0]}
            out.append(f"{place}: {act}. " + (st[2].split(". ")[2] + ". " if i == 1 else "") + PORTAL_TIP[L])
        heads[13] = {**heads.get(13, {}), L: hz}
        out.append(st[6] + " " + st[7])
        steps[L] = out
    HEAD_OVERRIDE[g["id"]] = heads
    return {**g, "steps": steps}


EXPORT = pathlib.Path("C:/Users/Legion/Projects/gta6/Карусели")
EXPORT_NAME = {"crowex-watches": "Crowex watches", "1010-murals": "1010 murals and Cheetah",
               "secret-cars": "Secret cars", "secret-cars-2": "Secret cars 2", "movie-eggs": "Movie and game Easter eggs", "presidents-bunker": "Presidents bunker and armored car",
               "vice-city-portal": "Vice City portal", "paranormal": "UFOs ghosts and monsters",
               "weird-secrets": "Weirdest secrets", "secret-codes": "Secret codes"}
TAGS = "#gta6 #gtavi #grandtheftauto6 #gta6secrets #gta6map #gta6easteregg #vicecity #leonida #gaming"


def item_photo(guide_id, idx, size=(400, 252)):
    lst = ITEMS.get(guide_id) or []
    if idx >= len(lst) or not lst[idx]:
        return None
    spec = lst[idx] if isinstance(lst[idx], tuple) else (lst[idx], (0.5, 0.5), 1.0)
    path, focus, zoom = (spec + ((0.5, 0.5), 1.0))[:3]
    if not (ART / path).exists():
        return None
    src = Image.open(ART / path).convert("RGB")
    if zoom > 1:                          # crop around focus first
        cw, ch = int(src.width / zoom), int(src.height / zoom)
        x0 = int(min(max(src.width * focus[0] - cw / 2, 0), src.width - cw))
        y0 = int(min(max(src.height * focus[1] - ch / 2, 0), src.height - ch))
        fx, fy = (src.width * focus[0] - x0) / cw, (src.height * focus[1] - y0) / ch
        src = src.crop((x0, y0, x0 + cw, y0 + ch))
        focus = (fx, fy)
    im = cover_fit(src, size, focus).convert("RGBA")
    return rounded(im, 26)


def slide_pin(base, guide, pins, idx, t, icon, lang):
    p = pins[idx]
    sel = STEP_FOR_PIN.get(guide["id"], range(len(pins)))[idx]
    steps = guide["steps"][lang]
    step = " ".join(steps[i] for i in sel) if isinstance(sel, (list, tuple)) else steps[sel]
    head, where, how = split_step(step)
    ov = HEAD_OVERRIDE.get(guide["id"], {}).get(idx, {}).get(lang)
    if ov:                                   # custom title: keep the whole step as body text
        head = ov
        where, _, how = step.partition(". ")
        where = where.rstrip(".")
    slide = background().convert("RGBA")
    kicker = guide["title"][lang].upper()
    y = header(slide, kicker, head, f"{idx + 1}/{len(pins)}")
    card = (56, y + 18, W - 56, y + 18 + 640)
    size = (card[2] - card[0], card[3] - card[1])
    span = max(getattr(base, "span", 150), p.get("r", 6) * 14)
    photo = item_photo(guide["id"], idx)
    vx = p["x"] - (span * 0.12 if photo else 0)      # nudge pin right to clear the photo
    crop, to_px = map_crop(base, vx, p["y"], span, size)
    crop = crop.convert("RGBA")
    over = Image.new("RGBA", crop.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for q in pins:
        if q is not p:
            x, yy = to_px(q["x"], q["y"])
            if 0 < x < size[0] and 0 < yy < size[1]:
                draw_pin(d, x, yy, 22, q.get("n"), big=False)
    x, yy = to_px(p["x"], p["y"])
    draw_pin(d, x, yy, 34, p.get("n"), big=True)
    crop.alpha_composite(over)
    slide.alpha_composite(rounded(crop, 34), card[:2])
    neon_frame(slide, card, 34)
    # watermark(slide, card, icon)  # off for now (user, 2026-12-06)
    h_u = span * size[1] / size[0]
    mm = minimap(base, pins, p, (vx - span / 2, p["y"] - h_u / 2, vx + span / 2, p["y"] + h_u / 2), 190)
    slide.alpha_composite(mm, (card[2] - mm.width - 18, card[1] + 18))
    if photo:
        px0, py0 = card[0] + 20, card[3] - photo.height - 20
        glow = Image.new("RGBA", slide.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle((px0 - 6, py0 - 6, px0 + photo.width + 6, py0 + photo.height + 6), 30, fill=PINK + (255,))
        slide.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
        ImageDraw.Draw(slide).rounded_rectangle((px0 - 4, py0 - 4, px0 + photo.width + 4, py0 + photo.height + 4), 30, fill=(255, 255, 255))
        slide.alpha_composite(photo, (px0, py0))
    d = ImageDraw.Draw(slide)
    ty = card[3] + 28
    d.ellipse((56, ty + 6, 84, ty + 34), fill=PINK)
    d.ellipse((65, ty + 15, 75, ty + 25), fill=(255, 255, 255))
    wf = font("segoeuib.ttf", 36)
    where = where[:1].upper() + where[1:]
    wl = wrap(d, where, wf, W - 160)
    if len(wl) > 4:                       # very long step: keep 4 bold lines, rest as details
        how = (" ".join(wl[4:]) + ". " + how).strip(". ") if how else " ".join(wl[4:])
    for ln in wl[:4]:
        d.text((100, ty), ln, font=wf, fill=(255, 255, 255))
        ty += 46
    for size, lh in ((29, 38), (26, 34)):                # shrink once before dropping text
        hf = font("segoeui.ttf", size)
        room = max(0, int((1205 - 44 - ty) // lh) + 1)  # detail lines that fit above the footer
        hl = wrap(d, how, hf, W - 160)
        if len(hl) <= room:
            break
    while len(hl) > room and ". " in how:                # drop whole sentences, never cut mid-sentence
        how = how.rsplit(". ", 1)[0] + "."
        hl = wrap(d, how, hf, W - 160)
    for ln in hl[:room]:
        d.text((100, ty + 6), ln, font=hf, fill=(214, 200, 232))
        ty += lh
    footer(slide, t, icon)
    return slide


def slide_cta(base, guides_total, t, icon):
    slide = background().convert("RGBA")
    mapimg = base.whole(700).convert("RGBA")
    all_pins = json.loads((ROOT / "map" / "pins.json").read_text(encoding="utf-8"))
    d = ImageDraw.Draw(mapimg)
    s = 700 / 1000
    for p in all_pins:
        d.ellipse((p["x"] * s - 6, p["y"] * s - 6, p["x"] * s + 6, p["y"] * s + 6), fill=PINK, outline=(255, 255, 255), width=2)
    vign = Image.new("L", mapimg.size, 0)
    ImageDraw.Draw(vign).ellipse((60, 40, mapimg.width - 60, mapimg.height - 40), fill=150)
    mapimg.putalpha(vign.filter(ImageFilter.GaussianBlur(60)))
    slide.alpha_composite(mapimg, ((W - 700) // 2, 150))
    ic = rounded(icon.resize((300, 300), Image.LANCZOS), 68)
    glow = Image.new("RGBA", slide.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((390, 330, 690, 630), radius=68, fill=PINK + (200,))
    slide.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
    slide.alpha_composite(ic, (390, 330))
    d = ImageDraw.Draw(slide)
    gradient_text(slide, (W // 2, 700), t["cta1"], font("pricedown", 96), anchor="ma")
    gradient_text(slide, (W // 2, 800), t["cta2"], font("pricedown", 96), anchor="ma")
    bf = font("segoeuib.ttf", 34)
    y = 930
    for ln in t["cta_body"].format(n=guides_total).split("\n"):
        d.text((W // 2, y), ln, font=bf, fill=(235, 225, 245), anchor="ma")
        y += 48
    sf = font("segoeuib.ttf", 34)                      # share CTA, finger points at the search box
    ef = ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf", 34)
    lead = t["share"] + " "
    sx = W // 2 - (d.textlength(lead, font=sf) + d.textlength("\U0001F447", font=ef)) / 2
    d.text((sx, 1072), lead, font=sf, fill=PINK, anchor="ls")
    d.text((sx + d.textlength(lead, font=sf), 1074), "\U0001F447", font=ef, embedded_color=True, anchor="ls")
    d.text((W // 2, 1105), t["search"], font=font("segoeui.ttf", 30), fill=(200, 185, 220), anchor="ma")
    qf = font("seguibl.ttf", 44)
    qw = d.textlength(t["query"], font=qf)
    box = (W // 2 - qw / 2 - 70, 1150, W // 2 + qw / 2 + 40, 1230)
    d.rounded_rectangle(box, radius=40, fill=(255, 255, 255))
    gx, gy = box[0] + 42, 1190
    d.ellipse((gx - 14, gy - 14, gx + 10, gy + 10), outline=(120, 120, 130), width=5)
    d.line((gx + 7, gy + 7, gx + 20, gy + 20), fill=(120, 120, 130), width=6)
    d.text((box[0] + 80, 1190), t["query"], font=qf, fill=(30, 20, 40), anchor="lm")
    d.text((W // 2, 1272), t["app"], font=font("segoeuib.ttf", 30), fill=(255, 255, 255), anchor="ma")
    return slide


def main():
    gid = sys.argv[1]
    lang = sys.argv[2] if len(sys.argv) > 2 else "en"
    kind = "orig" if "--orig" in sys.argv else "detail" if "--detail" in sys.argv else "ours"
    sys.argv = [a for a in sys.argv if a not in ("--orig", "--detail")]
    only = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
    t = TEXT.get(lang, TEXT["en"])
    guides = json.loads((ROOT / "content" / "guides.json").read_text(encoding="utf-8"))["items"]
    guide = compilation_guide(gid, guides) if gid in COMPILATIONS else next(g for g in guides if g["id"] == gid)
    if gid == "vice-city-portal":
        guide = portal_guide(guide)
    pins = guide["map"]
    icon = Image.open(APP / "App" / "Resources" / "Assets.xcassets" / "AppIcon.appiconset" / "icon-1024.png").convert("RGBA")
    base = base_map(kind)
    out = OUT / gid / (lang + ("" if kind == "ours" else "-" + kind))
    out.mkdir(parents=True, exist_ok=True)
    slides = [slide_hero(base, guide, pins, t, icon, lang), slide_cover(base, guide, pins, t, icon, lang)]
    for i in range(len(pins)):
        if only is None or (i + 1) in only:
            slides.append(slide_pin(base, guide, pins, i, t, icon, lang))
    slides.append(slide_cta(base, len(guides), t, icon))
    for n, s in enumerate(slides, 1):
        s.convert("RGB").save(out / f"{n:02d}.png")
    print(out, len(slides), "slides")
    if only is None and kind == "detail":           # full set: copy to the easy-to-find folder
        import shutil
        dst = EXPORT / f"{EXPORT_NAME.get(gid, guide['title']['en'])} - {lang.upper()}"
        dst.mkdir(parents=True, exist_ok=True)
        for old in dst.iterdir():            # clear files, keep the folder (it may be open in Explorer)
            if old.is_file():
                old.unlink()
        for f in sorted(out.glob("*.png")):
            shutil.copy2(f, dst / f.name)
        title = guide["title"][lang]
        cap = (f"{title}\n\n" + ("All locations on the map, step by step. Save this post!\n\n"
               "Send this to your GTA squad \U0001F447\n\n"
               "Every GTA 6 secret on one map: get the free app \"" + t["app"] + "\" on the App Store.\n\n"
               if lang == "en" else
               "Все места на карте и пошагово. Сохрани пост!\n\n"
               "Скинь своей банде в GTA \U0001F447\n\n"
               "Все секреты GTA 6 на одной карте: бесплатное приложение \"" + t["app"] + "\" в App Store.\n\n") + TAGS
               + ("" if lang == "en" else " #гта6 #гта6секреты #гта6пасхалки #читыгта6"))
        (dst / "caption.txt").write_text(cap, encoding="utf-8")
        print("exported", dst)


if __name__ == "__main__":
    main()
