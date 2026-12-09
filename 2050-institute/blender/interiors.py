"""Interiors and the neighbourhood: stills for the gallery, the observatory, the two portals,
the district (Path A) and the home (Path B).

usage: python interiors.py <still> [preview]
Writes blender/out/stills/<still>.png and <still>.json (screen corners in 1920x1080 space).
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
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402

srgb = W.srgb
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "stills")

# ---------------------------------------------------------------- the vaulted gallery
# A straightened length of the podium ring: half-elliptical ribs with open slots between them.

VAULT_W = 15.0  # half width
VAULT_H = 17.0
RIB_STEP = 1.55
RIB_T = 0.42
RIB_D = 1.1


def vault_section(n=40, scale=1.0):
    return [(VAULT_W * scale * math.cos(math.pi * i / n), VAULT_H * scale * math.sin(math.pi * i / n) ** 0.85)
            for i in range(n + 1)]


def place_xy(s, lateral):
    """Point on the bent gallery: s along the centre line, lateral toward the inside of the bend.
    Returns x, y and the heading angle a (tangent = (cos a, sin a), inward normal = (-sin a, cos a))."""
    R = 52.0
    a = s / R
    cx, cy = R * math.sin(a), R * (1 - math.cos(a))
    return cx - math.sin(a) * lateral, cy + math.cos(a) * lateral, a


def build_vault(M, length=95.0, night=False):
    sec = vault_section()
    n_ribs = int(length / RIB_STEP)
    for i in range(n_ribs):
        s = i * RIB_STEP - 10
        vs, fs = [], []
        for (lat, z) in sec:
            x, y, a = place_xy(s, lat)
            tx, ty = math.cos(a), math.sin(a)
            vs.append((x - tx * RIB_T / 2, y - ty * RIB_T / 2, z))
            vs.append((x + tx * RIB_T / 2, y + ty * RIB_T / 2, z))
        base = len(vs)
        for (lat, z) in vault_section(scale=(VAULT_H - RIB_D) / VAULT_H):
            lat2 = lat * (VAULT_W - RIB_D) / (VAULT_W * (VAULT_H - RIB_D) / VAULT_H)
            x, y, a = place_xy(s, lat2)
            tx, ty = math.cos(a), math.sin(a)
            vs.append((x - tx * RIB_T / 2, y - ty * RIB_T / 2, z))
            vs.append((x + tx * RIB_T / 2, y + ty * RIB_T / 2, z))
        n = len(sec)
        for j in range(n - 1):
            a0 = 2 * j
            fs.append((a0, a0 + 2, a0 + 3, a0 + 1))
            fs.append((base + a0, base + a0 + 1, base + a0 + 3, base + a0 + 2))
            fs.append((a0, base + a0, base + a0 + 2, a0 + 2))
            fs.append((a0 + 1, a0 + 3, base + a0 + 3, base + a0 + 1))
        W.mesh_ob(f"rib_{i}", vs, fs, M.fin)
    W.join_prefix("rib_", "ribs")
    # thin glass skin outside the ribs (lets the sun through, catches reflections)
    # floor
    bpy.ops.mesh.primitive_plane_add(size=1, location=(30, 10, 0.0))
    fl = bpy.context.active_object
    fl.scale = (200, 200, 1)
    fl.data.materials.append(M.floor)
    # low stone kerbs along both feet of the vault
    for lat in (-(VAULT_W - 0.6), VAULT_W - 0.6):
        pts = []
        for k in range(160):
            s = -10 + k * 0.7
            x, y, _ = place_xy(s, lat)
            pts.append(Vector((x, y, 0.0)))
        W.curve_tube(f"kerb_{lat}", pts, 0.75, M.ivory, resolution=1)
    # gold inlay lines along the gallery
    for lat in (-3.2, 3.2):
        pts = []
        for k in range(160):
            s = -10 + k * 0.7
            x, y, _ = place_xy(s, lat)
            pts.append(Vector((x, y, 0.012)))
        W.curve_tube(f"inlay_{lat}", pts, 0.03, M.gold)
    # cove light strip along both feet of the vault
    for lat in ():
        pts = []
        for k in range(160):
            s = -10 + k * 0.7
            x, y, _ = place_xy(s, lat)
            pts.append(Vector((x, y, 0.06)))
        W.curve_tube(f"cove_{lat}", pts, 0.05, M.cove)


class IMats(W.Mats):
    def __init__(self, night=False):
        super().__init__(dusk=night)
        self.floor = self._floor()
        self.screen = W.mat_simple("screen", srgb("#0b1a1b"), rough=0.08, metal=0.0,
                                   emit=srgb("#0f3a3a"), emit_strength=0.6 if not night else 1.2)
        self.screen_frame = W.mat_simple("screen_frame", srgb("#d8c7a3"), rough=0.25, metal=1.0)
        self.cove = W.mat_simple("cove", srgb("#ffffff"), emit=srgb("#ffdcae"), emit_strength=8.0 if night else 2.0)
        self.portal_warm = W.mat_simple("portal_warm", srgb("#ffffff"), emit=srgb("#ffc27a"), emit_strength=6.0)
        self.portal_teal = W.mat_simple("portal_teal", srgb("#ffffff"), emit=srgb("#8fe8d8"), emit_strength=6.0)

    def _floor(self):
        m, nt, b = W.node_mat("floor")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 0.42
        brick.inputs["Mortar Size"].default_value = 0.003
        brick.inputs["Color1"].default_value = (*srgb("#d8c9b0"), 1)
        brick.inputs["Color2"].default_value = (*srgb("#cfbea3"), 1)
        brick.inputs["Mortar"].default_value = (*srgb("#b09d80"), 1)
        nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
        nt.links.new(brick.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.14
        b.inputs["Coat Weight"].default_value = 0.4
        b.inputs["Coat Roughness"].default_value = 0.05
        return m


def screen(name, s, lat, M, w=2.3, h=4.0, yaw_deg=0.0, base_z=0.35):
    """A free-standing display monolith facing the walkway. Returns screen corners TL, TR, BR, BL."""
    x, y, a = place_xy(s, lat)
    t = Vector((math.cos(a), math.sin(a), 0))
    n = Vector((-math.sin(a), math.cos(a), 0))
    f = n * (-1 if lat > 0 else 1)  # toward the centre line
    yaw = math.radians(abs(yaw_deg))
    f = (f * math.cos(yaw) - t * math.sin(yaw)).normalized()  # turn toward the arriving visitor
    right = Vector((-f.y, f.x, 0))
    depth = 0.28
    rot = math.atan2(right.y, right.x)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, base_z + h / 2))
    body = bpy.context.active_object
    body.name = name
    body.scale = (w + 0.16, depth, h + 0.16)
    body.rotation_euler = (0, 0, rot)
    body.data.materials.append(M.screen_frame)
    c = Vector((x, y, base_z)) + f * (depth / 2 + 0.006)
    up = Vector((0, 0, 1))
    tl, tr = c - right * w / 2 + up * h, c + right * w / 2 + up * h
    br, bl = c + right * w / 2, c - right * w / 2
    W.mesh_ob(name + "_face", [bl, br, tr, tl], [(0, 1, 2, 3)], M.screen)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, base_z / 2))
    pl = bpy.context.active_object
    pl.scale = (w + 0.5, depth + 0.5, base_z)
    pl.rotation_euler = (0, 0, rot)
    pl.data.materials.append(M.ivory)
    return [tl, tr, br, bl]


def project(sc, cam, pts):
    out = []
    for p in pts:
        q = world_to_camera_view(sc, cam, p)
        out.append([round(q.x * 1920, 2), round((1 - q.y) * 1080, 2)])
    return out


def interior_light(night):
    if night:
        W.build_sky(-6, 150, 0.25, dusk=True)
    else:
        W.build_sky(11, 215, 0.35)
        W.add_sun(11, 215, 4.2, color=(1.0, 0.8, 0.58))


# ---------------------------------------------------------------- stills

def still_gallery(sc, night=False, which="gallery"):
    M = IMats(night=night)
    build_vault(M, night=night)
    interior_light(night)
    screens = {}
    # ten monoliths, alternating sides, angled to the walkway
    layout = [(7.5, -4.4, 60), (9.5, 5.2, 58), (15, -5.2, 55), (18.5, 5.2, 55), (25, -5.2, 52), (28.5, 5.2, 52),
              (35, -5.2, 50), (38.5, 5.2, 50), (45, -5.2, 48), (48.5, 5.2, 48)]
    for k, (s, lat, yaw) in enumerate(layout):
        screens[f"s{k}"] = screen(f"scr{k}", s, lat, M, yaw_deg=yaw)
    cam = W.add_camera(lens=22)
    cx, cy, a = place_xy(-6.5, 0.6)
    cam.location = (cx, cy, 1.7)
    tx, ty, _ = place_xy(30, -0.5)
    W.look_at(cam, (tx, ty, 4.2))
    cam.data.dof.use_dof = False
    return M, cam, screens


def still_observatory(sc):
    M = IMats(night=True)
    build_vault(M, night=True)
    interior_light(True)
    # a large curved data wall across the gallery
    s0 = 34.0
    corners = []
    x, y, a = place_xy(s0, 0)
    tx, ty = math.cos(a), math.sin(a)
    nx, ny = -math.sin(a), math.cos(a)
    w, h, z0 = 20.0, 8.4, 1.6
    pts = [Vector((x + nx * w / 2, y + ny * w / 2, z0 + h)), Vector((x - nx * w / 2, y - ny * w / 2, z0 + h)),
           Vector((x - nx * w / 2, y - ny * w / 2, z0)), Vector((x + nx * w / 2, y + ny * w / 2, z0))]
    W.mesh_ob("wall_face", [pts[3], pts[2], pts[1], pts[0]], [(0, 1, 2, 3)], M.screen)
    W.box("wall_back", (x + tx * 0.25, y + ty * 0.25, z0 + h / 2), (1, 1, 1), M.dark_metal)
    bw = bpy.data.objects["wall_back"]
    bw.scale = (0.4, w + 0.4, h + 0.4)
    bw.rotation_euler = (0, 0, a)
    W.box("wall_plinth", (x + tx * 0.1, y + ty * 0.1, z0 / 2), (1, 1, 1), M.ivory)
    pb = bpy.data.objects["wall_plinth"]
    pb.scale = (1.6, w + 1.0, z0)
    pb.rotation_euler = (0, 0, a)
    # a ring console in front
    cx, cy, _ = place_xy(s0 - 8, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=3.2, minor_radius=0.45, location=(cx, cy, 1.0))
    tor = bpy.context.active_object
    tor.scale = (1, 1, 0.5)
    tor.data.materials.append(M.gold)
    bpy.ops.mesh.primitive_cylinder_add(radius=2.9, depth=0.08, location=(cx, cy, 1.1))
    disc = bpy.context.active_object
    disc.data.materials.append(M.teal_light)
    cam = W.add_camera(lens=24)
    ox, oy, _ = place_xy(s0 - 22, 1.5)
    cam.location = (ox, oy, 2.4)
    W.look_at(cam, (x, y, 5.0))
    return M, cam, {"wall": pts}


def still_portals(sc):
    M = IMats(night=False)
    build_vault(M, length=40)
    interior_light(False)
    s0 = 22.0
    x, y, a = place_xy(s0, 0)
    nx, ny = -math.sin(a), math.cos(a)
    tx, ty = math.cos(a), math.sin(a)
    # end wall with two arched openings
    W.box("end_wall", (x + tx * 0.6, y + ty * 0.6, 9), (1, 1, 1), M.ivory)
    ew = bpy.data.objects["end_wall"]
    ew.scale = (1.2, 2 * VAULT_W + 2, 18)
    ew.rotation_euler = (0, 0, a)
    portals = {}
    for side, mat in ((1, M.portal_warm), (-1, M.portal_teal)):
        cxp, cyp = x + nx * side * 5.2, y + ny * side * 5.2
        arch = []
        for i in range(41):
            ang = math.pi * i / 40
            arch.append(Vector((cxp + nx * 3.6 * math.cos(ang) - tx * 0.05, cyp + ny * 3.6 * math.cos(ang) - ty * 0.05,
                                7.0 * math.sin(ang) ** 0.85 + 0.0)))
        W.mesh_ob(f"portal_{side}", [Vector((cxp - tx * 0.05, cyp - ty * 0.05, 0))] + arch,
                  [(0, i, i + 1) for i in range(1, 41)], mat)
        W.curve_tube(f"portal_frame_{side}", [p - Vector((tx * 0.15, ty * 0.15, 0)) for p in arch], 0.16, M.gold)
        portals["warm" if side > 0 else "teal"] = arch[::4]
    cam = W.add_camera(lens=28)
    ox, oy, _ = place_xy(s0 - 21, 0)
    cam.location = (ox, oy, 1.7)
    W.look_at(cam, (x, y, 4.0))
    return M, cam, portals


def still_gallery_close(sc):
    M, cam, screens = still_gallery(sc, False)
    cx, cy, _ = place_xy(25.0, -1.2)
    cam.location = (cx, cy, 1.75)
    tx, ty, _ = place_xy(37.0, -0.9)
    W.look_at(cam, (tx, ty, 2.5))
    cam.data.lens = 24
    return M, cam, screens


def still_obs_wall(sc, side):
    """Close three-quarter views of the observatory data wall, for content shown in the room."""
    M, cam, shapes = still_observatory(sc)
    s0 = 34.0
    if side == "left":
        ox, oy, _ = place_xy(s0 - 17.0, -5.6)
        cam.location = (ox, oy, 1.8)
        tx, ty, _ = place_xy(s0, 1.0)
        W.look_at(cam, (tx, ty, 5.4))
        cam.data.lens = 26
    else:
        ox, oy, _ = place_xy(s0 - 17.5, 5.4)
        cam.location = (ox, oy, 2.5)
        tx, ty, _ = place_xy(s0, 2.2)
        W.look_at(cam, (tx, ty, 5.4))
        cam.data.lens = 28
    return M, cam, shapes


def still_kit_screen(sc):
    """One gallery monolith close up, shallow focus: the visitor's own screen."""
    M, cam, screens = still_gallery(sc, False)
    cx, cy, _ = place_xy(16.0, 0.2)
    cam.location = (cx, cy, 1.9)
    fx, fy, _ = place_xy(25.0, -5.2)
    W.look_at(cam, (fx, fy, 2.25))
    cam.data.lens = 34
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector((fx, fy, 2.3)) - cam.location).length
    cam.data.dof.aperture_fstop = 2.0
    return M, cam, {"s4": screens["s4"], "s5": screens["s5"], "s6": screens["s6"], "s7": screens["s7"]}


STILLS = {
    "obs_wall": lambda sc: still_obs_wall(sc, "left"),
    "obs_wall2": lambda sc: still_obs_wall(sc, "right"),
    "kit_screen": still_kit_screen,
    "gallery": lambda sc: still_gallery(sc, False),
    "gallery_close": still_gallery_close,
    "observatory": still_observatory,
    "portals": still_portals,
}


def main():
    name = sys.argv[1]
    preview = len(sys.argv) > 2
    sc = W.reset()
    sc.view_settings.exposure = -1.9
    M, cam, shapes = STILLS[name](sc)
    if name.startswith("obs"):
        sc.view_settings.exposure = -0.2
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if preview else (2240, 1260)
    sc.cycles.samples = 16 if preview else 64
    if os.environ.get("FAST") and not preview:  # shots added late: 1080p, fewer samples, OIDN does the rest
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
            xs = [p[0] for p in v]
            ys = [p[1] for p in v]
            print(k, "x", round(min(xs)), round(max(xs)), "y", round(min(ys)), round(max(ys)))
        return
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[{name}] {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
