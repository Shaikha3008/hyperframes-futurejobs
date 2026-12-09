"""The institute's working floors, high in the towers: the Human Potential Lab, the Future Capabilities
Studio and the Future Jobs Sandbox, plus an exterior that shows the five floors.

usage: python labs.py <still> [preview]
Writes blender/out/stills/<still>.png and <still>.json (surface corners in 1920x1080 space), like
interiors.py. FAST=1 renders 1920x1080 at 40 samples; NORENDER=1 only prints the projected boxes.
"""

import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import world as W  # noqa: E402
from interiors import IMats, project  # noqa: E402
from mathutils import Vector  # noqa: E402

srgb = W.srgb
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "stills")
Z0 = 62.0  # floor level of the room, high above the desert


class LMats(IMats):
    def __init__(self):
        super().__init__(night=False)
        self.oak = W.mat_simple("oak", srgb("#a77b52"), rough=0.45, coat=0.3)
        self.fabric = W.mat_simple("fabric", srgb("#d9c6a8"), rough=0.9)
        self.fabric_dark = W.mat_simple("fabric_dark", srgb("#3c4a48"), rough=0.85)
        self.steel = W.mat_simple("steel", srgb("#b9bcbc"), rough=0.28, metal=1.0)
        self.insul = W.mat_simple("insul", srgb("#d8b766"), rough=0.95)
        self.clad = W.mat_simple("clad", srgb("#e9e1d3"), rough=0.5)
        self.tint = W.mat_simple("tint", srgb("#2f5f5c"), rough=0.05, metal=0.3)
        self.sand = W.mat_simple("sand", srgb("#d9c09a"), rough=0.95)
        self.model = W.mat_simple("model", srgb("#f3eee6"), rough=0.7)
        self.model_base = W.mat_simple("model_base", srgb("#e2d8c8"), rough=0.6)
        self.model_hot = W.mat_simple("model_hot", srgb("#f6d2a6"), emit=srgb("#f0a45a"), emit_strength=2.6)
        self.model_road = W.mat_simple("model_road", srgb("#b7aa96"), rough=0.7)
        self.model_green = W.mat_simple("model_green", srgb("#8aa37c"), rough=0.85)
        self.ceiling = W.mat_simple("ceiling", srgb("#efe8dc"), rough=0.8)
        self.slot = W.mat_simple("slot", srgb("#ffffff"), emit=srgb("#fff0dc"), emit_strength=6.0)
        self.ring = W.mat_simple("ring", srgb("#ffffff"), emit=srgb("#ffe7c4"), emit_strength=9.0)
        self.plant = W.mat_simple("plant", srgb("#5b7a4a"), rough=0.8)
        self.table_face = W.mat_simple("table_face", srgb("#0b1a1b"), rough=0.08,
                                       emit=srgb("#123f3d"), emit_strength=0.9)


def quad(name, tl, tr, br, bl, mat):
    W.mesh_ob(name, [bl, br, tr, tl], [(0, 1, 2, 3)], mat)
    return [tl, tr, br, bl]


