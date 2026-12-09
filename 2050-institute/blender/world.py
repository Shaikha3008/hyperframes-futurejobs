"""The 2050 Institute: procedural campus for the proposal film (Blender 5, Cycles).

Everything is generated from code with a fixed seed, so every render is repeatable.
Units are metres, Z is up, the tower stands at the origin and the entrance faces -Y.
"""

import math
import random

import bpy  # noqa: I001  (bpy must load before addon_utils)
import addon_utils
from mathutils import Euler, Vector

RNG = random.Random(2050)

# ---------------------------------------------------------------- basics


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = 64
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces = 4
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 2
    cy.transmission_bounces = 2
    cy.transparent_max_bounces = 6
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.sample_clamp_indirect = 6.0
    cy.blur_glossy = 1.0
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -1.2
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.fps = 30
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.render.film_transparent = False
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_ob(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    return link(ob)


# ---------------------------------------------------------------- materials


def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    return m, nt, bsdf


def mat_simple(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0, coat=0.0):
    m, nt, b = node_mat(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


HAZE = {"day": srgb("#d9c7b0"), "dusk": srgb("#3c5462")}


def add_fog(m, color, dist, strength=1.0):
    """Aerial perspective inside the material: fade to a haze colour with camera distance."""
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    cam = nt.nodes.new("ShaderNodeCameraData")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = -dist
    nt.links.new(cam.outputs["View Distance"], div.inputs[0])
    ex = nt.nodes.new("ShaderNodeMath")
    ex.operation = "EXPONENT"
    nt.links.new(div.outputs[0], ex.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    inv.use_clamp = True
    nt.links.new(ex.outputs[0], inv.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(inv.outputs[0], mix.inputs["Fac"])
    nt.links.new(src, mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


class Mats:
    """All materials, with a dusk switch for the lit-at-night look."""

    def __init__(self, dusk=False):
        self.dusk = dusk
        self.gold = mat_simple("gold", srgb("#d9b77a"), rough=0.22, metal=1.0)
        self.gold_dark = mat_simple("gold_dark", srgb("#b8925a"), rough=0.3, metal=1.0)
        self.ivory = self._stone("ivory", "#efe7da", "#e2d6c3")
        self.fin = mat_simple("fin", srgb("#ece2d2"), rough=0.42)
        self.glass = self._tower_glass()
        self.podium_glass = self._podium_glass()
        self.paving = self._paving()
        self.water = self._water()
        self.trunk = mat_simple("trunk", srgb("#6d5a45"), rough=0.85)
        self.frond = self._frond()
        self.city = self._city()
        self.city_far = mat_simple("city_far", srgb("#9aa7a8"), rough=0.35, metal=0.4)
        self.person_dark = mat_simple("abaya", srgb("#141416"), rough=0.6)
        self.person_light = mat_simple("kandura", srgb("#f2efe8"), rough=0.7)
        self.lobby = mat_simple(
            "lobby", srgb("#ffe7bf"), rough=0.5, emit=srgb("#ffc77a"), emit_strength=6.0 if dusk else 1.1
        )
        self.uplight = mat_simple(
            "uplight", srgb("#ffffff"), emit=srgb("#ffe2b0"), emit_strength=18.0 if dusk else 0.0
        )
        self.teal_light = mat_simple(
            "teal_light", srgb("#10282a"), emit=srgb("#5fc9b8"), emit_strength=6.0 if dusk else 0.25
        )
        self.dark_metal = mat_simple("dark_metal", srgb("#2a2f30"), rough=0.35, metal=0.8)
        self.cap_glass = mat_simple(
            "cap_glass", srgb("#3a4a48"), rough=0.06, metal=0.45, emit=srgb("#ffcf8f"), emit_strength=3.5 if dusk else 0.5
        )
        self.arch_glass = mat_simple("arch_glass", srgb("#ffffff"), rough=0.02)
        self.arch_glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
        self.bridge = mat_simple(
            "bridge", srgb("#cdeee6"), rough=0.08, metal=0.3, emit=srgb("#9ff0e0"), emit_strength=9.0 if dusk else 3.0
        )
        self.lawn = self._lawn()
        hz = HAZE["dusk" if dusk else "day"]
        hs = 0.35 if dusk else 0.85
        add_fog(self.city, hz, 1800, hs)
        add_fog(self.city_far, hz, 1400, hs)
        add_fog(self.paving, hz, 2600, hs)
        add_fog(self.lawn, hz, 1400, hs)
        add_fog(self.frond, hz, 1600, hs)
        add_fog(self.trunk, hz, 1600, hs)

    def _stone(self, name, a, b_):
        m, nt, b = node_mat(name)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.0
        noise.inputs["Detail"].default_value = 6.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*srgb(b_), 1)
        ramp.color_ramp.elements[1].color = (*srgb(a), 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.55
        return m

    def _tower_glass(self):
        m, nt, b = node_mat("tower_glass")
        b.inputs["Base Color"].default_value = (*srgb("#1d3a3d"), 1)
        b.inputs["Roughness"].default_value = 0.04
        b.inputs["Metallic"].default_value = 0.55
        b.inputs["Specular IOR Level"].default_value = 0.8
        # warm floor-plate glow behind the glass, every 4.2 m
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        div = nt.nodes.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        div.inputs[1].default_value = 4.2
        nt.links.new(sep.outputs["Z"], div.inputs[0])
        fr = nt.nodes.new("ShaderNodeMath")
        fr.operation = "FRACT"
        nt.links.new(div.outputs[0], fr.inputs[0])
        band = nt.nodes.new("ShaderNodeMapRange")
        band.inputs["From Min"].default_value = 0.0
        band.inputs["From Max"].default_value = 0.35
        band.inputs["To Min"].default_value = 1.0
        band.inputs["To Max"].default_value = 0.0
        nt.links.new(fr.outputs[0], band.inputs["Value"])
        # break the glow up into rooms so it does not read as stripes
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 0.35
        n2.inputs["Detail"].default_value = 1.0
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.42
        mr.inputs["From Max"].default_value = 0.62
        nt.links.new(n2.outputs["Fac"], mr.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(band.outputs[0], mul.inputs[0])
        nt.links.new(mr.outputs[0], mul.inputs[1])
        k = nt.nodes.new("ShaderNodeMath")
        k.operation = "MULTIPLY"
        k.inputs[1].default_value = 4.5 if self.dusk else 0.35
        nt.links.new(mul.outputs[0], k.inputs[0])
        b.inputs["Emission Color"].default_value = (*srgb("#ffd29a"), 1)
        nt.links.new(k.outputs[0], b.inputs["Emission Strength"])
        return m

    def _podium_glass(self):
        m, nt, b = node_mat("podium_glass")
        b.inputs["Base Color"].default_value = (*srgb("#2b4446"), 1)
        b.inputs["Roughness"].default_value = 0.05
        b.inputs["Metallic"].default_value = 0.5
        b.inputs["Emission Color"].default_value = (*srgb("#ffd8a0"), 1)
        b.inputs["Emission Strength"].default_value = 2.8 if self.dusk else 0.15
        return m

    def _paving(self):
        m, nt, b = node_mat("paving")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 0.25
        brick.inputs["Mortar Size"].default_value = 0.006
        brick.inputs["Color1"].default_value = (*srgb("#e6dccb"), 1)
        brick.inputs["Color2"].default_value = (*srgb("#d9ccb5"), 1)
        brick.inputs["Mortar"].default_value = (*srgb("#bfb19a"), 1)
        brick.offset = 0.5
        nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
        # beyond the plaza the ground turns to landscaped desert
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(sep.outputs["X"], comb.inputs["X"])
        nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
        ln = nt.nodes.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        nt.links.new(comb.outputs[0], ln.inputs[0])
        edge = nt.nodes.new("ShaderNodeMapRange")
        edge.inputs["From Min"].default_value = 380
        edge.inputs["From Max"].default_value = 440
        nt.links.new(ln.outputs["Value"], edge.inputs["Value"])
        sn = nt.nodes.new("ShaderNodeTexNoise")
        sn.inputs["Scale"].default_value = 0.01
        sn.inputs["Detail"].default_value = 8
        sr = nt.nodes.new("ShaderNodeValToRGB")
        sr.color_ramp.elements[0].color = (*srgb("#b89a72"), 1)
        sr.color_ramp.elements[1].color = (*srgb("#d2b68c"), 1)
        nt.links.new(sn.outputs["Fac"], sr.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(edge.outputs[0], mix.inputs["Factor"])
        nt.links.new(brick.outputs["Color"], mix.inputs[6])
        nt.links.new(sr.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.08
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.28
        mr.inputs["To Max"].default_value = 0.6
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs[0], b.inputs["Roughness"])
        return m

    def _water(self):
        m, nt, b = node_mat("water")
        b.inputs["Base Color"].default_value = (*srgb("#0f2a2c"), 1)
        b.inputs["Roughness"].default_value = 0.015
        b.inputs["Metallic"].default_value = 0.0
        b.inputs["Specular IOR Level"].default_value = 1.0
        b.inputs["IOR"].default_value = 1.33
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 0.6
        noise.inputs["Detail"].default_value = 4.0
        self.water_noise = noise
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.06
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        return m

    def _frond(self):
        m, nt, b = node_mat("frond")
        b.inputs["Transmission Weight"].default_value = 0.0
        b.inputs["Base Color"].default_value = (*srgb("#3f5a2a"), 1)
        b.inputs["Roughness"].default_value = 0.55
        b.inputs["Subsurface Weight"].default_value = 0.0
        b.inputs["Transmission Weight"].default_value = 0.0
        return m

    def _lawn(self):
        m, nt, b = node_mat("lawn")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.5
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*srgb("#4d6a2e"), 1)
        ramp.color_ramp.elements[1].color = (*srgb("#6f8a3c"), 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.9
        return m

    def _city(self):
        m, nt, b = node_mat("city")
        b.inputs["Base Color"].default_value = (*srgb("#6f8486"), 1)
        b.inputs["Roughness"].default_value = 0.12
        b.inputs["Metallic"].default_value = 0.6
        tc = nt.nodes.new("ShaderNodeTexCoord")
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 0.22
        brick.inputs["Mortar Size"].default_value = 0.25
        brick.inputs["Color1"].default_value = (1, 0.82, 0.55, 1)
        brick.inputs["Color2"].default_value = (0.1, 0.1, 0.1, 1)
        brick.inputs["Mortar"].default_value = (0, 0, 0, 1)
        brick.inputs["Bias"].default_value = 0.1 if self.dusk else -1.0
        nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
        nt.links.new(brick.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 7.0 if self.dusk else 0.0
        return m


# ---------------------------------------------------------------- the twin helix towers

TOWER_H = 150.0
ORBIT = 14.0  # distance of each tower axis from the centre line
TWIST = math.radians(200)  # how far the pair turns around each other, base to top


def axis(k, t):
    """Centre of tower k (0 or 1) at height fraction t."""
    a = k * math.pi + TWIST * t + math.radians(90)
    return Vector((ORBIT * math.cos(a), ORBIT * math.sin(a) * 0.9, TOWER_H * t))


def tower_r(k, t):
    top = 1.0 if k == 0 else 0.88
    if t > top:
        return 0.0
    u = t / top
    return 10.5 * (0.78 + 0.32 * math.sin(math.pi * (0.15 + 0.7 * u))) * (1 - u**6) ** 0.5


def tower_point(k, theta, t, inset=0.0):
    c = axis(k, t)
    r = max(tower_r(k, t) + inset, 0.05)
    spin = TWIST * t
    a = theta + spin
    return Vector((c.x + r * math.cos(a), c.y + r * math.sin(a) * 0.82, c.z))


def build_tower(M):
    for k in (0, 1):
        top = 1.0 if k == 0 else 0.88
        nu, nv = 64, 140
        verts, faces = [], []
        for j in range(nv + 1):
            t = top * 0.985 * j / nv
            for i in range(nu):
                verts.append(tower_point(k, 2 * math.pi * i / nu, t, inset=-0.5))
        for j in range(nv):
            for i in range(nu):
                a = j * nu + i
                b = j * nu + (i + 1) % nu
                faces.append((a, b, b + nu, a + nu))
        tip = len(verts)
        verts.append(axis(k, top))
        for i in range(nu):
            faces.append((nv * nu + i, nv * nu + (i + 1) % nu, tip))
        mesh_ob(f"tower_glass_{k}", verts, faces, M.glass, smooth=True)
        # vertical gold fins that twist with the tower
        n_f = 36
        for f in range(n_f):
            pts = [tower_point(k, 2 * math.pi * f / n_f, top * s / 120, inset=0.25) for s in range(121)]
            curve_tube(f"fin_t{k}_{f}", pts, 0.2, M.gold)
        # white floor bands every three floors
        for fl in range(1, 60):
            t = fl * 12.6 / TOWER_H
            if t > top * 0.94:
                break
            pts = [tower_point(k, 2 * math.pi * i / 90, t, inset=0.35) for i in range(91)]
            curve_tube(f"band_t{k}_{fl}", pts, 0.28, M.fin)
    join_prefix("fin_t", "tower_fins")
    join_prefix("band_t", "tower_bands")
    # sky-bridges: the rungs between the two strands
    for j in range(1, 11):
        t = j * 0.075 + 0.04
        a, b = axis(0, t), axis(1, t)
        d = (b - a)
        n = d.normalized()
        ra, rb = tower_r(0, t) * 0.8, tower_r(1, t) * 0.8
        p0, p1 = a + n * ra, b - n * rb
        bridge(f"bridge_{j}", p0, p1, M)


def bridge(name, p0, p1, M):
    mid = (p0 + p1) / 2
    d = p1 - p0
    length = d.length
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=2.3, depth=length + 2, location=mid)
    ob = bpy.context.active_object
    ob.name = name
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    ob.scale = (1.0, 0.7, 1.0)
    ob.data.materials.append(M.bridge)
    for p in ob.data.polygons:
        p.use_smooth = True
    for e in (p0, p1):
        pass


def curve_tube(name, pts, radius, mat, resolution=3):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = resolution
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts):
        p.co = (v.x, v.y, v.z, 1)
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    return link(ob)


# ---------------------------------------------------------------- podium

POD_R = 52.0  # major radius of the ribbed ring
POD_W = 17.0  # half-width of the ring section
POD_H = 21.0  # height of the ring section
GATE = math.radians(13)  # half-angle of the entrance gap, centred on -Y


def section(n=28):
    """Half-ellipse cross-section of the podium ring, in (radial offset, z)."""
    pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((POD_W * math.cos(a), POD_H * math.sin(a) ** 0.85))
    return pts


def build_podium(M):
    sec = section()
    # glass ring just inside the fins
    nu = 220
    verts, faces = [], []
    gstart, gend = -math.pi / 2 + GATE, 1.5 * math.pi - GATE
    for i in range(nu + 1):
        phi = gstart + (gend - gstart) * i / nu
        for (dr, z) in sec:
            r = POD_R + dr * 0.94
            verts.append((r * math.cos(phi), r * math.sin(phi), z * 0.94))
    ns = len(sec)
    for i in range(nu):
        for j in range(ns - 1):
            a = i * ns + j
            faces.append((a, a + 1, a + ns + 1, a + ns))
    mesh_ob("podium_glass", verts, faces, M.podium_glass, smooth=True)

    # radial fins (thin slices of the section)
    fin_verts = []
    for (dr, z) in sec:
        fin_verts.append((dr, z))
    nfin = 230
    th = 0.45
    for i in range(nfin + 1):
        phi = gstart + (gend - gstart) * i / nfin
        c, s = math.cos(phi), math.sin(phi)
        tx, ty = -s, c
        vs, fs = [], []
        for (dr, z) in fin_verts:
            r = POD_R + dr
            px, py = r * c, r * s
            vs.append((px - tx * th / 2, py - ty * th / 2, z + 0.25))
            vs.append((px + tx * th / 2, py + ty * th / 2, z + 0.25))
        # inner lip to give the fin depth toward the glass
        n = len(fin_verts)
        for j in range(n - 1):
            a = 2 * j
            fs.append((a, a + 2, a + 3, a + 1))
        # depth: duplicate scaled inward
        base = len(vs)
        for (dr, z) in fin_verts:
            r = POD_R + dr * 0.9
            px, py = r * c, r * s
            vs.append((px - tx * th / 2, py - ty * th / 2, z * 0.9))
            vs.append((px + tx * th / 2, py + ty * th / 2, z * 0.9))
        for j in range(n - 1):
            a = 2 * j
            fs.append((a, base + a, base + a + 2, a + 2))
            fs.append((a + 1, a + 3, base + a + 3, base + a + 1))
        mesh_ob(f"fin_{i}", vs, fs, M.fin)
    join_prefix("fin_", "podium_fins")

    # end caps: warm glass walls closing the two ends of the ring either side of the entrance
    for phi in (gstart, gend):
        c, s_ = math.cos(phi), math.sin(phi)
        vs = [(POD_R * c, POD_R * s_, 0.0)]
        for (dr, z) in sec:
            r = POD_R + dr * 0.97
            vs.append((r * c, r * s_, z * 0.97))
        fs = [(0, i, i + 1) for i in range(1, len(vs) - 1)]
        mesh_ob(f"cap_{phi:.2f}", vs, fs, M.cap_glass)
        for (dr, z) in sec[::3]:
            pass
        # mullions on the caps
        for m in range(-6, 7):
            dr = m * POD_W / 7
            zz = POD_H * max(0.0, 1 - (dr / POD_W) ** 2) ** 0.5 * 0.97
            r = POD_R + dr
            curve_tube(f"mul_{phi:.2f}_{m}", [Vector((r * c, r * s_, 0)), Vector((r * c, r * s_, zz))], 0.09, M.gold_dark)
    join_prefix("mul_", "cap_mullions")

    # entrance: recessed lobby glow behind an arched glass screen with gold mullions
    ey = -(POD_R - POD_W)
    def arch_xy(w, h, n=60):
        return [(w * math.cos(math.pi * i / n), h * math.sin(math.pi * i / n) ** 0.85) for i in range(n + 1)]
    vs = [(0, ey + 6, 0)] + [(x, ey + 6, z) for (x, z) in arch_xy(9.4, 17.4)]
    mesh_ob("lobby", vs, [(0, i, i + 1) for i in range(1, 61)], M.lobby)
    vs = [(0, ey - 0.2, 0)] + [(x, ey - 0.2, z) for (x, z) in arch_xy(9.4, 17.4)]
    mesh_ob("arch_glass", vs, [(0, i, i + 1) for i in range(1, 61)], M.arch_glass)
    for m in range(-4, 5):
        x = m * 2.1
        zz = 17.4 * max(0.0, 1 - (x / 9.4) ** 2) ** (0.85 / 2)
        curve_tube(f"amul_{m}", [Vector((x, ey - 0.3, 0)), Vector((x, ey - 0.3, zz))], 0.08, M.gold)
    for zz in (3.2,):
        curve_tube("atransom", [Vector((-9.3, ey - 0.3, zz)), Vector((9.3, ey - 0.3, zz))], 0.08, M.gold)
    curve_tube("arch_inner", [Vector((x, ey - 0.4, z)) for (x, z) in arch_xy(9.6, 17.7)], 0.5, M.gold)
    curve_tube("arch_outer", [Vector((x, ey - 2.2, z)) for (x, z) in arch_xy(12.2, 20.4)], 0.32, M.gold_dark)
    # deep reveal walls between the arch and the two caps
    for side in (-1, 1):
        box(f"gate_wall_{side}", (side * 13.2, ey - 5, 10.5), (4.6, 12, 21), M.ivory)
    # slim gold canopy bridging the gap; the sign plate sits on its face
    box("canopy", (0, ey - 7.5, 24.2), (30, 14, 0.7), M.gold_dark)
    box("sign_band", (0, ey - 14.4, 24.2), (24, 0.3, 1.9), M.dark_metal)
    box("sign_light", (0, ey - 14.6, 24.2), (23.4, 0.06, 1.5), M.teal_light)
    gx = 0
    return gx


def box(name, loc, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    ob.data.materials.append(mat)
    return ob


def join_prefix(prefix, new_name):
    obs = [o for o in bpy.context.scene.objects if o.name.startswith(prefix)]
    if not obs:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = new_name
    return obs[0]


# ---------------------------------------------------------------- landscape


def build_ground(M):
    # paving
    bpy.ops.mesh.primitive_plane_add(size=400000, location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = "paving"
    g.data.materials.append(M.paving)
    # reflecting pools either side of the central causeway, in front of the entrance
    y0, y1 = -(POD_R + POD_W) - 6, -330
    for side in (-1, 1):
        x0, x1 = side * 7.5, side * 38
        xa, xb = min(x0, x1), max(x0, x1)
        cx, w = (xa + xb) / 2, xb - xa
        cy, h = (y0 + y1) / 2, abs(y1 - y0)
        box(f"pool_rim_{side}", (cx, cy, 0.12), (w + 1.2, h + 1.2, 0.24), M.ivory)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, 0.27))
        wtr = bpy.context.active_object
        wtr.name = f"water_{side}"
        wtr.scale = (w, h, 1)
        wtr.data.materials.append(M.water)
        # submerged uplights along the inner edge (lit at dusk)
        for k in range(26):
            yy = y0 - 6 - k * 12
            box(f"upl_{side}_{k}", (side * 9.2, yy, 0.25), (0.6, 0.6, 0.05), M.uplight)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(side * 52, (y0 + y1) / 2, 0.03))
        lw = bpy.context.active_object
        lw.name = f"lawn_{side}"
        lw.scale = (26, abs(y1 - y0), 1)
        lw.data.materials.append(M.lawn)
    return y0, y1


def palm(name, loc, height, lean, M, seed):
    r = random.Random(seed)
    pts = []
    lx, ly = lean
    for i in range(13):
        t = i / 12
        pts.append(Vector((loc[0] + lx * t * t * height, loc[1] + ly * t * t * height, height * t)))
    cu = bpy.data.curves.new(name + "_t", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.32
    cu.bevel_resolution = 2
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts):
        p.co = (*v, 1)
    for i, p in enumerate(sp.points):
        p.radius = 1.15 - 0.45 * (i / 12)
    cu.materials.append(M.trunk)
    link(bpy.data.objects.new(name + "_trunk", cu))
    top = pts[-1]
    verts, faces = [], []
    n_fr = 22
    for f in range(n_fr):
        az = 2 * math.pi * f / n_fr + r.uniform(-0.12, 0.12)
        el = r.uniform(-0.4, 0.7) if f % 3 else r.uniform(0.6, 1.1)
        length = r.uniform(4.6, 6.0)
        d = Vector((math.cos(az), math.sin(az), 0))
        side = Vector((-math.sin(az), math.cos(az), 0))
        n_seg = 26
        rach = []
        for s_ in range(n_seg + 1):
            t = s_ / n_seg
            droop = -2.2 * t * t + el * t
            rach.append(top + d * (length * t) + Vector((0, 0, droop * length * 0.55)))
        for s_ in range(1, n_seg):
            t = s_ / n_seg
            wdt = 1.25 * math.sin(math.pi * min(1, t * 1.1)) + 0.1
            p0 = rach[s_]
            p1 = rach[min(s_ + 1, n_seg)]
            for sgn in (-1, 1):
                tip = p0 + d * 0.5 * wdt + side * sgn * wdt + Vector((0, 0, -0.55 * wdt))
                base = len(verts)
                verts += [p0, p0.lerp(p1, 0.45), tip]
                faces.append((base, base + 1, base + 2))
    mesh_ob(name + "_crown", verts, faces, M.frond)


def build_palms(M):
    k = 0
    for side in (-1, 1):
        for i in range(12):
            y = -(POD_R + POD_W) - 14 - i * 24
            for off in (44.0,):
                x = side * off
                h = RNG.uniform(10.5, 13.5)
                lean = (side * RNG.uniform(0.02, 0.08), RNG.uniform(-0.05, 0.05))
                palm(f"palm{k}", (x, y, 0), h, lean, M, k)
                k += 1
    # a grove behind the podium
    for i in range(26):
        a = RNG.uniform(0, 2 * math.pi)
        if abs(math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2))) < 0.6:
            continue
        rr = RNG.uniform(POD_R + POD_W + 10, POD_R + POD_W + 40)
        palm(f"palm{k}", (rr * math.cos(a), rr * math.sin(a), 0), RNG.uniform(10, 14),
             (RNG.uniform(-0.05, 0.05), RNG.uniform(-0.05, 0.05)), M, k)
        k += 1


def build_city(M):
    """A distant skyline on a ring around the campus: original towers, no real landmarks."""
    r = random.Random(7)
    for i in range(240):
        a = r.uniform(0, 2 * math.pi)
        # keep the sky behind the institute clear from the main camera direction
        d = r.uniform(900, 2600)
        x, y = d * math.cos(a), d * math.sin(a)
        if y < 0 and abs(x) < 1400:
            continue
        h = r.choice([r.uniform(30, 90)] * 4 + [r.uniform(110, 260)])
        w = r.uniform(18, 42)
        ob = box(f"city_{i}", (x, y, h / 2), (w, w * r.uniform(0.6, 1.2), h), M.city if d < 1700 else M.city_far)
        ob.rotation_euler = (0, 0, r.uniform(0, math.pi))
        if h > 200 and r.random() < 0.6:
            sp = box(f"spire_{i}", (x, y, h + 18), (2, 2, 36), M.city_far)


def build_people(M, n=46, seed=3):
    """Small figures for scale: robes and abayas, seen at distance only."""
    r = random.Random(seed)
    placed = []
    for i in range(n):
        x = r.choice([-1, 1]) * r.uniform(0.6, 6.5) if r.random() < 0.6 else r.uniform(-60, 60)
        y = r.uniform(-300, -75)
        if 7.5 < abs(x) < 39 and y < -(POD_R + POD_W) - 6:
            x = math.copysign(r.uniform(39.5, 48), x)
        dark = r.random() < 0.5
        mat = M.person_dark if dark else M.person_light
        h = r.uniform(1.62, 1.85)
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.33, radius2=0.2, depth=h * 0.86,
                                        location=(x, y, h * 0.43))
        b = bpy.context.active_object
        b.data.materials.append(mat)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.12, location=(x, y, h * 0.93))
        hd = bpy.context.active_object
        hd.data.materials.append(mat if dark else M.person_light)
        placed.append((x, y))
    return placed


# ---------------------------------------------------------------- sky and light


def build_sky(elev_deg, rot_deg, strength=1.0, dusk=False):
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(elev_deg)
    sky.sun_rotation = math.radians(rot_deg)
    sky.altitude = 0.0
    sky.air_density = 1.0
    sky.aerosol_density = 2.2
    sky.sun_disc = not dusk
    sky.sun_intensity = 0.6
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return sky


def add_sun(elev_deg, rot_deg, strength, color=(1.0, 0.86, 0.68)):
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = strength
    ld.angle = math.radians(0.8)
    ld.color = color
    ob = bpy.data.objects.new("sun", ld)
    # the sky's sun_rotation is measured from +Y toward -X in Blender's convention
    ob.rotation_euler = Euler((math.radians(90 - elev_deg), 0, math.radians(rot_deg) + math.pi), "XYZ")
    return link(ob)


def add_camera(name="cam", lens=35):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_end = 6000
    ob = bpy.data.objects.new(name, cd)
    link(ob)
    bpy.context.scene.camera = ob
    return ob


def look_at(ob, target, roll=0.0):
    d = Vector(target) - ob.location
    q = d.to_track_quat("-Z", "Y")
    ob.rotation_euler = q.to_euler()
    if roll:
        ob.rotation_euler.rotate_axis("Z", roll)


def build_campus(dusk=False, people=False):
    M = Mats(dusk=dusk)
    build_tower(M)
    build_podium(M)
    build_ground(M)
    build_palms(M)
    build_city(M)
    if people:
        build_people(M)
    return M
