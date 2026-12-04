"""Short promo clip of the app for UGC videos (TikTok / Reels), 1080x1920, 30 fps.

    python store/promo/promo.py <raw screenshots dir> <splash icon png> [lang]

<raw screenshots dir> holds the un-captioned app screens (02-cheats.png, 03-cheat.png,
05-map.png ...) of one language. Writes store/promo/out/<lang>/:
  promo_green.mp4  phone + caption on pure green, for CapCut "Chroma key" over a video
  promo_dark.mp4   the same on the app's dark background (end card / preview)
  promo_alpha/     PNG frames with transparency, for overlay.py
"""
import math
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SECONDS = 1080, 1920, 30, 4.0
FONT_BLACK = "C:/Windows/Fonts/seguibl.ttf"
FONT_BOLD = "C:/Windows/Fonts/segoeuib.ttf"
BG = (14, 11, 20)
PINK = (255, 79, 163)
CYAN = (60, 220, 255)
YELLOW = (245, 196, 66)
ORANGE = (245, 160, 66)
LINE = (46, 38, 56)

TEXT = {
    "ru": ("ВСЕ ЧИТЫ", "GTA 6", "коды · секреты · карта", "Ссылка в профиле"),
    "en": ("ALL CHEATS", "GTA 6", "codes · secrets · map", "Link in bio"),
}

# Phone on the left of the upper half: clear of TikTok/Reels buttons (right) and caption (bottom).
PHONE_W = 430
SCREEN_RATIO = 2868 / 1320
PHONE_X, PHONE_Y = 70, 300
BEZEL = 12


def ease_out_back(t, s=1.4):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def ease_out(t):
    return 1 - (1 - t) ** 3


def clamp(t):
    return max(0.0, min(1.0, t))


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    return mask