def cyl(name, loc, r, depth, mat, verts=48, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def bevel(ob, w=0.03, seg=3):
    m = ob.modifiers.new("bev", "BEVEL")
    m.width = w
    m.segments = seg
    return ob


def room(M, w, d, h, sun_rot=125, sun_elev=24):
    """A tower floor: glazed facade with gold fins on -X, ivory walls, ceiling with light slots.
    The room spans x -w/2..w/2, y 0..d, z Z0..Z0+h."""
    W.build_sky(sun_elev, sun_rot, 0.35)
    W.add_sun(sun_elev, sun_rot, 4.0, color=(1.0, 0.82, 0.62))
    # the desert and city below
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    g = bpy.context.active_object
    g.scale = (9000, 9000, 1)
    g.data.materials.append(M.sand)
    W.build_city(M)
    zf = Z0
    # floor slab and ceiling
    fl = W.box("floor", (0, d / 2, zf - 0.2), (w + 6, d + 6, 0.4), M.floor)
    W.box("ceil", (0, d / 2, zf + h + 0.2), (w + 6, d + 6, 0.4), M.ceiling)
    # light slots in the ceiling, along y
    for i in range(-2, 3):
        W.box(f"slot{i}", (i * w / 5.2, d / 2, zf + h - 0.005), (0.08, d * 0.86, 0.02), M.slot)
    # back wall (screens go here) and right wall with vertical ivory slats
    W.box("back", (0, d + 0.2, zf + h / 2), (w + 6, 0.4, h + 1), M.ivory)
    W.box("right", (w / 2 + 0.2, d / 2, zf + h / 2), (0.4, d + 6, h + 1), M.ivory)
    for k in range(int(d / 0.45)):
        W.box(f"slat{k}", (w / 2 - 0.06, 0.3 + k * 0.45, zf + h / 2), (0.1, 0.12, h), M.fin)
    W.join_prefix("slat", "slats")
    # facade on -X: open glazing with deep gold fins, a sill and a transom
    xf = -w / 2
    n = int((d + 4) / 1.25)
    for k in range(n):
        W.box(f"gfin{k}", (xf - 0.25, -2 + k * 1.25, zf + h / 2), (0.7, 0.07, h + 0.4), M.gold)
    W.join_prefix("gfin", "gfins")
    W.box("sill", (xf, d / 2, zf + 0.05), (0.5, d + 6, 0.1), M.gold_dark)
    W.box("transom", (xf - 0.1, d / 2, zf + h - 0.12), (0.6, d + 6, 0.24), M.gold_dark)
    return fl


def wall_screen(name, M, cx, w, h, d, z_bottom):
    """A large display set into the back wall, with a thin gold frame. Returns its corners."""
    y = d - 0.005
    zb = Z0 + z_bottom
    W.box(name + "_frame", (cx, d + 0.0, zb + h / 2), (w + 0.14, 0.06, h + 0.14), M.gold)
    return quad(name, Vector((cx - w / 2, y - 0.04, zb + h)), Vector((cx + w / 2, y - 0.04, zb + h)),
                Vector((cx + w / 2, y - 0.04, zb)), Vector((cx - w / 2, y - 0.04, zb)), M.screen)


def chair(name, M, loc, yaw):
    x, y = loc
    z = Z0
    parts = []
    seat = bevel(W.box(name + "_seat", (0, 0, 0.42), (0.78, 0.72, 0.18), M.fabric), 0.06)
    back = bevel(W.box(name + "_back", (0, 0.32, 0.72), (0.78, 0.14, 0.5), M.fabric), 0.06)
    base = cyl(name + "_base", (0, 0, 0.17), 0.26, 0.34, M.gold_dark)
    for p in (seat, back, base):
        parts.append(p)
    c, s = math.cos(yaw), math.sin(yaw)
    for p in parts:
        px, py, pz = p.location
        p.location = (x + px * c - py * s, y + px * s + py * c, z + pz)
        p.rotation_euler = (0, 0, yaw)


def plant(name, M, loc, r=0.55, hgt=1.6):
    x, y = loc
    cyl(name + "_pot", (x, y, Z0 + 0.3), r * 0.7, 0.6, M.ivory)
    rr = random.Random(hash(name) & 0xFFFF)
    for k in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rr.uniform(0.25, 0.4),
                                              location=(x + rr.uniform(-r, r) * 0.6, y + rr.uniform(-r, r) * 0.6,
                                                        Z0 + 0.6 + rr.uniform(0.3, hgt)))
        ob = bpy.context.active_object
        ob.name = f"{name}_leaf{k}"
        ob.data.materials.append(M.plant)
        for p in ob.data.polygons:
            p.use_smooth = True


# ---------------------------------------------------------------- the Human Potential Lab


