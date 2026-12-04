"""Vertical easter-egg short (TikTok / Reels): hook, the app finds the secret, the spot in game, call to action.

    python store/promo/egg_video.py <plan.json>

plan.json:
{
  "source": "C:/.../clip.mp4",          gameplay video of the secret
  "shots": "C:/.../screens/en",         raw app screens (07-secrets.png, 05-map.png)
  "icon": "C:/.../splash-icon.png",
  "voice": "en-US-BrianNeural", "rate": "+15%",
  "pin": [0.81, 0.607],                 the secret's pin on 05-map.png (0..1)
  "card": ["Killer clown in the elevator", "Easter egg · Vice Beach"],
  "out": "C:/.../clown.mp4",
  "segments": [
    {"kind": "clip", "from": 54.6, "to": 56.5, "speed": 0.5, "game": 0.35, "say": "..."},
    {"kind": "app", "say": "..."},
    {"kind": "clip", "from": 6, "to": 16, "say": "..."},           duration = voice (+pad), speed fits
    {"kind": "clip", "from": 52, "to": 57.6, "speed": 1, "game": 1},
    {"kind": "end", "say": "..."}
  ]
}
Voice lines come from edge-tts; subtitles are the same lines. Needs imageio-ffmpeg and edge-tts.
The gameplay video is the creator's own footage or used with permission; it is never committed.
"""
import json
import math
import pathlib
import subprocess
import sys
import tempfile

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import promo  # noqa: E402  (phone mockup, promo frames, easing)

FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1080, 1920, 30
VIDEO_Y = 150  # gameplay sits below the middle; subtitles go above it
FG_H = 900  # gameplay height; the sides of a 16:9 clip are cropped


def run(args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def duration(path):
    out = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = out.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def speak(text, voice, rate, path):
    subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={rate}",
                    "--text", text, "--write-media", str(path)], check=True, capture_output=True)
    return duration(path)


def phrases(text):
    """Short subtitle phrases: sentences, long ones split at commas or in half."""
    out = []
    for sentence in [p.strip() for p in text.replace("? ", "?|").replace(". ", ".|").replace("! ", "!|").split("|") if p.strip()]:
        words = sentence.split()
        if len(words) <= 5:
            out.append(sentence)
        elif "," in sentence:
            out += [p.strip() + ("," if i < sentence.count(",") else "") for i, p in enumerate(sentence.split(","))]
        else:
            half = (len(words) + 1) // 2
            out += [" ".join(words[:half]), " ".join(words[half:])]
    return [p.rstrip(",") for p in out if p.strip(", ")]


def subtitle_track(text, length, tmp, tag):
    """PNG per phrase with its time window, by word count."""
    parts = phrases(text) if text else []
    total = sum(len(p.split()) for p in parts) or 1
    t, out = 0.0, []
    for i, part in enumerate(parts):
        span = length * len(part.split()) / total
        png = tmp / f"{tag}_{i}.png"
        subtitle(part, png)
        out.append((png, t, t + span))
        t += span
    return out