class Screens:
    def __init__(self, shots: pathlib.Path, icon: pathlib.Path):
        self.sw = PHONE_W - 2 * BEZEL
        self.sh = round(self.sw * SCREEN_RATIO)
        self.big = {}
        for name in ("03-cheat", "05-map", "02-cheats"):
            img = Image.open(shots / f"{name}.png").convert("RGB")
            # Kept at 2x for the zooms.
            self.big[name] = img.resize((self.sw * 2, self.sh * 2), Image.LANCZOS)
        self.icon = Image.open(icon).convert("RGBA")
        self.arrow_font = ImageFont.truetype(FONT_BOLD, 34)

    def zoomed(self, name, zoom, cx, cy):
        """Screen `name` zoomed by `zoom` around (cx, cy) in 0..1 screen coords."""
        img = self.big[name]
        w, h = img.size
        cw, ch = w / zoom, h / zoom
        x0 = min(max(cx * w - cw / 2, 0), w - cw)
        y0 = min(max(cy * h - ch / 2, 0), h - ch)
        return img.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((self.sw, self.sh), Image.LANCZOS)

    def splash(self, t):
        """The app's launch animation: sun rises, icon pops, D-pad arrows light up."""
        sw, sh = self.sw, self.sh
        img = Image.new("RGB", (sw, sh), BG)
        k = sw / 393  # app points -> pixels
        # Sun
        sun_d = round(320 * k * 0.9)
        rise = ease_out(clamp(t / 0.55))
        sun = Image.new("RGBA", (sun_d, sun_d))
        grad = Image.new("RGBA", (1, sun_d))
        for y in range(sun_d):
            f = y / sun_d
            c = [YELLOW, ORANGE, PINK]
            a, b, u = (c[0], c[1], f * 2) if f < 0.5 else (c[1], c[2], f * 2 - 1)
            grad.putpixel((0, y), tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3)) + (255,))
        grad = grad.resize((sun_d, sun_d))
        mask = Image.new("L", (sun_d, sun_d), 0)
        md = ImageDraw.Draw(mask)
        md.ellipse((0, 0, sun_d - 1, sun_d - 1), fill=255)
        y = sun_d * 0.5
        for i in range(6):  # stripes cut into the lower half
            y += (22 - i * 3) * k * 0.9
            gap = (4 + i * 2) * k * 0.9
            md.rectangle((0, y, sun_d, y + gap), fill=0)
            y += gap
        sun.paste(grad, (0, 0), mask)
        sun.putalpha(Image.eval(sun.getchannel("A"), lambda v: round(v * 0.85 * rise)))
        sy = round(sh / 2 - sun_d / 2 + (260 - 330 * rise) * k)
        img.paste(sun, ((sw - sun_d) // 2, sy), sun)
        # Icon
        pop = clamp((t - 0.12) / 0.45)
        if pop > 0:
            s = 0.55 + 0.45 * ease_out_back(pop)
            d = max(2, round(148 * k * s))
            icon = self.icon.resize((d, d), Image.LANCZOS)
            icon.putalpha(Image.composite(icon.getchannel("A"), Image.new("L", (d, d), 0), rounded_mask((d, d), round(34 * k * s))))
            icon.putalpha(Image.eval(icon.getchannel("A"), lambda v: round(v * min(1, pop * 2))))
            img.paste(icon, ((sw - d) // 2, round(sh / 2 - d / 2 - 30 * k)), icon)
        # Arrows
        draw = ImageDraw.Draw(img)
        lit = int(clamp((t - 0.45) / 0.5) * 4.999)
        arrows = ["↑", "→", "↓", "←"]
        gap = 46 * k
        x0 = sw / 2 - gap * 1.5
        for i, a in enumerate(arrows):
            draw.text((x0 + i * gap, sh / 2 + 85 * k), a, font=self.arrow_font, anchor="mm",
                      fill=CYAN if i < lit else LINE)
        return img

    def screen(self, t):
        """Phone screen at time t: splash, a cheat's code, then the secrets map zooming in."""
        if t < 1.15:
            return self.splash(t)
        if t < 2.45:
            u = (t - 1.15) / 1.3
            # Slow push onto the code card.
            return self.zoomed("03-cheat", 1 + 0.05 * ease_out(u), 0.5, 0.3)
        u = (t - 2.45) / (SECONDS - 2.45)
        return self.zoomed("05-map", 1 + 1.1 * ease_out(clamp(u * 1.2)), 0.72, 0.62)


def phone(screen: Image.Image) -> Image.Image:
    sw, sh = screen.size
    pw, ph = sw + 2 * BEZEL, sh + 2 * BEZEL
    body = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 64, fill=(8, 8, 10, 255), outline=(70, 60, 85, 255), width=3)
    body.paste(screen, (BEZEL, BEZEL), rounded_mask((sw, sh), 52))
    # Dynamic Island
    d.rounded_rectangle((pw / 2 - 52, BEZEL + 14, pw / 2 + 52, BEZEL + 44), 15, fill=(0, 0, 0, 255))
    return body


def caption(lang, t):
    """Text block right of the phone, popping in line by line."""
    l1, l2, l3, l4 = TEXT[lang]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x = PHONE_X + PHONE_W + 40
    lines = [
        (l1, ImageFont.truetype(FONT_BLACK, 64), (255, 255, 255), 0.15, PHONE_Y + 40),
        (l2, ImageFont.truetype(FONT_BLACK, 118), PINK, 0.3, PHONE_Y + 118),
        (l3, ImageFont.truetype(FONT_BOLD, 40), (230, 225, 240), 0.55, PHONE_Y + 270),
    ]
    for text, font, color, start, y in lines:
        p = clamp((t - start) / 0.3)
        if p <= 0:
            continue
        dx = round((1 - ease_out(p)) * 60)
        a = round(255 * min(1, p * 1.5))
        d.text((x + dx + 3, y + 4), text, font=font, fill=(0, 0, 0, round(a * 0.6)))
        d.text((x + dx, y), text, font=font, fill=color + (a,))
    # Call to action pill.
    p = clamp((t - 1.3) / 0.35)
    if p > 0:
        font = ImageFont.truetype(FONT_BLACK, 38)
        tw = d.textlength(l4, font=font)
        s = ease_out_back(p)
        pw, ph = (tw + 70) * s, 84 * s
        y = PHONE_Y + 360
        pulse = 1 + 0.04 * math.sin(max(0, t - 1.65) * 9) if t > 1.65 else 1
        pw2, ph2 = pw * pulse, ph * pulse
        box = (x, y + (84 - ph2) / 2, x + pw2, y + (84 - ph2) / 2 + ph2)
        d.rounded_rectangle(box, ph2 / 2, fill=PINK + (255,))
        if s > 0.6:
            d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), l4, font=font, anchor="mm", fill=(255, 255, 255, 255))
    return layer


def frame(screens, lang, i):
    t = i / FPS
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # In: slide from the left with a little overshoot. Out: slide back in the last 0.35 s.
    enter = ease_out_back(clamp(t / 0.4), 1.2)
    leave = ease_out(clamp((t - (SECONDS - 0.35)) / 0.35))
    x = round(PHONE_X - (1 - enter) * (PHONE_W + 120) - leave * (PHONE_W + 160))
    ph = phone(screens.screen(t))
    tilt = (1 - enter) * 8
    if abs(tilt) > 0.05:
        ph = ph.rotate(tilt, resample=Image.BICUBIC, expand=True)
    layer.alpha_composite(ph, (x, PHONE_Y))
    cap = caption(lang, t)
    if leave > 0:
        cap.putalpha(Image.eval(cap.getchannel("A"), lambda v: round(v * (1 - leave))))
    layer.alpha_composite(cap)
    return layer


def writer(path):
    for codec in ("avc1", "mp4v"):
        w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*codec), FPS, (W, H))
        if w.isOpened():
            return w
    raise SystemExit("no mp4 encoder")


def main():
    shots, icon = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    lang = sys.argv[3] if len(sys.argv) > 3 else "ru"
    out = pathlib.Path(__file__).resolve().parent / "out" / lang
    (out / "promo_alpha").mkdir(parents=True, exist_ok=True)
    screens = Screens(shots, icon)
    green, dark = writer(out / "promo_green.mp4"), writer(out / "promo_dark.mp4")
    for i in range(round(SECONDS * FPS)):
        layer = frame(screens, lang, i)
        layer.save(out / "promo_alpha" / f"{i:04d}.png", compress_level=1)
        for bg, w in (((0, 255, 0), green), (BG, dark)):
            base = Image.new("RGBA", (W, H), bg + (255,))
            base.alpha_composite(layer)
            w.write(cv2.cvtColor(np.asarray(base.convert("RGB")), cv2.COLOR_RGB2BGR))
    green.release()
    dark.release()
    print("wrote", out)


if __name__ == "__main__":
    main()