def still_potential(sc):
    M = LMats()
    w, d, h = 18.0, 14.0, 4.6
    room(M, w, d, h)
    scr = wall_screen("wall", M, -0.6, 8.4, 3.3, d, 0.75)
    # a round discovery table with a screen top, and an adviser's and a visitor's chair
    tx, ty = 0.6, 7.2
    cyl("tbl_base", (tx, ty, Z0 + 0.36), 0.42, 0.72, M.ivory)
    cyl("tbl_top", (tx, ty, Z0 + 0.74), 1.25, 0.06, M.ivory)
    cyl("tbl_rim", (tx, ty, Z0 + 0.745), 1.27, 0.055, M.gold, verts=64)
    top = cyl("tbl_face", (tx, ty, Z0 + 0.775), 1.12, 0.004, M.table_face, verts=64)
    chair("ch1", M, (tx - 1.9, ty - 0.2), math.radians(-80))
    chair("ch2", M, (tx + 1.9, ty + 0.25), math.radians(95))
    # a ring of light above the table
    bpy.ops.mesh.primitive_torus_add(major_radius=1.6, minor_radius=0.035, location=(tx, ty, Z0 + h - 0.55))
    bpy.context.active_object.data.materials.append(M.ring)
    for k in range(3):
        a = k * 2 * math.pi / 3
        W.box(f"ring_wire{k}", (tx + 1.6 * math.cos(a), ty + 1.6 * math.sin(a), Z0 + h - 0.27), (0.01, 0.01, 0.55),
              M.steel)
    plant("pl1", M, (w / 2 - 1.3, d - 1.6))
    plant("pl2", M, (-w / 2 + 1.6, d - 1.4), 0.45, 1.2)
    # a low credenza under the screen
    bevel(W.box("cred", (-0.6, d - 0.55, Z0 + 0.3), (6.0, 0.7, 0.6), M.oak), 0.02)
    cam = W.add_camera(lens=24)
    cam.location = (6.4, 0.4, Z0 + 1.55)
    W.look_at(cam, (-2.6, d - 1.0, Z0 + 1.75))
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector((tx, ty, Z0 + 0.8)) - cam.location).length
    cam.data.dof.aperture_fstop = 4.0
    disc = []
    for k in range(4):  # the table top as a square inscribed in the disc, TL TR BR BL as seen
        a = math.radians(135 - 90 * k) + math.pi / 2
        disc.append(Vector((tx + 1.1 * math.cos(a), ty + 1.1 * math.sin(a), Z0 + 0.78)))
    return M, cam, {"wall": scr, "table": [disc[1], disc[2], disc[3], disc[0]]}


# ---------------------------------------------------------------- the Future Capabilities Studio


def still_studio(sc):
    M = LMats()
    w, d, h = 22.0, 16.0, 5.0
    room(M, w, d, h, sun_rot=118, sun_elev=20)
    scr = wall_screen("wall", M, -1.5, 9.0, 3.4, d, 0.9)
    # two long workbenches
    for b, by in enumerate((6.2, 10.0)):
        bevel(W.box(f"bench{b}", (1.0, by, Z0 + 0.92), (7.2, 1.3, 0.06), M.oak), 0.01)
        for lx in (-2.4, 4.4):
            W.box(f"bleg{b}_{lx}", (lx, by, Z0 + 0.45), (0.08, 1.1, 0.9), M.dark_metal)
        for k in range(4):
            bevel(W.box(f"stool{b}{k}", (-1.4 + k * 1.7, by - 1.0, Z0 + 0.36), (0.42, 0.42, 0.72), M.fabric_dark), 0.05)
    # a facade test section on the near bench: cladding, insulation cut-away, a tinted glazing unit, fins
    rx, ry, rz = -1.0, 6.2, Z0 + 0.95
    W.box("rig_base", (rx, ry, rz + 0.03), (2.4, 0.9, 0.06), M.dark_metal)
    W.box("rig_clad", (rx - 0.55, ry + 0.18, rz + 0.95), (1.1, 0.08, 1.8), M.clad)
    W.box("rig_insul", (rx - 0.55, ry + 0.06, rz + 0.8), (1.1, 0.16, 1.5), M.insul)
    W.box("rig_block", (rx - 0.55, ry - 0.08, rz + 0.75), (1.1, 0.12, 1.4), M.ivory)
    W.box("rig_glass", (rx + 0.55, ry + 0.1, rz + 0.95), (1.0, 0.05, 1.8), M.tint)
    for k in range(5):
        W.box(f"rig_fin{k}", (rx + 0.1 + k * 0.22, ry + 0.32, rz + 0.95), (0.03, 0.3, 1.86), M.gold)
    W.box("rig_frame", (rx, ry + 0.1, rz + 1.9), (2.3, 0.12, 0.08), M.steel)
    # a sensor on a tripod aimed at the rig
    px, py = rx + 0.4, ry - 2.6
    for k in range(3):
        a = k * 2 * math.pi / 3
        leg = W.box(f"tri{k}", (px + 0.22 * math.cos(a), py + 0.22 * math.sin(a), Z0 + 0.7), (0.025, 0.025, 1.42),
                    M.dark_metal)
        leg.rotation_euler = (0.16 * math.sin(a), -0.16 * math.cos(a), 0)
    W.box("cam_body", (px, py, Z0 + 1.48), (0.22, 0.3, 0.18), M.dark_metal)
    cyl("cam_lens", (px, py + 0.22, Z0 + 1.48), 0.06, 0.16, M.tint, rot=(math.pi / 2, 0, 0))
    # an overhead duct run dropping to a heat-pump unit, and a tablet on each bench
    cyl("duct", (4.0, 13.6, Z0 + h - 0.6), 0.32, 8.0, M.steel, rot=(0, math.pi / 2, 0))
    cyl("duct_drop", (7.6, 13.6, Z0 + h / 2 - 0.3), 0.32, h - 1.1, M.steel)
    bevel(W.box("hp", (7.6, 13.6, Z0 + 0.75), (1.4, 1.0, 1.5), M.clad), 0.03)
    cyl("hp_fan", (7.6, 13.08, Z0 + 0.9), 0.42, 0.04, M.dark_metal, rot=(math.pi / 2, 0, 0))
    tabs = {}
    for b, (bx, by) in enumerate(((2.3, 6.1), (3.4, 9.9))):
        bevel(W.box(f"tab{b}", (bx, by, Z0 + 0.96), (0.62, 0.44, 0.02), M.dark_metal), 0.008)
        y0, y1, x0, x1, z = by - 0.2, by + 0.2, bx - 0.29, bx + 0.29, Z0 + 0.972
        tabs[f"tab{b}"] = quad(f"tabf{b}", Vector((x0, y1, z)), Vector((x1, y1, z)), Vector((x1, y0, z)),
                               Vector((x0, y0, z)), M.screen)
    plant("pl1", M, (w / 2 - 1.2, 1.5), 0.5, 1.4)
    cam = W.add_camera(lens=28)
    cam.location = (8.6, 1.0, Z0 + 1.65)
    W.look_at(cam, (-3.6, d - 2.0, Z0 + 1.5))
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector((rx, ry, rz + 0.9)) - cam.location).length
    cam.data.dof.aperture_fstop = 3.2
    return M, cam, {"wall": scr, **tabs}