def subtitle(text, path):
    """Bold white words with a black outline, wrapped, above the gameplay."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if text:
        d = ImageDraw.Draw(img)
        font = ImageFont.truetype(promo.FONT_BLACK, 74)
        words, lines, line = text.split(), [], ""
        for word in words:
            test = (line + " " + word).strip()
            if d.textlength(test, font=font) > W - 140 and line:
                lines.append(line)
                line = word
            else:
                line = test
        lines.append(line)
        y = 470 - (len(lines) - 1) * 44
        for ln in lines:
            d.text((W / 2, y), ln, font=font, anchor="mm", fill="white", stroke_width=7, stroke_fill="black")
            y += 88
    img.save(path)


def clip_segment(plan, seg, voice_path, voice_len, sub_png, out, tmp):
    src = plan["source"]
    start, end = seg["from"], seg["to"]
    if "speed" in seg:
        speed = seg["speed"]
        dur = (end - start) / speed
    else:
        dur = max(voice_len + 0.25, 1.0)
        speed = (end - start) / dur
    game = seg.get("game", 0)
    vf = (f"[0:v]trim=start={start}:end={end},setpts=(PTS-STARTPTS)/{speed},fps={FPS},split[a][b];"
          f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:2,eq=brightness=-0.18[bg];"
          f"[b]scale=-2:{FG_H},crop='min(iw,{W})':ih[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2+{VIDEO_Y}[v0];[v0][1:v]overlay=0:0,format=yuv420p[v]")
    inputs = ["-i", src, "-loop", "1", "-t", f"{dur}", "-i", str(sub_png)]
    if voice_path:
        inputs += ["-i", str(voice_path)]
    af = []
    mix = []
    if game > 0:
        tempo = []
        s = speed
        while s > 2:
            tempo.append("atempo=2")
            s /= 2
        while s < 0.5:
            tempo.append("atempo=0.5")
            s /= 0.5
        tempo.append(f"atempo={s}")
        af.append(f"[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS,{','.join(tempo)},volume={game}[g]")
        mix.append("[g]")
    if voice_path:
        af.append("[2:a]volume=1.6,apad[vo]")
        mix.append("[vo]")
    if not mix:
        af.append(f"anullsrc=r=44100:cl=stereo[s]")
        mix.append("[s]")
    af.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0,atrim=0:{dur},aresample=44100[a]")
    run([*inputs, "-filter_complex", vf + ";" + ";".join(af), "-map", "[v]", "-map", "[a]", "-t", f"{dur}",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(out)])


def background(plan, at):
    """Blurred, darkened gameplay frame behind the phone."""
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t) / "f.png"
        run(["-ss", str(at), "-i", plan["source"], "-frames:v", "1", str(p)])
        img = Image.open(p).convert("RGB")
    s = max(W / img.width, H / img.height)
    img = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)))
    img = img.crop(((img.width - W) // 2, (img.height - H) // 2, (img.width - W) // 2 + W, (img.height - H) // 2 + H))
    img = img.filter(ImageFilter.GaussianBlur(28))
    return Image.blend(img, Image.new("RGB", (W, H), promo.BG), 0.55).convert("RGBA")


def app_frames(plan, dur, folder):
    """Phone in the middle: Secrets list, tap, then the map zooms to the secret's pin and its card pops up."""
    shots = pathlib.Path(plan["shots"])
    pw = 560
    sw = pw - 2 * promo.BEZEL
    sh = round(sw * promo.SCREEN_RATIO)
    secrets = Image.open(shots / "07-secrets.png").convert("RGB").resize((sw, sh), Image.LANCZOS)
    big_map = Image.open(shots / "05-map.png").convert("RGB").resize((sw * 3, sh * 3), Image.LANCZOS)
    bg = background(plan, plan.get("background_at", 25))
    px, py = (W - pw) // 2, 640
    pin_x, pin_y = plan["pin"]
    card_title, card_sub = plan["card"]
    f_title = ImageFont.truetype(promo.FONT_BOLD, 30)
    f_sub = ImageFont.truetype(promo.FONT_BOLD, 22)
    n = round(dur * FPS)
    for i in range(n):
        t = i / FPS
        if t < 1.1:
            screen = secrets.copy()
            if t > 0.75:  # tap on the Map tab
                d = ImageDraw.Draw(screen)
                r = 18 + (t - 0.75) * 120
                cx, cy = sw * 0.535, sh * 0.955
                d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255), width=4)
        else:
            u = promo.ease_out(promo.clamp((t - 1.1) / 1.4))
            zoom = 1 + 1.6 * u
            w, h = big_map.size
            cw, ch = w / zoom, h / zoom
            cx = 0.5 + (pin_x - 0.5) * u
            cy = 0.5 + (pin_y - 0.5) * u
            x0 = min(max(cx * w - cw / 2, 0), w - cw)
            y0 = min(max(cy * h - ch / 2, 0), h - ch)
            screen = big_map.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((sw, sh), Image.LANCZOS)
            d = ImageDraw.Draw(screen, "RGBA")
            # The secret's pin on screen, highlighted like a selected pin.
            sx = (pin_x * w - x0) / cw * sw
            sy = (pin_y * h - y0) / ch * sh
            if t > 2.3:
                k = (t - 2.3) * 2.2
                pulse = 34 + 22 * (k % 1)
                d.ellipse((sx - pulse, sy - pulse, sx + pulse, sy + pulse), outline=(60, 220, 255, round(255 * (1 - k % 1))), width=6)
                d.ellipse((sx - 26, sy - 26, sx + 26, sy + 26), fill=(60, 220, 255, 255), outline=(255, 255, 255, 255), width=5)
            if t > 2.6:  # the card the app shows for a tapped pin
                p = promo.ease_out_back(promo.clamp((t - 2.6) / 0.35), 1.1)
                box = (24, sh - 54 - 130 * p, sw - 24, sh - 54 - 130 * p + 120)
                d.rounded_rectangle(box, 26, fill=(28, 24, 36, 235), outline=(70, 60, 85, 255), width=2)
                d.text((box[0] + 26, box[1] + 26), card_title, font=f_title, fill=(255, 255, 255, 255))
                d.text((box[0] + 26, box[1] + 72), card_sub, font=f_sub, fill=(167, 159, 181, 255))
        frame = bg.copy()
        enter = promo.ease_out_back(promo.clamp(t / 0.35), 1.2)
        ph = promo.phone(screen)
        frame.alpha_composite(ph, (px, round(py + (1 - enter) * 900)))
        frame.convert("RGB").save(folder / f"{i:04d}.png", compress_level=1)


