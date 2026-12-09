"""Build the trailer's shot materials (1920x1080, 30 fps, silent) in edit order."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
S = "/tmp/claude-0/s/516520113390/scratchpad/mpt/"
P = "/home/user/hyperframes-futurejobs/2050-institute/"
V2 = "/tmp/claude-0/s/516520113390/scratchpad/finals/2050-Institute_Five-Functions_v2.mp4"
L300 = S + "fonts/ibm-plex-sans-latin-300-normal.ttf"
L500 = S + "fonts/ibm-plex-sans-latin-500-normal.ttf"
os.makedirs(S + "shots", exist_ok=True)
G = "eq=contrast=1.07:saturation=0.97:brightness=0.0,vignette=angle=PI/5.5,noise=alls=4:allf=t+u"

def esc(t): return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace(",", "\\,")

def card(lines, dur):
    """lines: list of (text, size, colour, font, y). Text fades in and drifts up slightly."""
    dt = []
    for i, (t, size, col, font, y) in enumerate(lines):
        d = 0.25 + i * 0.5
        a = f"if(lt(t\\,{d})\\,0\\,if(lt(t\\,{d+0.6})\\,(t-{d})/0.6\\,if(gt(t\\,{dur-0.3})\\,max(0\\,({dur}-t)/0.3)\\,1)))"
        dt.append(f"drawtext=fontfile={font}:text='{esc(t)}':fontsize={size}:fontcolor={col}:x=(w-text_w)/2:"
                  f"y={y}-6*min(1\\,t/{d+0.6}):alpha='{a}'")
    vf = ",".join(dt) + ",vignette=angle=PI/3.5,noise=alls=4:allf=t+u"
    return ["-f", "lavfi", "-i", f"color=c=0x05090a:s=1920x1080:r=30:d={dur}"], vf

def plate(img, dur, z1=1.12, sat=None, cx=0.5, cy=0.5):
    n = int(round(dur * 30))
    g = G if sat is None else G.replace("saturation=0.92", f"saturation={sat}")
    vf = (f"scale=3840:2160,zoompan=z='1+({z1}-1)*on/{n}':d=1:s=1920x1080:fps=30:"
          f"x='iw*{cx}-iw/zoom/2':y='ih*{cy}-ih/zoom/2',{g}")
    return ["-loop", "1", "-framerate", "30", "-t", f"{dur}", "-i", img], vf

def clip(src, start, dur, extra=""):
    return ["-ss", f"{start}", "-t", f"{dur}", "-i", src], (extra + "," if extra else "") + "fps=30,scale=1920:1080," + G

SHOTS = [
    ("card", [("", 10, "white", L300, 500)], 1.5),
    ("card", [("Every era ends the same way.", 84, "0xF4EEE3", L300, 490)], 3.1),
    ("plate", P + "assets/plates/gallery.jpg", 3.2, 1.10, 0.25),
    ("clip", P + "assets/footage/arrival.mp4", 0.0, 3.6),
    ("card", [("2050", 260, "0xE6C58C", L300, 380)], 2.2),
    ("clip", V2, 105.2, 4.2),
    ("plate", P + "assets/plates/observatory.jpg", 4.2, 1.14, None),
    ("card", [("Will we be ready?", 110, "0xF4EEE3", L300, 470)], 2.8),
    ("card", [("", 10, "white", L300, 500)], 0.8),
    ("card", [("This is our proposal.", 64, "0xE6C58C", L300, 500)], 2.0),
    ("card", [("The 2050 Institute", 120, "0xF4EEE3", L300, 420), ("معهد 2050", 0, "0x000000", L300, 0)][:1] + [], 2.8),
    ("clip", P + "assets/footage/arrival.mp4", 7.6, 4.4),
    ("clip", V2, 14.6, 5.2),
    ("clip", V2, 26.0, 8.8),
    ("clip", V2, 34.4, 3.0),
    ("clip", V2, 41.6, 5.8),
    ("clip", V2, 54.6, 8.0),
    ("clip", V2, 68.6, 6.3),
    ("clip", V2, 83.2, 3.8),
    ("clip", V2, 93.0, 4.6),
    ("clip", V2, 105.6, 4.8),
    ("card", [("The future will not wait.", 96, "0xF4EEE3", L300, 470)], 2.9),
    ("clip", P + "assets/footage/closing-dusk.mp4", 0.0, 4.5, "minterpolate=fps=30:mi_mode=blend"),
    ("clip", V2, 113.4, 10.6),
]

def build(i_s):
    i, s = i_s
    out = f"{S}shots/{i:02d}.mp4"
    kind = s[0]
    if kind == "card":
        inp, vf = card(s[1], s[2])
    elif kind == "plate":
        inp, vf = plate(s[1], s[2], s[3], s[4])
    else:
        inp, vf = clip(s[1], s[2], s[3], s[4] if len(s) > 4 else "")
    cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-vf", vf, "-an", "-r", "30", "-pix_fmt", "yuv420p",
           "-c:v", "libx264", "-preset", "fast", "-crf", "16", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FAIL", i, r.stderr[-400:])
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]).decode())
    return i, round(d, 3)

only = [int(a) for a in sys.argv[1:]]
with ThreadPoolExecutor(4) as ex:
    res = sorted(ex.map(build, [x for x in enumerate(SHOTS) if not only or x[0] in only]))
if only:
    old = dict(json.load(open(S + "shots.json")))
    old.update(dict(res)); res = sorted(old.items())
t = 0
for i, d in res:
    print(i, f"{t:.2f}", d); t += d
print("total", round(t, 2))
json.dump(res, open(S + "shots.json", "w"))