# ---------------------------------------------------------------- the Future Jobs Sandbox


def still_sandbox(sc):
    M = LMats()
    w, d, h = 24.0, 18.0, 6.0
    room(M, w, d, h, sun_rot=130, sun_elev=28)
    scr = wall_screen("wall", M, -1.5, 10.0, 3.8, d, 1.1)
    # a large model of a neighbourhood on a table, the pilot blocks lit
    tx, ty, tw, td, tz = 0.5, 8.0, 7.2, 4.6, Z0 + 0.92
    bevel(W.box("mt_top", (tx, ty, tz - 0.04), (tw, td, 0.08), M.model_base), 0.01)
    W.box("mt_edge", (tx, ty, tz - 0.1), (tw + 0.04, td + 0.04, 0.04), M.gold)
    W.box("mt_plinth", (tx, ty, Z0 + 0.43), (tw - 0.6, td - 0.6, 0.86), M.ivory)
    r = random.Random(5)
    blk, st = 0.62, 0.16
    nx, ny = int(tw / (blk + st)), int(td / (blk + st))
    ox = tx - (nx * (blk + st)) / 2 + (blk + st) / 2
    oy = ty - (ny * (blk + st)) / 2 + (blk + st) / 2
    pilot = {(4, 2), (5, 2), (4, 3), (5, 3)}
    for i in range(nx):
        for j in range(ny):
            cx, cy = ox + i * (blk + st), oy + j * (blk + st)
            hot = (i, j) in pilot
            if (i, j) == (2, 4):
                W.box(f"mg_{i}_{j}", (cx, cy, tz + 0.005), (blk, blk, 0.01), M.model_green)
                continue
            for a in range(2):
                for b in range(2):
                    bw, bd = blk / 2 - r.uniform(0.04, 0.08), blk / 2 - r.uniform(0.04, 0.08)
                    bh = r.choice([0.05, 0.05, 0.075, 0.075, 0.1, 0.14])
                    W.box(f"mb_{i}_{j}_{a}{b}", (cx + (a - 0.5) * blk / 2, cy + (b - 0.5) * blk / 2, tz + bh / 2),
                          (bw, bd, bh), M.model_hot if hot else M.model)
    W.join_prefix("mb_", "model_blocks")
    # projector pods above the table
    for k in (-1, 1):
        cyl(f"proj{k}", (tx + k * 1.8, ty, Z0 + h - 0.5), 0.16, 0.3, M.dark_metal)
        W.box(f"proj_rod{k}", (tx + k * 1.8, ty, Z0 + h - 0.18), (0.02, 0.02, 0.36), M.steel)
    plant("pl1", M, (w / 2 - 1.4, d - 1.5))
    cam = W.add_camera(lens=26)
    cam.location = (7.4, 0.2, Z0 + 3.3)
    W.look_at(cam, (-2.6, d - 3.0, Z0 + 0.9))
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector((tx, ty, tz)) - cam.location).length
    cam.data.dof.aperture_fstop = 5.6
    x0, x1, y0, y1 = tx - tw / 2 + 0.1, tx + tw / 2 - 0.1, ty - td / 2 + 0.1, ty + td / 2 - 0.1
    table = [Vector((x0, y1, tz + 0.002)), Vector((x1, y1, tz + 0.002)), Vector((x1, y0, tz + 0.002)),
             Vector((x0, y0, tz + 0.002))]
    px0, px1 = ox + 4 * (blk + st) - blk / 2, ox + 5 * (blk + st) + blk / 2
    py0, py1 = oy + 2 * (blk + st) - blk / 2, oy + 3 * (blk + st) + blk / 2
    pil = [Vector((px0, py1, tz + 0.15)), Vector((px1, py1, tz + 0.15)), Vector((px1, py0, tz + 0.15)),
           Vector((px0, py0, tz + 0.15))]
    return M, cam, {"wall": scr, "table": table, "pilot": pil}


