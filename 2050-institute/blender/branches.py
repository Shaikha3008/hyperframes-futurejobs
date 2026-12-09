"""Branch worlds.

Path A (Climate Retrofitter): an oblique aerial of an existing UAE neighbourhood, rendered
  before and after a heat retrofit, each as a photographic plate and as a thermal plate.
Path B (Care Technologist): a family living room with a tablet on a stand beside an armchair.

usage: python branches.py <district_before|district_after|thermal_before|thermal_after|home> [preview]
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


def mat(name, hexc, rough=0.6, metal=0.0, emit=None, es=0.0):
    return W.mat_simple(name, srgb(hexc), rough=rough, metal=metal, emit=srgb(emit) if emit else None, emit_strength=es)


def thermal(name, heat):
    """Emission-only material for the thermal plates. heat 0 (cool) .. 1 (hot)."""
    stops = [(0.0, "#1c3f6e"), (0.3, "#2f8f9d"), (0.55, "#e2c35a"), (0.75, "#e2703a"), (1.0, "#b8261f")]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if a <= heat <= b:
            u = (heat - a) / (b - a)
            c1, c2 = srgb(ca), srgb(cb)
            col = tuple(x + (y - x) * u for x, y in zip(c1, c2))
            break
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


class DistrictMats:
    def __init__(self, after, thermal_mode):
        self.after = after
        if thermal_mode:
            self.roof = thermal("roof", 0.2 if after else 0.95)
            self.roof_alt = thermal("roof_alt", 0.25 if after else 0.85)
            self.wall = thermal("wall", 0.45 if after else 0.7)
            self.asphalt = thermal("asphalt", 0.5 if after else 0.98)
            self.walk = thermal("walk", 0.35 if after else 0.8)
            self.sand = thermal("sand", 0.75)
            self.tree = thermal("tree", 0.08)
            self.shade = thermal("shade", 0.18)
            self.shade_floor = thermal("shade_floor", 0.3)
            self.solar = thermal("solar", 0.4)
            self.ac = thermal("ac", 0.9)
            self.car = thermal("car", 0.9)
            self.lawn = thermal("lawn", 0.12)
            self.parapet = thermal("parapet", 0.6 if not after else 0.3)
        else:
            self.roof = mat("roof", "#f1eee8" if after else "#4a4744", rough=0.75)
            self.roof_alt = mat("roof_alt", "#e9e5dc" if after else "#6a5f53", rough=0.8)
            self.wall = mat("wall", "#e8dccb", rough=0.8)
            self.asphalt = mat("asphalt", "#2a2a2c", rough=0.85)
            self.walk = mat("walk", "#cdbfa8" if after else "#b9a993", rough=0.8)
            self.sand = mat("sand", "#c9a979", rough=0.95)
            self.tree = mat("tree", "#4e6b2f", rough=0.8)
            self.shade = mat("shade", "#f4f1ea", rough=0.5)
            self.shade_floor = self.walk
            self.solar = mat("solar", "#1d2a3a", rough=0.15, metal=0.4)
            self.ac = mat("ac", "#9a9a96", rough=0.5, metal=0.3)
            self.car = mat("car", "#e8e8e8", rough=0.3, metal=0.6)
            self.lawn = mat("lawn", "#6d8a3a", rough=0.9)
            self.parapet = mat("parapet", "#ddd0bc", rough=0.8)


BLOCK = 60.0
STREET = 14.0


class Acc:
    """Collects boxes per material into one mesh each: thousands of objects stay fast."""

    def __init__(self):
        self.parts = {}

    def box(self, mat, center, size, rx=0.0):
        vs, fs = self.parts.setdefault(mat.name, (mat, ([], [])))[1]
        cx, cy, cz = center
        sx, sy, sz = (v / 2 for v in size)
        c, s_ = math.cos(rx), math.sin(rx)
        base = len(vs)
        for dx in (-sx, sx):
            for dy in (-sy, sy):
                for dz in (-sz, sz):
                    y2, z2 = dy * c - dz * s_, dy * s_ + dz * c
                    vs.append((cx + dx, cy + y2, cz + z2))
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            fs.append(tuple(base + i for i in f))

    def quad(self, mat, pts):
        vs, fs = self.parts.setdefault(mat.name, (mat, ([], [])))[1]
        base = len(vs)
        vs.extend(pts)
        fs.append((base, base + 1, base + 2, base + 3))

    def build(self):
        for name, (m, (vs, fs)) in self.parts.items():
            W.mesh_ob("acc_" + name, vs, fs, m)


def district(after, thermal_mode):
    M = DistrictMats(after, thermal_mode)
    A = Acc()
    r = random.Random(11)
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0))
    g = bpy.context.active_object
    g.data.materials.append(M.asphalt)
    nb = 6
    span = BLOCK + STREET
    trees = []
    for bi in range(-nb, nb + 1):
        for bj in range(-nb, nb + 1):
            cx, cy = bi * span, bj * span
            A.box(M.walk, (cx, cy, 0.1), (BLOCK + 5, BLOCK + 5, 0.2))
            if (bi, bj) in ((1, 0), (-2, 2)):
                A.box(M.lawn if after else M.sand, (cx, cy, 0.22), (BLOCK - 2, BLOCK - 2, 0.05))
                if after:
                    for k in range(18):
                        trees.append((cx + r.uniform(-24, 24), cy + r.uniform(-24, 24), r.uniform(3.2, 4.6)))
                    for k in range(3):
                        sail(A, (cx - 15 + k * 15, cy + r.uniform(-10, 10), 4.5), 9, M)
                continue
            nx = r.choice([2, 2, 3])
            ny = 2
            for i in range(nx):
                for j in range(ny):
                    w = BLOCK / nx - r.uniform(4, 8)
                    d = BLOCK / ny - r.uniform(4, 8)
                    x = cx - BLOCK / 2 + (i + 0.5) * BLOCK / nx + r.uniform(-1.5, 1.5)
                    y = cy - BLOCK / 2 + (j + 0.5) * BLOCK / ny + r.uniform(-1.5, 1.5)
                    h = r.choice([7.5, 7.5, 11, 11, 14.5, 18])
                    A.box(M.wall, (x, y, h / 2), (w, d, h))
                    A.box(M.roof if r.random() < 0.7 else M.roof_alt, (x, y, h + 0.05), (w - 0.8, d - 0.8, 0.12))
                    for (px, py, sx, sy) in ((0, d / 2, w, 0.3), (0, -d / 2, w, 0.3), (w / 2, 0, 0.3, d), (-w / 2, 0, 0.3, d)):
                        A.box(M.parapet, (x + px, y + py, h + 0.5), (sx, sy, 1.0))
                    for k in range(r.randint(2, 5)):
                        A.box(M.ac, (x + r.uniform(-w / 3, w / 3), y + r.uniform(-d / 3, d / 3), h + 0.7), (1.6, 1.2, 1.1))
                    if after and r.random() < 0.65:
                        rows = int((d - 6) / 3.2)
                        for k in range(max(1, rows)):
                            A.box(M.solar, (x, y - d / 2 + 3 + k * 3.2, h + 1.0), (w - 5, 2.0, 0.08), rx=math.radians(22))
            for k in range(r.randint(3, 8)):
                side = r.choice([-1, 1])
                A.box(M.car, (cx + side * (BLOCK / 2 + 4.2), cy + r.uniform(-25, 25), 0.75), (2.0, 4.5, 1.4))
            if after:
                for k in range(-2, 3):
                    trees.append((cx + BLOCK / 2 + 1.0, cy + k * 12 + 6, r.uniform(2.6, 3.4)))
                    trees.append((cx + k * 12 + 6, cy - BLOCK / 2 - 1.0, r.uniform(2.6, 3.4)))
                sail(A, (cx - BLOCK / 2 - 1.2, cy, 4.2), 3.2, M, length=BLOCK - 6)
            else:
                for k in range(r.randint(0, 2)):
                    trees.append((cx + r.choice([-1, 1]) * (BLOCK / 2 + 1), cy + r.uniform(-25, 25), r.uniform(1.8, 2.4)))
    A.build()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, -50))
    proto = bpy.context.active_object
    proto.data.materials.append(M.tree)
    for f in proto.data.polygons:
        f.use_smooth = True
    for k, (x, y, rad) in enumerate(trees):
        t = bpy.data.objects.new(f"tree{k}", proto.data)
        t.location = (x, y, rad * 0.75 + 2.2)
        t.scale = (rad, rad, rad * 0.75)
        W.link(t)
    return M


def sail(A, loc, width, M, length=None):
    length = length or width
    x, y, z = loc
    vs = [(x - width / 2, y - length / 2, z), (x + width / 2, y - length / 2, z - 0.6),
          (x + width / 2, y + length / 2, z), (x - width / 2, y + length / 2, z - 0.6)]
    A.quad(M.shade, vs)
    for (px, py, pz) in vs:
        A.box(M.ac, (px, py, pz / 2), (0.16, 0.16, pz))


def still_district(sc, after, thermal_mode):
    district(after, thermal_mode)
    if thermal_mode:
        w = bpy.data.worlds.new("flat")
        sc.world = w
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = (*srgb("#1c3f6e"), 1)
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0
        sc.cycles.samples = 8
        sc.cycles.max_bounces = 0
    else:
        W.build_sky(52, 150, 0.4)
        W.add_sun(52, 150, 4.6)
        sc.view_settings.exposure = -1.7
    cam = W.add_camera(lens=32)
    cam.location = (-95, -190, 175)
    W.look_at(cam, (10, 10, 0))
    return cam, {}


# ---------------------------------------------------------------- the home (Path B)


def still_home(sc):
    m = {
        "wall": mat("h_wall", "#efe6d8", 0.85),
        "floor": mat("h_floor", "#c8ad8a", 0.35),
        "sofa": mat("h_sofa", "#ebe3d6", 0.9),
        "cushion": mat("h_cush", "#2f5d5a", 0.9),
        "cushion2": mat("h_cush2", "#c99d59", 0.85),
        "wood": mat("h_wood", "#6b4a2f", 0.45),
        "brass": mat("h_brass", "#c9a46a", 0.25, 1.0),
        "rug": mat("h_rug", "#b9946a", 0.95),
        "glass": mat("h_glass", "#ffffff", 0.02),
        "screen": mat("h_screen", "#0b1516", 0.08, 0.0, "#12302e", 0.5),
        "black": mat("h_black", "#141416", 0.4),
        "plant": mat("h_plant", "#3f5f2c", 0.7),
        "pot": mat("h_pot", "#d9cdb9", 0.6),
        "cane": mat("h_cane", "#3a2a1c", 0.4),
    }
    m["glass"].node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
    # room: floor, back wall with a tall window, left wall
    W.box("floor", (0, 0, -0.05), (14, 12, 0.1), m["floor"])
    W.box("ceiling", (0, 0, 3.6), (14, 12, 0.1), m["wall"])
    W.box("wall_l", (-7, 0, 1.8), (0.2, 12, 3.6), m["wall"])
    W.box("wall_r", (7, 0, 1.8), (0.2, 12, 3.6), m["wall"])
    # back wall in pieces around a window from x=-1.2..3.2, z=0.5..3.2
    W.box("wb_left", (-4.1, 6, 1.8), (5.8, 0.25, 3.6), m["wall"])
    W.box("wb_right", (5.1, 6, 1.8), (3.8, 0.25, 3.6), m["wall"])
    W.box("wb_low", (1.0, 6, 0.25), (4.4, 0.25, 0.5), m["wall"])
    W.box("wb_high", (1.0, 6, 3.4), (4.4, 0.25, 0.4), m["wall"])
    # mashrabiya screen in the window: a patterned cut-out that throws the light pattern
    mash = bpy.data.materials.new("mashrabiya")
    mash.use_nodes = True
    nt = mash.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb("#d9c4a0"), 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])

    def mathn(op, a_, b_=None, v=None):
        n_ = nt.nodes.new("ShaderNodeMath")
        n_.operation = op
        if isinstance(a_, float):
            n_.inputs[0].default_value = a_
        else:
            nt.links.new(a_, n_.inputs[0])
        if b_ is not None:
            if isinstance(b_, float):
                n_.inputs[1].default_value = b_
            else:
                nt.links.new(b_, n_.inputs[1])
        return n_.outputs[0]

    k = 14.0
    u = mathn("MULTIPLY", sep.outputs["X"], k * 1.63)
    v = mathn("MULTIPLY", sep.outputs["Y"], k)
    ur = mathn("MULTIPLY", mathn("ADD", u, v), 0.7071)
    vr = mathn("MULTIPLY", mathn("SUBTRACT", u, v), 0.7071)

    def bar(x):
        return mathn("GREATER_THAN", mathn("ABSOLUTE", mathn("SUBTRACT", mathn("FRACT", x), 0.5)), 0.4)

    solid = mathn("MAXIMUM", mathn("MAXIMUM", bar(u), bar(v)), mathn("MAXIMUM", bar(ur), bar(vr)))
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "MULTIPLY"
    gt.inputs[1].default_value = 1.0
    nt.links.new(solid, gt.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gt.outputs[0], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.0, 5.9, 1.85))
    sc_ = bpy.context.active_object
    sc_.rotation_euler = (math.radians(90), 0, 0)
    sc_.scale = (4.4, 2.7, 1)
    sc_.data.materials.append(mash)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.0, 9.0, 1.8))
    bd = bpy.context.active_object
    bd.rotation_euler = (math.radians(90), 0, 0)
    bd.scale = (30, 12, 1)
    bd.data.materials.append(mat("h_out", "#ffffff", 0.5, 0, "#fff0d8", 3.0))
    # rug, sofa (L), coffee table, armchair with tablet stand, plant, side table with tea
    W.box("rug", (0.2, 1.0, 0.01), (5.6, 4.0, 0.02), m["rug"])
    W.box("sofa_base", (-4.6, 1.2, 0.25), (1.0, 5.4, 0.5), m["sofa"])
    W.box("sofa_back", (-5.2, 1.2, 0.75), (0.35, 5.4, 0.9), m["sofa"])
    W.box("sofa_base2", (-2.3, 4.2, 0.25), (4.0, 1.0, 0.5), m["sofa"])
    W.box("sofa_back2", (-2.3, 4.85, 0.75), (4.0, 0.35, 0.9), m["sofa"])
    for k, (x, y) in enumerate([(-4.8, -0.6), (-4.8, 0.6), (-4.8, 2.6), (-3.3, 4.6), (-1.6, 4.6)]):
        c = W.box(f"cush{k}", (x, y, 0.72), (0.18 if y < 4 else 0.7, 0.7 if y < 4 else 0.18, 0.55), m["cushion"] if k % 2 else m["cushion2"])
    W.box("table_top", (0.0, 1.4, 0.42), (2.0, 1.1, 0.06), m["wood"])
    for (x, y) in ((-0.9, 0.95), (0.9, 0.95), (-0.9, 1.85), (0.9, 1.85)):
        W.box(f"tleg_{x}_{y}", (x, y, 0.2), (0.05, 0.05, 0.4), m["brass"])
    # tea: a small dallah-like pot and two cups
    bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.2, location=(-0.4, 1.3, 0.55))
    bpy.context.active_object.data.materials.append(m["brass"])
    for k, x in enumerate((0.0, 0.25)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.06, location=(x, 1.2, 0.48))
        bpy.context.active_object.data.materials.append(m["pot"])
    # armchair on the right, facing the camera a little
    W.box("chair_seat", (2.6, 0.6, 0.3), (1.1, 1.0, 0.6), m["sofa"])
    W.box("chair_back", (3.05, 0.6, 0.8), (0.25, 1.0, 1.0), m["sofa"])
    W.box("chair_arm_l", (2.6, 0.05, 0.55), (1.1, 0.18, 0.5), m["sofa"])
    W.box("chair_arm_r", (2.6, 1.15, 0.55), (1.1, 0.18, 0.5), m["sofa"])
    W.box("chair_cush", (2.4, 0.6, 0.64), (0.8, 0.8, 0.12), m["cushion2"])
    # walking cane resting against the chair
    W.curve_tube("cane", [Vector((2.05, -0.15, 0.0)), Vector((2.1, -0.05, 0.86)), Vector((2.0, -0.02, 0.9))], 0.018, m["cane"])
    # tablet on a stand beside the chair, angled to the seat and the camera
    W.curve_tube("stand", [Vector((1.55, 0.2, 0.0)), Vector((1.55, 0.2, 0.95))], 0.025, m["brass"])
    W.box("stand_base", (1.55, 0.2, 0.01), (0.35, 0.35, 0.02), m["brass"])
    tw, th = 0.62, 0.42
    c0 = Vector((1.55, 0.12, 1.12))
    yaw = math.radians(-28)
    tilt = math.radians(14)
    right = Vector((math.cos(yaw), math.sin(yaw), 0))
    fwd = Vector((-math.sin(yaw), math.cos(yaw), 0))
    up = Vector((0, 0, 1)) * math.cos(tilt) + fwd * math.sin(tilt)
    face = c0 - fwd * 0.012
    tl, tr_, br, bl = face - right * tw / 2 + up * th / 2, face + right * tw / 2 + up * th / 2, face + right * tw / 2 - up * th / 2, face - right * tw / 2 - up * th / 2
    W.box("tablet_body", c0, (tw + 0.03, 0.012, th + 0.03), m["black"])
    body = bpy.data.objects["tablet_body"]
    body.rotation_euler = (-tilt, 0, yaw)
    W.mesh_ob("tablet_face", [bl, br, tr_, tl], [(0, 1, 2, 3)], m["screen"])
    # wall screen (for the video call) on the left wall
    ws = [Vector((-6.88, 2.6, 2.55)), Vector((-6.88, -0.4, 2.55)), Vector((-6.88, -0.4, 0.86)), Vector((-6.88, 2.6, 0.86))]
    W.box("wallscreen_body", (-6.94, 1.1, 1.705), (0.06, 3.1, 1.75), m["black"])
    W.mesh_ob("wallscreen_face", [ws[3], ws[2], ws[1], ws[0]], [(0, 1, 2, 3)], m["screen"])
    # plant
    bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=0.55, location=(5.6, 4.9, 0.28))
    bpy.context.active_object.data.materials.append(m["pot"])
    for k in range(9):
        a = k * 0.7
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, location=(5.6 + 0.3 * math.cos(a), 4.9 + 0.3 * math.sin(a), 0.9 + 0.12 * k))
        lf = bpy.context.active_object
        lf.scale = (1, 0.4, 1.4)
        lf.rotation_euler = (0.3, 0, a)
        lf.data.materials.append(m["plant"])
    # pendant light
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(0.0, 1.4, 2.6))
    bpy.context.active_object.data.materials.append(mat("pend", "#ffffff", 0.5, 0, "#ffd9a8", 6.0))
    # light: low sun through the mashrabiya, sky fill through the window
    W.build_sky(24, 200, 0.6)
    sun = W.add_sun(24, 200, 5.5, color=(1.0, 0.82, 0.62))
    sun.rotation_euler = (math.radians(62), 0, math.radians(195))
    bpy.ops.object.light_add(type="AREA", location=(1.0, 5.6, 1.9))
    a = bpy.context.active_object
    a.data.energy = 220
    a.data.size = 4.0
    a.data.size_y = 2.6
    a.data.shape = "RECTANGLE"
    a.data.color = (0.85, 0.92, 1.0)
    a.rotation_euler = (math.radians(-90), 0, 0)
    sc.view_settings.exposure = -1.0
    cam = W.add_camera(lens=50)
    cam.location = (0.95, -1.75, 1.42)
    W.look_at(cam, (1.62, 0.3, 1.08))
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector((1.55, 0.12, 1.12)) - Vector(cam.location)).length
    cam.data.dof.aperture_fstop = 1.4
    return cam, {"tablet": [tl, tr_, br, bl], "wallscreen": ws}


STILLS = {
    "district_before": lambda sc: still_district(sc, False, False),
    "district_after": lambda sc: still_district(sc, True, False),
    "thermal_before": lambda sc: still_district(sc, False, True),
    "thermal_after": lambda sc: still_district(sc, True, True),
    "home": still_home,
}


def main():
    name = sys.argv[1]
    preview = len(sys.argv) > 2
    sc = W.reset()
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.transparent_max_bounces = 12
    cam, shapes = STILLS[name](sc)
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if preview else (2240, 1260)
    if not name.startswith("thermal"):
        sc.cycles.samples = 16 if preview else 64
    os.makedirs(OUT, exist_ok=True)
    tag = name + ("_preview" if preview else "")
    sc.render.filepath = os.path.join(OUT, tag + ".png")
    bpy.context.view_layer.update()
    data = {}
    for k, pts in shapes.items():
        data[k] = []
        for p in pts:
            q = world_to_camera_view(sc, cam, p)
            data[k].append([round(q.x * 1920, 2), round((1 - q.y) * 1080, 2)])
    json.dump(data, open(os.path.join(OUT, tag + ".json"), "w"), indent=1)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[{name}] {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
