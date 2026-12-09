"""Render one camera shot of the campus as a PNG sequence, plus a JSON track of the sign plate.

usage: python render_shot.py <shot> [first_frame] [last_frame]
Frames land in blender/out/<shot>/NNNN.png; the track in blender/out/<shot>/track.json.
"""

import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import world as W  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402

EY = -(W.POD_R - W.POD_W)  # y of the entrance arch


def bez(p, t):
    a, b, c, d = (Vector(x) for x in p)
    u = 1 - t
    return a * u**3 + b * 3 * u * u * t + c * 3 * u * t * t + d * t**3


def smooth(t):
    return t * t * t * (t * (6 * t - 15) + 10)


def ease_out(t):
    return 1 - (1 - t) ** 3


def glide(t):
    """Eases in, then keeps a steady drift to the last frame: never comes to rest."""
    return 0.6 * t + 0.4 * (0.5 - 0.5 * math.cos(math.pi * t))


SHOTS = {
    # opening: glide low over the reflecting pools toward the arch, golden hour
    "open_day": dict(
        frames=252,
        dusk=False,
        sun=(5, 140),
        res=(1600, 900),
        samples=12,
        path=[(-14, -380, 30), (-8, -300, 15), (0, -200, 4.5), (0, -122, 3.4)],
        look=[(0, 0, 80), (0, EY, 12.5)],
        lens=(26, 30),
        timing=smooth,
    ),
    # closing: rise and pull back from the lit entrance at dusk to the whole campus
    "close_dusk": dict(
        frames=176,
        dusk=True,
        sun=(-4, 150),
        res=(1280, 720),  # sits under the end card and a dark scrim: traded for render time
        samples=16,
        path=[(4, -150, 5), (8, -210, 14), (10, -300, 30), (6, -390, 44)],
        look=[(0, EY, 20), (0, 0, 70)],
        lens=(30, 26),
        timing=glide,
    ),
}


def main():
    name = sys.argv[1]
    cfg = SHOTS[name]
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    last = int(sys.argv[3]) if len(sys.argv) > 3 else cfg["frames"]
    sc = W.reset()
    M = W.build_campus(dusk=cfg["dusk"])
    elev, rot = cfg["sun"]
    if cfg["dusk"]:
        W.build_sky(elev, rot, 0.9, dusk=True)
        sc.view_settings.exposure = -0.15
    else:
        W.build_sky(elev, rot, 0.45)
        W.add_sun(elev, rot, 2.4)
    cam = W.add_camera(lens=cfg["lens"][0])
    sc.render.resolution_x, sc.render.resolution_y = cfg["res"]
    sc.cycles.samples = cfg["samples"]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", name)
    step = 1
    if os.environ.get("PREVIEW"):
        sc.render.resolution_x, sc.render.resolution_y = 640, 360
        sc.cycles.samples = 8
        out += "_preview"
        step = int(os.environ["PREVIEW"])
    if os.environ.get("BENCH"):
        out += "_bench"
        step = int(os.environ["BENCH"])
    os.makedirs(out, exist_ok=True)
    sign = bpy.data.objects["sign_band"]
    corners = [Vector((sx * 0.5, -0.5, sz * 0.5)) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    track_path = os.path.join(out, "track.json")
    track = json.load(open(track_path)) if os.path.exists(track_path) else {}
    n = cfg["frames"]
    for f in range(first, last + 1, step):
        t = cfg["timing"]((f - 1) / (n - 1))
        cam.location = bez(cfg["path"], t)
        la, lb = Vector(cfg["look"][0]), Vector(cfg["look"][1])
        W.look_at(cam, la.lerp(lb, t))
        cam.data.lens = cfg["lens"][0] + (cfg["lens"][1] - cfg["lens"][0]) * t
        M.water_noise.inputs["W"].default_value = f * 0.012
        bpy.context.view_layer.update()
        pts = []
        for c in corners:
            wv = sign.matrix_world @ c
            p = world_to_camera_view(sc, cam, wv)
            pts.append([round(p.x * 1920, 2), round((1 - p.y) * 1080, 2)])
        arch = world_to_camera_view(sc, cam, Vector((0, EY, 8.7)))
        track[str(f)] = {"sign": pts, "arch": [round(arch.x * 1920, 2), round((1 - arch.y) * 1080, 2)]}
        fp = os.path.join(out, f"{f:04d}.png")
        if os.path.exists(fp):
            continue
        sc.render.filepath = fp
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[{name}] frame {f}/{n} {time.time() - t0:.1f}s", flush=True)
        json.dump(track, open(track_path, "w"))
    json.dump(track, open(track_path, "w"))


if __name__ == "__main__":
    main()