# ---------------------------------------------------------------- the five floors, from outside


def still_floors(sc):
    M = W.build_campus(dusk=False)
    W.build_sky(16, 200, 0.35)
    W.add_sun(16, 200, 4.4)
    cam = W.add_camera(lens=40)
    cam.location = (-205, -265, 22)
    W.look_at(cam, (0, 0, 72))
    sc.view_settings.exposure = -1.25
    # five levels: the podium gallery, then four bands up the taller tower
    levels = {"f1": Vector((0, -W.POD_R + W.POD_W, 12))}
    cdir = (cam.location - Vector((0, 0, 0))).normalized()
    theta = math.atan2(cdir.y, cdir.x)
    for n, t in (("f2", 0.22), ("f3", 0.38), ("f4", 0.54), ("f5", 0.70)):
        best = None
        for k in (0, 1):  # whichever tower face is nearer the camera at that height
            for dth in range(-60, 61, 6):
                p = W.tower_point(k, theta + math.radians(dth) - W.TWIST * t, t)
                dist = (p - cam.location).length
                if best is None or dist < best[0]:
                    best = (dist, p)
        levels[n] = best[1]
    return M, cam, {k: [v] for k, v in levels.items()}


STILLS = {
    "potential_lab": still_potential,
    "studio": still_studio,
    "sandbox": still_sandbox,
    "floors": still_floors,
}


def main():
    name = sys.argv[1]
    preview = len(sys.argv) > 2
    sc = W.reset()
    sc.view_settings.exposure = -1.5
    M, cam, shapes = STILLS[name](sc)
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if preview else (2240, 1260)
    sc.cycles.samples = 16 if preview else 64
    if os.environ.get("MID") and not preview:
        sc.render.resolution_x, sc.render.resolution_y = 1600, 900
        sc.cycles.samples = 20
    if os.environ.get("FAST") and not preview:
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        sc.cycles.samples = 40
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    os.makedirs(OUT, exist_ok=True)
    tag = name + ("_preview" if preview else "")
    sc.render.filepath = os.path.join(OUT, tag + ".png")
    bpy.context.view_layer.update()
    data = {k: project(sc, cam, v) for k, v in shapes.items()}
    json.dump(data, open(os.path.join(OUT, tag + ".json"), "w"), indent=1)
    if os.environ.get("NORENDER"):
        for k, v in data.items():
            print(k, v)
        return
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[{name}] {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
