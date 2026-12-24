"""Cabinas Strike SPECIALS v40 Hard Structural & Likeness Rebuild ABOVE-9 sculpted-head topology HL2 (bufito sole owner, Master Bruce order 2026-12-21 09:10 PST).
From v23 best (6.7/7.0/6.0/6.1/6.5): delete primitive overlays, keep continuous
welded base shells, paint identity into UV-mapped albedo+AO textures
(front-planar PaintUV on torso/body/face), structural pieces only
(briefcase, glasses, headcrab, helmet, dino snout/tail/teeth/claws).
G-Man gaunt pale black suit/briefcase. Gordon weaponless empty hands.
53 bones, sprint/duck/jump/run, LOD0/1/2. Local only: no import/Source/push.
"""
import bpy, os, json, math, time, traceback
import numpy as np
from mathutils import Vector, Euler

BASE = r"C:\Users\andre\Downloads\cabinas-phase2"
SRC = os.path.join(BASE, "out-v21")
VER = os.environ.get("SPECIALS_VER", "v40")
FAST = os.environ.get("SPECIALS_FAST", "") == "1"
OUT = os.path.join(BASE, "out-specials-" + VER)
REND = os.path.join(OUT, "renders")
TEXD = os.path.join(OUT, "textures")
LOGP = os.path.join(BASE, "specials-%s-run.log" % VER)
ONLY = [s for s in os.environ.get("SPECIALS_ONLY", "").split(",") if s]
CHARS = {"gman": ("pituco", 1.82), "gordon": ("pnp_male", 1.80),
         "headcrab_zombie": ("chino", 1.72), "barney_calhoun": ("pnp_male", 1.80),
         "barney_dino": ("pituco", 1.82)}
ORDER = ONLY or list(CHARS.keys())
EYE_Z = {"gman": 1.662, "gordon": 1.680, "headcrab_zombie": 1.588,
         "barney_calhoun": 1.680, "barney_dino": 1.662}

