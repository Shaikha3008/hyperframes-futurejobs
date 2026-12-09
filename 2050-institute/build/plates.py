"""Grade the Blender renders into the film's plates and footage.

- stills  -> assets/plates/<name>.jpg (2240x1260 graded) and <name>-soft.jpg (blurred, darker)
- shots   -> assets/footage/<shot>.mp4 (graded, frame-interpolated to 30 fps, 1920x1080)

The grade is baked into the source images (this is how the plates are made), so the
compositions show them untouched. Run with --stills, --shot open_day, --shot close_dusk.
"""

import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "blender", "out")
PLATES = os.path.join(ROOT, "assets", "plates")
FOOT = os.path.join(ROOT, "assets", "footage")


def grade(im, warmth=1.0, bloom=0.22, vignette=0.2, lift=0.0):
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    # gentle filmic S-curve around mid grey
    a = np.clip(a, 0, 1)
    s = a * a * (3 - 2 * a)
    a = a * 0.55 + s * 0.45
    # split tone: teal into the shadows, warm into the highlights
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2])[..., None]
    shadow = np.clip(1 - lum * 2.2, 0, 1)
    high = np.clip((lum - 0.55) * 2.2, 0, 1)
    a += shadow * np.array([-0.012, 0.010, 0.016]) * warmth
    a += high * np.array([0.022, 0.010, -0.018]) * warmth
    a = a * (1 - lift) + lift
    # bloom from the highlights
    if bloom:
        hl = np.clip((a - 0.72) / 0.28, 0, 1)
        hi = Image.fromarray((hl * 255).astype(np.uint8))
        h, w = a.shape[:2]
        r = max(6, int(w / 90))
        bl = np.asarray(hi.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0
        bl2 = np.asarray(hi.filter(ImageFilter.GaussianBlur(r * 4))).astype(np.float32) / 255.0
        a = 1 - (1 - a) * (1 - (bl * 0.6 + bl2 * 0.4) * bloom * np.array([1.0, 0.93, 0.82]))
    # vignette
    if vignette:
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
        a *= (1 - vignette * np.clip(d - 0.35, 0, 1) ** 1.5 * 1.6)[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def src(name):
    final = os.path.join(OUT, "stills", name + ".png")
    prev = os.path.join(OUT, "stills", name + "_preview.png")
    return final if os.path.exists(final) else prev


STILL_OPTS = {
    "gallery": dict(),
    "gallery_close": dict(),
    "obs_wall": dict(bloom=0.35, vignette=0.28),
    "obs_wall2": dict(bloom=0.35, vignette=0.28),
    "kit_screen": dict(),
    "observatory": dict(bloom=0.35, vignette=0.28),
    "portals": dict(),
    "district_before": dict(bloom=0.12, warmth=1.3),
    "district_after": dict(bloom=0.12),
    "thermal_before": None,  # data plates stay ungraded
    "thermal_after": None,
    "home": dict(bloom=0.3),
}
SOFT = {"gallery": 0.45, "observatory": 0.7, "home": 0.6}


def stills():
    os.makedirs(PLATES, exist_ok=True)
    for name, opt in STILL_OPTS.items():
        p = src(name)
        if not os.path.exists(p):
            print("missing", name)
            continue
        im = Image.open(p).convert("RGB")
        if im.size != (2240, 1260):
            im = im.resize((2240, 1260), Image.LANCZOS)
        g = im if opt is None else grade(im, **opt)
        g.save(os.path.join(PLATES, name.replace("_", "-") + ".jpg"), quality=92, subsampling=0)
        if name in SOFT:
            soft = g.resize((1120, 630), Image.LANCZOS).filter(ImageFilter.GaussianBlur(14))
            a = np.asarray(soft).astype(np.float32) * SOFT[name]
            Image.fromarray(a.astype(np.uint8)).resize((1920, 1080), Image.LANCZOS).save(
                os.path.join(PLATES, name.replace("_", "-") + "-soft.jpg"), quality=90)
        print("plate", name, "final" if "preview" not in p else "PREVIEW")


SHOT_OPTS = {"open_day": dict(fps=24, out="arrival.mp4"), "close_dusk": dict(fps=16, out="closing-dusk.mp4", bloom=0.4)}


def shot(name):
    cfg = SHOT_OPTS[name]
    frames = sorted(glob.glob(os.path.join(OUT, name, "*.png")))
    tmp = os.path.join(OUT, name + "_graded")
    os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(frames):
        dst = os.path.join(tmp, f"{i + 1:04d}.png")
        if os.path.exists(dst) and os.path.getmtime(dst) > os.path.getmtime(f):
            continue
        grade(Image.open(f), bloom=cfg.get("bloom", 0.22)).save(dst)
    # the last graded frame also becomes a still, for holds and zooms past the end of the shot
    os.makedirs(PLATES, exist_ok=True)
    Image.open(os.path.join(tmp, f"{len(frames):04d}.png")).resize((1920, 1080), Image.LANCZOS).save(
        os.path.join(PLATES, cfg["out"].replace(".mp4", "-last.jpg")), quality=94)
    os.makedirs(FOOT, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(cfg["fps"]), "-i", os.path.join(tmp, "%04d.png"),
        "-vf", "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=1920:1080:flags=lanczos,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-movflags", "+faststart", "-an",
        os.path.join(FOOT, cfg["out"]),
    ]
    subprocess.run(cmd, check=True)
    print("footage", cfg["out"], len(frames), "frames")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--stills" in args:
        stills()
    if "--shot" in args:
        shot(args[args.index("--shot") + 1])