def end_frames(plan, dur, folder):
    bg = background(plan, plan.get("background_at", 25))
    screens = promo.Screens(pathlib.Path(plan["shots"]), pathlib.Path(plan["icon"]))
    n = round(dur * FPS)
    total = round(promo.SECONDS * FPS)
    for i in range(n):
        frame = bg.copy()
        layer = promo.frame(screens, plan.get("lang", "en"), min(i, total - 12))  # hold before it slides out
        frame.alpha_composite(layer, (0, 260))
        frame.convert("RGB").save(folder / f"{i:04d}.png", compress_level=1)


def frames_segment(make, plan, voice_path, voice_len, sub_png, out, tmp, min_len):
    dur = max(voice_len + 0.3, min_len)
    folder = tmp / out.stem
    folder.mkdir()
    make(plan, dur, folder)
    inputs = ["-framerate", str(FPS), "-i", str(folder / "%04d.png"), "-loop", "1", "-t", f"{dur}", "-i", str(sub_png)]
    if voice_path:
        inputs += ["-i", str(voice_path)]
        af = f"[2:a]volume=1.6,apad,atrim=0:{dur},aresample=44100[a]"
    else:
        af = f"anullsrc=r=44100:cl=stereo,atrim=0:{dur}[a]"
    run([*inputs, "-filter_complex", f"[0:v][1:v]overlay=0:0,format=yuv420p[v];{af}", "-map", "[v]", "-map", "[a]",
         "-t", f"{dur}", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "160k", str(out)])


def add_subtitles(src, track, out):
    if not track:
        src.replace(out)
        return
    inputs, chain, last = ["-i", str(src)], [], "[0:v]"
    for i, (png, a, b) in enumerate(track):
        inputs += ["-i", str(png)]
        chain.append(f"{last}[{i + 1}:v]overlay=0:0:enable='between(t,{a:.3f},{b:.3f})'[o{i}]")
        last = f"[o{i}]"
    run([*inputs, "-filter_complex", ";".join(chain) + f";{last}format=yuv420p[v]", "-map", "[v]", "-map", "0:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "copy", str(out)])


def main():
    plan = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    voice, rate = plan.get("voice", "en-US-BrianNeural"), plan.get("rate", "+15%")
    with tempfile.TemporaryDirectory() as t:
        tmp = pathlib.Path(t)
        parts = []
        for k, seg in enumerate(plan["segments"]):
            say = seg.get("say", "")
            voice_path, voice_len = None, 0.0
            if say:
                voice_path = tmp / f"v{k}.mp3"
                voice_len = speak(say, voice, rate, voice_path)
            sub_png = tmp / f"s{k}.png"
            subtitle("", sub_png)
            raw = tmp / f"r{k:02d}.mp4"
            out = tmp / f"p{k:02d}.mp4"
            final, out = out, raw
            if seg["kind"] == "clip":
                clip_segment(plan, seg, voice_path, voice_len, sub_png, out, tmp)
            elif seg["kind"] == "app":
                frames_segment(app_frames, plan, voice_path, voice_len, sub_png, out, tmp, 3.4)
            else:
                frames_segment(end_frames, plan, voice_path, voice_len, sub_png, out, tmp, 3.6)
            track = subtitle_track(say, voice_len, tmp, f"t{k}") if seg["kind"] != "end" else []
            add_subtitles(raw, track, final)
            out = final
            parts.append(out)
            print(f"segment {k}: {seg['kind']} {duration(out):.2f}s")
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
        run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", plan["out"]])
    print("wrote", plan["out"], f"{duration(plan['out']):.1f}s")


if __name__ == "__main__":
    main()