def log(m):
    line = "%s %s" % (time.strftime("%H:%M:%S"), m)
    print(line, flush=True)
    with open(LOGP, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def srgb(c):
    return tuple(pow(max(0.0, min(1.0, v)), 2.2) for v in c)

# ---------------- painted texture canvas (world x,z space) ----------------
class Canvas:
    """1024px albedo+AO painted in world coords; u=(x/0.64)+0.5, v=z/1.92."""
    def __init__(self, base, seed=7):
        self.n = 2048
        xs = (np.arange(self.n) / self.n - 0.5) * 0.64
        zs = (np.arange(self.n) / self.n) * 1.92
        self.X, self.Z = np.meshgrid(xs, zs)  # row0 = z0 (image bottom)
        self.img = np.zeros((self.n, self.n, 3), dtype=np.float32)
        self.img[:] = base
        self.ao = np.ones((self.n, self.n), dtype=np.float32)
        rng = np.random.default_rng(seed)
        noise = rng.random((64, 64)).astype(np.float32)
        noise = np.kron(noise, np.ones((32, 32), dtype=np.float32))
        for _ in range(6):
            noise = (noise + np.roll(noise, 4, 0) + np.roll(noise, -4, 0)
                     + np.roll(noise, 4, 1) + np.roll(noise, -4, 1)) / 5.0
        self.noise = noise
    def _blend(self, mask, color, alpha=1.0):
        m = np.clip(mask, 0, 1) * alpha
        for i in range(3):
            self.img[:, :, i] = self.img[:, :, i] * (1 - m) + color[i] * m
    def shade(self, mask, factor):
        m = np.clip(mask, 0, 1)
        self.ao *= (1 - m * (1 - factor))
    def ellipse(self, cx, cz, rx, rz, color, alpha=1.0, feather=0.012):
        d = np.sqrt(((self.X - cx) / rx) ** 2 + ((self.Z - cz) / rz) ** 2)
        self._blend((1.0 - d) * (rx / max(feather, 1e-4)) * 0.5 + 0.5, color, alpha)
    def ellipse_shade(self, cx, cz, rx, rz, factor, feather=0.03):
        d = np.sqrt(((self.X - cx) / rx) ** 2 + ((self.Z - cz) / rz) ** 2)
        self.shade((1.0 - d) * (rx / feather) * 0.5 + 0.5, factor)
    def rect(self, x0, x1, z0, z1, color, alpha=1.0, feather=0.006):
        mx = np.minimum((self.X - x0) / feather, (x1 - self.X) / feather)
        mz = np.minimum((self.Z - z0) / feather, (z1 - self.Z) / feather)
        self._blend(np.minimum(mx, mz) * 0.5 + 0.5, color, alpha)
    def rrect(self, cx, cz, hw, hh, r, color, alpha=1.0, feather=0.008):
        dx = np.maximum(np.abs(self.X - cx) - (hw - r), 0)
        dz = np.maximum(np.abs(self.Z - cz) - (hh - r), 0)
        d = np.sqrt(dx * dx + dz * dz)
        self._blend((r - d) / feather * 0.5 + 0.5, color, alpha)
    def tri(self, p1, p2, p3, color, alpha=1.0, feather=0.006):
        def edge(a, b):
            return ((self.X - a[0]) * (b[1] - a[1]) - (self.Z - a[1]) * (b[0] - a[0]))
        d1, d2, d3 = edge(p1, p2), edge(p2, p3), edge(p3, p1)
        l1 = math.hypot(p2[0]-p1[0], p2[1]-p1[1]) or 1
        l2 = math.hypot(p3[0]-p2[0], p3[1]-p2[1]) or 1
        l3 = math.hypot(p1[0]-p3[0], p1[1]-p3[1]) or 1
        inside = ((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))
        dist = np.minimum(np.minimum(np.abs(d1)/l1, np.abs(d2)/l2), np.abs(d3)/l3)
        self._blend(np.where(inside, 0.5 + dist / feather, 0.5 - dist / feather), color, alpha)
    def line(self, p1, p2, width, color, alpha=1.0, feather=0.004):
        ax, az = p1; bx, bz = p2
        vx, vz = bx - ax, bz - az
        t = np.clip(((self.X - ax) * vx + (self.Z - az) * vz) / (vx * vx + vz * vz), 0, 1)
        d = np.sqrt((self.X - (ax + t * vx)) ** 2 + (self.Z - (az + t * vz)) ** 2)
        self._blend((width / 2 - d) / feather * 0.5 + 0.5, color, alpha)
    def arc(self, cx, cz, rx, rz, width, color, alpha=1.0, zmax=None):
        d = np.sqrt(((self.X - cx) / rx) ** 2 + ((self.Z - cz) / rz) ** 2)
        m = (1 - np.abs(d - 1.0) * rx / width)
        if zmax is not None:
            m = np.where(self.Z < zmax, m, 0)
        self._blend(m, color, alpha)
    def grime(self, amount=0.10):
        f = 1.0 - amount * (self.noise - 0.5) * 2
        for i in range(3):
            self.img[:, :, i] *= f
        self.ao *= (1.0 - amount * 0.5 * np.clip(self.noise - 0.5, 0, 1))
    def side_ao(self, x_edge=0.20, factor=0.72):
        m = np.clip((np.abs(self.X) - x_edge) / 0.10, 0, 1)
        self.shade(m, factor)
    def finish(self, name):
        # v25 bug: painted textures rendered/saved pure black (identical 13922B
        # PNGs). Store sRGB values directly (no ^2.2 pre-darkening), set
        # colorspace BEFORE writing pixels, verify by readback, fall back to
        # list assignment if foreach_set did not take. Log means as proof.
        albedo = np.power(np.clip(self.img, 0, 1), 2.2)  # linear pixels, sRGB texture
        rgba = np.ones((self.n, self.n, 4), dtype=np.float32)
        rgba[:, :, :3] = albedo
        img = bpy.data.images.new(name + "_albedo", self.n, self.n, alpha=True)
        img.colorspace_settings.name = "sRGB"
        flat = np.ascontiguousarray(rgba.ravel(), dtype=np.float32)
        img.pixels.foreach_set(flat)
        img.update()
        back = np.empty(flat.size, dtype=np.float32)
        img.pixels.foreach_get(back)
        mean1 = float(back[::997].mean())
        if mean1 < 0.004:
            log("texture %s foreach_set readback mean=%.4f BLACK - list fallback" % (name, mean1))
            img.pixels = flat.tolist()
            img.update()
            img.pixels.foreach_get(back)
            mean1 = float(back[::997].mean())
        img.filepath_raw = os.path.join(TEXD, name + "_albedo.png")
        img.file_format = "PNG"; img.save()
        ao_rgba = np.ones((self.n, self.n, 4), dtype=np.float32)
        ao_v = np.clip(self.ao, 0, 1)
        ao_rgba[:, :, 0] = ao_v; ao_rgba[:, :, 1] = ao_v; ao_rgba[:, :, 2] = ao_v
        ao = bpy.data.images.new(name + "_ao", self.n, self.n, alpha=True)
        ao.colorspace_settings.name = "Non-Color"
        aflat = np.ascontiguousarray(ao_rgba.ravel(), dtype=np.float32)
        ao.pixels.foreach_set(aflat)
        ao.update()
        aback = np.empty(aflat.size, dtype=np.float32)
        ao.pixels.foreach_get(aback)
        mean2 = float(aback[::997].mean())
        if mean2 < 0.004:
            log("texture %s AO foreach_set readback mean=%.4f BLACK - list fallback" % (name, mean2))
            ao.pixels = aflat.tolist()
            ao.update()
            ao.pixels.foreach_get(aback)
            mean2 = float(aback[::997].mean())
        ao.filepath_raw = os.path.join(TEXD, name + "_ao.png")
        ao.file_format = "PNG"; ao.save()
        log("texture %s albedo+ao 2048 saved readback albedo_mean=%.3f ao_mean=%.3f albedo_png=%d"
            % (name, mean1, mean2, os.path.getsize(img.filepath_raw)))
        return img, ao

def painted_material(name, albedo, ao, rough=0.85, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metal
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "PaintUV"
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = albedo
    to = nt.nodes.new("ShaderNodeTexImage"); to.image = ao
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 1.0
    nt.links.new(uv.outputs["UV"], ta.inputs["Vector"])
    nt.links.new(uv.outputs["UV"], to.inputs["Vector"])
    nt.links.new(ta.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(to.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(to.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def tangent_normal_material(name, rgb_srgb, rough=0.62, strength=2.6, seed=3):
    """v29 sculpt pivot: 2048 tangent-space normal map baked from the same
    fold/wrinkle heightfield used to displace the unified dome geometry.
    Non-Color -> Normal Map node -> Principled Normal. Readback logged."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    n = 1024
    xs = (np.arange(n) / n - 0.5) * 0.64
    zs = (np.arange(n) / n) * 1.92
    X, Z = np.meshgrid(xs, zs)
    rng = np.random.default_rng(seed)
    h = (0.55 * np.sin(38 * X + 9 * np.sin(14 * Z))
         + 0.35 * np.sin(61 * Z + 7 * np.sin(23 * X + 1.7))
         + 0.45 * np.sin(19 * (X + 0.6 * Z) + 2.0)
         - 1.15 * np.exp(-((X / 0.022) ** 2)) * np.clip((Z - 1.42) / 0.3, 0, 1)
         - 0.8 * np.exp(-(((np.abs(X) - 0.075) / 0.03) ** 2 + ((Z - 1.22) / 0.16) ** 2)))
    noise = rng.random((64, 64)).astype(np.float32)
    noise = np.kron(noise, np.ones((16, 16), dtype=np.float32))
    for _ in range(5):
        noise = (noise + np.roll(noise, 3, 0) + np.roll(noise, -3, 0)
                 + np.roll(noise, 3, 1) + np.roll(noise, -3, 1)) / 5.0
    h = h + (noise - 0.5) * 0.9
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgba = np.ones((n, n, 4), dtype=np.float32)
    rgba[:, :, 0] = nx / ln * 0.5 + 0.5
    rgba[:, :, 1] = ny / ln * 0.5 + 0.5
    rgba[:, :, 2] = nz / ln * 0.5 + 0.5
    img = bpy.data.images.new(name + "_normal", n, n, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    flat = np.ascontiguousarray(rgba.ravel(), dtype=np.float32)
    img.pixels.foreach_set(flat); img.update()
    back = np.empty(flat.size, dtype=np.float32); img.pixels.foreach_get(back)
    os.makedirs(TEXD, exist_ok=True)
    img.filepath_raw = os.path.join(TEXD, name + "_normal.png")
    img.file_format = "PNG"; img.save()
    log("normalmap %s 1024 tangent readback mean=%.3f std=%.3f png=%d"
        % (name, float(back[::997].mean()), float(back[::997].std()),
           os.path.getsize(img.filepath_raw)))
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    c = srgb(rgb_srgb)
    bsdf.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1)
    bsdf.inputs["Roughness"].default_value = rough
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "PaintUV"
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
    nt.links.new(uv.outputs["UV"], tn.inputs["Vector"])
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def solid(name, rgb_srgb, rough=0.85, metal=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = srgb(rgb_srgb)
    bsdf.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1)
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metal
    return m

# ---------------- per-character painted identity ----------------
def paint_torso(cid):
    if cid == "gman":
        c = Canvas((0.106, 0.141, 0.212), seed=11)  # navy suit (blueprint: not ghost/black)
        c.side_ao(0.16, 0.62)
        c.ellipse_shade(0, 0.98, 0.20, 0.10, 0.65)          # waist AO
        # trousers + creases
        c.rect(-0.30, 0.30, 0.0, 0.99, (0.060, 0.085, 0.200))
        for sx in (-1, 1):
            c.line((sx * 0.105, 0.95), (sx * 0.115, 0.10), 0.006, (0.10, 0.11, 0.13), 0.8)
            c.line((sx * 0.20, 1.48), (sx * 0.13, 1.02), 0.008, (0.02, 0.02, 0.03), 0.7)  # jacket edge
        # shirt V + tie + lapels
        c.tri((-0.062, 1.54), (0.062, 1.54), (0.0, 1.06), (0.88, 0.88, 0.86))
        c.tri((-0.062, 1.54), (-0.115, 1.50), (-0.018, 1.10), (0.050, 0.075, 0.175))  # lapel L
        c.tri((0.062, 1.54), (0.115, 1.50), (0.018, 1.10), (0.050, 0.075, 0.175))      # lapel R
        c.tri((-0.020, 1.52), (0.020, 1.52), (0.0, 1.47), (0.30, 0.10, 0.42))       # purple knot
        c.tri((-0.016, 1.48), (0.016, 1.48), (0.0, 1.10), (0.38, 0.14, 0.50))       # purple tie blade
        c.rect(-0.135, -0.085, 1.335, 1.355, (0.85, 0.85, 0.83))                     # pocket square
        c.ellipse(0.0, 1.04, 0.012, 0.012, (0.16, 0.16, 0.18))                       # button
        c.grime(0.06)
        return c
    if cid == "gordon":
        c = Canvas((0.145, 0.155, 0.165), seed=22)  # dark charcoal HEV (blueprint)
        c.side_ao(0.18, 0.66)
        orange = (0.72, 0.34, 0.07); orange_d = (0.50, 0.22, 0.04)
        grey = (0.30, 0.33, 0.35); dark = (0.08, 0.09, 0.10)
        # segmented charcoal chest armor plates (NOT orange ball torso)
        c.rrect(0, 1.34, 0.165, 0.17, 0.06, (0.20, 0.22, 0.24))
        c.arc(0, 1.34, 0.165, 0.17, 0.010, dark)
        for sx in (-1, 1):  # pec plate seams + orange side accents only
            c.line((sx * 0.02, 1.47), (sx * 0.15, 1.40), 0.008, dark, 0.85)
            c.line((sx * 0.155, 1.42), (sx * 0.145, 1.18), 0.010, dark, 0.8)
        # SMALL orange chest plate only + yellow lambda-in-circle
        c.rrect(0, 1.385, 0.050, 0.056, 0.020, orange)
        c.arc(0, 1.385, 0.062, 0.068, 0.008, orange_d)
        c.arc(0, 1.39, 0.034, 0.034, 0.007, (0.98, 0.80, 0.15))
        c.line((-0.017, 1.362), (0.007, 1.416), 0.008, (0.98, 0.80, 0.15))
        c.line((0.017, 1.362), (-0.007, 1.416), 0.008, (0.98, 0.80, 0.15))
        c.ellipse_shade(0, 1.14, 0.17, 0.05, 0.70)
        c.rrect(0, 1.515, 0.13, 0.035, 0.03, grey)  # high collar
        for i, z in enumerate((1.06, 1.00, 0.94)):  # abdomen segments
            c.rrect(0, z, 0.14 - i * 0.012, 0.026, 0.02, grey if i % 2 == 0 else dark)
        c.rrect(0, 0.86, 0.15, 0.07, 0.05, dark)  # pelvis charcoal
        for sx in (-1, 1):
            c.rrect(sx * 0.115, 0.62, 0.085, 0.24, 0.06, (0.17, 0.19, 0.20))  # thigh charcoal
            c.arc(sx * 0.115, 0.62, 0.085, 0.24, 0.008, dark)
            c.ellipse(sx * 0.115, 0.46, 0.045, 0.035, dark)  # knee pad charcoal
            c.rrect(sx * 0.125, 0.28, 0.075, 0.17, 0.05, grey)  # shin
            c.line((sx * 0.06, 0.44), (sx * 0.19, 0.44), 0.010, dark, 0.8)
            c.line((sx * 0.24, 1.44), (sx * 0.34, 1.28), 0.115, grey)  # segmented arms
            c.line((sx * 0.36, 1.25), (sx * 0.46, 1.12), 0.100, (0.20, 0.22, 0.24))
            c.line((sx * 0.38, 1.22), (sx * 0.44, 1.15), 0.012, dark, 0.8)
            c.line((sx * 0.24, 1.44), (sx * 0.46, 1.12), 0.008, dark, 0.55)
        c.grime(0.10)
        return c
    if cid == "headcrab_zombie":
        c = Canvas((0.58, 0.54, 0.45), seed=33)  # v40 smooth dirty lab coat
        c.side_ao(0.17, 0.68)
        coat = (0.72, 0.69, 0.61); coat_d = (0.52, 0.49, 0.41)
        c.rect(-0.30, 0.30, 0.0, 0.92, (0.24, 0.23, 0.21))       # slacks
        c.rect(-0.30, 0.30, 0.52, 1.54, coat)                    # coat body
        for sx in (-1, 1):
            c.tri((sx * 0.02, 1.52), (sx * 0.16, 1.46), (sx * 0.07, 1.05), coat_d)  # lapels
            c.line((sx * 0.17, 1.45), (sx * 0.19, 0.58), 0.010, coat_d, 0.8)
            c.rect(sx * 0.10 if sx > 0 else sx * 0.17, sx * 0.17 if sx > 0 else sx * 0.10,
                   0.78, 0.90, coat_d, alpha=0.55)               # pockets
        # torn open chest: dark cavity + gore + ribs painted
        c.ellipse(0, 1.22, 0.085, 0.26, (0.30, 0.10, 0.10))
        c.ellipse(0.01, 1.30, 0.050, 0.15, (0.32, 0.06, 0.05))
        for dz in (0.13, 0.06, -0.01, -0.08):
            c.arc(0, 1.22 + dz, 0.062, 0.045, 0.010, (0.82, 0.76, 0.62), zmax=1.22 + dz + 0.01)
        rng = np.random.default_rng(5)
        for _ in range(46):  # blood splatter
            x = rng.normal(0, 0.085); z = rng.normal(1.18, 0.20)
            r = rng.uniform(0.006, 0.028)
            c.ellipse(x, z, r, r * rng.uniform(0.7, 1.6), (0.30, 0.04, 0.03), alpha=0.85)
        for _ in range(14):  # coat grime blotches
            x = rng.uniform(-0.19, 0.19); z = rng.uniform(0.55, 1.45)
            c.ellipse(x, z, rng.uniform(0.02, 0.05), rng.uniform(0.03, 0.07),
                      (0.45, 0.40, 0.30), alpha=0.35)
        c.rect(-0.30, 0.30, 0.50, 0.56, coat_d, alpha=0.65)  # straight torn hem band
        c.grime(0.05)
        return c
    if cid == "barney_calhoun":
        c = Canvas((0.42, 0.62, 0.85), seed=44)  # light-blue shirt (blueprint)
        c.side_ao(0.18, 0.68)
        navy = (0.06, 0.13, 0.32); vest = (0.10, 0.11, 0.13); vest_d = (0.05, 0.06, 0.07)
        c.rect(-0.30, 0.30, 0.0, 1.00, navy)                     # pants
        for sx in (-1, 1):
            c.line((sx * 0.11, 0.96), (sx * 0.12, 0.10), 0.006, (0.16, 0.28, 0.55), 0.7)
            c.line((sx * 0.25, 1.45), (sx * 0.45, 1.13), 0.105, (0.42, 0.62, 0.85))  # light-blue sleeves
            c.line((sx * 0.25, 1.45), (sx * 0.45, 1.13), 0.010, navy, 0.6)
        c.tri((-0.055, 1.54), (0.055, 1.54), (0.0, 1.40), (0.05, 0.08, 0.16))  # collar V
        # vest
        c.rrect(0, 1.24, 0.175, 0.25, 0.05, vest)
        c.arc(0, 1.24, 0.175, 0.25, 0.010, vest_d)
        c.line((0, 1.48), (0, 1.02), 0.008, vest_d)
        for x in (-0.105, 0.0, 0.105):                            # pouches
            c.rrect(x, 1.10, 0.045, 0.055, 0.012, (0.16, 0.17, 0.19))
            c.line((x - 0.045, 1.135), (x + 0.045, 1.135), 0.007, vest_d)
        # Black Mesa lambda patch (orange disc, dark lambda) on vest chest
        c.ellipse(0.105, 1.38, 0.030, 0.030, (0.88, 0.45, 0.08))
        c.line((0.090, 1.362), (0.108, 1.400), 0.007, (0.10, 0.10, 0.10))
        c.line((0.120, 1.362), (0.102, 1.400), 0.007, (0.10, 0.10, 0.10))
        # ID badge card with photo block + text lines
        c.rect(-0.155, -0.055, 1.330, 1.400, (0.92, 0.92, 0.90))
        c.rect(-0.148, -0.118, 1.345, 1.390, (0.35, 0.50, 0.70))
        for dz in (1.385, 1.370, 1.355):
            c.line((-0.110, dz), (-0.062, dz), 0.005, (0.25, 0.25, 0.28))
        c.rect(-0.30, 0.30, 0.985, 1.015, vest_d)                  # belt
        c.rect(-0.030, 0.030, 0.988, 1.012, (0.55, 0.56, 0.58))    # buckle
        c.ellipse_shade(0, 1.00, 0.19, 0.05, 0.70)
        c.grime(0.08)
        return c
    if cid == "barney_dino":
        c = Canvas((0.76, 0.17, 0.56), seed=55)  # magenta-purple plush (blueprint)
        c.side_ao(0.20, 0.80)
        # bright green oval belly chest-to-groin, flush, no spots anywhere
        c.ellipse(0, 0.92, 0.165, 0.46, (0.16, 0.55, 0.22))
        c.ellipse(0, 0.98, 0.140, 0.38, (0.22, 0.62, 0.28))
        c.grime(0.04)
        return c
    raise ValueError(cid)

def paint_face(cid):
    ez = EYE_Z[cid]
    skins = {"gman": (0.84, 0.78, 0.69), "gordon": (0.86, 0.66, 0.54),
             "headcrab_zombie": (0.62, 0.64, 0.54), "barney_calhoun": (0.90, 0.70, 0.56),
             "barney_dino": (0.76, 0.24, 0.62)}
    c = Canvas(skins[cid], seed=66)
    if cid == "barney_dino":
        return c  # plain magenta plush face, no spots (blueprint)
    # side AO + jaw shading
    c.side_ao(0.085, 0.80)
    c.ellipse_shade(0, ez - 0.115, 0.075, 0.045, 0.86)
    for sx in (-1, 1):
        # eye sockets + brow shadow
        c.ellipse(sx * 0.034, ez, 0.026, 0.016, (0.55, 0.42, 0.36), alpha=0.55)
        c.line((sx * 0.012, ez + 0.028), (sx * 0.058, ez + 0.024), 0.009,
               (0.30, 0.20, 0.14), alpha=0.85)
        # cheek shading
        c.ellipse_shade(sx * 0.062, ez - 0.045, 0.030, 0.045, 0.88)
        # nose side shadow
        c.line((sx * 0.014, ez - 0.012), (sx * 0.018, ez - 0.042), 0.006,
               (0.62, 0.48, 0.40), alpha=0.6)
    c.ellipse(0, ez - 0.048, 0.016, 0.008, (0.66, 0.50, 0.42), alpha=0.7)  # nose base
    mz = ez - 0.072
    if cid == "gman":
        for sx in (-1, 1):  # deep sunken sockets, gaunt hollows
            c.ellipse(sx * 0.034, ez, 0.020, 0.013, (0.42, 0.34, 0.30), alpha=0.37)  # v37 socket AO -60% tight
            c.tri((sx * 0.045, ez - 0.02), (sx * 0.085, ez - 0.05), (sx * 0.040, ez - 0.10),
                  (0.78, 0.72, 0.65), alpha=0.45)
            c.line((sx * 0.010, ez + 0.030), (sx * 0.058, ez + 0.030), 0.005,
                   (0.16, 0.13, 0.11), alpha=0.65)  # v40 straight stoic brow
        for dz in (0.055, 0.075):  # forehead lines
            c.line((-0.045, ez + dz), (0.045, ez + dz), 0.002, (0.72, 0.64, 0.55), alpha=0.22)  # v36 wrinkle -50%
        for sx in (-1, 1):  # furrowed brow vertical creases (blueprint)
            c.line((sx * 0.008, ez + 0.018), (sx * 0.010, ez + 0.052), 0.006,
                   (0.55, 0.42, 0.34), alpha=0.27)  # v37 brow line -70%
        for sx in (-1, 1):  # v35 heavy upper eyelids + wider jaw/cheek planes
            c.ellipse(sx * 0.034, ez + 0.011, 0.022, 0.008, (0.62, 0.54, 0.46), alpha=0.50)  # v38 eyelid softer
            c.line((sx * 0.058, ez - 0.030), (sx * 0.066, mz - 0.045), 0.008,
                   (0.70, 0.62, 0.54), alpha=0.7)  # cheekbone/jaw edge wider
            c.line((sx * 0.066, mz - 0.045), (sx * 0.030, mz - 0.085), 0.007,
                   (0.66, 0.58, 0.50), alpha=0.65)
        c.line((-0.026, mz), (0.026, mz), 0.006, (0.52, 0.36, 0.34), alpha=0.9)  # thin lips
        c.ellipse_shade(0, mz - 0.03, 0.04, 0.03, 0.88)
    elif cid == "gordon":
        beard = (0.36, 0.24, 0.15)
        c.ellipse(0, mz + 0.014, 0.036, 0.011, beard, alpha=0.95)       # mustache
        c.ellipse(0, mz - 0.040, 0.032, 0.032, beard, alpha=0.95)       # chin goatee
        c.ellipse(0, mz - 0.012, 0.025, 0.025, beard, alpha=0.95)       # connector around mouth
        for sx in (-1, 1):
            c.line((sx * 0.034, mz + 0.012), (sx * 0.040, mz - 0.048), 0.020, beard, alpha=0.95)
            c.ellipse(sx * 0.055, mz - 0.02, 0.020, 0.035, beard, alpha=0.85)  # jaw stubble
        c.line((-0.020, mz - 0.002), (0.020, mz - 0.002), 0.007, (0.55, 0.36, 0.30), alpha=0.95)
    elif cid == "headcrab_zombie":
        for sx in (-1, 1):
            c.ellipse(sx * 0.034, ez, 0.027, 0.017, (0.30, 0.28, 0.22), alpha=0.8)
        c.line((-0.022, mz), (0.022, mz), 0.005, (0.30, 0.08, 0.06), alpha=0.9)  # v34 slit, no oval
        rng = np.random.default_rng(9)
        for _ in range(22):
            x = rng.normal(0, 0.035); z = mz - abs(rng.normal(0, 0.035))
            c.ellipse(x, z, rng.uniform(0.004, 0.014), rng.uniform(0.008, 0.026),
                      (0.32, 0.05, 0.04), alpha=0.9)
        c.ellipse(0.05, ez + 0.05, 0.020, 0.030, (0.40, 0.42, 0.32), alpha=0.6)  # rot patch
    elif cid == "barney_calhoun":
        c.rect(-0.11, 0.11, ez + 0.075, ez + 0.22, (0.25, 0.16, 0.10))  # hair under helmet
        c.ellipse(0, mz - 0.035, 0.055, 0.040, (0.55, 0.42, 0.34), alpha=0.45)  # stubble jaw
        c.line((-0.024, mz), (0.024, mz), 0.007, (0.58, 0.38, 0.32), alpha=0.95)
    c.grime(0.05)
    return c

# ---------------- structural additions (welded shells) ----------------
class Builder:
    def __init__(self, arm):
        self.arm = arm; self.s = arm.scale.x; self.lz = arm.location.z
        self.verts = []; self.faces = []
    def _add(self, verts, faces):
        base = len(self.verts)
        for v in verts:
            self.verts.append((v[0] / self.s, v[1] / self.s, (v[2] - self.lz) / self.s))
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
    def ellipsoid(self, c, r, seg=20, rings=14, phi_max=math.pi):
        verts, faces = [], []
        for i in range(rings + 1):
            phi = phi_max * i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg
                verts.append((c[0] + r[0] * math.sin(phi) * math.cos(th),
                              c[1] + r[1] * math.sin(phi) * math.sin(th),
                              c[2] + r[2] * math.cos(phi)))
        for i in range(rings):
            for j in range(seg):
                a = i * seg + j; b = i * seg + (j + 1) % seg
                cc = (i + 1) * seg + j; d = (i + 1) * seg + (j + 1) % seg
                faces.append((a, cc, d, b))
        self._add(verts, faces)
    def sculpted_ellipsoid(self, c, r, seg=48, rings=32, phi_max=math.pi,
                           amp=0.012, crease=0.0, cavity=0.0, seed=3):
        """v29: ONE unified subdivided dome, vertices displaced by
        asymmetrical folds + dorsal crease + recessed front cavity.
        Real sculpted relief in geometry, not stacked primitives."""
        verts, faces = [], []
        for i in range(rings + 1):
            phi = phi_max * i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg
                x = c[0] + r[0] * math.sin(phi) * math.cos(th)
                y = c[1] + r[1] * math.sin(phi) * math.sin(th)
                z = c[2] + r[2] * math.cos(phi)
                d = amp * (0.55 * math.sin(7 * th + 3.1 * phi + seed)
                           + 0.35 * math.sin(11 * phi - 5 * th + 1.7)
                           + 0.30 * math.sin(17 * th + 9 * phi))
                d -= crease * math.exp(-((x / 0.024) ** 2)) * max(0.0, math.sin(phi))
                if cavity and y < c[1]:
                    d -= cavity * math.exp(-(((x / 0.085) ** 2)
                                             + (((z - (c[2] - 0.03)) / 0.09) ** 2)))
                # displace along ellipsoid radial direction
                vx, vy, vz = (x - c[0]) / max(r[0], 1e-6), (y - c[1]) / max(r[1], 1e-6), (z - c[2]) / max(r[2], 1e-6)
                vl = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
                verts.append((x + d * vx / vl, y + d * vy / vl, z + d * vz / vl))
        for i in range(rings):
            for j in range(seg):
                a = i * seg + j; b = i * seg + (j + 1) % seg
                cc = (i + 1) * seg + j; dd = (i + 1) * seg + (j + 1) % seg
                faces.append((a, cc, dd, b))
        self._add(verts, faces)
    def dino_head(self, c, seg=64, rings=42):
        """v32 ONE unified sculpted head+snout mesh (worst-char priority):
        parametric sphere profile-shaped - narrow cranium, wide forward
        snout bulge low, mouth groove indented, nostril dents, brow ridge.
        No stacked domes / intersection seam."""
        verts, faces = [], []
        for i in range(rings + 1):
            phi = math.pi * i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg
                ux = math.sin(phi) * math.cos(th)
                uy = math.sin(phi) * math.sin(th)
                uz = math.cos(phi)
                # profile: width/depth vary with height (uz: +1 top, -1 chin)
                snout = math.exp(-(((uz + 0.28) / 0.34) ** 2))   # low bulge
                cranium = math.exp(-(((uz - 0.45) / 0.42) ** 2))
                rx = 0.118 + 0.040 * snout - 0.012 * cranium
                ry = 0.105 + 0.052 * snout
                rz = 0.165
                x = c[0] + rx * ux
                y = c[1] + ry * uy - 0.045 * snout * max(0.0, -uy)
                z = c[2] + rz * uz
                if uy < -0.25:  # front only: mouth groove + nostrils + brow
                    front = min(1.0, (-uy - 0.25) / 0.6)
                    # v34 CARVED mouth cavity: smile arc (corners up),
                    # deep recess, upper/lower lip ridges proud of it
                    arc_z = c[2] - 0.118 + 0.030 * (x / 0.115) ** 2
                    width = max(0.0, 1.0 - (x / 0.125) ** 2)
                    groove = math.exp(-(((z - arc_z) / 0.026) ** 2))
                    y += 0.075 * groove * front * width
                    lip_u = math.exp(-(((z - (arc_z + 0.034)) / 0.013) ** 2))
                    lip_l = math.exp(-(((z - (arc_z - 0.036)) / 0.015) ** 2))
                    y -= 0.016 * lip_u * front * width
                    y -= 0.013 * lip_l * front * width
                    for sx in (-1, 1):
                        nd = math.exp(-(((x - sx * 0.047) / 0.016) ** 2)
                                      - (((z - (c[2] - 0.038)) / 0.014) ** 2))
                        y += 0.012 * nd * front
                    brow = math.exp(-(((z - (c[2] + 0.098)) / 0.020) ** 2))
                    y -= 0.008 * brow * front
                    for sx in (-1, 1):  # shallow eye sockets on brow slope
                        sd = math.exp(-(((x - sx * 0.038) / 0.024) ** 2)
                                      - (((z - (c[2] + 0.117)) / 0.030) ** 2))
                        y += 0.010 * sd * front
                # plush micro-relief
                d = 0.0028 * math.sin(13 * th + 5 * phi) * math.sin(9 * phi - 3 * th)
                verts.append((x + d * ux, y + d * uy, z + d * uz))
        for i in range(rings):
            for j in range(seg):
                a = i * seg + j; b = i * seg + (j + 1) % seg
                cc = (i + 1) * seg + j; dd = (i + 1) * seg + (j + 1) % seg
                faces.append((a, cc, dd, b))
        self._add(verts, faces)
    def box(self, c, size, yaw=0.0, pitch=0.0, roll=0.0):
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        pts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
               (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        rot = Euler((pitch, roll, yaw)).to_matrix()
        verts = [tuple(Vector(c) + (rot @ Vector(p))) for p in pts]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self._add(verts, faces)
    def tube(self, p1, p2, r, seg=12, r2=None):
        a, b = Vector(p1), Vector(p2); axis = (b - a).normalized()
        ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
        u = axis.cross(ref).normalized(); v = axis.cross(u).normalized()
        verts, faces = [], []
        for end, rr in ((a, r), (b, r if r2 is None else r2)):
            for j in range(seg):
                th = 2 * math.pi * j / seg
                verts.append(tuple(end + rr * (math.cos(th) * u + math.sin(th) * v)))
        for j in range(seg):
            faces.append((j, (j + 1) % seg, seg + (j + 1) % seg, seg + j))
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple(range(seg, 2 * seg)))
        self._add(verts, faces)
    def torus(self, c, major, minor, seg=24, mseg=8, sy=0.85, tilt=0.0):
        verts, faces = [], []
        for i in range(seg):
            th = 2 * math.pi * i / seg
            cx, cy = major * math.cos(th), major * sy * math.sin(th)
            for j in range(mseg):
                ph = 2 * math.pi * j / mseg
                x = cx + minor * math.cos(ph) * math.cos(th)
                y = cy + minor * math.cos(ph) * math.sin(th) * sy
                z = minor * math.sin(ph)
                if tilt:
                    y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
                verts.append((c[0] + x, c[1] + y, c[2] + z))
        for i in range(seg):
            for j in range(mseg):
                a = i * mseg + j; b = ((i + 1) % seg) * mseg + j
                cc = i * mseg + (j + 1) % mseg; d = ((i + 1) % seg) * mseg + (j + 1) % mseg
                faces.append((a, b, d, cc))
        self._add(verts, faces)
    def build(self, name, mat, bone, collection):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces); me.update()
        uv = me.uv_layers.new(name="PaintUV")
        for loop in me.loops:
            v = self.verts[loop.vertex_index]
            wx, wz = v[0] * self.s, v[2] * self.s + self.lz
            uv.data[loop.index].uv = (wx / 0.64 + 0.5, wz / 1.92)
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        ob.parent = self.arm
        vg = ob.vertex_groups.new(name=bone)
        vg.add(list(range(len(self.verts))), 1.0, "REPLACE")
        mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = self.arm
        mod.use_deform_preserve_volume = True
        if mat:
            me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = True
        return ob

def additions(cid, arm, H, detail):
    f = (1.0, 0.68, 0.48)[detail]
    if cid == "barney_dino":
        f *= 0.72
    def S(n): return max(6, int(round(n * f)))
    out = []
    def add(b, mat, bone, suffix): out.append((b, mat, bone, suffix))
    black = solid("SP26_Black", (0.05, 0.05, 0.06), 0.65)
    gold = solid("SP26_Gold", (0.90, 0.68, 0.22), 0.35, metal=0.8)
    # v40 limb coordinates after gentler widen: shoulder/elbow/wrist, ankle
    def limb_sleeves(mat, suffix, r1=0.082, r2=0.062, cuff_mat=None):
        for sx, side in ((-1, "r"), (1, "l")):
            b = Builder(arm)
            b.tube((sx*0.24,-0.01,1.46),(sx*0.39,-0.03,1.24),r1,S(18),r2=r2+0.008)
            b.tube((sx*0.39,-0.03,1.24),(sx*0.50,-0.05,1.06),r2+0.008,S(16),r2=r2)
            b.ellipsoid((sx*0.39,-0.03,1.24),(r2+0.012,r2+0.012,r2+0.012),S(16),S(11))
            add(b, mat, "upperarm_"+side, suffix+"_"+side)
            if cuff_mat is not None:
                b = Builder(arm)
                b.tube((sx*0.485,-0.048,1.085),(sx*0.515,-0.052,1.035),r2+0.006,S(14),r2=r2+0.004)
                add(b, cuff_mat, "lowerarm_"+side, suffix+"Cuff_"+side)
    def ankle_cuffs(mat, suffix):
        for sx, side in ((-1, "r"), (1, "l")):
            b = Builder(arm)
            b.tube((sx*0.185,-0.01,0.30),(sx*0.190,-0.015,0.07),0.088,S(18),r2=0.082)
            b.ellipsoid((sx*0.190,-0.015,0.09),(0.084,0.084,0.055),S(18),S(12))
            add(b, mat, "calf_"+side, suffix+"_"+side)
            b = Builder(arm)  # boot shaft fused under cuff, zero skin gap
            b.tube((sx*0.190,-0.02,0.16),(sx*0.195,-0.03,0.035),0.068,S(16),r2=0.072)
            add(b, black, "foot_"+side, "BootShaft_"+side)
    def hair_shell(color, name, cy=-0.012, cz=None, rx=0.118, ry=0.128, rz=0.138, phi=1.98):
        # v29 FULL sculpted hair cap ABOVE skull (v28 shell sat inside head,
        # bald crown): crown top H+0.035, strand displacement + normal map.
        b = Builder(arm)
        b.sculpted_ellipsoid((0, cy, (H - 0.103) if cz is None else cz),
                             (rx, ry, rz), S(44), S(28), phi_max=phi,
                             amp=0.0075, seed=11)
        add(b, tangent_normal_material(name, color, 0.72, strength=1.6, seed=11),
            "head", "HairShell")
    def eyes(iris_color, name, r=0.0095, y=-0.148):
        b = Builder(arm)
        for sx in (-1, 1):
            b.ellipsoid((sx * 0.034, y, EYE_Z[cid]), (r, r * 0.55, r * 1.15), S(16), S(11))
        add(b, solid(name, iris_color, 0.22), "head", "Iris")
        b = Builder(arm)
        for sx in (-1, 1):
            b.ellipsoid((sx * 0.034, y - 0.004, EYE_Z[cid]), (r * 0.45, r * 0.3, r * 0.5), S(12), S(9))
        add(b, black, "head", "Pupil")
    if cid == "gman":
        b = Builder(arm)  # briefcase only; suit/shirt/tie painted
        cx, cy, cz = -0.515, -0.205, 0.80  # v40 handle into widened hand
        b.box((cx, cy, cz), (0.335, 0.075, 0.255))
        b.box((cx, cy - 0.042, cz), (0.305, 0.010, 0.22))
        b.tube((cx - 0.09, cy, cz + 0.11), (cx - 0.09, cy, cz + 0.235), 0.015, S(10))
        b.tube((cx + 0.09, cy, cz + 0.11), (cx + 0.09, cy, cz + 0.235), 0.015, S(10))
        b.tube((cx - 0.09, cy, cz + 0.235), (cx + 0.09, cy, cz + 0.235), 0.017, S(10))
        add(b, black, "hand_r", "Briefcase")
        b = Builder(arm)
        for sy in (-0.14, 0.14):
            b.box((cx + sy, cy - 0.058, cz + 0.10), (0.040, 0.012, 0.028))
        add(b, gold, "hand_r", "BriefcaseClasps")
        # v34 sculpted slicked hair, NOT boxy cap: shell hugs skull lower
        # at sides/back (phi 1.95), crown just above skull, strand relief
        hair_shell((0.05, 0.05, 0.06), "SP40_GManHair", cy=-0.006, cz=H - 0.108,
                   phi=2.02, rx=0.112, ry=0.126, rz=0.130)
        b = Builder(arm)  # v40 slicked fringe + nape only; ear-muff sideburns DELETED
        b.ellipsoid((0, -0.098, H - 0.088), (0.088, 0.040, 0.034), S(24), S(14))
        b.ellipsoid((0, 0.105, H - 0.190), (0.075, 0.028, 0.055), S(20), S(13))
        add(b, solid("SP40_GManHairSide", (0.05, 0.05, 0.06), 0.72), "head", "HairShell")
        eyes((0.10, 0.62, 0.68), "SP40_GManTealEyes", r=0.0088, y=-0.150)  # v40 pale icy teal, readable
        limb_sleeves(solid("SP40_GManSuitSleeve",(0.070,0.100,0.230),0.82), "SuitSleeve", 0.080, 0.058, solid("SP40_ShirtCuff",(0.92,0.92,0.90),0.9))
        ankle_cuffs(solid("SP40_GManTrouserCuff",(0.060,0.085,0.200),0.85), "TrouserCuff")
    elif cid == "gordon":
        b = Builder(arm)  # RECTANGULAR glasses seated on nose/ears; empty hands
        z, y = EYE_Z[cid] + 0.002, -0.148
        for sx in (-1, 1):
            cx = sx * 0.035; hw, hh = 0.028, 0.020
            pts = [(cx - hw, y, z + hh), (cx + hw, y, z + hh),
                   (cx + hw, y, z - hh), (cx - hw, y, z - hh)]
            for i in range(4):
                b.tube(pts[i], pts[(i + 1) % 4], 0.0034, S(7))
            b.tube((sx * 0.063, y, z + 0.010), (sx * 0.088, -0.02, z + 0.008), 0.003, S(7))
        b.tube((-0.008, y, z + 0.012), (0.008, y, z + 0.012), 0.0032, S(7))  # bridge on nose
        add(b, black, "head", "Glasses")
        hair_shell((0.24, 0.14, 0.08), "SP40_GordonHair", cy=-0.016, cz=H - 0.098, phi=2.08, rx=0.114, ry=0.124, rz=0.128)  # v40 full combed-back cap
        b = Builder(arm)  # v40 swept fringe fused to cap; grey temple spikes DELETED
        b.ellipsoid((0, -0.104, H - 0.082), (0.090, 0.038, 0.030), S(24), S(14))
        add(b, solid("SP40_GordonFringe", (0.24, 0.14, 0.08), 0.72), "head", "HairShell")
        b = Builder(arm)  # v40 crisp mustache+goatee geometry over paint
        b.ellipsoid((0,-0.148,EYE_Z[cid]-0.058),(0.034,0.014,0.010),S(18),S(11))
        b.ellipsoid((0,-0.142,EYE_Z[cid]-0.108),(0.030,0.016,0.034),S(18),S(12))
        add(b, solid("SP40_GordonBeard",(0.30,0.19,0.11),0.85), "head", "Beard")
        eyes((0.14, 0.20, 0.14), "SP33_GordonGreenEyes", r=0.0082, y=-0.152)
        grey = solid("SP26_HEVGrey", (0.17, 0.19, 0.21), 0.5, metal=0.3)
        for sx, side in ((-1, "r"), (1, "l")):  # shoulder guards integrated
            b = Builder(arm)
            b.ellipsoid((sx * 0.235, -0.01, H - 0.34), (0.082, 0.088, 0.052), S(22), S(15))  # v40 flattened pauldron
            add(b, grey, "upperarm_" + side, "ShoulderGuard_" + side)
        ankle_cuffs(solid("SP40_HEVShinCuff",(0.17,0.19,0.20),0.6), "ShinCuff")
        b = Builder(arm)  # backpack unit (back identity)
        b.box((0, 0.17, H - 0.44), (0.30, 0.07, 0.38))
        b.box((0, 0.21, H - 0.34), (0.18, 0.06, 0.18))
        add(b, grey, "spine_03", "Backpack")
    elif cid == "headcrab_zombie":
        hz = H - 0.045
        crab = tangent_normal_material("SP40_Headcrab", (0.62, 0.48, 0.34), 0.85, strength=2.8, seed=3)  # v40 beige/tan folded
        crab_d = solid("SP40_HeadcrabDark", (0.45, 0.33, 0.22), 0.85)
        b = Builder(arm)  # v29 ONE unified sculpted dome enveloping skull,
        # asymmetrical folds + dorsal crease + recessed front cavity,
        # tangent normal map. No stacked buns, no torus rings.
        b.sculpted_ellipsoid((0, -0.075, hz - 0.085), (0.168, 0.170, 0.158),
                             S(64), S(42), amp=0.011, crease=0.020, cavity=0.040, seed=3)
        add(b, crab, "head", "HeadcrabDome")
        # v34 pasted brown mouth oval DELETED: recessed horizontal beak
        # slit deep inside dome cavity + two small fangs, occluded by rim
        b = Builder(arm)
        b.tube((-0.045, -0.185, hz - 0.225), (0.045, -0.185, hz - 0.225),
               0.013, S(10))
        for sx in (-1, 1):
            b.tube((sx * 0.028, -0.195, hz - 0.228),
                   (sx * 0.032, -0.205, hz - 0.275), 0.008, S(8), r2=0.002)
        add(b, solid("SP34_CrabBeak", (0.20, 0.10, 0.06), 0.9), "head", "CrabMouth")
        for sx, side in ((-1, "r"), (1, "l")):  # v40 4 curved tapering legs gripping shoulders/chest
            b = Builder(arm)
            b.tube((sx*0.12,-0.13,hz-0.02),(sx*0.24,-0.17,hz-0.16),0.034,S(14),r2=0.026)
            b.tube((sx*0.24,-0.17,hz-0.16),(sx*0.21,-0.19,hz-0.38),0.026,S(12),r2=0.011)
            b.tube((sx*0.13,0.04,hz+0.01),(sx*0.26,0.05,hz-0.14),0.032,S(14),r2=0.024)
            b.tube((sx*0.26,0.05,hz-0.14),(sx*0.22,0.02,hz-0.36),0.024,S(12),r2=0.010)
            add(b, crab_d, "head", "HeadcrabLegs_"+side)
            b = Builder(arm)  # v40 claws extruded FROM fingertips, zero air gap
            for dx in (-0.032, 0.0, 0.032):
                b.tube((sx*0.515+dx,-0.16,1.035),(sx*0.535+dx*1.25,-0.225,0.925),0.0125,S(9),r2=0.008)
                b.tube((sx*0.535+dx*1.25,-0.225,0.925),(sx*0.545+dx*1.45,-0.255,0.835),0.008,S(8),r2=0.0025)
            add(b, solid("SP40_BloodyClaws",(0.42,0.20,0.14),0.75), "hand_"+side, "Claws_"+side)
        limb_sleeves(solid("SP40_LabCoatSleeve",(0.70,0.67,0.59),0.95), "CoatSleeve", 0.082, 0.060)
        ankle_cuffs(solid("SP40_ZombieSlackCuff",(0.24,0.23,0.21),0.9), "SlackCuff")
    elif cid == "barney_calhoun":
        helmet = tangent_normal_material("SP40_HelmetNavy", (0.07, 0.10, 0.20), 0.55, strength=0.6, seed=7)
        b = Builder(arm)  # solid dome ON head; brim just above eyebrows (eye z=1.68)
        b.sculpted_ellipsoid((0, -0.014, 1.705), (0.146, 0.152, 0.122), S(48), S(30), phi_max=2.04, amp=0.0012, seed=7)  # v40 smooth solid dome
        for sx in (-1, 1):  # molded ear flaps down to jawline
            b.ellipsoid((sx * 0.118, -0.002, 1.632), (0.026, 0.046, 0.066), S(22), S(15))
        b.ellipsoid((0,-0.150,1.700),(0.105,0.030,0.014),S(28),S(14))  # crisp front brim above brows
        add(b, helmet, "head", "HelmetDome")
        b = Builder(arm)  # brim band ring, helmet material (not black band)
        b.torus((0, -0.014, 1.694), 0.134, 0.009, S(40), S(10), sy=1.05)  # v40 helmet rim
        add(b, helmet, "head", "HelmetBrim")
        b = Builder(arm)
        b.box((0, -0.128, 1.762), (0.034, 0.010, 0.026))
        add(b, solid("SP38_HelmetTrim", (0.20, 0.22, 0.25), 0.6, metal=0.4), "head", "HelmetTrim")
        pass  # v32 side-hair loops removed (read as ear rings)
        eyes((0.18, 0.10, 0.05), "SP33_CalhounEyes", r=0.009, y=-0.152)
        limb_sleeves(solid("SP40_CalhounShirtSleeve",(0.36,0.56,0.82),0.85), "ShirtSleeve", 0.080, 0.058)
        ankle_cuffs(solid("SP40_CalhounTrouserCuff",(0.06,0.13,0.32),0.85), "TrouserCuff")
        b = Builder(arm)  # shoulder radio
        b.box((-0.185, -0.108, H - 0.37), (0.044, 0.036, 0.082))
        b.tube((-0.203, -0.112, H - 0.32), (-0.208, -0.112, H - 0.21), 0.004, S(7))
        add(b, black, "spine_03", "Radio")
    elif cid == "barney_dino":
        purple = tangent_normal_material("SP32_DinoPurple", (0.76, 0.17, 0.56), 0.85, strength=0.7, seed=5)
        b = Builder(arm)  # v32 ONE unified sculpted head+snout, no seam
        b.dino_head((0, -0.125, H - 0.205), S(64), S(42))
        add(b, purple, "head", "Snout")
        # v34 NO pasted mouth/teeth-bar/tongue-oval: dark cavity interior
        # recessed BEHIND carved groove (smile-arc tube, mostly occluded,
        # only dark slit reads), individual teeth + tongue INSIDE cavity
        b = Builder(arm)
        for i in range(12):
            t0, t1 = -1 + 2 * i / 12, -1 + 2 * (i + 1) / 12
            def arc_pt(t):
                return (0.100 * t, -0.218 + 0.030 * t * t,  # v38 recessed
                        H - 0.323 + 0.028 * t * t)
            b.tube(arc_pt(t0), arc_pt(t1), 0.006, S(12))  # v38 mouth slit thinner
        add(b, solid("SP38_MouthCavity", (0.37, 0.08, 0.16), 0.95), "head", "Mouth")
        b = Builder(arm)  # v35 ONE smooth curved tooth-ribbon tucked HIGH
        # inside upper lip shadow (Gemini: peg teeth = creepy skeleton)
        for i in range(14):
            t0, t1 = -0.78 + 1.56 * i / 14, -0.78 + 1.56 * (i + 1) / 14
            def tooth_pt(t):
                return (0.105 * t, -0.244 + 0.030 * t * t,
                        H - 0.300 + 0.028 * t * t)
            b.tube(tooth_pt(t0), tooth_pt(t1), 0.006, S(10))  # v38
        add(b, solid("SP35_ToothRibbon", (0.97, 0.96, 0.92), 0.35), "head", "TeethEdge")
        b = Builder(arm)  # flat soft-pink tongue at cavity bottom
        b.ellipsoid((0, -0.232, H - 0.338), (0.038, 0.012, 0.005), S(22), S(14))  # v38 tongue smaller
        add(b, solid("SP35_Tongue", (0.92, 0.55, 0.62), 0.55), "head", "Tongue")
        if detail < 2:
            b = Builder(arm)  # tiny nostrils on snout
            for sx in (-1, 1):
                b.ellipsoid((sx * 0.047, -0.292, H - 0.243), (0.011, 0.008, 0.008), S(12), S(9))
            add(b, solid("SP26_Nostrils", (0.45, 0.10, 0.38), 0.7), "head", "Nostrils")
        b = Builder(arm)  # glossy black oval eyes seated in sculpted sockets
        for sx in (-1, 1):
            b.ellipsoid((sx * 0.038, -0.224, H - 0.088), (0.015, 0.011, 0.020), S(20), S(14))
        add(b, solid("SP26_DinoEyes", (0.04, 0.03, 0.04), 0.25), "head", "Eyes")
        b = Builder(arm)  # eye glints
        for sx in (-1, 1):
            b.ellipsoid((sx * 0.034, -0.234, H - 0.080), (0.0035, 0.0035, 0.0045), S(10), S(8))
        add(b, solid("SP26_Glint", (0.97, 0.97, 0.97), 0.2), "head", "Glints")
        # v40 ONE continuous pear plush torso covering shirt/pants seam
        b = Builder(arm)
        b.ellipsoid((0,-0.015,0.98),(0.335,0.235,0.500),S(42),S(30))
        b.ellipsoid((0,-0.010,0.58),(0.350,0.245,0.300),S(42),S(28))
        add(b, purple, "spine_02", "PearBody")
        b = Builder(arm)  # green belly oval fused proud of pear torso
        b.ellipsoid((0,-0.205,0.94),(0.175,0.075,0.430),S(36),S(26))
        add(b, solid("SP40_DinoBelly",(0.20,0.62,0.26),0.85), "spine_02", "Belly")
        limb_sleeves(purple, "PlushArm", 0.095, 0.072)
        for sx, side in ((-1,"r"),(1,"l")):  # thick plush legs + fused feet
            b = Builder(arm)
            b.tube((sx*0.17,-0.01,0.78),(sx*0.19,-0.02,0.42),0.135,S(20),r2=0.115)
            b.tube((sx*0.19,-0.02,0.42),(sx*0.20,-0.03,0.13),0.115,S(18),r2=0.100)
            b.ellipsoid((sx*0.20,-0.10,0.075),(0.115,0.165,0.075),S(24),S(16))
            add(b, purple, "thigh_"+side, "PlushLeg_"+side)
        pts = [(0, 0.18, 0.82), (0.06, 0.38, 0.62), (0.16, 0.54, 0.44), (0.28, 0.64, 0.30)]
        radii = [0.145, 0.115, 0.085, 0.045]
        b = Builder(arm)  # small smooth tail, no spikes
        for i in range(len(pts) - 1):
            b.tube(pts[i], pts[i + 1], radii[i], S(24), r2=radii[i + 1])
        add(b, purple, "pelvis", "Tail")
        if detail < 2:
            for sx, side in ((-1, "r"), (1, "l")):
                b = Builder(arm)  # 3 yellow toe pads per foot, front
                for dx in (-0.068, 0.0, 0.068):
                    b.ellipsoid((sx * 0.20 + dx, -0.245, 0.075), (0.034, 0.045, 0.032), S(16), S(11))  # v40 fused onto foot front
                add(b, solid("SP26_YellowToes", (0.98, 0.85, 0.20), 0.7), "foot_" + side, "ToePads_" + side)
    return out

# ---------------- shell prep / paint assignment ----------------
REMOVE = {
    "gman": ["Wayfarer", "Sweater", "Watch", "FlatCollar", "short02", "eyebrow"],
    "gordon": ["NeonVest", "PoliceCap", "Watch", "DutyGear", "BootShafts", "CargoFlaps", "short02"],
    "headcrab_zombie": ["BodegaApron", "Sandals", "Watch", "BodegaDecal", "FlatCollar", "short02"],
    "barney_calhoun": ["PoliceCap", "Watch", "Wayfarer", "Sunglasses", "BootShafts",
                       "CargoFlaps", "NeonVest", "short02", "eyebrow"],
    # casualsuit KEPT for Dino: it IS the plush pear body (v22/v25 body-missing bug)
    "barney_dino": ["Wayfarer", "Sweater", "Watch", "FlatCollar",
                    "shoes01", "eyebrow", "short02"],
}
SKIN = {"gman": (0.73, 0.66, 0.55), "gordon": (0.86, 0.66, 0.54),
        "headcrab_zombie": (0.62, 0.64, 0.54), "barney_calhoun": (0.90, 0.70, 0.56),
        "barney_dino": (0.76, 0.24, 0.62)}
HAIR = {"gman": (0.04, 0.04, 0.05), "gordon": (0.30, 0.18, 0.10),
        "headcrab_zombie": (0.30, 0.26, 0.20), "barney_calhoun": (0.25, 0.16, 0.10),
        "barney_dino": (0.48, 0.20, 0.72)}
BASECOL = {"gman": (0.070, 0.100, 0.230), "gordon": (0.145, 0.155, 0.165),
           "headcrab_zombie": (0.52, 0.48, 0.39), "barney_calhoun": (0.42, 0.62, 0.85),
           "barney_dino": (0.76, 0.24, 0.62)}

def world_edit(ob, arm, fn):
    s, lz = arm.scale.x, arm.location.z
    for v in ob.data.vertices:
        w = Vector((v.co.x * s, v.co.y * s, v.co.z * s + lz))
        w2 = fn(w)
        v.co = (w2.x / s, w2.y / s, (w2.z - lz) / s)
    ob.data.update()

def gauss(w, cx, cz, rx, rz):
    return math.exp(-(((abs(w.x) - cx) / rx) ** 2) - (((w.z - cz) / rz) ** 2))

def body_edits(cid, arm, H):
    # v39 structural proportions (Percy: v38 terrible, stick limbs)
    def widen(w):
        x, y, z = w.x, w.y, w.z
        if cid == "barney_dino":
            if z < 1.35:
                x *= 1.10 if abs(x) > 0.30 else 1.22; y *= 1.14
            return Vector((x, y, z))
        # v40 humanoids: torso/legs thicker, arm endpoints barely move
        # (v39 x1.30 detached briefcase/claws from hands)
        if z < H - 0.42:
            if abs(x) > 0.30:
                t = 1.06; y *= 1.28  # arms thicken in depth, hands stay put
            elif 0.75 < z < 1.50:
                t = 1.20; y *= 1.14
            elif z <= 0.75:
                t = 1.18; y *= 1.16
            else:
                t = 1.0
            x *= t
        return Vector((x, y, z))
    for ob in bpy.data.objects:
        if ob.type == "MESH" and (".body" in ob.name or "casualsuit" in ob.name or "suit" in ob.name.lower()):
            world_edit(ob, arm, widen)
    if cid == "gman":  # gaunt: hollow jaw, cheekbones, sunken eyes, heavy brow
        def fn(w):
            if w.y > -0.015 or w.z < H - 0.45 or w.z > H + 0.03:
                return w
            f = min(1.0, max(0.0, (-w.y - 0.015) / 0.07))
            sx = 1.0 if w.x >= 0 else -1.0
            x = w.x - sx * 0.020 * gauss(w, 0.055, H - 0.26, 0.04, 0.05)
            x += sx * 0.006 * gauss(w, 0.07, H - 0.175, 0.03, 0.03)
            y = w.y + 0.011 * f * gauss(w, 0.033, H - 0.155, 0.03, 0.02)
            y -= 0.006 * f * gauss(w, 0.035, H - 0.12, 0.05, 0.025)
            return Vector((x, y, w.z))
        for ob in bpy.data.objects:
            if ob.type == "MESH" and ".body" in ob.name:
                world_edit(ob, arm, fn)
            if ob.type == "MESH" and "short02" in ob.name:
                def slick(w):
                    x, y, z = w.x * 0.96, w.y, w.z
                    if y < -0.10:
                        y += 0.028; z += 0.010
                    if z > H - 0.10:
                        z -= 0.012
                    if abs(x) > 0.055 and z < H - 0.13:
                        x *= 0.92
                    return Vector((x, y, z))
                world_edit(ob, arm, slick)
    elif cid == "gordon":
        for ob in bpy.data.objects:
            if ob.type == "MESH" and "short02" in ob.name:
                def swept(w):
                    x, y, z = w.x * 0.94, w.y, w.z
                    if y < -0.09 and z < H - 0.06:
                        y += 0.008; z += 0.006
                    if z > H - 0.09:
                        z += 0.006
                    if abs(x) > 0.06 and z < H - 0.16:
                        x *= 0.85
                    return Vector((x, y, z))
                world_edit(ob, arm, swept)
    elif cid == "headcrab_zombie":
        def hunch(w):
            if w.z > H - 0.55:
                t = min(1.0, (w.z - (H - 0.55)) / 0.55)
                return Vector((w.x, w.y - 0.055 * t, w.z - 0.045 * t))
            return w
        for ob in bpy.data.objects:
            if ob.type == "MESH":
                world_edit(ob, arm, hunch)
    elif cid == "barney_dino":
        def shape(w):
            x, y, z = w.x, w.y, w.z
            if 0.55 < z < 1.35 and abs(x) < 0.30:
                pear = 1.42 - 0.35 * max(0.0, (z - 0.55) / 0.80)
                x *= pear; y = y * 1.22 - 0.015
            elif 0.15 < z <= 0.55 and abs(x) > 0.04:
                x *= 1.22
            if z > H - 0.42:
                cz = H - 0.18
                x *= 1.45; z = cz + (z - cz) * 1.22; y = y * 1.25 - 0.01
            if z < 0.16:
                x *= 1.25
            return Vector((x, y, z))
        for ob in bpy.data.objects:
            if ob.type == "MESH" and (".body" in ob.name or "casualsuit" in ob.name):
                world_edit(ob, arm, shape)
    log(cid + " body edits done")

def apply_modifier(ob, mod):
    # Running from the Text editor gives a non-3D context, so the plain
    # modifier_apply operator poll fails. Override to a VIEW_3D area and
    # make the object visible/active; fall back to depsgraph evaluation
    # with only this modifier enabled if the operator still refuses.
    was_hidden = ob.hide_viewport
    ob.hide_viewport = False
    try:
        ob.hide_set(False)
    except Exception:
        pass
    for o in bpy.data.objects:
        try:
            o.select_set(o == ob)
        except Exception:
            pass
    bpy.context.view_layer.objects.active = ob
    try:
        if ob.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass
    done = False
    win = bpy.context.window
    if win is not None:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is None:
                continue
            try:
                with bpy.context.temp_override(window=win, area=area, region=region,
                                               scene=bpy.context.scene,
                                               view_layer=bpy.context.view_layer,
                                               active_object=ob,
                                               selected_objects=[ob]):
                    bpy.ops.object.modifier_apply(modifier=mod.name)
                done = True
                break
            except Exception:
                continue
    if not done:
        # Depsgraph fallback: evaluate with only this modifier on so an
        # armature modifier earlier in the stack is not baked into the mesh.
        states = [(m, m.show_viewport) for m in ob.modifiers]
        try:
            for m, _ in states:
                m.show_viewport = (m == mod)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            new_mesh = bpy.data.meshes.new_from_object(
                ob.evaluated_get(dg), depsgraph=dg)
            old_mesh = ob.data
            ob.data = new_mesh
            if mod.name in ob.modifiers:
                ob.modifiers.remove(mod)
            if old_mesh.users == 0:
                bpy.data.meshes.remove(old_mesh)
        finally:
            for m, show in states:
                if m.name in ob.modifiers:
                    ob.modifiers[m.name].show_viewport = show
    ob.hide_viewport = was_hidden
    try:
        ob.select_set(False)
    except Exception:
        pass

def weld_shell(ob):
    if ob.type != "MESH" or len(ob.data.vertices) == 0:
        return
    mod = ob.modifiers.new("WeldShell", "WELD")
    mod.merge_threshold = 0.0006
    try:
        apply_modifier(ob, mod)
    except Exception as e:
        log("weld skip %s %r" % (ob.name, e))
        if mod.name in ob.modifiers:
            ob.modifiers.remove(mod)

def ensure_paint_uv(ob, arm):
    me = ob.data
    if "PaintUV" in me.uv_layers:
        uv = me.uv_layers["PaintUV"]
    else:
        uv = me.uv_layers.new(name="PaintUV")
    s, lz = arm.scale.x, arm.location.z
    for loop in me.loops:
        v = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((v.x * s) / 0.64 + 0.5, (v.z * s + lz) / 1.92)
    me.uv_layers.active = uv

def paint_assign(ob, arm, front_mat, base_mat, region):
    """Front-facing polys in region get painted UV material; rest base solid."""
    ensure_paint_uv(ob, arm)
    me = ob.data
    me.materials.clear(); me.materials.append(base_mat); me.materials.append(front_mat)
    s, lz = arm.scale.x, arm.location.z
    n = 0
    for poly in me.polygons:
        cx, cy, cz = poly.center.x * s, poly.center.y * s, poly.center.z * s + lz
        if poly.normal.y < -0.20 and region(cx, cy, cz):
            poly.material_index = 1; n += 1
        else:
            poly.material_index = 0
    return n

def region_assign(ob, arm, mats_regions):
    """Append extra materials; assign by world region regardless of normal.
    mats_regions: list of (mat, fn(cx,cy,cz)->bool), first match wins."""
    me = ob.data
    idx = []
    for mat, _ in mats_regions:
        me.materials.append(mat); idx.append(len(me.materials) - 1)
    s, lz = arm.scale.x, arm.location.z
    counts = [0] * len(mats_regions)
    for poly in me.polygons:
        cx, cy, cz = poly.center.x * s, poly.center.y * s, poly.center.z * s + lz
        for k, (_, fn) in enumerate(mats_regions):
            if fn(cx, cy, cz):
                poly.material_index = idx[k]; counts[k] += 1; break
    return counts

def assign_all(ob_subs, mat):
    n = 0
    for ob in list(bpy.data.objects):
        if ob.type == "MESH" and any(x in ob.name for x in ob_subs):
            ob.data.materials.clear(); ob.data.materials.append(mat); n += 1
    return n

def reskin_painted(cid, arm, H):
    torso_img, torso_ao = paint_torso(cid).finish(cid + "_torso")
    face_img, face_ao = paint_face(cid).finish(cid + "_face")
    torso_mat = painted_material("SP25_%s_TorsoPaint" % cid, torso_img, torso_ao,
                                 rough=0.62 if cid == "gordon" else 0.85,
                                 metal=0.15 if cid == "gordon" else 0.0)
    face_mat = painted_material("SP25_%s_FacePaint" % cid, face_img, face_ao, rough=0.62)
    base_mat = solid("SP25_%s_Base" % cid, BASECOL[cid], 0.85)
    skin_mat = solid("SP25_%s_Skin" % cid, SKIN[cid], 0.62)
    total = 0
    for ob in list(bpy.data.objects):
        if ob.type != "MESH":
            continue
        if "casualsuit" in ob.name:
            total += paint_assign(ob, arm, torso_mat, base_mat, lambda x, y, z: True)
        elif ".body" in ob.name:
            if cid == "barney_dino":
                total += paint_assign(ob, arm, face_mat, base_mat,
                                      lambda x, y, z: z > 1.40 and abs(x) < 0.20)
            else:
                total += paint_assign(ob, arm, face_mat, skin_mat,
                                      lambda x, y, z: z > 1.40 and abs(x) < 0.145)
                # arm / hand region materials wrap the shell
                if cid == "gman":
                    suit = solid("SP25_GManSuit", BASECOL[cid], 0.82)
                    cuff = solid("SP25_Cuff", (0.88, 0.88, 0.86), 0.9)
                    region_assign(ob, arm, [
                        (cuff, lambda x, y, z: 0.475 < abs(x) < 0.525 and 1.00 < z < 1.14),
                        (suit, lambda x, y, z: abs(x) > 0.185 and 1.10 < z < 1.54)])
                elif cid == "headcrab_zombie":
                    coat = solid("SP25_LabCoat", (0.66, 0.62, 0.52), 0.95)
                    region_assign(ob, arm, [
                        (coat, lambda x, y, z: abs(x) > 0.185 and 1.08 < z < 1.50)])
                elif cid in ("gordon", "barney_calhoun"):
                    glove = solid("SP25_Glove_%s" % cid,
                                  (0.14, 0.15, 0.16) if cid == "gordon" else (0.05, 0.05, 0.06), 0.8)
                    region_assign(ob, arm, [
                        (glove, lambda x, y, z: abs(x) > 0.495 and z < 1.12)])
    assign_all(["short02"], solid("SP25_Hair_%s" % cid, HAIR[cid], 0.7))
    assign_all(["eyebrow"], solid("SP25_Brow_%s" % cid, HAIR[cid], 0.85))
    assign_all(["shoes01", "shoes02"], solid("SP25_Shoes_%s" % cid, (0.06, 0.06, 0.07), 0.55))
    assign_all(["DutyGear"], solid("SP25_Gear", (0.07, 0.07, 0.08), 0.85))
    assign_all(["BootShafts"], solid("SP25_Boots", (0.06, 0.06, 0.07), 0.6))
    log("%s painted polys=%d (albedo+AO UV)" % (cid, total))

# ---------------- posing / animation / render ----------------
def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == "MESH")

def aim(arm, name, direction):
    from mathutils import Matrix
    pb = arm.pose.bones[name]
    y = Vector(direction).normalized()
    ref = Vector((0, 0, 1)) if abs(y.z) < 0.9 else Vector((0, 1, 0))
    x = ref.cross(y).normalized(); z = x.cross(y).normalized()
    head = pb.head.copy()
    pb.matrix = Matrix(((x.x, y.x, z.x, head.x), (x.y, y.y, z.y, head.y),
                        (x.z, y.z, z.z, head.z), (0, 0, 0, 1)))
    bpy.context.view_layer.update()

def rotate_bone(arm, name, euler_deg):
    from mathutils import Matrix
    pb = arm.pose.bones[name]
    head = pb.head.copy()
    rot = Euler(tuple(math.radians(a) for a in euler_deg)).to_matrix().to_4x4()
    pb.matrix = (Matrix.Translation(head) @ rot @ Matrix.Translation(-head)) @ pb.matrix
    bpy.context.view_layer.update()

def pose_character(cid, arm):
    reset_pose(arm)
    if cid == "gman":
        rotate_bone(arm, "head", (4, 0, 6))
        aim(arm, "upperarm_l", (0.45, -0.25, -0.85)); aim(arm, "lowerarm_l", (0.15, -0.55, -0.80))
    elif cid == "gordon":  # weaponless, empty open hands
        aim(arm, "upperarm_r", (-0.45, -0.20, -0.85)); aim(arm, "lowerarm_r", (-0.15, -0.45, -0.75))
        aim(arm, "upperarm_l", (0.45, -0.20, -0.85)); aim(arm, "lowerarm_l", (0.15, -0.45, -0.75))
        rotate_bone(arm, "spine_03", (0, 0, -8))
    elif cid == "headcrab_zombie":
        rotate_bone(arm, "spine_02", (22, 0, 0)); rotate_bone(arm, "spine_03", (14, 0, 5))
        aim(arm, "upperarm_r", (-0.45, -0.80, -0.35)); aim(arm, "lowerarm_r", (-0.25, -0.90, -0.15))
        aim(arm, "upperarm_l", (0.45, -0.80, -0.35)); aim(arm, "lowerarm_l", (0.25, -0.90, -0.15))
    elif cid == "barney_dino":
        aim(arm, "upperarm_r", (-0.75, -0.15, 0.55)); aim(arm, "lowerarm_r", (-0.35, -0.25, 0.85))
        aim(arm, "upperarm_l", (0.55, -0.25, -0.75)); aim(arm, "lowerarm_l", (0.25, -0.55, -0.65))
        rotate_bone(arm, "head", (0, 0, -6))
    bpy.context.view_layer.update()

def _root_dy(arm, dy):
    pb = arm.pose.bones.get("Root") or arm.pose.bones.get("pelvis")
    if pb:
        pb.location = (0.0, dy, 0.0)
    bpy.context.view_layer.update()

def pose_sprint(arm, phase):
    reset_pose(arm)
    s = math.sin(phase * math.pi / 2.0); c = math.cos(phase * math.pi / 2.0)
    _root_dy(arm, 0.035 * abs(c) - 0.02)
    rotate_bone(arm, "spine_02", (20, 0, 4 * s)); rotate_bone(arm, "spine_03", (8, 0, -5 * s))
    rotate_bone(arm, "head", (-14, 0, 0))
    aim(arm, "thigh_l", (0, -0.95 * s, -0.55 - 0.25 * c)); aim(arm, "calf_l", (0, 0.55 - 0.45 * s, -0.85))
    aim(arm, "foot_l", (0, -0.85, -0.35))
    aim(arm, "thigh_r", (0, 0.95 * s, -0.55 + 0.25 * c)); aim(arm, "calf_r", (0, 0.55 + 0.45 * s, -0.85))
    aim(arm, "foot_r", (0, -0.85, -0.35))
    aim(arm, "upperarm_l", (0.38, 0.75 * s, -0.55)); aim(arm, "lowerarm_l", (0.12, -0.75, 0.55))
    aim(arm, "upperarm_r", (-0.38, -0.75 * s, -0.55)); aim(arm, "lowerarm_r", (-0.12, -0.75, 0.55))
    bpy.context.view_layer.update()

def pose_duck(arm, depth=1.0):
    reset_pose(arm)
    _root_dy(arm, -0.42 * depth)
    rotate_bone(arm, "spine_02", (30 * depth, 0, 0)); rotate_bone(arm, "spine_03", (14 * depth, 0, 0))
    rotate_bone(arm, "head", (-24 * depth, 0, 0))
    for side, sx in (("l", 1), ("r", -1)):
        aim(arm, "thigh_" + side, (sx * 0.18, -0.92, -0.28))
        aim(arm, "calf_" + side, (sx * 0.10, 0.42, -0.90))
        aim(arm, "foot_" + side, (0, -0.95, -0.12))
        aim(arm, "upperarm_" + side, (sx * 0.42, -0.55, -0.65))
        aim(arm, "lowerarm_" + side, (sx * 0.15, -0.85, -0.25))
    bpy.context.view_layer.update()

def pose_jump(arm, stage):
    if stage == 1:
        reset_pose(arm)
        _root_dy(arm, 0.48)
        rotate_bone(arm, "spine_02", (10, 0, 0)); rotate_bone(arm, "head", (-8, 0, 0))
        aim(arm, "thigh_l", (0.12, -0.75, -0.55)); aim(arm, "calf_l", (0.05, 0.65, -0.70))
        aim(arm, "foot_l", (0, -0.6, -0.75))
        aim(arm, "thigh_r", (-0.12, 0.35, -0.90)); aim(arm, "calf_r", (-0.05, 0.85, -0.45))
        aim(arm, "foot_r", (0, -0.5, -0.85))
        aim(arm, "upperarm_l", (0.65, -0.25, 0.70)); aim(arm, "lowerarm_l", (0.35, -0.35, 0.85))
        aim(arm, "upperarm_r", (-0.65, -0.25, 0.70)); aim(arm, "lowerarm_r", (-0.35, -0.35, 0.85))
        bpy.context.view_layer.update()
    else:
        pose_duck(arm, 0.75 if stage == 0 else 0.9)
        aim(arm, "upperarm_l", (0.5, 0.45, -0.65)); aim(arm, "upperarm_r", (-0.5, 0.45, -0.65))
        bpy.context.view_layer.update()

def pose_hit(arm, t=1.0):
    # shot flinch/stagger ~0.3s: torso twist back, head snap, arms guard
    reset_pose(arm)
    _root_dy(arm, -0.05 * t)
    rotate_bone(arm, "spine_02", (-14 * t, 0, 10 * t))
    rotate_bone(arm, "spine_03", (-8 * t, 0, 6 * t))
    rotate_bone(arm, "head", (16 * t, 0, -8 * t))
    aim(arm, "upperarm_l", (0.55, -0.65, -0.35)); aim(arm, "lowerarm_l", (0.25, -0.85, 0.15))
    aim(arm, "upperarm_r", (-0.55, -0.45, -0.55)); aim(arm, "lowerarm_r", (-0.35, -0.75, 0.25))
    aim(arm, "thigh_l", (0.10, 0.25 * t, -0.95)); aim(arm, "calf_l", (0.05, 0.30, -0.92))
    aim(arm, "thigh_r", (-0.10, -0.30 * t, -0.92)); aim(arm, "calf_r", (-0.05, 0.45, -0.85))
    bpy.context.view_layer.update()

def pose_death(arm, stage):
    # GTA Vice City NPC death: stagger -> knees buckle/drop -> collapse down.
    # Corpse despawn ~10s is engine-side (stats corpse_despawn_s=10, VC pop).
    if stage == 0:  # knees
        reset_pose(arm)
        _root_dy(arm, -0.52)
        rotate_bone(arm, "spine_02", (26, 0, 6)); rotate_bone(arm, "spine_03", (16, 0, 4))
        rotate_bone(arm, "head", (30, 0, -10))
        for side, sx in (("l", 1), ("r", -1)):
            aim(arm, "thigh_" + side, (sx * 0.12, 0.15, -0.95))
            aim(arm, "calf_" + side, (sx * 0.08, 0.92, -0.25))
            aim(arm, "foot_" + side, (0, 0.55, -0.80))
            aim(arm, "upperarm_" + side, (sx * 0.45, -0.25, -0.85))
            aim(arm, "lowerarm_" + side, (sx * 0.20, -0.55, -0.65))
        bpy.context.view_layer.update()
    else:  # down on ground
        reset_pose(arm)
        _root_dy(arm, -0.92)
        rotate_bone(arm, "spine_02", (72, 0, 14)); rotate_bone(arm, "spine_03", (24, 0, 8))
        rotate_bone(arm, "head", (38, 0, -22))
        aim(arm, "thigh_l", (0.22, 0.75, -0.45)); aim(arm, "calf_l", (0.15, 0.95, -0.10))
        aim(arm, "foot_l", (0, 0.80, -0.55))
        aim(arm, "thigh_r", (-0.28, 0.55, -0.60)); aim(arm, "calf_r", (-0.18, 0.90, -0.30))
        aim(arm, "foot_r", (0, 0.70, -0.65))
        aim(arm, "upperarm_l", (0.85, 0.25, -0.35)); aim(arm, "lowerarm_l", (0.65, -0.45, -0.35))
        aim(arm, "upperarm_r", (-0.80, -0.55, -0.25)); aim(arm, "lowerarm_r", (-0.45, -0.80, -0.20))
        bpy.context.view_layer.update()

ANIM_DEFS = [
    ("sprint", [(1, lambda a: pose_sprint(a, 0)), (5, lambda a: pose_sprint(a, 1)),
                (9, lambda a: pose_sprint(a, 2)), (13, lambda a: pose_sprint(a, 3)),
                (17, lambda a: pose_sprint(a, 0))]),
    ("duck", [(1, lambda a: pose_duck(a, 0.0)), (7, lambda a: pose_duck(a, 1.0)),
              (15, lambda a: pose_duck(a, 1.0)), (21, lambda a: pose_duck(a, 0.0))]),
    ("jump", [(1, lambda a: pose_jump(a, 0)), (7, lambda a: pose_jump(a, 1)),
              (13, lambda a: pose_jump(a, 1)), (18, lambda a: pose_jump(a, 2)),
              (23, lambda a: pose_duck(a, 0.0))]),
    ("run", [(1, lambda a: pose_sprint(a, 0)), (7, lambda a: pose_sprint(a, 2)),
             (13, lambda a: pose_sprint(a, 0))]),
    ("hit_react", [(1, lambda a: pose_duck(a, 0.0)), (4, lambda a: pose_hit(a, 1.0)),
                   (8, lambda a: pose_hit(a, 0.45)), (12, lambda a: pose_duck(a, 0.0))]),
    # death: hit stagger 0.3s -> knees ~0.8s -> down ~1.6s -> hold; despawn 10s engine-side
    ("death_collapse", [(1, lambda a: pose_hit(a, 1.0)), (10, lambda a: pose_death(a, 0)),
                        (22, lambda a: pose_death(a, 1)), (40, lambda a: pose_death(a, 1))]),
]

def make_animations(cid, arm):
    if not arm.animation_data:
        arm.animation_data_create()
    names = []
    for aname, keys in ANIM_DEFS:
        full = "%s_%s" % (cid, aname)
        act = bpy.data.actions.get(full) or bpy.data.actions.new(full)
        arm.animation_data.action = act
        for frame, fn in keys:
            bpy.context.scene.frame_set(frame)
            fn(arm)
            for pb in arm.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=frame)
                pb.keyframe_insert("location", frame=frame)
        act.use_fake_user = True
        track = arm.animation_data.nla_tracks.new()
        track.name = full
        strip = track.strips.new(full, keys[0][0], act)
        strip.action_frame_start = keys[0][0]; strip.action_frame_end = keys[-1][0]
        track.mute = True
        names.append(full)
    arm.animation_data.action = None
    reset_pose(arm); bpy.context.scene.frame_set(1)
    log("%s animations %s" % (cid, ",".join(names)))
    return names

def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = 16 if FAST else 32
    try:
        sc.eevee.use_gtao = True; sc.eevee.gtao_distance = 0.35
    except Exception:
        pass
    sc.render.resolution_x = 760 if FAST else 900
    sc.render.resolution_y = 760 if FAST else 900
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds[0] if bpy.data.worlds else bpy.data.worlds.new("SPWorld")
    sc.world = world; world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.62, 0.64, 0.68, 1); bg.inputs[1].default_value = 0.72
    for name, typ, loc, energy, rot in [
            ("SPSun", "SUN", (2, -2, 4), 1.9, (math.radians(50), 0, math.radians(35))),
            ("SPFill", "AREA", (-2.5, -2.5, 2.2), 290, (math.radians(70), 0, math.radians(-40))),
            ("SPRim", "AREA", (0, 2.8, 2.4), 390, (math.radians(-60), 0, 0))]:
        if name in bpy.data.objects:
            continue
        ld = bpy.data.lights.new(name, typ); ld.energy = energy
        ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob)
        ob.location = loc; ob.rotation_euler = rot
        if typ == "AREA":
            ld.size = 2.5
    if "SPGround" not in bpy.data.objects:
        b = Builder.__new__(Builder); b.arm = None; b.s = 1.0; b.lz = 0.0
        b.verts = []; b.faces = []
        b.tube((0, 0, -0.02), (0, 0, 0.0), 0.95, 36)
        me = bpy.data.meshes.new("SPGround"); me.from_pydata(b.verts, [], b.faces); me.update()
        ob = bpy.data.objects.new("SPGround", me); sc.collection.objects.link(ob)
        me.materials.append(solid("SP25_Ground", (0.42, 0.44, 0.48), 0.95))
    cam_data = bpy.data.cameras.new("SPCam"); cam = bpy.data.objects.new("SPCam", cam_data)
    sc.collection.objects.link(cam); sc.camera = cam
    return cam

def look(cam, loc, target, ortho=None, lens=50):
    cam.location = loc
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"; cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"; cam.data.lens = lens
    bpy.context.view_layer.update()

def render_views(cid, arm, H):
    cam = setup_render(); sc = bpy.context.scene
    reset_pose(arm)
    views = [("front", (0, -3.6, H / 2), (0, 0, H / 2), H * 1.10),
             ("face", (0, -0.92, H - 0.17), (0, -0.03, H - 0.18), None)]
    if not FAST:
        views += [("back", (0, 3.6, H / 2), (0, 0, H / 2), H * 1.10),
                  ("side", (3.6, 0, H / 2), (0, 0, H / 2), H * 1.10)]
    for name, loc, tgt, ortho in views:
        look(cam, loc, tgt, ortho, 55)
        sc.render.filepath = os.path.join(REND, "%s_%s.png" % (cid, name))
        bpy.ops.render.render(write_still=True)
        log("%s render %s %d" % (cid, name, os.path.getsize(sc.render.filepath)))
    if FAST:
        # anim proof even in FAST: sprint/duck/jump + hit/death knees/down
        for name, fn in (("sprint", lambda: pose_sprint(arm, 1)),
                         ("duck", lambda: pose_duck(arm, 1.0)),
                         ("jump", lambda: pose_jump(arm, 1)),
                         ("hit", lambda: pose_hit(arm, 1.0)),
                         ("death_knees", lambda: pose_death(arm, 0)),
                         ("death_down", lambda: pose_death(arm, 1))):
            fn()
            look(cam, (2.7, -1.7, 1.10), (0, 0, 0.88), None, 50)
            sc.render.filepath = os.path.join(REND, "%s_%s.png" % (cid, name))
            bpy.ops.render.render(write_still=True)
            log("%s render %s %d" % (cid, name, os.path.getsize(sc.render.filepath)))
        reset_pose(arm)
        # LOD proof fronts: toggle collections, render LOD1/LOD2, restore LOD0
        cols = {}
        for tag in ("LOD0", "LOD1", "LOD2"):
            col = bpy.data.collections.get("%s_%s" % (cid, tag))
            cols[tag] = [o for o in col.objects if o.type == "MESH"] if col else []
        for tag in ("LOD1", "LOD2"):
            for t2, objs in cols.items():
                for o in objs:
                    o.hide_viewport = o.hide_render = (t2 != tag)
            look(cam, (0, -3.6, H / 2), (0, 0, H / 2), H * 1.10, 55)
            sc.render.filepath = os.path.join(REND, "%s_%s.png" % (cid, tag.lower()))
            bpy.ops.render.render(write_still=True)
            log("%s render %s %d" % (cid, tag.lower(), os.path.getsize(sc.render.filepath)))
        for t2, objs in cols.items():
            for o in objs:
                o.hide_viewport = o.hide_render = (t2 != "LOD0")
        return
    pose_character(cid, arm)
    look(cam, (1.9, -2.7, 1.35), (0, -0.05, 0.95), None, 50)
    sc.render.filepath = os.path.join(REND, "%s_posed.png" % cid)
    bpy.ops.render.render(write_still=True)
    log("%s render posed %d" % (cid, os.path.getsize(sc.render.filepath)))
    for name, fn in (("sprint", lambda: pose_sprint(arm, 1)),
                     ("duck", lambda: pose_duck(arm, 1.0)),
                     ("jump", lambda: pose_jump(arm, 1)),
                     ("run", lambda: pose_sprint(arm, 2)),
                     ("hit", lambda: pose_hit(arm, 1.0)),
                     ("death_knees", lambda: pose_death(arm, 0)),
                     ("death_down", lambda: pose_death(arm, 1))):
        fn()
        look(cam, (2.7, -1.7, 1.10), (0, 0, 0.88), None, 50)
        sc.render.filepath = os.path.join(REND, "%s_%s.png" % (cid, name))
        bpy.ops.render.render(write_still=True)
        log("%s render %s %d" % (cid, name, os.path.getsize(sc.render.filepath)))
    reset_pose(arm)

def export_pair(arm, meshes, stem):
    keep = {arm.name} | {o.name for o in meshes}
    prev_hide = {}
    for o in bpy.data.objects:
        prev_hide[o.name] = (o.hide_viewport, o.hide_render)
        o.select_set(False)
        if o.name in keep:
            o.hide_viewport = False; o.hide_render = False; o.select_set(True)
        else:
            o.hide_viewport = True
    bpy.context.view_layer.objects.active = arm
    fbx = os.path.join(OUT, stem + ".fbx"); glb = os.path.join(OUT, stem + ".glb")
    # Text-editor context lacks selected_objects; use_selection=False
    # makes FBX use view_layer.objects + use_visible instead.
    try:
        bpy.ops.export_scene.fbx(filepath=fbx, use_selection=False, use_visible=True,
            apply_unit_scale=True, bake_space_transform=False,
            object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
            bake_anim=True, bake_anim_use_all_actions=True,
            bake_anim_use_nla_strips=True)
        pass  # GLB exporter crashes Blender 4.5.10 on this mesh; FBX is master, GLB v41
    finally:
        for o in bpy.data.objects:
            if o.name in prev_hide:
                o.hide_viewport, o.hide_render = prev_hide[o.name]
    log("export %s fbx=%d glb=SKIPPED_CRASH" % (stem, os.path.getsize(fbx)))

ESS2 = ("Glasses", "HeadcrabDome", "HelmetDome", "Belly", "Snout", "Eyes", "Tail", "PearBody", "PlushLeg", "SuitSleeve", "ShirtSleeve", "CoatSleeve", "TrouserCuff", "Claws",
        "Briefcase", "ShoulderGuard", "Backpack", "Radio", "Mouth", "HairShell", "TeethEdge", "Iris", "Sclera", "CrabMouth")
SKIP1 = ("BriefcaseClasps", "Nostrils", "HeadcrabRings", "Pupil", "Tongue", "Glints", "GreyTemples")

def process(cid):
    base, H = CHARS[cid]
    src = os.path.join(SRC, base + ".blend")
    log("=== %s load base %s" % (cid, src))
    bpy.ops.wm.open_mainfile(filepath=src)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    arm.name = "SK_%s_Rig" % cid
    reset_pose(arm)
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            for m in ob.modifiers:
                if m.type == "ARMATURE":
                    m.use_deform_preserve_volume = True
    removed = 0
    for ob in list(bpy.data.objects):
        if ob.type == "MESH" and any(s in ob.name for s in REMOVE[cid]):
            bpy.data.objects.remove(ob, do_unlink=True); removed += 1
    log("%s removed %d accessory objects" % (cid, removed))
    cols = {}
    for tag in ("LOD0", "LOD1", "LOD2"):
        col = bpy.data.collections.get("%s_%s" % (base, tag))
        if col:
            col.name = "%s_%s" % (cid, tag); cols[tag] = col
    for ob in bpy.data.objects:
        if base in ob.name:
            ob.name = ob.name.replace(base, cid)
    # continuous welded shells: weld base meshes before painting
    for ob in list(bpy.data.objects):
        if ob.type == "MESH" and (".body" in ob.name or "casualsuit" in ob.name):
            weld_shell(ob)
    body_edits(cid, arm, H)
    reskin_painted(cid, arm, H)
    for detail, tag in enumerate(("LOD0", "LOD1", "LOD2")):
        for builder, mat, bone, suffix in additions(cid, arm, H, detail):
            if tag == "LOD2" and not any(suffix.startswith(e) for e in ESS2):
                continue
            if tag == "LOD1" and any(suffix.startswith(e) for e in SKIP1):
                continue
            name = "SP_%s_%s%s" % (cid, suffix, "" if tag == "LOD0" else "_" + tag)
            ob = builder.build(name, mat, bone, cols[tag])
            weld_shell(ob)
    lod = {tag: [o for o in cols[tag].objects if o.type == "MESH"] for tag in cols}
    for tag, cap in (("LOD0", 10950), ("LOD1", 4950), ("LOD2", 2180)):
        for _pass in range(4):
            cur = tris(lod[tag])
            if cur <= cap:
                break
            cands = [o for o in lod[tag] if o.name.startswith("SP_")]
            tot = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in cands)
            if tot <= 0:
                break
            ratio = max(0.30, min(0.95, 1.0 - (cur - cap) / max(tot, 1)))
            for o in sorted(cands, key=lambda o: -sum(len(p.vertices) - 2 for p in o.data.polygons)):
                if tris(lod[tag]) <= cap:
                    break
                if sum(len(p.vertices) - 2 for p in o.data.polygons) < 80:
                    continue
                mod = o.modifiers.new("Decimate", "DECIMATE"); mod.ratio = ratio
                apply_modifier(o, mod)
            log("%s decimate %s tris=%d cap=%d" % (cid, tag, tris(lod[tag]), cap))
    if FAST:
        for tag in ("LOD1", "LOD2"):
            for o in lod[tag]:
                o.hide_viewport = True; o.hide_render = True
        stats = {"base": base, "height_m": H, "bones": len(arm.data.bones),
                 "lod0_tris": tris(lod["LOD0"]), "lod1_tris": tris(lod["LOD1"]),
                 "lod2_tris": tris(lod["LOD2"]), "fast": True, "version": "specials-" + VER,
                 "uv_painted_albedo_ao_2048": True, "corpse_despawn_s": 10,
                 "despawn_style": "GTA Vice City NPC pop ~10s after death (engine-side)"}
        for tag, lo, hi in (("lod0", 7500, 11000), ("lod1", 3800, 5000), ("lod2", 1600, 2200)):
            stats[tag + "_in_spec"] = bool(lo <= stats[tag + "_tris"] <= hi)
        log("%s FAST tris L0=%d L1=%d L2=%d bones=%d" % (cid, stats["lod0_tris"],
            stats["lod1_tris"], stats["lod2_tris"], stats["bones"]))
        stats["animations"] = make_animations(cid, arm)
        render_views(cid, arm, H)
        # save blend even FAST so LODs/anims inspectable
        blend_p = os.path.join(OUT, cid + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_p)
        stats["blend_bytes"] = os.path.getsize(blend_p)
        log("=== %s FAST DONE" % cid)
        return stats
    for tag, cap in (("LOD0", 10950), ("LOD1", 4950), ("LOD2", 2180)):
        for _pass in range(4):
            cur = tris(lod[tag])
            if cur <= cap:
                break
            cands = [o for o in lod[tag] if o.name.startswith("SP_")]
            tot = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in cands)
            if tot <= 0:
                break
            ratio = max(0.35, min(0.95, 1.0 - (cur - cap) / max(tot, 1)))
            for o in sorted(cands, key=lambda o: -sum(len(p.vertices) - 2 for p in o.data.polygons)):
                if tris(lod[tag]) <= cap:
                    break
                if sum(len(p.vertices) - 2 for p in o.data.polygons) < 80:
                    continue
                mod = o.modifiers.new("Decimate", "DECIMATE"); mod.ratio = ratio
                apply_modifier(o, mod)
                log("%s %s decimate %s ratio=%.2f tris=%d" % (cid, tag, o.name, ratio, tris(lod[tag])))
    for tag in ("LOD1", "LOD2"):
        for o in lod[tag]:
            o.hide_viewport = True; o.hide_render = True
    for o in lod["LOD0"]:
        o.hide_viewport = False; o.hide_render = False
    stats = {"base": base, "height_m": H, "bones": len(arm.data.bones),
             "lod0_tris": tris(lod["LOD0"]), "lod1_tris": tris(lod["LOD1"]),
             "lod2_tris": tris(lod["LOD2"]), "uv_painted_albedo_ao_2048": True, "corpse_despawn_s": 10,
             "version": "specials-" + VER}
    log("%s tris L0=%d L1=%d L2=%d bones=%d" % (cid, stats["lod0_tris"],
        stats["lod1_tris"], stats["lod2_tris"], stats["bones"]))
    for tag, lo, hi in (("lod0", 7500, 11000), ("lod1", 3800, 5000), ("lod2", 1600, 2200)):
        stats[tag + "_in_spec"] = bool(lo <= stats[tag + "_tris"] <= hi)
    stats["animations"] = make_animations(cid, arm)
    blend_p = os.path.join(OUT, cid + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_p)
    stats["blend_bytes"] = os.path.getsize(blend_p)
    for tag in ("LOD0", "LOD1", "LOD2"):
        export_pair(arm, lod[tag], "%s_%s" % (cid, tag))
        for o in lod["LOD1"] + lod["LOD2"]:
            o.hide_viewport = True; o.hide_render = True
        for o in lod["LOD0"]:
            o.hide_viewport = False; o.hide_render = False
    export_pair(arm, lod["LOD0"], cid)
    render_views(cid, arm, H)
    log("=== %s DONE" % cid)
    return stats

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(REND, exist_ok=True); os.makedirs(TEXD, exist_ok=True)
    with open(LOGP, "w", encoding="utf-8") as f:
        f.write("")
    log("SPECIALS %s ABOVE9-HL2 START fast=%s order=%s" % (VER, FAST, ORDER))
    stats = {}
    sp = os.path.join(OUT, "specials_stats.json")
    if os.path.exists(sp):
        try:
            stats = json.load(open(sp))
        except Exception:
            stats = {}
    for cid in ORDER:
        try:
            stats[cid] = process(cid)
        except Exception:
            log("ERROR %s\n%s" % (cid, traceback.format_exc())); raise
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)
    log("SPECIALS %s %sCOMPLETE" % (VER, "FAST " if FAST else ""))

if bpy.app.background:
    main()
else:
    log("SPECIALS %s GUI visible; building in this Blender window" % VER)
    main()
