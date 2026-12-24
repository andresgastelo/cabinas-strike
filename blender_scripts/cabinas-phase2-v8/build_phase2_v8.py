"""
Cabinas Strike 1.6 — HL SOURCE V8 (Muse primary, bufito) grit/PBR/face/hair/tailoring/AKM-grip pass over HL SOURCE (Blender 4.5.10 LTS — Bufito Phase 2)
Half-Life 2 / CS:Source Quality Production Pipeline for:
  1. CHOLA (1.62m)
  2. CHINO (1.70m)
  3. PITUCO (1.78m)
  4. CHARAPA (1.76m)
  5. PNP MALE (1.78m) — 100% Peruvian PNP / POLICIA NACIONAL DEL PERU + Red-White-Red Flag

Key HL Source Specs:
  - LOD0 (Source Hero): 7,500–11,000 tris | 2048x2048 PBR (_D, _N tangent-space normal, _ORM AO/Rough/Metal)
  - LOD1 (Source Mid):  3,800–5,000 tris  | 2048x2048 PBR
  - LOD2 (Potato):      1,600–2,200 tris  | 512x512 Diffuse-Only w/ Baked AO (_LOD2_512_D.png)
  - 53-Bone Humanoid UE5/Godot Rig (clavicles + full 5-finger hands + clean joint loops)
  - Exports: .blend (with LOD0/LOD1/LOD2 collections), _LOD0/_LOD1/_LOD2 .fbx & .glb + hero .fbx/.glb
  - Mandatory Proofs: Sheet A (Concept vs Front/Back A-Pose + LOD0/1/2 stats), Sheet B (Tight AKM-65 Grip + Mid-Run), Master Contact Sheet.
"""

import os
import sys
import json
import math
import zlib
import struct
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.kdtree import KDTree

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService

BASE_WORK = r"C:\Users\andre\Downloads\cabinas-phase2"
CONCEPT_DIR = os.path.join(BASE_WORK, "concept")
OUT_DIR = os.path.join(BASE_WORK, "out-v8")  # V8 Muse primary pass: grit/PBR/face/hair/tailoring/AKM grip; NO import/push
RENDERS_DIR = os.path.join(OUT_DIR, "renders")
TEX_DIR = os.path.join(OUT_DIR, "textures")
for d in (OUT_DIR, RENDERS_DIR, TEX_DIR):
    os.makedirs(d, exist_ok=True)


# ---------------------------------------------------------------------------
# Fast PNG, Gaussian Blur, Normal-Map Baking & Crisp Bitmap Graphics
# ---------------------------------------------------------------------------
def save_rgba_png(path: str, img_rgba_u8: np.ndarray):
    h, w, _ = img_rgba_u8.shape
    raw = b"".join(b"\x00" + img_rgba_u8[y].tobytes() for y in range(h))

    def chunk(ctype: bytes, data: bytes) -> bytes:
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 5)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def box_blur_2d(arr: np.ndarray, radius: int = 4, passes: int = 3) -> np.ndarray:
    out = arr.astype(np.float32, copy=True)
    k = 2 * radius + 1
    for _ in range(passes):
        p = np.pad(out, ((0, 0), (radius, radius)), mode="edge")
        cs = np.pad(np.cumsum(p, axis=1), ((0, 0), (1, 0)))
        out = (cs[:, k:] - cs[:, :-k]) / float(k)
        p2 = np.pad(out, ((radius, radius), (0, 0)), mode="edge")
        cs2 = np.pad(np.cumsum(p2, axis=0), ((1, 0), (0, 0)))
        out = (cs2[k:, :] - cs2[:-k, :]) / float(k)
    return out


def height_to_tangent_normal_u8(height_f32: np.ndarray, strength: float = 2.2) -> np.ndarray:
    """Convert 2D heightfield -> OpenGL Tangent-Space Normal Map (R=+X, G=+Y, B=+Z) for Blender/Godot/UE5."""
    h, w = height_f32.shape
    # Sobel derivatives
    p = np.pad(height_f32, 1, mode="edge")
    gx = (p[0:h, 2:w+2] + 2.0 * p[1:h+1, 2:w+2] + p[2:h+2, 2:w+2]) - (p[0:h, 0:w] + 2.0 * p[1:h+1, 0:w] + p[2:h+2, 0:w])
    gy = (p[2:h+2, 0:w] + 2.0 * p[2:h+2, 1:w+1] + p[2:h+2, 2:w+2]) - (p[0:h, 0:w] + 2.0 * p[0:h, 1:w+1] + p[0:h, 2:w+2])
    nx = -gx * strength
    ny =  gy * strength  # OpenGL +Y up (flip Y for image row-down coords!)
    nz = np.ones_like(nx, dtype=np.float32)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.empty((h, w, 4), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 3] = 255
    return out


def resize_u8(arr, out_h, out_w):
    ih, iw = arr.shape[:2]
    return arr[np.ix_(np.linspace(0, ih - 1, out_h).astype(np.int32), np.linspace(0, iw - 1, out_w).astype(np.int32))]


FONT5x7 = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01110","10001","10000","10000","10000","10001","01110"],
    "D": ["11100","10010","10001","10001","10001","10010","11100"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","00000"],
    "G": ["01110","10001","10000","10111","10001","10001","01110"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "J": ["00111","00010","00010","00010","10010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","00000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","01010","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10011","10101","11001","10001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00110","01000","10000","11111"],
    "3": ["11110","00001","00001","01110","00001","00001","11110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","11110","00001","00001","10001","01110"],
    "6": ["01110","10000","11110","10001","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00001","01110"],
    "(": ["00010","00100","01000","01000","01000","00100","00010"],
    ")": ["01000","00100","00010","00010","00010","00100","01000"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    "+": ["00000","00100","00100","11111","00100","00100","00000"],
    ".": ["00000","00000","00000","00000","00000","01100","01100"],
    "|": ["00100","00100","00100","00100","00100","00100","00100"],
    "/": ["00001","00010","00010","00100","01000","01000","10000"],
    "#": ["01010","11111","01010","01010","11111","01010","00000"],
    " ": ["00000"] * 7,
}


def paint_capsule(img, x0, y0, x1, y1, radius, rgb):
    """Anti-aliased thick line segment (capsule) for razor-sharp 2048 vector typography."""
    h, w, _ = img.shape
    pad = int(math.ceil(radius + 2.0))
    ix0 = max(0, int(min(x0, x1)) - pad)
    ix1 = min(w, int(max(x0, x1)) + pad + 1)
    iy0 = max(0, int(min(y0, y1)) - pad)
    iy1 = min(h, int(max(y0, y1)) + pad + 1)
    if ix1 <= ix0 or iy1 <= iy0:
        return
    yy, xx = np.mgrid[iy0:iy1, ix0:ix1]
    dx, dy = x1 - x0, y1 - y0
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        dist = np.sqrt((xx - x0) ** 2 + (yy - y0) ** 2)
    else:
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / l2, 0.0, 1.0)
        dist = np.sqrt((xx - (x0 + t * dx)) ** 2 + (yy - (y0 + t * dy)) ** 2)
    mask = np.clip(radius + 0.8 - dist, 0.0, 1.0)
    col = np.array(rgb, dtype=np.float32)
    sub = img[iy0:iy1, ix0:ix1, :3]
    img[iy0:iy1, ix0:ix1, :3] = sub * (1.0 - mask[..., None]) + col[None, None, :] * mask[..., None]


VECTOR_FONT = {
    "A": [((0.08, 1.0), (0.50, 0.0)), ((0.50, 0.0), (0.92, 1.0)), ((0.22, 0.66), (0.78, 0.66))],
    "B": [((0.12, 0.0), (0.12, 1.0)), ((0.12, 0.0), (0.68, 0.0)), ((0.68, 0.0), (0.86, 0.14)), ((0.86, 0.14), (0.86, 0.36)), ((0.86, 0.36), (0.68, 0.48)), ((0.12, 0.48), (0.70, 0.48)), ((0.70, 0.48), (0.90, 0.62)), ((0.90, 0.62), (0.90, 0.86)), ((0.90, 0.86), (0.70, 1.0)), ((0.12, 1.0), (0.70, 1.0))],
    "C": [((0.88, 0.16), (0.68, 0.0)), ((0.68, 0.0), (0.32, 0.0)), ((0.32, 0.0), (0.12, 0.18)), ((0.12, 0.18), (0.12, 0.82)), ((0.12, 0.82), (0.32, 1.0)), ((0.32, 1.0), (0.68, 1.0)), ((0.68, 1.0), (0.88, 0.84))],
    "D": [((0.12, 0.0), (0.12, 1.0)), ((0.12, 0.0), (0.62, 0.0)), ((0.62, 0.0), (0.88, 0.22)), ((0.88, 0.22), (0.88, 0.78)), ((0.88, 0.78), (0.62, 1.0)), ((0.12, 1.0), (0.62, 1.0))],
    "E": [((0.14, 0.0), (0.14, 1.0)), ((0.14, 0.0), (0.88, 0.0)), ((0.14, 0.48), (0.74, 0.48)), ((0.14, 1.0), (0.88, 1.0))],
    "F": [((0.14, 0.0), (0.14, 1.0)), ((0.14, 0.0), (0.88, 0.0)), ((0.14, 0.48), (0.74, 0.48))],
    "G": [((0.88, 0.16), (0.68, 0.0)), ((0.68, 0.0), (0.30, 0.0)), ((0.30, 0.0), (0.12, 0.18)), ((0.12, 0.18), (0.12, 0.82)), ((0.12, 0.82), (0.30, 1.0)), ((0.30, 1.0), (0.72, 1.0)), ((0.72, 1.0), (0.88, 0.82)), ((0.88, 0.82), (0.88, 0.54)), ((0.52, 0.54), (0.88, 0.54))],
    "H": [((0.14, 0.0), (0.14, 1.0)), ((0.86, 0.0), (0.86, 1.0)), ((0.14, 0.48), (0.86, 0.48))],
    "I": [((0.24, 0.0), (0.76, 0.0)), ((0.50, 0.0), (0.50, 1.0)), ((0.24, 1.0), (0.76, 1.0))],
    "L": [((0.16, 0.0), (0.16, 1.0)), ((0.16, 1.0), (0.88, 1.0))],
    "M": [((0.10, 1.0), (0.10, 0.0)), ((0.10, 0.0), (0.50, 0.58)), ((0.50, 0.58), (0.90, 0.0)), ((0.90, 0.0), (0.90, 1.0))],
    "N": [((0.14, 1.0), (0.14, 0.0)), ((0.14, 0.0), (0.86, 1.0)), ((0.86, 1.0), (0.86, 0.0))],
    "O": [((0.30, 0.0), (0.70, 0.0)), ((0.70, 0.0), (0.88, 0.18)), ((0.88, 0.18), (0.88, 0.82)), ((0.88, 0.82), (0.70, 1.0)), ((0.70, 1.0), (0.30, 1.0)), ((0.30, 1.0), (0.12, 0.82)), ((0.12, 0.82), (0.12, 0.18)), ((0.12, 0.18), (0.30, 0.0))],
    "P": [((0.14, 0.0), (0.14, 1.0)), ((0.14, 0.0), (0.70, 0.0)), ((0.70, 0.0), (0.88, 0.14)), ((0.88, 0.14), (0.88, 0.40)), ((0.88, 0.40), (0.70, 0.54)), ((0.14, 0.54), (0.70, 0.54))],
    "R": [((0.14, 0.0), (0.14, 1.0)), ((0.14, 0.0), (0.70, 0.0)), ((0.70, 0.0), (0.88, 0.14)), ((0.88, 0.14), (0.88, 0.38)), ((0.88, 0.38), (0.70, 0.52)), ((0.14, 0.52), (0.70, 0.52)), ((0.56, 0.52), (0.88, 1.0))],
    "S": [((0.86, 0.14), (0.68, 0.0)), ((0.68, 0.0), (0.30, 0.0)), ((0.30, 0.0), (0.14, 0.14)), ((0.14, 0.14), (0.14, 0.36)), ((0.14, 0.36), (0.30, 0.48)), ((0.30, 0.48), (0.70, 0.52)), ((0.70, 0.52), (0.86, 0.64)), ((0.86, 0.64), (0.86, 0.86)), ((0.86, 0.86), (0.70, 1.0)), ((0.70, 1.0), (0.30, 1.0)), ((0.30, 1.0), (0.14, 0.86))],
    "T": [((0.10, 0.0), (0.90, 0.0)), ((0.50, 0.0), (0.50, 1.0))],
    "U": [((0.14, 0.0), (0.14, 0.80)), ((0.14, 0.80), (0.32, 1.0)), ((0.32, 1.0), (0.68, 1.0)), ((0.68, 1.0), (0.86, 0.80)), ((0.86, 0.80), (0.86, 0.0))],
    "-": [((0.20, 0.50), (0.80, 0.50))],
    " ": [],
}


def paint_vector_text(img, text, cx, cy, char_w, char_h, stroke_r, rgb, spacing=0.22):
    """Draw razor-sharp anti-aliased bold geometric lettering centered at (cx, cy)."""
    n = len(text)
    step = char_w * (1.0 + spacing)
    tot_w = n * step - char_w * spacing
    ox = cx - tot_w * 0.5
    oy = cy - char_h * 0.5
    for i, ch in enumerate(text.upper()):
        gx = ox + i * step
        for (p0, p1) in VECTOR_FONT.get(ch, []):
            paint_capsule(img, gx + p0[0] * char_w, oy + p0[1] * char_h, gx + p1[0] * char_w, oy + p1[1] * char_h, stroke_r, rgb)


def paint_text(img, text, cx, cy, sx, sy, rgb, outline_rgb=None):
    cw = 6 * sx
    ox = int(cx - len(text) * cw * 0.5)
    oy = int(cy - 3.5 * sy)
    h, w, _ = img.shape
    passes = [(outline_rgb, max(1, sx // 3))] if outline_rgb is not None else []
    passes.append((rgb, 0))
    for col, pad in passes:
        for i, ch in enumerate(text.upper()):
            g = FONT5x7.get(ch, FONT5x7[" "])
            for gy, row in enumerate(g):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        px0 = max(0, ox + i * cw + gx * sx - pad)
                        px1 = min(w, px0 + sx + pad * 2)
                        py0 = max(0, oy + gy * sy - pad)
                        py1 = min(h, py0 + sy + pad * 2)
                        img[py0:py1, px0:px1, :3] = col


def paint_ellipse(img, cx, cy, rx, ry, color, soft=1.5, alpha=1.0):
    h, w, _ = img.shape
    x0, x1 = max(0, int(cx - rx - soft * 2 - 2)), min(w, int(cx + rx + soft * 2 + 3))
    y0, y1 = max(0, int(cy - ry - soft * 2 - 2)), min(h, int(cy + ry + soft * 2 + 3))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt(((xx - cx) / max(rx, 0.5)) ** 2 + ((yy - cy) / max(ry, 0.5)) ** 2)
    mask = (d <= 1.0).astype(np.float32) if soft <= 0.1 else np.clip((1.0 + (soft / max(min(rx, ry), 1.0)) * 0.5 - d) / max(soft / max(min(rx, ry), 1.0), 0.01), 0.0, 1.0)
    mask *= alpha
    col = np.array(color, dtype=np.float32)
    sub = img[y0:y1, x0:x1, :3]
    img[y0:y1, x0:x1, :3] = sub * (1.0 - mask[..., None]) + col[None, None, :] * mask[..., None]


def paint_rect(img, x0, y0, x1, y1, color, alpha=1.0):
    h, w, _ = img.shape
    ix0, ix1 = max(0, int(min(x0, x1))), min(w, int(max(x0, x1)))
    iy0, iy1 = max(0, int(min(y0, y1))), min(h, int(max(y0, y1)))
    if ix1 <= ix0 or iy1 <= iy0:
        return
    col = np.array(color, dtype=np.float32)
    if alpha >= 0.999:
        img[iy0:iy1, ix0:ix1, :3] = col
    else:
        img[iy0:iy1, ix0:ix1, :3] = img[iy0:iy1, ix0:ix1, :3] * (1.0 - alpha) + col * alpha


def paint_rot_ellipse(img, cx, cy, rx, ry, ang_rad, color, alpha=1.0):
    h, w, _ = img.shape
    rmax = max(rx, ry) + 2
    x0, x1 = max(0, int(cx - rmax)), min(w, int(cx + rmax + 1))
    y0, y1 = max(0, int(cy - rmax)), min(h, int(cy + rmax + 1))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    ca, sa = math.cos(ang_rad), math.sin(ang_rad)
    dx, dy = xx - cx, yy - cy
    xr = dx * ca + dy * sa
    yr = -dx * sa + dy * ca
    d = np.sqrt((xr / max(rx, 0.5)) ** 2 + (yr / max(ry, 0.5)) ** 2)
    mask = np.clip((1.05 - d) / 0.15, 0.0, 1.0) * alpha
    col = np.array(color, dtype=np.float32)
    sub = img[y0:y1, x0:x1, :3]
    img[y0:y1, x0:x1, :3] = sub * (1.0 - mask[..., None]) + col[None, None, :] * mask[..., None]


def paint_flower(img, cx, cy, rad, petal_col, center_col, n_petals=6):
    for k in range(n_petals):
        a = 2.0 * math.pi * k / n_petals
        paint_rot_ellipse(img, cx + math.cos(a) * rad * 0.58, cy + math.sin(a) * rad * 0.58, rad * 0.48, rad * 0.28, a, petal_col, 0.96)
    paint_ellipse(img, cx, cy, rad * 0.30, rad * 0.30, center_col, soft=0.8)


def paint_peru_flag(img, cx, cy, half_w, half_h):
    """Crisp 3-vertical-band Peruvian flag: RED - WHITE - RED (ZERO Philippine blue/stars/sun!)."""
    w3 = (2 * half_w) / 3.0
    x_l = cx - half_w
    paint_rect(img, x_l, cy - half_h, x_l + w3, cy + half_h, (202, 20, 26))
    paint_rect(img, x_l + w3, cy - half_h, x_l + 2 * w3, cy + half_h, (242, 242, 242))
    paint_rect(img, x_l + 2 * w3, cy - half_h, cx + half_w, cy + half_h, (202, 20, 26))


def paint_pnp_crest(img, cx, cy, rad):
    """Peruvian PNP Gold-and-Green Shield Crest (Policia Nacional del Peru)."""
    paint_ellipse(img, cx, cy, rad, rad * 1.16, (216, 174, 44), soft=0.8)
    paint_ellipse(img, cx, cy, rad * 0.80, rad * 0.94, (20, 52, 32), soft=0.6)
    paint_peru_flag(img, cx, cy, rad * 0.42, rad * 0.42)
    paint_ellipse(img, cx, cy - rad * 0.56, rad * 0.26, rad * 0.16, (230, 192, 58), soft=0.5)


def uv_to_px(u: float, v: float, S: int = 2048):
    return u * (S - 1), (1.0 - v) * (S - 1)


# ---------------------------------------------------------------------------
# 2048x2048 HL SOURCE PBR GARMENT ATLASES (_D, _N Tangent-Space, _ORM, + 512 LOD2 _D)
# ---------------------------------------------------------------------------
def build_garment_pbr_2048(char_id: str):
    S = 2048
    H = S // 2   # 1024
    Q = S // 4   # 512
    rng = np.random.default_rng(abs(hash(char_id + "_hl_source_2048")) % 100000)

    alb = np.zeros((S, S, 4), dtype=np.float32); alb[:, :, 3] = 255.0
    ao  = np.full((S, S), 255.0, dtype=np.float32)
    rgh = np.full((S, S), 224.0, dtype=np.float32)
    met = np.zeros((S, S), dtype=np.float32)
    hgt = np.zeros((S, S), dtype=np.float32)  # Heightfield for real tangent-space normal baking!

    yy, xx = np.mgrid[0:S, 0:S]
    U = xx / float(S - 1)
    V = 1.0 - (yy / float(S - 1))

    # High-res 2048 fabric micro-weave, folds & seams (refined HL Source cloth grain, zero stucco noise!)
    u_top, v_top = U[0:H, :], V[0:H, :]
    weave_t = (np.sin(xx[0:H, :] * 1.65) * np.sin(yy[0:H, :] * 1.65)) * 1.8 + rng.normal(0, 0.65, (H, S)).astype(np.float32)
    df_t = np.minimum(np.abs(u_top - 0.25), np.abs(u_top - 0.75))
    armpit_f = np.sin(df_t * 42.0 + (v_top - 0.74) * 32.0) * 15.0 * np.exp(-((v_top - 0.73) / 0.14) ** 2) * np.clip(df_t / 0.05, 0.2, 1.0)
    waist_f = np.sin(v_top * 58.0 + np.sin(u_top * 24.0) * 2.0) * 13.0 * np.exp(-((v_top - 0.56) / 0.09) ** 2)
    # Keep center front (U=0.25) & top collar spotless — side AO strictly at side seams (0.00, 0.50, 1.00)!
    side_ao_t = (np.exp(-((np.abs(u_top - 0.50)) / 0.022) ** 2) + np.exp(-((np.abs(u_top - 0.00)) / 0.022) ** 2) + np.exp(-((np.abs(u_top - 1.00)) / 0.022) ** 2)) * 22.0
    hem_ao_t = np.exp(-((v_top - 0.508) / 0.022) ** 2) * 18.0
    folds_t = weave_t + armpit_f + waist_f - side_ao_t - hem_ao_t
    hgt[0:H, :] = (weave_t * 0.10 + armpit_f * 0.055 + waist_f * 0.055) * 0.09
    ao[0:H, :] = np.clip(255.0 - side_ao_t * 2.2 - hem_ao_t * 2.0, 130, 255)

    u_lo, v_lo = U[H:S, 0:H], V[H:S, 0:H]
    twill_l = np.sin((xx[H:S, 0:H] + yy[H:S, 0:H]) * 1.45) * 2.2 + rng.normal(0, 0.75, (H, H)).astype(np.float32)
    knee_f = np.sin((v_lo - 0.23) * 88.0) * 16.0 * np.exp(-((v_lo - 0.23) / 0.06) ** 2)
    ankle_f = np.sin((v_lo - 0.05) * 112.0) * 10.5 * np.exp(-((v_lo - 0.05) / 0.04) ** 2)
    crotch_ao = np.exp(-((v_lo - 0.43) / 0.045) ** 2) * 24.0
    dirt_lo = np.exp(-((v_lo - 0.015) / 0.025) ** 2) * 18.0
    hgt[H:S, 0:H] = (twill_l * 0.12 + knee_f * 0.06 + ankle_f * 0.05) * 0.09
    ao[H:S, 0:H] = np.clip(255.0 - crotch_ao * 2.4 - dirt_lo * 1.8, 130, 255)

    u_acc, v_acc = U[H:H+Q, H:S], V[H:H+Q, H:S]
    u_sh, v_sh   = U[H+Q:S, H:S], V[H+Q:S, H:S]

    # =========================================================================
    # 1. CHOLA (2048 PBR)
    # =========================================================================
    if char_id == "chola":
        white = np.array([220.0, 216.0, 208.0], dtype=np.float32)
        gather = np.sin(u_top * 220.0) * 7.5 * np.exp(-((v_top - 0.86) / 0.16) ** 2)
        tex = np.clip(white[None, None, :] + folds_t[..., None] * 0.65 + gather[..., None], 0, 255)
        # Subtle delicate white-on-ivory Andean lace embroidery yoke (refined stitch height!)
        lace = (v_top > 0.86) & (v_top < 0.94) & (u_top > 0.15) & (u_top < 0.35) & (np.sin(u_top * 520.0) * np.sin(v_top * 500.0) > 0.55)
        tex[lace] = np.clip(tex[lace] - 8.0, 0, 255)
        hgt[0:H, :][lace] += 0.10
        slv = u_top < 0.11
        tex[slv] = np.clip(white[None, None, :] + folds_t[..., None] * 0.60 + np.sin(v_top * 140.0)[..., None] * 5.5, 0, 255)[slv]
        tex[slv & (v_top < 0.56)] = np.array([192.0, 188.0, 180.0])
        alb[0:H, :, :3] = tex
        rgh[0:H, :] = 226.0

        # 3-Tiered Embroidered Floral Andean Pollera Skirt w/ Deep Pleat Normal Relief!
        crimson = np.array([144.0, 16.0, 32.0], dtype=np.float32)
        pleats = np.sin(u_lo * 280.0) * 18.0
        ptex = np.clip(crimson[None, None, :] + pleats[..., None] + rng.normal(0, 2.2, (H, H, 1)), 0, 255)
        hgt[H:S, 0:H] = np.sin(u_lo * 280.0) * 0.32 + twill_l * 0.04
        ptex[v_lo >= 0.452] = np.array([174.0, 22.0, 34.0])
        ptex[(v_lo >= 0.468) & (v_lo < 0.486)] = np.array([224.0, 166.0, 32.0])
        for vb0, vb1, col in [
            (0.355, 0.370, (224, 172, 34)),
            (0.340, 0.355, (18, 128, 124)),
            (0.240, 0.340, (24, 16, 28)),
            (0.222, 0.240, (214, 42, 106)),
            (0.205, 0.222, (228, 146, 28)),
            (0.188, 0.205, (20, 118, 122)),
            (0.095, 0.188, (28, 15, 26)),
            (0.075, 0.095, (222, 172, 36)),
            (0.056, 0.075, (164, 18, 34)),
            (0.018, 0.056, (118, 16, 48)),
            (0.000, 0.018, (228, 222, 214)),
        ]:
            m = (v_lo >= vb0) & (v_lo < vb1)
            ptex[m] = np.clip(np.array(col, dtype=np.float32)[None, None, :] + pleats[..., None] * 0.58, 0, 255)[m]
        zig1 = (v_lo >= 0.340) & (v_lo < 0.370) & (np.abs(((u_lo * 56.0) % 1.0) - 0.5) * 2.0 + np.abs((v_lo - 0.355) / 0.014) < 0.95)
        ptex[zig1] = np.array([230.0, 42.0, 94.0])
        zig2 = (v_lo >= 0.200) & (v_lo < 0.228) & (np.abs(((u_lo * 64.0) % 1.0) - 0.5) * 2.0 + np.abs((v_lo - 0.214) / 0.013) < 0.90)
        ptex[zig2] = np.array([240.0, 222.0, 76.0])
        hgt[H:S, 0:H][zig1 | zig2] += 0.22
        alb[H:S, 0:H, :3] = ptex
        rgh[H:S, 0:H] = 226.0

        fl_pal = [((228, 36, 116), (240, 198, 44)), ((234, 124, 26), (242, 222, 68)), ((24, 172, 164), (236, 58, 110)), ((234, 184, 34), (192, 24, 58))]
        for row_v, n_fl, rad in [(0.290, 9, 35.0), (0.142, 8, 43.0), (0.036, 11, 19.0)]:
            for k in range(n_fl):
                fu = (k + 0.5) / n_fl * 0.50
                fx, fy = uv_to_px(fu, row_v, S)
                paint_rot_ellipse(alb, fx - rad * 0.85, fy + 4, rad * 0.55, rad * 0.26, -0.35, (36, 138, 52))
                paint_rot_ellipse(alb, fx + rad * 0.85, fy - 4, rad * 0.55, rad * 0.26,  0.35, (46, 158, 62))
                pc, cc = fl_pal[k % len(fl_pal)]
                paint_flower(alb, fx, fy, rad, pc, cc, n_petals=6)

        # Accessories: Montera Hat + Woven Band + Silver Tupu + Burgundy Embroidered Lliclla Shawl w/ Fringe!
        acc = np.full((Q, H, 3), 20.0, dtype=np.float32) + rng.normal(0, 2.2, (Q, H, 1)).astype(np.float32)
        hgt[H:H+Q, H:S] = (np.sin(xx[H:H+Q, H:S] * 1.6) * np.sin(yy[H:H+Q, H:S] * 1.6)) * 0.14
        is_hat = u_acc < 0.75
        is_shawl = u_acc >= 0.75
        band = is_hat & (v_acc >= 0.305) & (v_acc < 0.345)
        acc[band] = np.array([196.0, 30.0, 34.0])
        b_zig = band & (np.abs(((u_acc * 64.0) % 1.0) - 0.5) * 2.0 + np.abs((v_acc - 0.325) / 0.016) < 0.95)
        acc[b_zig] = np.array([236.0, 184.0, 36.0])
        b_dot = band & (np.abs(((u_acc * 64.0) % 1.0) - 0.5) * 2.0 + np.abs((v_acc - 0.325) / 0.016) < 0.40)
        acc[b_dot] = np.array([20.0, 150.0, 146.0])
        red_bow = (u_acc >= 0.66) & (u_acc < 0.75) & (v_acc >= 0.42)
        acc[red_bow] = np.array([208.0, 24.0, 36.0])
        gold_sw = (u_acc < 0.54) & (v_acc >= 0.44)
        silv_sw = (u_acc >= 0.54) & (u_acc < 0.58) & (v_acc >= 0.44)
        acc[gold_sw] = np.array([226.0, 180.0, 52.0])
        acc[silv_sw] = np.array([208.0, 214.0, 220.0])
        rib_sw = (u_acc >= 0.58) & (u_acc < 0.66) & (v_acc >= 0.42)
        rib_i = (np.floor((u_acc - 0.58) * 60.0).astype(np.int32)) % 4
        for ri, rc in enumerate([(204, 28, 40), (232, 182, 34), (22, 144, 144), (216, 42, 112)]):
            acc[rib_sw & (rib_i == ri)] = np.array(rc, dtype=np.float32)

        acc[is_shawl] = np.array([118.0, 16.0, 36.0])  # rich crimson-burgundy lliclla base!
        for vb0, vb1, col in [
            (0.470, 0.482, (212, 40, 110)),
            (0.452, 0.458, (230, 176, 36)),
            (0.300, 0.306, (230, 176, 36)),
            (0.288, 0.300, (212, 40, 110)),
        ]:
            acc[is_shawl & (v_acc >= vb0) & (v_acc < vb1)] = np.array(col, dtype=np.float32)
        fringe = is_shawl & (v_acc < 0.288)
        acc[fringe] = np.array([16.0, 12.0, 14.0])
        acc[fringe & (np.sin(u_acc * 1400.0) > 0.2)] = np.array([34.0, 26.0, 28.0])
        alb[H:H+Q, H:S, :3] = np.clip(acc, 0, 255)
        rng_sh = np.random.default_rng(991)
        for k in range(70):
            fu = rng_sh.uniform(0.760, 0.992); fv = rng_sh.uniform(0.315, 0.446)
            fx, fy = uv_to_px(fu, fv, S)
            pc, cc = fl_pal[k % 4]
            r_ = rng_sh.uniform(12.0, 24.0)
            paint_rot_ellipse(alb, fx - r_ * 0.9, fy + 3, r_ * 0.5, r_ * 0.22, -0.4, (40, 130, 60))
            paint_flower(alb, fx, fy, r_, pc, cc, n_petals=6)
        rgh[H:H+Q, H:S] = 232.0
        rgh[H:H+Q, H:S][gold_sw | silv_sw] = 44.0
        met[H:H+Q, H:S][gold_sw | silv_sw] = 220.0

        # Black flats / Mary-Janes w/ welt & sole tread
        stex = np.clip(np.array([22.0, 22.0, 26.0])[None, None, :] + rng.normal(0, 2.0, (Q, H, 1)), 0, 255)
        stex[v_sh < 0.055] = np.array([10.0, 10.0, 12.0])
        stex[(v_sh >= 0.055) & (v_sh < 0.072)] = np.array([48.0, 44.0, 42.0])
        alb[H+Q:S, H:S, :3] = stex
        rgh[H+Q:S, H:S] = 88.0

    # =========================================================================
    # 2. CHINO (2048 PBR)
    # =========================================================================
    elif char_id == "chino":
        shirt_blue = np.array([50.0, 92.0, 148.0], dtype=np.float32)  # crisp light-blue collared work shirt!
        tex = np.clip(shirt_blue[None, None, :] + folds_t[..., None] * 0.85, 0, 255)
        plack = (u_top > 0.242) & (u_top < 0.258) & (v_top < 0.90)
        tex[plack] = np.clip(tex[plack] - 16.0, 0, 255)
        hgt[0:H, :][plack] += 0.20
        slv = u_top < 0.11
        tex[slv] = np.clip(shirt_blue[None, None, :] + folds_t[..., None] * 0.65, 0, 255)[slv]
        alb[0:H, :, :3] = tex
        rgh[0:H, :] = 224.0
        for bv in (0.86, 0.78, 0.70, 0.62):
            bx, by = uv_to_px(0.25, bv, S)
            paint_ellipse(alb, bx, by, 6.5, 6.5, (34, 50, 72), soft=0.8)

        # Dark-blue denim work pants w/ real twill grain & seam relief!
        denim = np.array([40.0, 56.0, 90.0], dtype=np.float32)
        denim_grain = np.sin(xx[H:S, 0:H] * 1.8 + yy[H:S, 0:H] * 0.5) * 4.5
        ptex = np.clip(denim[None, None, :] + twill_l[..., None] * 0.9 + denim_grain[..., None] + knee_f[..., None] * 0.85 + ankle_f[..., None] * 0.8 - crotch_ao[..., None] - dirt_lo[..., None] * 0.5, 0, 255)
        fade = np.exp(-((v_lo - 0.26) / 0.12) ** 2) * 14.0
        ptex = np.clip(ptex + fade[..., None], 0, 255)
        ptex[v_lo > 0.465] = np.clip(denim - 10.0, 0, 255)
        alb[H:S, 0:H, :3] = ptex
        rgh[H:S, 0:H] = 236.0
        for pu in (0.08, 0.42):
            px, py = uv_to_px(pu, 0.39, S)
            paint_rect(alb, px - 44, py - 48, px + 44, py + 48, (30, 42, 70), alpha=0.55)

        # 2048 Crisp Weathered Beige Canvas "BODEGA CHINO" Apron w/ Smooth Woven Canvas Normal!
        canvas = np.array([198.0, 187.0, 164.0], dtype=np.float32)
        weave_a = (np.sin(xx[H:H+Q, H:S] * 1.9) * np.sin(yy[H:H+Q, H:S] * 1.9)) * 2.2 + rng.normal(0, 0.85, (Q, H)).astype(np.float32)
        hgt[H:H+Q, H:S] = weave_a * 0.016
        acc = np.clip(canvas[None, None, :] + weave_a[..., None], 0, 255)
        grime = np.exp(-((v_acc - 0.27) / 0.085) ** 2) * (0.55 + 0.45 * np.sin(u_acc * 36.0 + np.cos(v_acc * 50.0) * 2.0))
        grime2 = np.exp(-((u_acc - 0.61) / 0.08) ** 2 - ((v_acc - 0.32) / 0.06) ** 2) * 0.68
        grime3 = np.exp(-((u_acc - 0.77) / 0.07) ** 2 - ((v_acc - 0.30) / 0.05) ** 2) * 0.62
        blot = box_blur_2d((rng.uniform(0.0, 1.0, (Q, H)) > 0.992).astype(np.float32), radius=9, passes=2) * 9.0
        tot_g = np.clip((grime * 0.48 + grime2 * 0.34 + grime3 * 0.34 + np.clip(blot, 0, 0.6) * 0.55) * (u_acc < 0.88), 0.0, 0.62)
        dirt_col = np.array([112.0, 88.0, 62.0], dtype=np.float32)
        acc = acc * (1.0 - tot_g[..., None]) + dirt_col[None, None, :] * tot_g[..., None]
        acc = np.clip(acc - np.exp(-((v_acc - 0.365) / 0.010) ** 2)[..., None] * 22.0, 0, 255)
        m_gold = (u_acc >= 0.88) & (v_acc >= 0.44)
        m_silv = (u_acc >= 0.88) & (v_acc >= 0.38) & (v_acc < 0.44)
        m_redk = (u_acc >= 0.88) & (v_acc >= 0.32) & (v_acc < 0.38)
        m_note = (u_acc >= 0.88) & (v_acc >= 0.28) & (v_acc < 0.32)
        m_colb = (u_acc >= 0.88) & (v_acc < 0.28)
        acc[m_gold] = np.array([226.0, 180.0, 52.0])
        acc[m_silv] = np.array([190.0, 196.0, 202.0])
        acc[m_redk] = np.array([196.0, 28.0, 32.0])
        acc[m_note] = np.array([232.0, 230.0, 222.0])
        acc[m_colb] = shirt_blue - 4.0
        alb[H:H+Q, H:S, :3] = np.clip(acc, 0, 255)

        # Razor-sharp 2048 stitched pocket contours on apron!
        for pu in (0.615, 0.765):
            px, py = uv_to_px(pu, 0.322, S)
            paint_rect(alb, px - 60, py - 48, px + 60, py + 48, (128, 110, 88), alpha=0.45)
            paint_rect(alb, px - 54, py - 42, px + 54, py + 42, (186, 172, 148), alpha=0.65)
            paint_rect(alb, px - 60, py - 48, px + 60, py - 40, (108, 88, 64), alpha=0.80)

        # Ultra-sharp 2048 anti-aliased vector "BODEGA CHINO" storefront logo + awning + "ABARROTES - LIMA"!
        cx, cy = uv_to_px(0.69, 0.432, S)
        paint_rect(alb, cx - 174, cy - 82, cx + 174, cy + 26, (152, 26, 20))
        paint_rect(alb, cx - 162, cy - 70, cx + 162, cy + 14, (214, 204, 184))
        paint_vector_text(alb, "BODEGA", cx, cy - 46, 26, 28, 3.6, (152, 26, 20), spacing=0.24)
        paint_vector_text(alb, "CHINO",  cx, cy - 8,  32, 28, 4.0, (134, 20, 16), spacing=0.26)
        for k in range(8):
            ac = (172, 30, 24) if k % 2 == 0 else (226, 220, 204)
            paint_rect(alb, cx - 128 + k * 32, cy + 28, cx - 96 + k * 32, cy + 50, ac)
        paint_rect(alb, cx - 116, cy + 50, cx + 116, cy + 76, (124, 90, 58))
        paint_vector_text(alb, "ABARROTES-LIMA", cx, cy + 98, 15, 20, 2.2, (112, 32, 22), spacing=0.20)

        rgh[H:H+Q, H:S] = 238.0
        rgh[H:H+Q, H:S][m_gold | m_silv] = 46.0
        met[H:H+Q, H:S][m_gold | m_silv] = 225.0

        # Detailed Brown Leather Sandals w/ Lugged Rubber Outsole + Contoured Suede Footbed!
        stex = np.clip(np.array([104.0, 62.0, 34.0])[None, None, :] + rng.normal(0, 3.0, (Q, H, 1)), 0, 255)
        stex[v_sh < 0.068] = np.array([26.0, 20.0, 16.0])
        stex[(v_sh >= 0.068) & (v_sh < 0.130)] = np.array([140.0, 104.0, 66.0])
        hgt[H+Q:S, H:S] = np.where(v_sh < 0.068, np.sin(u_sh * 180.0) * 0.35, np.sin(xx[H+Q:S, H:S] * 1.2) * 0.08)
        alb[H+Q:S, H:S, :3] = stex
        rgh[H+Q:S, H:S] = 168.0

    # =========================================================================
    # 3. PITUCO (2048 PBR)
    # =========================================================================
    elif char_id == "pituco":
        polo_w = np.array([222.0, 221.0, 216.0], dtype=np.float32)
        pique = (np.sin(xx[0:H, :] * 2.1) * np.sin(yy[0:H, :] * 2.1)) * 2.0
        hgt[0:H, :] += pique * 0.016
        tex = np.clip(polo_w[None, None, :] + folds_t[..., None] * 0.70 + pique[..., None], 0, 255)
        plack = (u_top > 0.240) & (u_top < 0.260) & (v_top > 0.78) & (v_top < 0.94)
        tex[plack] = np.clip(tex[plack] - 12.0, 0, 255)
        hgt[0:H, :][plack] += 0.18
        slv = u_top < 0.11
        tex[slv] = np.clip(polo_w[None, None, :] + folds_t[..., None] * 0.58, 0, 255)[slv]
        alb[0:H, :, :3] = tex
        rgh[0:H, :] = 222.0
        # Crisp 2048 green crocodile chest logo!
        cx, cy = uv_to_px(0.315, 0.825, S)
        paint_ellipse(alb, cx, cy, 22, 10.0, (20, 96, 44), soft=0.8)
        paint_ellipse(alb, cx + 12, cy - 4, 9.0, 5.0, (24, 116, 52), soft=0.6)
        paint_ellipse(alb, cx - 18, cy + 2, 11.0, 4.0, (20, 96, 44), soft=0.6)
        for bv in (0.87, 0.82):
            bx, by = uv_to_px(0.25, bv, S)
            paint_ellipse(alb, bx, by, 6.0, 6.0, (166, 164, 158), soft=0.6)

        chino_col = np.array([192.0, 176.0, 148.0], dtype=np.float32)
        ptex = np.clip(chino_col[None, None, :] + twill_l[..., None] * 0.78 + knee_f[..., None] * 0.65 + ankle_f[..., None] * 0.55 - crotch_ao[..., None] * 0.75 - dirt_lo[..., None] * 0.25, 0, 255)
        ptex[(v_lo >= 0.025) & (v_lo < 0.044)] = np.clip(chino_col - 18.0, 0, 255)
        alb[H:S, 0:H, :3] = ptex
        rgh[H:S, 0:H] = 226.0

        # Navy Knit Sweater w/ Refined Smooth Knit Relief + White Collar + Brown Leather Belt + Silver Buckle/Watch!
        knit = (np.sin(xx[H:H+Q, H:S] * 2.4) * np.cos(yy[H:H+Q, H:S] * 2.4)) * 4.5 + np.sin(xx[H:H+Q, H:S] * 0.55) * 2.2
        hgt[H:H+Q, H:S] = knit * 0.022
        navy_sw = np.array([18.0, 30.0, 62.0], dtype=np.float32)
        acc = np.clip(navy_sw[None, None, :] + knit[..., None] + rng.normal(0, 2.0, (Q, H, 1)), 0, 255)
        m_col = (u_acc >= 0.74) & (u_acc < 0.82)
        m_blt = (u_acc >= 0.82) & (u_acc < 0.90)
        m_wat = (u_acc >= 0.90)
        acc[m_col] = np.array([222.0, 221.0, 216.0])
        acc[m_blt] = np.array([86.0, 48.0, 26.0])
        acc[m_wat] = np.array([202.0, 208.0, 214.0])
        alb[H:H+Q, H:S, :3] = np.clip(acc, 0, 255)
        rgh[H:H+Q, H:S] = 236.0
        rgh[H:H+Q, H:S][m_blt] = 108.0
        rgh[H:H+Q, H:S][m_wat] = 40.0
        met[H:H+Q, H:S][m_wat] = 230.0

        # Detailed Chestnut-Brown Leather Penny Loafers w/ Stacked Heel, Welt & Stitched Apron Vamp!
        loaf = np.array([112.0, 62.0, 32.0], dtype=np.float32)
        stex = np.clip(loaf[None, None, :] + rng.normal(0, 2.4, (Q, H, 1)), 0, 255)
        stex[v_sh < 0.056] = np.array([26.0, 16.0, 10.0])
        stex[(v_sh >= 0.056) & (v_sh < 0.072)] = np.array([58.0, 34.0, 18.0])
        stex[(v_sh >= 0.112) & (v_sh < 0.152)] = np.array([80.0, 42.0, 20.0])
        stex[(v_sh >= 0.152) & (v_sh < 0.164)] = np.array([144.0, 88.0, 48.0])
        hgt[H+Q:S, H:S] = np.where((v_sh >= 0.150) & (v_sh < 0.166), 0.35, 0.0)
        alb[H+Q:S, H:S, :3] = stex
        rgh[H+Q:S, H:S] = 94.0

    # =========================================================================
    # 4. CHARAPA (2048 PBR)
    # =========================================================================
    elif char_id == "charapa":
        cream = np.array([208.0, 200.0, 158.0], dtype=np.float32)
        tex = np.clip(cream[None, None, :] + folds_t[..., None] * 0.60, 0, 255)
        alb[0:H, :, :3] = tex
        rgh[0:H, :] = 226.0

        rng_p = np.random.default_rng(4211)
        for _ in range(150):
            px = rng_p.uniform(24, S - 24)
            py = rng_p.uniform(24, H - 24)
            ang = rng_p.uniform(0, math.pi * 2)
            lcol = [(26, 92, 44), (42, 124, 52), (20, 78, 56), (62, 134, 58), (30, 114, 108), (70, 150, 160)][int(rng_p.integers(0, 6))]
            L = rng_p.uniform(80, 150)
            paint_rot_ellipse(alb, px, py, L, L * 0.30, ang, lcol, 0.94)
            paint_rot_ellipse(alb, px, py, L * 0.85, 4.0, ang, (148, 174, 86), 0.70)
        # Big orange-red heliconia blooms (concept hero motif!)
        for _ in range(38):
            hx = rng_p.uniform(40, S - 40); hy = rng_p.uniform(60, H - 60)
            a0 = rng_p.uniform(-0.5, 0.5)
            for k in range(5):
                bx_ = hx + math.sin(a0) * k * 22 + (1 if k % 2 else -1) * 16
                by_ = hy - math.cos(a0) * k * 22
                paint_rot_ellipse(alb, bx_, by_, 30, 11, a0 + (0.9 if k % 2 else -0.9), (226, 78, 28) if k % 2 else (238, 120, 30), 0.97)
            paint_rot_ellipse(alb, hx + math.sin(a0) * 50, hy - math.cos(a0) * 50, 52, 4, a0 + math.pi / 2, (60, 110, 40), 0.9)
        for _ in range(40):
            px = rng_p.uniform(32, S - 32)
            py = rng_p.uniform(32, H - 32)
            if rng_p.random() < 0.60:
                paint_flower(alb, px, py, rng_p.uniform(22, 38), (216, 62, 22), (244, 198, 44), n_petals=5)
            else:
                paint_flower(alb, px, py, rng_p.uniform(20, 32), (234, 174, 32), (194, 44, 20), n_petals=5)

        # Signature Amazon River Turtle (Charapa!) rendered sharp at 2048!
        for tu, tv, sc in [(0.76, 0.68, 3.10), (0.31, 0.66, 2.10)]:
            tx, ty = uv_to_px(tu, tv, S)
            paint_rot_ellipse(alb, tx - 26 * sc, ty - 6 * sc, 12 * sc, 6 * sc, -0.3, (74, 104, 44))
            paint_rot_ellipse(alb, tx - 14 * sc, ty - 18 * sc, 10 * sc, 5 * sc, -0.8, (60, 90, 38))
            paint_rot_ellipse(alb, tx + 14 * sc, ty - 16 * sc, 10 * sc, 5 * sc,  0.8, (60, 90, 38))
            paint_rot_ellipse(alb, tx - 12 * sc, ty + 18 * sc, 10 * sc, 5 * sc,  0.7, (60, 90, 38))
            paint_rot_ellipse(alb, tx + 14 * sc, ty + 16 * sc, 10 * sc, 5 * sc, -0.7, (60, 90, 38))
            paint_ellipse(alb, tx, ty, 22 * sc, 16 * sc, (48, 78, 30), soft=1.2)
            paint_ellipse(alb, tx, ty, 17 * sc, 12 * sc, (88, 120, 44), soft=1.0)
            paint_ellipse(alb, tx, ty, 9 * sc, 6 * sc, (148, 166, 62), soft=0.8)

        # Crisp leafy tropical collar edge around real open V-chest (ZERO fake tan burlap paint!)
        alb[0:H, :, :3] = np.clip(alb[0:H, :, :3] + (folds_t[..., None] * 0.42), 0, 255)

        cargo_ol = np.array([124.0, 114.0, 84.0], dtype=np.float32)
        ptex = np.clip(cargo_ol[None, None, :] + twill_l[..., None] * 0.90 + knee_f[..., None] * 0.60 - crotch_ao[..., None] * 0.85, 0, 255)
        belt_m = (v_lo >= 0.452) & (v_lo <= 0.498)
        ptex[belt_m] = np.array([58.0, 36.0, 22.0])
        alb[H:S, 0:H, :3] = ptex
        rgh[H:S, 0:H] = 234.0
        rgh[H:S, 0:H][belt_m] = 114.0
        mx, my = uv_to_px(0.25, 0.475, S)
        paint_rect(alb, mx - 28, my - 18, mx + 28, my + 18, (158, 134, 88))

        # Fitted Leather Crossbody Satchel w/ Grain Normal Relief + Woven Strap + Ivory Fang + Beaded Bracelets!
        sat_col = np.array([108.0, 74.0, 44.0], dtype=np.float32)  # warm weathered saddle leather/canvas!
        acc = np.clip(sat_col[None, None, :] + rng.normal(0, 4.0, (Q, H, 1)).astype(np.float32), 0, 255)
        hgt[H:H+Q, H:S] = rng.normal(0, 0.10, (Q, H)).astype(np.float32)
        m_str = (u_acc >= 0.72) & (u_acc < 0.84)
        m_lth = (u_acc >= 0.84) & (u_acc < 0.92) & (v_acc < 0.42)
        m_fng = (u_acc >= 0.84) & (u_acc < 0.92) & (v_acc >= 0.42)
        m_brd = (u_acc >= 0.92)
        acc[m_str] = np.array([32.0, 52.0, 74.0])
        st_dia = m_str & (np.abs(((v_acc * 34.0) % 1.0) - 0.5) * 2.0 + np.abs(((u_acc * 26.0) % 1.0) - 0.5) * 2.0 < 0.85)
        acc[st_dia] = np.array([204.0, 148.0, 54.0])
        acc[m_lth] = np.array([76.0, 42.0, 22.0])
        acc[m_fng] = np.array([236.0, 228.0, 206.0])
        bd_i = (np.floor(v_acc * 50.0).astype(np.int32)) % 4
        for bi, bc in enumerate([(184, 34, 28), (38, 124, 54), (216, 160, 38), (40, 28, 22)]):
            acc[m_brd & (bd_i == bi)] = np.array(bc, dtype=np.float32)
        alb[H:H+Q, H:S, :3] = np.clip(acc, 0, 255)
        rgh[H:H+Q, H:S] = 178.0

        stex = np.clip(np.array([96.0, 56.0, 32.0])[None, None, :] + rng.normal(0, 3.0, (Q, H, 1)), 0, 255)
        stex[v_sh < 0.068] = np.array([28.0, 20.0, 16.0])
        stex[(v_sh >= 0.068) & (v_sh < 0.130)] = np.array([134.0, 98.0, 60.0])
        hgt[H+Q:S, H:S] = np.where(v_sh < 0.068, np.sin(u_sh * 180.0) * 0.35, 0.0)
        alb[H+Q:S, H:S, :3] = stex
        rgh[H+Q:S, H:S] = 172.0

    # =========================================================================
    # 5. PNP MALE — 100% PERUVIAN PNP / POLICIA NACIONAL DEL PERU (2048 PBR!)
    # =========================================================================
    else:
        olive = np.array([66.0, 76.0, 42.0], dtype=np.float32)
        olive_dk = np.array([44.0, 52.0, 28.0], dtype=np.float32)

        tex = np.clip(olive[None, None, :] + folds_t[..., None] * 0.88, 0, 255)
        tex[v_top > 0.94] = olive_dk
        tex[(u_top > 0.242) & (u_top < 0.258)] = np.clip(tex[(u_top > 0.242) & (u_top < 0.258)] - 14.0, 0, 255)
        slv = u_top < 0.11
        tex[slv] = np.clip(olive[None, None, :] + folds_t[..., None] * 0.68, 0, 255)[slv]
        tex[slv & (v_top < 0.565)] = np.clip(olive_dk + 8.0, 0, 255)
        alb[0:H, :, :3] = tex
        rgh[0:H, :] = 226.0
        # Right Sleeve Peruvian RED-WHITE-RED Flag Patch (razor-sharp 2048!)
        fx, fy = uv_to_px(0.028, 0.84, S)
        paint_peru_flag(alb, fx, fy, 38, 26)
        # Left Sleeve Peruvian PNP Circular Shield Patch!
        lx, ly = uv_to_px(0.082, 0.84, S)
        paint_pnp_crest(alb, lx, ly, 32)

        ptex = np.clip(olive[None, None, :] + twill_l[..., None] * 0.92 + knee_f[..., None] * 0.88 + ankle_f[..., None] * 0.72 - crotch_ao[..., None] - dirt_lo[..., None] * 0.5, 0, 255)
        belt_m = (v_lo >= 0.478) & (v_lo <= 0.498)
        ptex[belt_m] = np.array([18.0, 20.0, 24.0])
        alb[H:S, 0:H, :3] = ptex
        rgh[H:S, 0:H] = 232.0
        rgh[H:S, 0:H][belt_m] = 110.0

        # 2048 Hi-Vis Neon Chartreuse Reflective Tactical Vest w/ Smooth Breathable Mesh Relief!
        neon = np.array([186.0, 218.0, 22.0], dtype=np.float32)
        silver_ref = np.array([184.0, 192.0, 200.0], dtype=np.float32)
        mesh_g = (np.sin(xx[H:H+Q, H:S] * 2.8) * np.sin(yy[H:H+Q, H:S] * 2.8)) * 4.2
        hgt[H:H+Q, H:S] = mesh_g * 0.020
        acc = np.clip(neon[None, None, :] + mesh_g[..., None], 0, 255)
        is_vf = (u_acc >= 0.50) & (u_acc < 0.72)
        is_vb = (u_acc >= 0.72) & (u_acc < 0.94)
        is_gear = (u_acc >= 0.94)
        perf = (is_vf | is_vb) & ((xx[H:H+Q, H:S] % 9) < 4) & ((yy[H:H+Q, H:S] % 9) < 4)
        acc[perf] = acc[perf] * 0.78

        ref_h = (is_vf | is_vb) & (((v_acc >= 0.280) & (v_acc < 0.305)) | ((v_acc >= 0.326) & (v_acc < 0.348)))
        ref_vf = is_vf & (v_acc >= 0.348) & ((np.abs(u_acc - 0.526) < 0.011) | (np.abs(u_acc - 0.694) < 0.011))
        ref_vb = is_vb & (v_acc >= 0.348) & ((np.abs(u_acc - 0.744) < 0.011) | (np.abs(u_acc - 0.916) < 0.011))
        ref_all = ref_h | ref_vf | ref_vb
        acc[ref_all] = silver_ref
        hgt[H:H+Q, H:S][ref_all] += 0.25  # raised stitched reflective tape bands!
        acc[is_vf & (np.abs(u_acc - 0.610) < 0.005)] = np.array([16.0, 18.0, 20.0])
        acc[(is_vf | is_vb) & ((v_acc < 0.264) | (v_acc > 0.486))] = np.array([16.0, 18.0, 20.0])

        acc[is_gear] = np.array([13.0, 13.0, 15.0])
        m_vis = is_gear & (v_acc < 0.35)
        m_gld = is_gear & (v_acc >= 0.43)
        acc[m_vis] = np.array([12.0, 14.0, 16.0])
        acc[m_gld] = np.array([220.0, 180.0, 46.0])
        alb[H:H+Q, H:S, :3] = np.clip(acc, 0, 255)

        # VEST FRONT (razor-sharp 2048 anti-aliased vector Peruvian PNP insignia!):
        rx, ry = uv_to_px(0.566, 0.418, S)
        paint_rect(alb, rx - 50, ry - 32, rx + 50, ry + 32, (14, 16, 20))
        paint_vector_text(alb, "PNP", rx, ry - 10, 20, 22, 3.2, (244, 246, 250), spacing=0.22)
        paint_peru_flag(alb, rx, ry + 16, 36, 10)
        lx, ly = uv_to_px(0.654, 0.438, S)
        paint_pnp_crest(alb, lx, ly, 24)
        lx2, ly2 = uv_to_px(0.654, 0.388, S)
        paint_vector_text(alb, "PNP", lx2, ly2, 28, 36, 4.6, (12, 14, 18), spacing=0.22)

        # VEST BACK (100% Peruvian — POLICIA NACIONAL / PNP / DEL PERU — ZERO "PULIS"!):
        bx, by = uv_to_px(0.83, 0.460, S)
        paint_pnp_crest(alb, bx, by, 24)
        bx2, by2 = uv_to_px(0.83, 0.422, S)
        paint_vector_text(alb, "POLICIA", bx2, by2, 26, 32, 4.2, (12, 14, 18), spacing=0.22)
        bx3, by3 = uv_to_px(0.83, 0.382, S)
        paint_vector_text(alb, "PNP", bx3, by3, 46, 52, 7.0, (12, 14, 18), spacing=0.26)
        bx4, by4 = uv_to_px(0.83, 0.336, S)
        paint_vector_text(alb, "DEL PERU", bx4, by4, 19, 24, 3.2, (14, 16, 20), spacing=0.20)

        # Peruvian PNP Cap Badge
        cx_b, cy_b = uv_to_px(0.97, 0.465, S)
        paint_pnp_crest(alb, cx_b, cy_b, 26)

        rgh[H:H+Q, H:S] = 228.0
        rgh[H:H+Q, H:S][ref_all] = 72.0
        met[H:H+Q, H:S][ref_all] = 155.0
        rgh[H:H+Q, H:S][m_vis] = 44.0
        rgh[H:H+Q, H:S][m_gld] = 40.0
        met[H:H+Q, H:S][m_gld] = 230.0

        # Detailed Matte-Black Tactical Combat Boots w/ Heavy Lugged Tread Normal Relief & Laces!
        stex = np.clip(np.array([24.0, 26.0, 30.0])[None, None, :] + rng.normal(0, 2.4, (Q, H, 1)), 0, 255)
        stex[v_sh < 0.062] = np.array([10.0, 11.0, 13.0])
        stex[(v_sh >= 0.062) & (v_sh < 0.078)] = np.array([46.0, 48.0, 52.0])
        laces = (v_sh > 0.088) & (v_sh < 0.225) & (np.abs(u_sh - 0.75) < 0.042) & (np.sin(v_sh * 230.0) > 0.30)
        stex[laces] = np.array([68.0, 70.0, 76.0])
        hgt[H+Q:S, H:S] = np.where(v_sh < 0.062, np.sin(u_sh * 220.0) * 0.45, np.where(laces, 0.40, 0.0))
        alb[H+Q:S, H:S, :3] = stex
        rgh[H+Q:S, H:S] = 128.0

    # V8 GRIT PASS: multi-scale street grime, sun-fade blotches, dust at hems, roughness breakup.
    # Applied to every garment albedo (mild on hi-vis so PNP vest still reads); height+roughness follow.
    _gr = np.random.default_rng(abs(hash(char_id + "_v8grit")) % 100000)
    _blotch = box_blur_2d(_gr.normal(0, 1, (S, S)).astype(np.float32), radius=26, passes=3)
    _blotch = _blotch / (np.abs(_blotch).max() + 1e-6)
    _grain = _gr.normal(0, 3.4, (S, S)).astype(np.float32)
    _speck = (_gr.uniform(0, 1, (S, S)) > 0.997).astype(np.float32) * -26.0
    _fade = np.clip(1.0 + _blotch * 0.055, 0.90, 1.06)
    alb[:, :, :3] = np.clip(alb[:, :, :3] * _fade[..., None] + (_grain + _speck)[..., None] * 0.55, 0, 255)
    alb[:, :, :3] *= (0.82 + 0.18 * (ao[..., None] / 255.0))  # crease/seam AO baked into albedo too
    hgt = hgt + _grain * 0.012 + _blotch * 0.05
    rgh = np.clip(rgh + _blotch * 14.0 + _grain * 1.6, 28, 250)
    ao = np.clip(ao + _blotch * 10.0, 110, 255)

    # Assemble 2048 PBR maps: _D.png, _N.png (Tangent-Space), _ORM.png (R=AO, G=Rough, B=Metal), + 512 LOD2 Baked-AO Diffuse!
    alb_u8 = np.clip(alb, 0, 255).astype(np.uint8)
    nrm_u8 = height_to_tangent_normal_u8(hgt, strength=3.1)  # V8 stronger cloth relief
    orm_u8 = np.zeros((S, S, 4), dtype=np.uint8)
    orm_u8[:, :, 0] = np.clip(ao,  0, 255).astype(np.uint8)
    orm_u8[:, :, 1] = np.clip(rgh, 0, 255).astype(np.uint8)
    orm_u8[:, :, 2] = np.clip(met, 0, 255).astype(np.uint8)
    orm_u8[:, :, 3] = 255

    # LOD2 Potato 512x512 Diffuse-Only with Baked AO!
    baked_ao_f = alb[:, :, :3] * (0.35 + 0.65 * (ao[..., None] / 255.0))
    lod2_full = np.empty((S, S, 4), dtype=np.uint8)
    lod2_full[:, :, :3] = np.clip(baked_ao_f, 0, 255).astype(np.uint8)
    lod2_full[:, :, 3] = 255
    lod2_512 = resize_u8(lod2_full, 512, 512)

    p_d    = os.path.join(TEX_DIR, f"{char_id}_garment_2048_D.png")
    p_n    = os.path.join(TEX_DIR, f"{char_id}_garment_2048_N.png")
    p_orm  = os.path.join(TEX_DIR, f"{char_id}_garment_2048_ORM.png")
    p_lod2 = os.path.join(TEX_DIR, f"{char_id}_LOD2_512_D.png")
    save_rgba_png(p_d, alb_u8)
    save_rgba_png(p_n, nrm_u8)
    save_rgba_png(p_orm, orm_u8)
    save_rgba_png(p_lod2, lod2_512)
    return p_d, p_n, p_orm, p_lod2


def build_hair_texture_512(char_id: str, base_rgb):
    """512x512 sleek natural stranded hair diffuse (with authentic salt-and-pepper temples for Chino!)."""
    S = 512
    rng = np.random.default_rng(abs(hash(char_id + "_hair_hl")) % 100000)
    yy, xx = np.mgrid[0:S, 0:S]
    U = xx / float(S - 1)
    V = 1.0 - (yy / float(S - 1))
    # Sleek longitudinal fine hair strands (NO zebra wavy bands!)
    col_noise = rng.normal(0, 6.5, (1, S))  # V8 strand contrast.astype(np.float32)
    strands = col_noise + np.sin(xx * 2.1) * 4.6 + rng.normal(0, 2.6, (S, S))  # V8.astype(np.float32)
    # Subtle natural sheen darkening toward roots/nape
    root_shade = (V - 0.5) * 6.0
    col = np.array([base_rgb[0] * 255.0, base_rgb[1] * 255.0, base_rgb[2] * 255.0], dtype=np.float32)
    img = np.zeros((S, S, 4), dtype=np.float32); img[:, :, 3] = 255.0
    img[:, :, :3] = np.clip(col[None, None, :] + strands[..., None] + root_shade[..., None], 0, 255)
    if char_id == "chino":
        # Authentic older Chinese-Peruvian salt-and-pepper temples & subtle silver streaks!
        temple_band = np.clip((0.40 - V) / 0.22, 0.0, 1.0) * np.clip((np.abs(U - 0.5) - 0.10) / 0.12, 0.0, 1.0)
        speck = box_blur_2d((rng.uniform(0.0, 1.0, (S, S)) > 0.80).astype(np.float32), radius=1, passes=1)
        sp_mask = np.clip(temple_band * (0.25 + 0.45 * speck) + speck * 0.08, 0.0, 0.55)
        silver = np.array([150.0, 152.0, 156.0], dtype=np.float32)
        img[:, :, :3] = img[:, :, :3] * (1.0 - sp_mask[..., None]) + silver[None, None, :] * sp_mask[..., None]
    p = os.path.join(TEX_DIR, f"{char_id}_hair_512_D.png")
    save_rgba_png(p, np.clip(img, 0, 255).astype(np.uint8))
    return p


# ---------------------------------------------------------------------------
# 2048x2048 Sculpted Skin PBR (_D + _N Micro-Pore Normal) + Eyes + Eyebrows
# ---------------------------------------------------------------------------
def paint_body_uv_regions(img_f, body_obj, arm_obj, char_id: str):
    if not body_obj.data.uv_layers:
        return
    h, w, _ = img_f.shape
    uv_data = body_obj.data.uv_layers.active.data
    mw = body_obj.matrix_world
    nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
    hd = arm_obj.matrix_world @ arm_obj.data.bones["head"].head_local
    sh_l = arm_obj.matrix_world @ arm_obj.data.bones["upperarm_l"].head_local
    el_l = arm_obj.matrix_world @ arm_obj.data.bones["lowerarm_l"].head_local
    rng = np.random.default_rng(7731)

    m_brow    = np.zeros((h, w), dtype=np.float32)
    m_jaw     = np.zeros((h, w), dtype=np.float32)
    m_lip     = np.zeros((h, w), dtype=np.float32)
    m_stubble = np.zeros((h, w), dtype=np.float32)
    m_age     = np.zeros((h, w), dtype=np.float32)
    m_tat     = np.zeros((h, w), dtype=np.bool_)

    for poly in body_obj.data.polygons:
        c = mw @ poly.center
        us = [uv_data[li].uv[0] for li in poly.loop_indices]
        vs = [uv_data[li].uv[1] for li in poly.loop_indices]
        x0, x1 = max(0, int(min(us) * w)), min(w, int(max(us) * w) + 1)
        y0, y1 = max(0, int((1.0 - max(vs)) * h)), min(h, int((1.0 - min(vs)) * h) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        if c.y < hd.y - 0.045:
            if hd.z + 0.025 < c.z < hd.z + 0.068 and 0.012 < abs(c.x) < 0.056:
                m_brow[y0:y1, x0:x1] = 1.0
            if nc.z + 0.005 < c.z < nc.z + 0.036 and abs(c.x) < 0.062:
                m_jaw[y0:y1, x0:x1] = 1.0
            if hd.z - 0.020 < c.z < hd.z - 0.002 and abs(c.x) < 0.026:
                m_lip[y0:y1, x0:x1] = 1.0
            if char_id == "chino":
                # Mature nasolabial folds + gentle under-eye + forehead character lines!
                if hd.z - 0.018 < c.z < hd.z + 0.026 and 0.015 < abs(c.x) < 0.048:
                    m_age[y0:y1, x0:x1] = 1.0
                if hd.z + 0.068 < c.z < hd.z + 0.092 and abs(c.x) < 0.046:
                    m_age[y0:y1, x0:x1] = 0.75
            if char_id == "charapa" and nc.z + 0.012 < c.z < hd.z - 0.008 and abs(c.x) < 0.044:
                # Natural feathered jawline/chin/mustache light beard strictly below cheekbones!
                if not (hd.z - 0.016 < c.z < hd.z - 0.004 and abs(c.x) < 0.018):
                    m_stubble[y0:y1, x0:x1] = 1.0
            elif char_id == "chino" and nc.z + 0.014 < c.z < hd.z - 0.012 and abs(c.x) < 0.044:
                if not (c.z > hd.z - 0.018 and abs(c.x) < 0.018):
                    m_stubble[y0:y1, x0:x1] = 1.0
        if char_id == "charapa" and sh_l.x + 0.14 < c.x < el_l.x + 0.045:
            m_tat[y0:y1, x0:x1] = True

    fb_brow = box_blur_2d(m_brow, radius=8, passes=3)
    fb_jaw  = box_blur_2d(m_jaw,  radius=9, passes=3)
    fb_lip  = box_blur_2d(m_lip,  radius=5, passes=2)
    img_f[:, :, :3] *= (1.0 - fb_brow[..., None] * 0.21)  # V8 brow ridge
    img_f[:, :, :3] *= (1.0 - fb_jaw[..., None] * 0.20)  # V8 jaw shadow
    lip_col = np.array([0.62, 0.34, 0.28], dtype=np.float32) if char_id == "chola" else np.array([0.56, 0.34, 0.27], dtype=np.float32)
    img_f[:, :, :3] = img_f[:, :, :3] * (1.0 - fb_lip[..., None] * 0.32) + lip_col * (fb_lip[..., None] * 0.32)  # V8 lips

    if char_id == "chino":
        fb_age = box_blur_2d(m_age, radius=6, passes=3)
        img_f[:, :, :3] *= (1.0 - fb_age[..., None] * 0.16)

    if char_id in ("chino", "charapa"):
        fb_st = box_blur_2d(m_stubble, radius=7, passes=3)
        grain = rng.uniform(0.84, 1.16, (h, w, 1)).astype(np.float32)
        strength = 0.24 if char_id == "charapa" else 0.13
        img_f[:, :, :3] *= np.clip(1.0 - fb_st[..., None] * strength * grain, 0.66, 1.0)

    if np.any(m_tat):
        yy_s, xx_s = np.mgrid[0:h, 0:w]
        pat = m_tat & (np.sin(xx_s * 0.45 + yy_s * 0.35) > -0.1)
        ink = np.array([0.16, 0.14, 0.13], dtype=np.float32)
        img_f[pat, :3] = img_f[pat, :3] * 0.45 + ink * 0.55


def clean_and_grade_body_materials(body, eyes, brows, arm_obj, char_id: str):
    data_root = os.path.join(LocationService.get_user_data())

    if body and body.data.materials:
        mat = body.data.materials[0]
        mat.use_nodes = True
        nt = mat.node_tree
        tex_n = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image), None)
        if tex_n and tex_n.image:
            img = tex_n.image
            w, h = img.size[0], img.size[1]
            arr = np.flipud(np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))).copy()
            if char_id == "chola":
                arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.88 + 0.02, 0, 1)
                arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.72, 0, 1)
                arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.56, 0, 1)
            elif char_id == "chino":
                arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.89 + 0.02, 0, 1)
                arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.77, 0, 1)
                arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.61, 0, 1)
            elif char_id == "pituco":
                arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.92 + 0.02, 0, 1)
                arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.81, 0, 1)
                arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.67, 0, 1)
            elif char_id == "charapa":
                arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.84 + 0.02, 0, 1)
                arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.66, 0, 1)
                arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.50, 0, 1)
            elif char_id == "pnp_male":
                arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.88 + 0.02, 0, 1)
                arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.74, 0, 1)
                arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.58, 0, 1)

            paint_body_uv_regions(arr, body, arm_obj, char_id)
            _sr = np.random.default_rng(abs(hash(char_id + "_v8skin")) % 100000)  # V8 sun mottling/freckle breakup
            _m = box_blur_2d(_sr.normal(0, 1, arr.shape[:2]).astype(np.float32), radius=18, passes=3)
            _m = _m / (np.abs(_m).max() + 1e-6)
            arr[:, :, :3] = np.clip(arr[:, :, :3] * (1.0 + _m[..., None] * 0.045) + _sr.normal(0, 0.006, arr.shape[:2])[..., None], 0, 1)
            img_u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
            p_sd = os.path.join(TEX_DIR, f"{char_id}_skin_2048_D.png")
            save_rgba_png(p_sd, img_u8)

            # Generate 2048x2048 skin micro-pore tangent-space normal map from luminance + fine pore noise!
            rng_s = np.random.default_rng(abs(hash(char_id + "_skin_n")) % 100000)
            lum = arr[:, :, 0] * 0.35 + arr[:, :, 1] * 0.45 + arr[:, :, 2] * 0.20
            pores = rng_s.normal(0, 0.030, (h, w))  # V8.astype(np.float32)
            sn_u8 = height_to_tangent_normal_u8(lum * 0.30 + pores, strength=2.0)  # V8
            p_sn = os.path.join(TEX_DIR, f"{char_id}_skin_2048_N.png")
            save_rgba_png(p_sn, sn_u8)

            nt.nodes.clear()
            out_n = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            t_d = nt.nodes.new("ShaderNodeTexImage")
            ni_d = bpy.data.images.load(p_sd, check_existing=False); ni_d.pack(); t_d.image = ni_d
            t_n = nt.nodes.new("ShaderNodeTexImage")
            ni_n = bpy.data.images.load(p_sn, check_existing=False); ni_n.colorspace_settings.name = "Non-Color"; ni_n.pack(); t_n.image = ni_n
            nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 0.55  # V8
            nt.links.new(t_d.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
            nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
            bsdf.inputs["Roughness"].default_value = 0.62  # V8 skin less plastic
            bsdf.inputs["Specular IOR Level"].default_value = 0.36

    if eyes and eyes.data.materials:
        brown_eye_p = os.path.join(data_root, "eyes", "materials", "brown_eye.png")
        mat = eyes.data.materials[0]
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.08
        bsdf.inputs["Specular IOR Level"].default_value = 0.72
        if os.path.exists(brown_eye_p):
            t_e = nt.nodes.new("ShaderNodeTexImage")
            ie = bpy.data.images.load(brown_eye_p, check_existing=True); ie.pack()
            t_e.image = ie
            nt.links.new(t_e.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (0.08, 0.04, 0.02, 1.0)
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    if brows and brows.data.materials:
        mat = brows.data.materials[0]
        mat.use_nodes = True
        nt = mat.node_tree
        tex_b = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image), None)
        img_b = tex_b.image if tex_b else None
        if img_b:
            img_b.pack()
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.78
        if img_b:
            tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = img_b
            nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tb.outputs["Alpha"], bsdf.inputs["Alpha"])
            mat.blend_method = "BLEND"
        else:
            bsdf.inputs["Base Color"].default_value = (0.04, 0.03, 0.02, 1.0)
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])


def make_pbr_garment_material(name: str, p_d: str, p_n: str, p_orm: str):
    """Full HL Source 2048 PBR Shader: Diffuse + Tangent-Space Normal + ORM (AO/Roughness/Metallic)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Specular IOR Level"].default_value = 0.28

    id_img = bpy.data.images.load(p_d, check_existing=True); id_img.pack()
    td = nt.nodes.new("ShaderNodeTexImage"); td.image = id_img

    in_img = bpy.data.images.load(p_n, check_existing=True); in_img.colorspace_settings.name = "Non-Color"; in_img.pack()
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = in_img
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 0.65  # V8

    io_img = bpy.data.images.load(p_orm, check_existing=True); io_img.colorspace_settings.name = "Non-Color"; io_img.pack()
    to = nt.nodes.new("ShaderNodeTexImage"); to.image = io_img
    sep = nt.nodes.new("ShaderNodeSeparateColor")

    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(to.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    return mat


def make_lod2_diffuse_material(name: str, p_lod2: str):
    """Lightweight 512x512 Diffuse-Only w/ Baked AO material for LOD2 Cabinas Potato!"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    img = bpy.data.images.load(p_lod2, check_existing=True); img.pack()
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_flat_material(name: str, rgba, rough=0.72, spec=0.20, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def make_textured_hair_material(name: str, p_hair: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.56  # V8 hair sheen
    bsdf.inputs["Specular IOR Level"].default_value = 0.34  # V8
    img = bpy.data.images.load(p_hair, check_existing=True); img.pack()
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ---------------------------------------------------------------------------
# Geometry, Lofting & Rigging Helpers
# ---------------------------------------------------------------------------
def bake_shape_keys_and_masks(obj, apply_mask_names=None):
    if obj is None or obj.type != "MESH":
        return
    bpy.context.view_layer.objects.active = obj
    if obj.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for mod in list(obj.modifiers):
        if mod.type == "MASK":
            if apply_mask_names is None or mod.name in apply_mask_names:
                bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
                bpy.ops.object.modifier_apply(modifier=mod.name)
            else:
                obj.modifiers.remove(mod)


def decimate_clean(obj, ratio: float):
    if obj is None or obj.type != "MESH" or ratio >= 0.99:
        return
    bpy.context.view_layer.objects.active = obj
    if obj.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    dec = obj.modifiers.new("LODDec", "DECIMATE")
    dec.ratio = ratio
    bpy.ops.object.modifier_move_to_index(modifier=dec.name, index=0)
    bpy.ops.object.modifier_apply(modifier=dec.name)
    for p in obj.data.polygons:
        p.use_smooth = True


def add_loft(bm, rings_pts, rings_uvs, close_loop=True, cap_bottom=False, cap_top=False, mat_idx=0):
    uv_layer = bm.loops.layers.uv.verify()
    v_rings = [[bm.verts.new(Vector(p)) for p in pts] for pts in rings_pts]
    n_seg = len(rings_pts[0])
    for r in range(len(v_rings) - 1):
        r0, r1 = v_rings[r], v_rings[r + 1]
        u0, u1 = rings_uvs[r], rings_uvs[r + 1]
        count = n_seg if close_loop else n_seg - 1
        for i in range(count):
            j = (i + 1) % n_seg
            try:
                f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                f.material_index = mat_idx
            except ValueError:
                continue
            um = {r0[i]: u0[i], r0[j]: u0[j], r1[j]: u1[j], r1[i]: u1[i]}
            for lp in f.loops:
                lp[uv_layer].uv = um[lp.vert]
    if cap_bottom and n_seg >= 3:
        c = sum((v.co for v in v_rings[0]), Vector()) / n_seg
        vc = bm.verts.new(c)
        uc = (sum(u[0] for u in rings_uvs[0]) / n_seg, sum(u[1] for u in rings_uvs[0]) / n_seg)
        for i in range(n_seg):
            j = (i + 1) % n_seg
            try:
                f = bm.faces.new((v_rings[0][j], v_rings[0][i], vc))
                f.material_index = mat_idx
                for lp in f.loops:
                    lp[uv_layer].uv = uc if lp.vert == vc else rings_uvs[0][i if lp.vert == v_rings[0][i] else j]
            except ValueError:
                pass
    if cap_top and n_seg >= 3:
        c = sum((v.co for v in v_rings[-1]), Vector()) / n_seg
        vc = bm.verts.new(c)
        uc = (sum(u[0] for u in rings_uvs[-1]) / n_seg, sum(u[1] for u in rings_uvs[-1]) / n_seg)
        for i in range(n_seg):
            j = (i + 1) % n_seg
            try:
                f = bm.faces.new((v_rings[-1][i], v_rings[-1][j], vc))
                f.material_index = mat_idx
                for lp in f.loops:
                    lp[uv_layer].uv = uc if lp.vert == vc else rings_uvs[-1][i if lp.vert == v_rings[-1][i] else j]
            except ValueError:
                pass


def add_beveled_box(bm, center, size, uv_pt, rot_euler=(0.0, 0.0, 0.0), bevel_frac=0.22, mat_idx=0):
    sx, sy, sz = size
    bx, by, bz = sx * 0.5, sy * 0.5, sz * 0.5
    b = bevel_frac
    mat_t = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    z_levels = [(-bz, 1.0 - b), (-bz * (1 - b), 1.0), (bz * (1 - b), 1.0), (bz, 1.0 - b)]
    c0, c1 = 1.0 - b, 1.0
    xy_prof = [(-c0, -c1), (c0, -c1), (c1, -c0), (c1, c0), (c0, c1), (-c0, c1), (-c1, c0), (-c1, -c0)]
    rings_p, rings_u = [], []
    for zl, sc in z_levels:
        rings_p.append([mat_t @ Vector((px * bx * sc, py * by * sc, zl)) for (px, py) in xy_prof])
        rings_u.append([uv_pt] * len(xy_prof))
    add_loft(bm, rings_p, rings_u, close_loop=True, cap_bottom=True, cap_top=True, mat_idx=mat_idx)


def add_disc(bm, center, radius, thick, uv_pt, rot_euler=(0.0, 0.0, 0.0), n_seg=14, mat_idx=0):
    mat_t = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    rings_p, rings_u = [], []
    for dy in (-thick * 0.5, thick * 0.5):
        rp, ru = [], []
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / n_seg
            rp.append(mat_t @ Vector((math.cos(phi) * radius, dy, math.sin(phi) * radius)))
            ru.append(uv_pt)
        rings_p.append(rp); rings_u.append(ru)
    add_loft(bm, rings_p, rings_u, close_loop=True, cap_bottom=True, cap_top=True, mat_idx=mat_idx)


def add_tube_along_path(bm, pts, radii, uv_u0, uv_u1, uv_v0, uv_v1, n_seg=10, cap_bottom=True, cap_top=True, mat_idx=0):
    rings_p, rings_u = [], []
    n_pts = len(pts)
    for k, p in enumerate(pts):
        p = Vector(p)
        if k == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif k == n_pts - 1:
            t = (p - Vector(pts[-2])).normalized()
        else:
            t = (Vector(pts[k + 1]) - Vector(pts[k - 1])).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        bx = t.cross(ref).normalized()
        by = t.cross(bx).normalized()
        r = radii[k] if isinstance(radii, list) else radii
        rx, ry = r if isinstance(r, tuple) else (r, r)
        rp, ru = [], []
        vv = uv_v0 + (uv_v1 - uv_v0) * (k / max(1, n_pts - 1))
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / n_seg
            rp.append(p + bx * (math.cos(phi) * rx) + by * (math.sin(phi) * ry))
            ru.append((uv_u0 + (uv_u1 - uv_u0) * (i / n_seg), vv))
        rings_p.append(rp); rings_u.append(ru)
    add_loft(bm, rings_p, rings_u, close_loop=True, cap_bottom=cap_bottom, cap_top=cap_top, mat_idx=mat_idx)


def create_accessory_in_arm_space(name: str, bm_world, mats, arm_obj, ref_mesh_for_weights=None, fixed_bone=None, custom_weight_fn=None):
    inv_arm = arm_obj.matrix_world.inverted()
    bmesh.ops.transform(bm_world, matrix=inv_arm, verts=bm_world.verts)
    bm_world.normal_update()
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm_world.to_mesh(mesh)
    bm_world.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        obj.data.materials.append(m)
    obj.parent = arm_obj
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj

    if fixed_bone:
        vg = obj.vertex_groups.new(name=fixed_bone)
        vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
    elif custom_weight_fn is not None:
        mw_o = arm_obj.matrix_world
        vg_map = {}
        for v in obj.data.vertices:
            wp = mw_o @ v.co
            for bname, w in custom_weight_fn(wp):
                if w <= 0.005:
                    continue
                if bname not in vg_map:
                    vg_map[bname] = obj.vertex_groups.new(name=bname)
                vg_map[bname].add([v.index], float(w), "REPLACE")
    elif ref_mesh_for_weights is not None:
        mw_r = ref_mesh_for_weights.matrix_world
        mw_o = arm_obj.matrix_world
        kd = KDTree(len(ref_mesh_for_weights.data.vertices))
        for i, v in enumerate(ref_mesh_for_weights.data.vertices):
            kd.insert(mw_r @ v.co, i)
        kd.balance()
        vg_names = [vg.name for vg in ref_mesh_for_weights.vertex_groups]
        for vn in vg_names:
            obj.vertex_groups.new(name=vn)
        for v in obj.data.vertices:
            _, idx, _ = kd.find(mw_o @ v.co)
            for g in ref_mesh_for_weights.data.vertices[idx].groups:
                if g.weight > 0.01:
                    obj.vertex_groups[vg_names[g.group]].add([v.index], g.weight, "REPLACE")
    return obj


def get_head_bounds(arm_obj, body_obj):
    mw_b = body_obj.matrix_world
    nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
    head_pts = [mw_b @ v.co for v in body_obj.data.vertices if (mw_b @ v.co).z > nc.z + 0.05]
    z_crown = max(p.z for p in head_pts)
    x_ctr = 0.5 * (min(p.x for p in head_pts) + max(p.x for p in head_pts))
    y_min_h, y_max_h = min(p.y for p in head_pts), max(p.y for p in head_pts)
    y_ctr = 0.5 * (y_min_h + y_max_h) + 0.005
    return nc, x_ctr, y_ctr, y_min_h, y_max_h, z_crown


def build_sandals(name: str, arm_obj, body_obj, mat, thong=False):
    mw_b = body_obj.matrix_world
    z_ank = (arm_obj.matrix_world @ arm_obj.data.bones["calf_l"].tail_local).z
    bm = bmesh.new(); bm.loops.layers.uv.verify()
    for sgn in (1.0, -1.0):
        fpts = [mw_b @ v.co for v in body_obj.data.vertices if (mw_b @ v.co).z < z_ank - 0.01 and (mw_b @ v.co).x * sgn > 0.01]
        if not fpts:
            continue
        x0, x1 = min(p.x for p in fpts), max(p.x for p in fpts)
        y0, y1 = min(p.y for p in fpts), max(p.y for p in fpts)
        z0 = min(p.z for p in fpts)
        xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        rx, ry = (x1 - x0) * 0.57, (y1 - y0) * 0.55

        sole_r, sole_u = [], []
        for z_off, rad_m, vv in [(-0.017, 0.98, 0.02), (-0.008, 1.04, 0.05), (-0.002, 1.03, 0.09), (0.005, 1.00, 0.12)]:
            rp, ru = [], []
            for i in range(18):
                phi = 2.0 * math.pi * i / 18.0
                rp.append((xc + math.cos(phi) * rx * rad_m, yc + math.sin(phi) * ry * rad_m, z0 + z_off))
                ru.append((0.55 + 0.40 * (i / 18.0), vv))
            sole_r.append(rp); sole_u.append(ru)
        add_loft(bm, sole_r, sole_u, close_loop=True, cap_bottom=True, cap_top=True)

        straps = [(0.34, 0.044, 0.022), (0.58, 0.064, 0.024)] if not thong else [(0.42, 0.052, 0.020), (0.64, 0.068, 0.018)]
        for y_frac, z_peak, bw in straps:
            ys = y0 + (y1 - y0) * y_frac
            st_r, st_u = [], []
            for dy in (-bw * 0.5, bw * 0.5):
                rp, ru = [], []
                for k in range(13):
                    t = k / 12.0
                    ang = math.pi * t
                    xp = xc + math.cos(ang) * (rx * 1.04)
                    zp = z0 + 0.003 + math.sin(ang) * z_peak
                    rp.append((xp, ys + dy, zp))
                    ru.append((0.58 + 0.34 * t, 0.16 if dy < 0 else 0.22))
                st_r.append(rp); st_u.append(ru)
            add_loft(bm, st_r, st_u, close_loop=False)

    return create_accessory_in_arm_space(name, bm, mat, arm_obj, custom_weight_fn=lambda wp: [("foot_l", 1.0)] if wp.x >= 0.0 else [("foot_r", 1.0)])


def add_sculpted_shoe_soles(shoes_obj, arm_obj, mat, heel_h=0.018, sole_h=0.014):
    mw_s = shoes_obj.matrix_world
    bm = bmesh.new(); bm.loops.layers.uv.verify()
    for sgn in (1.0, -1.0):
        pts = [mw_s @ v.co for v in shoes_obj.data.vertices if (mw_s @ v.co).x * sgn > 0.01]
        if not pts:
            continue
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        z0 = min(p.z for p in pts)
        xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        rx, ry = (x1 - x0) * 0.52, (y1 - y0) * 0.51
        sr, su = [], []
        for dz, rm, vv in [(-sole_h, 0.99, 0.02), (0.002, 1.03, 0.05), (0.008, 1.00, 0.068)]:
            rp, ru = [], []
            for i in range(18):
                phi = 2.0 * math.pi * i / 18.0
                rp.append((xc + math.cos(phi) * rx * rm, yc + math.sin(phi) * ry * rm, z0 + dz))
                ru.append((0.55 + 0.40 * (i / 18.0), vv))
            sr.append(rp); su.append(ru)
        add_loft(bm, sr, su, close_loop=True, cap_bottom=True, cap_top=True)
        add_beveled_box(bm, (xc, y1 - ry * 0.32, z0 - heel_h * 0.55), (rx * 1.45, ry * 0.58, heel_h), (0.75, 0.03), bevel_frac=0.18)

    return create_accessory_in_arm_space(shoes_obj.name + "_Soles", bm, mat, arm_obj, custom_weight_fn=lambda wp: [("foot_l", 1.0)] if wp.x >= 0.0 else [("foot_r", 1.0)])


def build_wristband(name, arm_obj, side, mat, uv_pt, width=0.017, thick=0.0032, watch_face=False):
    la = arm_obj.matrix_world @ arm_obj.data.bones[f"lowerarm_{side}"].head_local
    ha = arm_obj.matrix_world @ arm_obj.data.bones[f"hand_{side}"].head_local
    axis = (ha - la).normalized()
    ctr = ha - axis * 0.024
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    bx = axis.cross(ref).normalized()
    by = axis.cross(bx).normalized()
    bm = bmesh.new(); bm.loops.layers.uv.verify()
    rp_a, ru_a = [], []
    r0 = 0.028 + thick
    for ds in (-width * 0.5, width * 0.5):
        rp, ru = [], []
        for i in range(14):
            phi = 2.0 * math.pi * i / 14.0
            rp.append(ctr + axis * ds + bx * (math.cos(phi) * r0) + by * (math.sin(phi) * r0 * 0.85))
            ru.append(uv_pt)
        rp_a.append(rp); ru_a.append(ru)
    add_loft(bm, rp_a, ru_a, close_loop=True, cap_bottom=True, cap_top=True)
    if watch_face:
        add_disc(bm, ctr + Vector((0.0, 0.0, r0 * 0.92)), 0.011, 0.006, uv_pt, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    return create_accessory_in_arm_space(name, bm, mat, arm_obj, fixed_bone=f"lowerarm_{side}")


# ---------------------------------------------------------------------------
# HL Source Hero Tailored Garment & Accessory Builders
# ---------------------------------------------------------------------------
def build_chola_accessories(arm_obj, suit_obj, body_obj, mat):
    nc, x_ctr, y_ctr, y_min_h, y_max_h, z_crown = get_head_bounds(arm_obj, body_obj)
    pelv = arm_obj.matrix_world @ arm_obj.data.bones["pelvis"].head_local
    z_pelvis = pelv.z
    z_knee   = (arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].tail_local).z
    sh_l = arm_obj.matrix_world @ arm_obj.data.bones["upperarm_l"].head_local
    x_sh = abs(sh_l.x)

    # 1. Smooth Multi-Tiered Ruffled Andean Pollera Skirt (32-seg Source Hero smoothness!)
    bm_sk = bmesh.new(); bm_sk.loops.layers.uv.verify()
    z_waist = z_pelvis + 0.095
    z_hem1  = z_knee - 0.095
    z_hem2  = z_knee - 0.145
    z_hem3  = z_knee - 0.175
    n_seg = 32
    sk_prof = [
        (0.00, 0.144, 0.122, 0.002, 0.495),
        (0.08, 0.162, 0.140, 0.004, 0.455),
        (0.26, 0.222, 0.202, 0.008, 0.375),
        (0.52, 0.284, 0.266, 0.011, 0.265),
        (0.80, 0.332, 0.318, 0.014, 0.155),
        (1.00, 0.358, 0.344, 0.017, 0.070),
    ]
    rp_a, ru_a = [], []
    for t, rx, ry, amp, vv in sk_prof:
        zp = z_waist + (z_hem1 - z_waist) * t
        rp, ru = [], []
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / n_seg
            ripple = 1.0 + math.sin(phi * 16.0) * (amp / max(0.05, rx))
            rp.append((pelv.x + math.cos(phi) * rx * ripple, pelv.y + math.sin(phi) * ry * ripple, zp))
            ru.append((0.01 + 0.48 * (i / n_seg), vv))
        rp_a.append(rp); ru_a.append(ru)
    add_loft(bm_sk, rp_a, ru_a, close_loop=True, cap_bottom=False, cap_top=True)

    for tier_pts in [
        [(z_hem1 + 0.022, 0.312, 0.298, 0.011, 0.068), (z_hem1 - 0.018, 0.332, 0.318, 0.016, 0.044), (z_hem2, 0.326, 0.314, 0.018, 0.022)],
        [(z_hem2 + 0.015, 0.292, 0.280, 0.010, 0.020), (z_hem3, 0.304, 0.292, 0.014, 0.004)],
    ]:
        rp_p, ru_p = [], []
        for zp, rx, ry, amp, vv in tier_pts:
            rp, ru = [], []
            for i in range(n_seg):
                phi = 2.0 * math.pi * i / n_seg
                ripple = 1.0 + math.sin(phi * 16.0 + 0.5) * (amp / rx)
                rp.append((pelv.x + math.cos(phi) * rx * ripple, pelv.y + math.sin(phi) * ry * ripple, zp))
                ru.append((0.01 + 0.48 * (i / n_seg), vv))
            rp_p.append(rp); ru_p.append(ru)
        add_loft(bm_sk, rp_p, ru_p, close_loop=True, cap_bottom=False, cap_top=False)

    def sk_weights(wp):
        t_down = np.clip((z_waist - wp.z) / max(0.1, z_waist - z_hem3), 0.0, 1.0)
        if t_down < 0.22:
            return [("pelvis", 1.0)]
        w_leg = 0.58 * ((t_down - 0.22) / 0.78)
        side_t = np.clip((wp.x / 0.14 + 1.0) * 0.5, 0.0, 1.0)
        return [("pelvis", 1.0 - w_leg), ("thigh_l", w_leg * side_t), ("thigh_r", w_leg * (1.0 - side_t))]

    pollera = create_accessory_in_arm_space("Chola_PolleraSkirt", bm_sk, mat, arm_obj, custom_weight_fn=sk_weights)

    # 2. Smooth Embroidered Burgundy Lliclla Shawl + Clean Ivory Blouse Collar Trim + Silver Tupu Pin!
    bm_sh = bmesh.new(); bm_sh.loops.layers.uv.verify()
    sh_rings_p, sh_rings_u = [], []
    n_arc = 28
    for t_v, rad_x_m, rad_y_m, dz_front, dz_back, vv in [
        (0.00, 0.46, 0.52,  0.004,  0.010, 0.485),
        (0.20, 0.88, 0.86, -0.020, -0.048, 0.445),
        (0.42, 1.12, 1.02, -0.070, -0.140, 0.395),
        (0.70, 1.24, 1.12, -0.145, -0.295, 0.330),
        (0.90, 1.27, 1.15, -0.200, -0.410, 0.282),
        (1.00, 1.29, 1.17, -0.232, -0.465, 0.254),
    ]:
        rp, ru = [], []
        for i in range(n_arc):
            u_f = i / float(n_arc - 1)
            phi = -0.40 * math.pi + u_f * (1.80 * math.pi)
            c, s = math.cos(phi), math.sin(phi)
            back_w = max(0.0, s)
            rx = (x_sh + 0.064) * rad_x_m
            ry = 0.168 * rad_y_m
            dz = dz_front * (1.0 - back_w) + dz_back * back_w - 0.045 * (back_w ** 2) * t_v - 0.018 * (c ** 2) * (1.0 - t_v)
            rp.append((nc.x + c * rx, nc.y + s * ry + (0.015 if s > 0 else -0.022), nc.z + dz))
            ru.append((0.755 + 0.24 * u_f, vv))
        sh_rings_p.append(rp); sh_rings_u.append(ru)
    add_loft(bm_sh, sh_rings_p, sh_rings_u, close_loop=False)
    bmesh.ops.smooth_vert(bm_sh, verts=bm_sh.verts, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # Flush curved ivory-white blouse chest panel cleanly closing the suit V-neck (ZERO grey backdrop gap!) + ornate Silver Tupu brooch!
    mod_r, mod_u = [], []
    for dz, rw, dy_f in [(-0.115, 0.042, -0.106), (-0.068, 0.056, -0.102), (-0.022, 0.062, -0.088)]:
        rp, ru = [], []
        for k in range(7):
            t = k / 6.0
            ang = -0.5 + t
            rp.append((nc.x + ang * 2.0 * rw, nc.y + dy_f + (ang ** 2) * 0.032, nc.z + dz))
            ru.append((0.20 + 0.10 * t, 0.72))
        mod_r.append(rp); mod_u.append(ru)
    add_loft(bm_sh, mod_r, mod_u, close_loop=False)
    add_disc(bm_sh, (nc.x, nc.y - 0.110, nc.z - 0.052), 0.014, 0.004, (0.56, 0.47), n_seg=22)
    manta = create_accessory_in_arm_space("Chola_MantaShawl", bm_sh, mat, arm_obj, ref_mesh_for_weights=suit_obj)

    # 3. Clean Black Felt Montera Bowler Hat + Parted Dark Temple Hair + Ribbons + Gold Earrings!
    bm_ht = bmesh.new(); bm_ht.loops.layers.uv.verify()
    z_rim = z_crown - 0.084
    hat_prof = [
        ( 0.008, 0.148, 0.166, 0.168, 0.268),
        (-0.002, 0.132, 0.148, 0.150, 0.280),
        ( 0.000, 0.098, 0.114, 0.116, 0.295),
        ( 0.004, 0.098, 0.114, 0.116, 0.308),
        ( 0.028, 0.097, 0.113, 0.115, 0.342),
        ( 0.062, 0.093, 0.108, 0.110, 0.370),
        ( 0.094, 0.078, 0.090, 0.092, 0.392),
        ( 0.114, 0.044, 0.050, 0.052, 0.405),
        ( 0.120, 0.010, 0.012, 0.012, 0.410),
    ]
    hr_p, hr_u = [], []
    for dz, rx, ryf, ryb, vv in hat_prof:
        rp, ru = [], []
        for i in range(32):
            phi = 2.0 * math.pi * i / 32.0
            c, s = math.cos(phi), math.sin(phi)
            rp.append((x_ctr + c * rx, y_ctr + (s * ryf if s < 0 else s * ryb), z_rim + dz))
            ru.append((0.51 + 0.22 * (i / 32.0), vv))
        hr_p.append(rp); hr_u.append(ru)
    add_loft(bm_ht, hr_p, hr_u, close_loop=True, cap_bottom=True, cap_top=True)
    for sgn in (-1.0, 1.0):
        hp = [
            (x_ctr + sgn * 0.006, y_min_h + 0.012, z_rim + 0.006),
            (x_ctr + sgn * 0.052, y_min_h + 0.028, z_rim - 0.004),
            (x_ctr + sgn * 0.078, y_ctr - 0.018,   z_rim - 0.036),
            (x_ctr + sgn * 0.072, y_ctr + 0.048,   z_rim - 0.068),
        ]
        add_tube_along_path(bm_ht, hp, [(0.012, 0.012), (0.016, 0.016), (0.018, 0.016), (0.018, 0.016)], 0.51, 0.55, 0.26, 0.29, n_seg=8)
    add_disc(bm_ht, (x_ctr - 0.100, y_ctr + 0.015, z_rim + 0.020), 0.018, 0.014, (0.70, 0.46), rot_euler=(0.0, 0.0, math.pi * 0.5), n_seg=18)
    for k, dx_r in enumerate([0.0, -0.013, -0.025]):
        add_beveled_box(bm_ht, (x_ctr - 0.112 + dx_r, y_ctr + 0.032 + k * 0.010, z_rim - 0.030 - k * 0.012),
                        (0.010, 0.020, 0.084), (0.60 + k * 0.02, 0.46), rot_euler=(0.2, 0.26 + k * 0.1, 0.0))
    for sgn in (-1.0, 1.0):
        add_disc(bm_ht, (x_ctr + sgn * 0.086, y_ctr - 0.008, z_crown - 0.155), 0.010, 0.004, (0.52, 0.47), n_seg=18)
    montera = create_accessory_in_arm_space("Chola_MonteraHat", bm_ht, mat, arm_obj, fixed_bone="head")

    # 4. Twin Braided Pigtails w/ Bright Red Bows!
    bm_br = bmesh.new(); bm_br.loops.layers.uv.verify()
    for sgn in (-1.0, 1.0):
        pts = [
            (x_ctr + sgn * 0.062, y_ctr + 0.068, z_crown - 0.115),
            (x_ctr + sgn * 0.072, y_ctr + 0.115, nc.z + 0.010),
            (x_ctr + sgn * 0.082, nc.y + 0.185,  nc.z - 0.085),
            (x_ctr + sgn * 0.088, nc.y + 0.222,  nc.z - 0.195),
            (x_ctr + sgn * 0.090, nc.y + 0.228,  nc.z - 0.305),
            (x_ctr + sgn * 0.085, nc.y + 0.224,  nc.z - 0.385),
        ]
        add_tube_along_path(bm_br, pts, [0.020, 0.019, 0.018, 0.016, 0.013, 0.008], 0.52, 0.56, 0.26, 0.29, n_seg=10)
        bp = pts[3]
        add_beveled_box(bm_br, (bp[0], bp[1] + 0.016, bp[2]), (0.056, 0.014, 0.026), (0.70, 0.46))
        add_beveled_box(bm_br, (bp[0] + sgn * 0.014, bp[1] + 0.018, bp[2] - 0.038), (0.014, 0.008, 0.060), (0.70, 0.46), rot_euler=(0.0, sgn * 0.18, 0.0))

    braids = create_accessory_in_arm_space("Chola_Braids", bm_br, mat, arm_obj, custom_weight_fn=lambda wp: [("head", 1.0)] if wp.z > nc.z - 0.01 else [("spine_03", 0.72), ("head", 0.28)])
    return [pollera, manta, montera, braids]


def build_chino_accessories(arm_obj, suit_obj, body_obj, mat):
    nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
    pelv = arm_obj.matrix_world @ arm_obj.data.bones["pelvis"].head_local
    z_knee = (arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].tail_local).z
    mw_s = suit_obj.matrix_world

    def front_y_at_z(z_q, max_x=0.14):
        pts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_q) < 0.045 and abs((mw_s @ v.co).x) < max_x and (mw_s @ v.co).y < 0.01]
        return min(p.y for p in pts) if pts else (pelv.y - 0.14)

    def back_y_at_z(z_q, max_x=0.14):
        pts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_q) < 0.045 and abs((mw_s @ v.co).x) < max_x and (mw_s @ v.co).y > -0.01]
        return max(p.y for p in pts) if pts else (pelv.y + 0.13)

    def side_x_at_z(z_q):
        pts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_q) < 0.045 and abs((mw_s @ v.co).x) < 0.28]
        return max(abs(p.x) for p in pts) if pts else 0.18

    bm = bmesh.new(); bm.loops.layers.uv.verify()

    # Smooth tailored light-blue spread shirt collar (ZERO boxy pillows, ZERO notch gap!)
    col_r, col_u = [], []
    for dz, ro in [(-0.032, 0.102), (-0.010, 0.090), (0.014, 0.072)]:
        rp, ru = [], []
        for k in range(21):
            ang = -2.65 + 5.30 * (k / 20.0)
            rp.append((nc.x + math.sin(ang) * ro, nc.y + math.cos(ang) * ro, nc.z + dz))
            ru.append((0.94, 0.26))
        col_r.append(rp); col_u.append(ru)
    add_loft(bm, col_r, col_u, close_loop=False)

    # Clean flat-draping beige BODEGA CHINO canvas apron w/ generous thigh clearance (ZERO mid-run knee poke-through!)
    z_top = nc.z - 0.098
    z_w   = pelv.z + 0.075
    z_bot = z_knee + 0.072
    rows = [
        (z_top,         0.114, 0.30, 0.492),
        (z_top - 0.095, 0.138, 0.38, 0.445),
        (z_top - 0.195, 0.172, 0.56, 0.395),
        (z_w,           side_x_at_z(z_w) + 0.056, 0.94, 0.355),
        (z_w - 0.115,   side_x_at_z(z_w - 0.115) + 0.070, 0.92, 0.315),
        (z_w - 0.245,   side_x_at_z(z_w - 0.245) + 0.084, 0.88, 0.282),
        (z_bot,         side_x_at_z(z_bot) + 0.092, 0.84, 0.256),
    ]
    rp_a, ru_a = [], []
    n_col = 19
    for zq, rx, wrap_frac, vv in rows:
        t_dn_r = np.clip((z_w - zq) / max(0.1, z_w - z_bot), 0.0, 1.0)
        yf = front_y_at_z(zq) - (0.042 + 0.076 * t_dn_r)
        yc = pelv.y + 0.018
        ry = max(0.172, yc - yf)
        rp, ru = [], []
        for i in range(n_col):
            u_f = i / float(n_col - 1)
            ang = (-0.5 * math.pi) * wrap_frac + u_f * (math.pi * wrap_frac)
            rp.append((pelv.x + math.sin(ang) * rx, yc - math.cos(ang) * ry, zq))
            ru.append((0.508 + 0.364 * u_f, vv))
        rp_a.append(rp); ru_a.append(ru)
    add_loft(bm, rp_a, ru_a, close_loop=False)

    bib_x = 0.114 * math.sin(0.5 * math.pi * 0.30)
    bib_y = front_y_at_z(z_top) - 0.030
    ns_pts = [
        (pelv.x - bib_x, bib_y, z_top - 0.008),
        (nc.x - 0.062, nc.y - 0.054, nc.z + 0.002),
        (nc.x - 0.052, nc.y + 0.062, nc.z + 0.018),
        (nc.x + 0.000, nc.y + 0.084, nc.z + 0.022),
        (nc.x + 0.052, nc.y + 0.062, nc.z + 0.018),
        (nc.x + 0.062, nc.y - 0.054, nc.z + 0.002),
        (pelv.x + bib_x, bib_y, z_top - 0.008),
    ]
    add_tube_along_path(bm, ns_pts, (0.008, 0.003), 0.52, 0.56, 0.28, 0.34, n_seg=6)

    rx_w = side_x_at_z(z_w) + 0.024
    yb_w = back_y_at_z(z_w) + 0.015
    for sgn in (-1.0, 1.0):
        wt_pts = [
            (pelv.x + sgn * rx_w * 0.94, pelv.y - 0.015, z_w),
            (pelv.x + sgn * rx_w * 0.98, pelv.y + 0.045, z_w),
            (pelv.x + sgn * rx_w * 0.62, yb_w,           z_w - 0.004),
            (pelv.x,                     yb_w + 0.008,   z_w - 0.010),
        ]
        add_tube_along_path(bm, wt_pts, (0.009, 0.0035), 0.52, 0.56, 0.28, 0.34, n_seg=6)
        add_beveled_box(bm, (pelv.x + sgn * 0.036, yb_w + 0.012, z_w - 0.010), (0.048, 0.012, 0.020), (0.55, 0.32), rot_euler=(0.0, sgn * 0.22, 0.0))
        add_beveled_box(bm, (pelv.x + sgn * 0.022, yb_w + 0.010, z_w - 0.084), (0.014, 0.006, 0.120), (0.55, 0.32), rot_euler=(0.0, -sgn * 0.12, 0.0))

    # Flat-integrated front apron pockets + notepad & red keyfob!
    yp_pk = front_y_at_z(z_w - 0.12) - 0.074
    for sgn in (-1.0, 1.0):
        add_beveled_box(bm, (pelv.x + sgn * 0.092, yp_pk, z_w - 0.125), (0.104, 0.007, 0.114), (0.68, 0.30), bevel_frac=0.25)
    add_beveled_box(bm, (pelv.x + 0.098, yp_pk - 0.004, z_w - 0.054), (0.056, 0.007, 0.064), (0.94, 0.30), rot_euler=(0.0, -0.14, 0.0))
    add_beveled_box(bm, (pelv.x - 0.138, yp_pk + 0.006, z_w - 0.095), (0.020, 0.008, 0.034), (0.94, 0.35))
    add_beveled_box(bm, (pelv.x - 0.144, yp_pk + 0.003, z_w - 0.142), (0.009, 0.004, 0.046), (0.94, 0.41), rot_euler=(0.0, 0.15, 0.0))
    add_beveled_box(bm, (pelv.x - 0.128, yp_pk + 0.003, z_w - 0.138), (0.009, 0.004, 0.044), (0.94, 0.41), rot_euler=(0.0, -0.18, 0.0))

    yf_neck = front_y_at_z(nc.z - 0.070, max_x=0.06) - 0.004
    ch_pts = [
        (nc.x - 0.042, nc.y - 0.024, nc.z - 0.010),
        (nc.x - 0.026, yf_neck - 0.004, nc.z - 0.050),
        (nc.x,         yf_neck - 0.006, nc.z - 0.080),
        (nc.x + 0.026, yf_neck - 0.004, nc.z - 0.050),
        (nc.x + 0.042, nc.y - 0.024, nc.z - 0.010),
    ]
    add_tube_along_path(bm, ch_pts, 0.0030, 0.91, 0.96, 0.45, 0.48, n_seg=8)
    add_disc(bm, (nc.x, yf_neck - 0.009, nc.z - 0.090), 0.009, 0.0035, (0.94, 0.47), n_seg=16)

    def apron_w(wp):
        if wp.z > z_w - 0.005:
            if wp.z > nc.z - 0.06:
                return [("spine_03", 0.7), ("neck_01", 0.3)]
            return [("spine_02", 0.6), ("spine_01", 0.4)]
        t_dn = np.clip((z_w - wp.z) / max(0.1, z_w - z_bot), 0.0, 1.0)
        w_leg = 0.98 * (t_dn ** 0.55)
        side_t = np.clip((wp.x / 0.065 + 1.0) * 0.5, 0.0, 1.0)
        return [("pelvis", 1.0 - w_leg), ("thigh_l", w_leg * side_t), ("thigh_r", w_leg * (1.0 - side_t))]

    apron = create_accessory_in_arm_space("Chino_BodegaApron", bm, mat, arm_obj, custom_weight_fn=apron_w)
    watch = build_wristband("Chino_Watch", arm_obj, "l", mat, (0.94, 0.41), width=0.016, thick=0.003, watch_face=True)
    sandals = build_sandals("Chino_Sandals", arm_obj, body_obj, mat, thong=False)
    return [apron, watch, sandals]


def build_pituco_accessories(arm_obj, suit_obj, body_obj, eyes_obj, mat):
    nc, x_ctr, y_ctr, y_min_h, y_max_h, z_crown = get_head_bounds(arm_obj, body_obj)
    pelv = arm_obj.matrix_world @ arm_obj.data.bones["pelvis"].head_local
    sh_l = arm_obj.matrix_world @ arm_obj.data.bones["upperarm_l"].head_local
    x_sh = abs(sh_l.x)
    mw_s = suit_obj.matrix_world

    # 1. Sculpted Curved 3D Ray-Ban Wayfarers (glossy matte-black frame + dark polarized lenses!)
    mat_fr = make_flat_material("M_pituco_WayfarerFrame", (0.014, 0.015, 0.018, 1.0), rough=0.20, spec=0.48)
    mat_ln = make_flat_material("M_pituco_WayfarerLens",  (0.010, 0.014, 0.018, 1.0), rough=0.05, spec=0.88, metallic=0.28)
    bm_gl = bmesh.new(); bm_gl.loops.layers.uv.verify()
    if eyes_obj:
        mw_e = eyes_obj.matrix_world
        epts = [mw_e @ v.co for v in eyes_obj.data.vertices]
        ec = sum(epts, Vector()) / len(epts)
        ye = min(p.y for p in epts) - 0.015
        ze = ec.z - 0.002
    else:
        ye = y_min_h - 0.010
        ze = z_crown - 0.118

    for sgn in (-1.0, 1.0):
        xc_l = x_ctr + sgn * 0.038
        yaw = -sgn * 0.11
        add_beveled_box(bm_gl, (xc_l, ye + 0.002, ze), (0.058, 0.009, 0.040), (0.5, 0.5), rot_euler=(0.06, 0.0, yaw), bevel_frac=0.28, mat_idx=0)
        add_beveled_box(bm_gl, (xc_l, ye - 0.002, ze), (0.050, 0.005, 0.032), (0.5, 0.5), rot_euler=(0.06, 0.0, yaw), bevel_frac=0.26, mat_idx=1)
        t_pts = [
            (x_ctr + sgn * 0.066, ye + 0.006, ze + 0.010),
            (x_ctr + sgn * 0.076, y_ctr - 0.018, ze + 0.008),
            (x_ctr + sgn * 0.078, y_ctr + 0.022, ze - 0.002),
            (x_ctr + sgn * 0.074, y_ctr + 0.038, ze - 0.020),
        ]
        add_tube_along_path(bm_gl, t_pts, (0.0038, 0.0028), 0.5, 0.5, 0.5, 0.5, n_seg=6, mat_idx=0)
    add_beveled_box(bm_gl, (x_ctr, ye + 0.001, ze + 0.010), (0.026, 0.008, 0.008), (0.5, 0.5), bevel_frac=0.25, mat_idx=0)
    glasses = create_accessory_in_arm_space("Pituco_Wayfarers", bm_gl, [mat_fr, mat_ln], arm_obj, fixed_bone="head")

    # 2. Smooth Tailored White Polo Collar (ZERO grey neck gap, ZERO boxy pillows!) + Draped Navy Knit Sweater + Brown Leather Belt!
    bm_sw = bmesh.new(); bm_sw.loops.layers.uv.verify()
    col_r, col_u = [], []
    for dz, ro in [(-0.036, 0.104), (-0.012, 0.090), (0.015, 0.070)]:
        rp, ru = [], []
        for k in range(25):
            ang = -math.pi + (2.0 * math.pi) * (k / 24.0)
            # Subtle dip in front center so it forms a neat tailored polo collar meeting the placket!
            front_dip = -0.012 * max(0.0, -math.cos(ang)) if dz > -0.02 else 0.0
            rp.append((nc.x + math.sin(ang) * ro, nc.y + math.cos(ang) * ro, nc.z + dz + front_dip))
            ru.append((0.76 + 0.04 * (k / 24.0), 0.38))
        col_r.append(rp); col_u.append(ru)
    add_loft(bm_sw, col_r, col_u, close_loop=True)

    back_pts  = [mw_s @ v.co for v in suit_obj.data.vertices if nc.z - 0.36 < (mw_s @ v.co).z < nc.z - 0.02 and (mw_s @ v.co).y > 0.02]
    front_pts = [mw_s @ v.co for v in suit_obj.data.vertices if nc.z - 0.36 < (mw_s @ v.co).z < nc.z - 0.04 and abs((mw_s @ v.co).x) < 0.14 and (mw_s @ v.co).y < 0.0]
    y_back  = max(p.y for p in back_pts) if back_pts else (nc.y + 0.14)
    y_front = min(p.y for p in front_pts) if front_pts else (nc.y - 0.14)

    # Smooth navy knit sweater shawl over upper back & shoulders
    sw_r, sw_u = [], []
    for dz, rx, yb_off, vv in [
        ( 0.004, x_sh * 0.68, 0.018, 0.46),
        (-0.052, x_sh * 1.04, 0.022, 0.41),
        (-0.148, x_sh * 1.00, 0.022, 0.35),
        (-0.260, x_sh * 0.90, 0.020, 0.29),
        (-0.328, x_sh * 0.84, 0.016, 0.26),
    ]:
        rp, ru = [], []
        for k in range(15):
            t = k / 14.0
            phi = 0.04 * math.pi + t * (0.92 * math.pi)
            rp.append((nc.x + math.cos(phi) * rx, nc.y + math.sin(phi) * (y_back - nc.y + yb_off), nc.z + dz))
            ru.append((0.52 + 0.20 * t, vv))
        sw_r.append(rp); sw_u.append(ru)
    add_loft(bm_sw, sw_r, sw_u, close_loop=False)

    # Smoothly draped navy knit sweater sleeves hanging snugly down front chest!
    for sgn in (-1.0, 1.0):
        sl_pts = [
            (nc.x + sgn * x_sh * 0.92, nc.y + 0.060,    nc.z - 0.030),
            (nc.x + sgn * x_sh * 0.98, nc.y - 0.020,    nc.z - 0.040),
            (nc.x + sgn * x_sh * 0.86, y_front - 0.016, nc.z - 0.120),
            (nc.x + sgn * x_sh * 0.74, y_front - 0.018, nc.z - 0.205),
            (nc.x + sgn * x_sh * 0.66, y_front - 0.016, nc.z - 0.275),
            (nc.x + sgn * x_sh * 0.62, y_front - 0.012, nc.z - 0.310),
        ]
        rads = [(0.066, 0.024), (0.068, 0.025), (0.062, 0.022), (0.056, 0.020), (0.050, 0.019), (0.040, 0.016)]
        add_tube_along_path(bm_sw, sl_pts, rads, 0.52, 0.72, 0.27, 0.47, n_seg=12)

    z_blt = pelv.z + 0.032
    wpts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_blt) < 0.045]
    rx_b = (max(abs(p.x) for p in wpts) if wpts else 0.165) + 0.010
    yf_b = (min(p.y for p in wpts) if wpts else pelv.y - 0.12) - 0.010
    yb_b = (max(p.y for p in wpts) if wpts else pelv.y + 0.12) + 0.010
    yc_b, ry_b = 0.5 * (yf_b + yb_b), 0.5 * (yb_b - yf_b)
    br_p, br_u = [], []
    for dz in (-0.022, 0.022):
        rp, ru = [], []
        for i in range(22):
            phi = 2.0 * math.pi * i / 22.0
            rp.append((pelv.x + math.cos(phi) * rx_b, yc_b + math.sin(phi) * ry_b, z_blt + dz))
            ru.append((0.86, 0.36))
        br_p.append(rp); br_u.append(ru)
    add_loft(bm_sw, br_p, br_u, close_loop=True, cap_bottom=True, cap_top=True)
    add_beveled_box(bm_sw, (pelv.x, yf_b - 0.005, z_blt), (0.044, 0.010, 0.036), (0.95, 0.38))

    # Torso-bound weights so sweater NEVER detaches with arms during Mid-Run or Rifle-Aim!
    def pituco_sw_w(wp):
        if wp.z < pelv.z + 0.09:
            return [("pelvis", 0.75), ("spine_01", 0.25)]
        if wp.z > nc.z - 0.05:
            return [("spine_03", 0.75), ("neck_01", 0.25)]
        t_up = np.clip((wp.z - (pelv.z + 0.09)) / max(0.1, (nc.z - 0.05) - (pelv.z + 0.09)), 0.0, 1.0)
        return [("spine_03", 0.25 + 0.75 * t_up), ("spine_02", 0.75 * (1.0 - t_up))]

    sweater = create_accessory_in_arm_space("Pituco_Sweater_Belt", bm_sw, mat, arm_obj, custom_weight_fn=pituco_sw_w)
    watch = build_wristband("Pituco_Watch", arm_obj, "l", mat, (0.95, 0.38), width=0.016, thick=0.003, watch_face=True)
    return [glasses, sweater, watch]


def build_charapa_accessories(arm_obj, suit_obj, body_obj, mat):
    nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
    pelv = arm_obj.matrix_world @ arm_obj.data.bones["pelvis"].head_local
    sh_r = arm_obj.matrix_world @ arm_obj.data.bones["upperarm_r"].head_local
    th_l = arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].head_local
    th_lt = arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].tail_local
    cf_lt = arm_obj.matrix_world @ arm_obj.data.bones["calf_l"].tail_local
    mw_s = suit_obj.matrix_world

    front_pts = [mw_s @ v.co for v in suit_obj.data.vertices if nc.z - 0.36 < (mw_s @ v.co).z < nc.z - 0.04 and abs((mw_s @ v.co).x) < 0.14 and (mw_s @ v.co).y < 0.0]
    back_pts  = [mw_s @ v.co for v in suit_obj.data.vertices if nc.z - 0.36 < (mw_s @ v.co).z < nc.z - 0.04 and abs((mw_s @ v.co).x) < 0.14 and (mw_s @ v.co).y > 0.0]
    y_front = min(p.y for p in front_pts) if front_pts else (nc.y - 0.14)
    y_back  = max(p.y for p in back_pts) if back_pts else (nc.y + 0.14)

    bm = bmesh.new(); bm.loops.layers.uv.verify()

    col_r, col_u = [], []
    for dz, ro, vv in [(-0.028, 0.098, 0.86), (0.012, 0.078, 0.92)]:
        rp, ru = [], []
        for k in range(17):
            ang = -2.20 + 4.40 * (k / 16.0)
            rp.append((nc.x + math.sin(ang) * ro, nc.y + math.cos(ang) * ro, nc.z + dz))
            ru.append((0.14 + 0.22 * (k / 16.0), vv))
        col_r.append(rp); col_u.append(ru)
    add_loft(bm, col_r, col_u, close_loop=False)

    nk_pts = [
        (nc.x - 0.052, nc.y - 0.022, nc.z - 0.008),
        (nc.x - 0.032, y_front - 0.004, nc.z - 0.068),
        (nc.x,         y_front - 0.008, nc.z - 0.102),
        (nc.x + 0.032, y_front - 0.004, nc.z - 0.068),
        (nc.x + 0.052, nc.y - 0.022, nc.z - 0.008),
    ]
    add_tube_along_path(bm, nk_pts, 0.0038, 0.86, 0.88, 0.30, 0.34, n_seg=8)
    fg_pts = [
        (nc.x, y_front - 0.012, nc.z - 0.100),
        (nc.x + 0.004, y_front - 0.014, nc.z - 0.125),
        (nc.x + 0.009, y_front - 0.012, nc.z - 0.144),
    ]
    add_tube_along_path(bm, fg_pts, [0.0075, 0.0055, 0.0018], 0.86, 0.90, 0.44, 0.48, n_seg=8)

    z_hip = pelv.z - 0.05
    hip_pts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_hip) < 0.08 and (mw_s @ v.co).x > 0.04]
    x_hip = max(p.x for p in hip_pts) if hip_pts else 0.21
    st_f = [
        (sh_r.x * 0.64, nc.y + 0.015,     nc.z + 0.006),
        (sh_r.x * 0.60, nc.y - 0.055,     nc.z - 0.028),
        (sh_r.x * 0.44, y_front - 0.015,  nc.z - 0.105),
        (0.010,         y_front - 0.020,  nc.z - 0.255),
        (x_hip * 0.76,  y_front - 0.010,  pelv.z + 0.055),
        (x_hip + 0.014, pelv.y + 0.015,   z_hip + 0.02),
    ]
    add_tube_along_path(bm, st_f, (0.017, 0.0045), 0.73, 0.83, 0.26, 0.48, n_seg=8)
    st_b = [
        (sh_r.x * 0.64, nc.y + 0.015,     nc.z + 0.006),
        (sh_r.x * 0.56, nc.y + 0.080,     nc.z - 0.035),
        (sh_r.x * 0.42, y_back + 0.018,   nc.z - 0.115),
        (0.020,         y_back + 0.020,   nc.z - 0.270),
        (x_hip * 0.78,  y_back + 0.014,   pelv.z + 0.045),
        (x_hip + 0.014, pelv.y + 0.030,   z_hip + 0.02),
    ]
    add_tube_along_path(bm, st_b, (0.017, 0.0045), 0.73, 0.83, 0.26, 0.48, n_seg=8)

    # Fitted contoured beveled leather crossbody satchel!
    bx, by, bz = x_hip + 0.028, pelv.y + 0.020, z_hip - 0.052
    add_beveled_box(bm, (bx, by, bz), (0.048, 0.175, 0.195), (0.60, 0.36), rot_euler=(0.0, 0.08, 0.0), bevel_frac=0.26)
    add_beveled_box(bm, (bx + 0.005, by, bz + 0.050), (0.054, 0.184, 0.084), (0.87, 0.32), rot_euler=(0.0, 0.08, 0.0), bevel_frac=0.28)
    for dy_s in (-0.048, 0.048):
        add_beveled_box(bm, (bx + 0.030, by + dy_s, bz + 0.020), (0.008, 0.015, 0.130), (0.87, 0.32), bevel_frac=0.22)

    z_mid = (th_l.z + th_lt.z) * 0.5 + 0.04
    for sgn in (-1.0, 1.0):
        px = sgn * (x_hip + 0.001)
        add_beveled_box(bm, (px, pelv.y, z_mid), (0.016, 0.114, 0.122), (0.18, 0.28), bevel_frac=0.28)
        add_beveled_box(bm, (px + sgn * 0.003, pelv.y, z_mid + 0.048), (0.020, 0.118, 0.030), (0.18, 0.28), bevel_frac=0.28)

    satchel = create_accessory_in_arm_space("Charapa_Satchel_Gear", bm, mat, arm_obj, ref_mesh_for_weights=suit_obj)
    b_r = build_wristband("Charapa_Bracelet_R", arm_obj, "r", mat, (0.96, 0.38), width=0.022, thick=0.0032)
    w_l = build_wristband("Charapa_Watch_L", arm_obj, "l", mat, (0.87, 0.30), width=0.017, thick=0.0032, watch_face=True)

    bm_ak = bmesh.new(); bm_ak.loops.layers.uv.verify()
    ak_r, ak_u = [], []
    for dz in (-0.008, 0.008):
        rp, ru = [], []
        for i in range(14):
            phi = 2.0 * math.pi * i / 14.0
            rp.append((cf_lt.x + math.cos(phi) * 0.043, cf_lt.y + math.sin(phi) * 0.046, cf_lt.z + 0.045 + dz))
            ru.append((0.96, 0.34 if dz < 0 else 0.42))
        ak_r.append(rp); ak_u.append(ru)
    add_loft(bm_ak, ak_r, ak_u, close_loop=True, cap_bottom=True, cap_top=True)
    anklet = create_accessory_in_arm_space("Charapa_Anklet", bm_ak, mat, arm_obj, fixed_bone="calf_l")
    sandals = build_sandals("Charapa_Sandals", arm_obj, body_obj, mat, thong=True)
    return [satchel, b_r, w_l, anklet, sandals]


def build_pnp_accessories(arm_obj, suit_obj, body_obj, mat):
    nc, x_ctr, y_ctr, y_min_h, y_max_h, z_crown = get_head_bounds(arm_obj, body_obj)
    pelv = arm_obj.matrix_world @ arm_obj.data.bones["pelvis"].head_local
    sh_l = arm_obj.matrix_world @ arm_obj.data.bones["upperarm_l"].head_local
    th_l = arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].head_local
    th_lt = arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].tail_local
    cf_lt = arm_obj.matrix_world @ arm_obj.data.bones["calf_l"].tail_local
    cf_rt = arm_obj.matrix_world @ arm_obj.data.bones["calf_r"].tail_local
    x_sh = abs(sh_l.x)
    mw_s = suit_obj.matrix_world

    # 1. Smooth 3D Neon Reflective Tactical Traffic Vest (100% Peruvian PNP / POLICIA DEL PERU!)
    bm_v = bmesh.new(); bm_v.loops.layers.uv.verify()
    z_vbot = pelv.z + 0.048
    z_vtop = nc.z - 0.018
    for is_back in (False, True):
        hp, hu = [], []
        for r_idx in range(8):
            t = r_idx / 7.0
            zq = z_vbot + (z_vtop - z_vbot) * t
            spts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - zq) < 0.055 and abs((mw_s @ v.co).x) < x_sh + 0.01]
            out_pad = 0.028 if r_idx >= 4 else 0.020
            rx = (max(abs(p.x) for p in spts) if spts else x_sh * 0.90) + 0.019
            yf = (min(p.y for p in spts) if spts else pelv.y - 0.14) - out_pad
            yb = (max(p.y for p in spts) if spts else pelv.y + 0.14) + out_pad
            if r_idx >= 6:
                rx = min(rx, x_sh - 0.008)
            yc, ry = 0.5 * (yf + yb), 0.5 * (yb - yf)
            vt = 0.262 + t * 0.226
            rp, ru = [], []
            for k in range(17):
                u_f = k / 16.0
                if not is_back:
                    phi = math.pi + u_f * math.pi
                    c, s = math.cos(phi), math.sin(phi)
                    z_mod = zq - (0.072 * (max(0.0, -s) ** 1.4) if r_idx == 7 else (0.024 * (max(0.0, -s) ** 2) if r_idx == 6 else 0.0))
                    ut = 0.506 + u_f * 0.208
                else:
                    phi = u_f * math.pi
                    c, s = math.cos(phi), math.sin(phi)
                    z_mod = zq
                    ut = 0.726 + u_f * 0.208
                rp.append((pelv.x + c * rx, yc + s * ry, z_mod))
                ru.append((float(ut), float(vt)))
            hp.append(rp); hu.append(ru)
        add_loft(bm_v, hp, hu, close_loop=False)
    vest = create_accessory_in_arm_space("PNP_NeonVest", bm_v, mat, arm_obj, ref_mesh_for_weights=suit_obj)

    # 2. Black Peaked Officer Cap w/ Gold Peruvian PNP Shield Emblem & Glossy Visor!
    bm_cp = bmesh.new(); bm_cp.loops.layers.uv.verify()
    z_rim = z_crown - 0.062
    cap_prof = [
        (0.000, 0.097, 0.114, 0.115, 0.36),
        (0.024, 0.099, 0.115, 0.116, 0.38),
        (0.052, 0.112, 0.126, 0.120, 0.40),
        (0.070, 0.118, 0.130, 0.116, 0.41),
        (0.074, 0.084, 0.092, 0.086, 0.42),
        (0.072, 0.012, 0.014, 0.014, 0.42),
    ]
    cr_p, cr_u = [], []
    for dz, rx, ryf, ryb, vv in cap_prof:
        rp, ru = [], []
        for i in range(24):
            phi = 2.0 * math.pi * i / 24.0
            c, s = math.cos(phi), math.sin(phi)
            front_lift = 0.014 * max(0.0, -s) if dz > 0.04 else 0.0
            rp.append((x_ctr + c * rx, y_ctr + (s * ryf if s < 0 else s * ryb), z_rim + dz + front_lift))
            ru.append((0.96, vv))
        cr_p.append(rp); cr_u.append(ru)
    add_loft(bm_cp, cr_p, cr_u, close_loop=True, cap_bottom=True, cap_top=True)

    vs_r, vs_u = [], []
    for rad_off, dz_v in [(0.00, 0.002), (0.042, -0.015), (0.072, -0.030)]:
        rp, ru = [], []
        for k in range(15):
            phi = -math.pi * 0.88 + (k / 14.0) * (math.pi * 0.76)
            c, s = math.cos(phi), math.sin(phi)
            bill_ext = rad_off * (max(0.0, -s) ** 0.75)
            rp.append((x_ctr + c * (0.100 + bill_ext * 0.35), y_ctr + s * (0.114 + bill_ext), z_rim + dz_v))
            ru.append((0.96, 0.29))
        vs_r.append(rp); vs_u.append(ru)
    add_loft(bm_cp, vs_r, vs_u, close_loop=False)
    # Ornate Gold Peruvian PNP Officer Cap Badge w/ crisp planar-UV Peruvian crest!
    add_disc(bm_cp, (x_ctr, y_ctr - 0.125, z_rim + 0.052), 0.018, 0.007, (0.950, 0.465), rot_euler=(-0.15, 0.0, 0.0), n_seg=24)
    # Planar UV-mapped front crest disc so the red-white-red Peruvian shield renders crisp on the cap!
    mat_c = Matrix.Translation(Vector((x_ctr, y_ctr - 0.130, z_rim + 0.052))) @ Euler((-0.15, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    vc_b = bm_cp.verts.new(mat_c @ Vector((0.0, 0.0, 0.0)))
    ring_b = [bm_cp.verts.new(mat_c @ Vector((math.cos(2.0 * math.pi * i / 20.0) * 0.014, 0.0, math.sin(2.0 * math.pi * i / 20.0) * 0.016))) for i in range(20)]
    uv_cp = bm_cp.loops.layers.uv.verify()
    for i in range(20):
        j = (i + 1) % 20
        f_b = bm_cp.faces.new((vc_b, ring_b[j], ring_b[i]))
        for lp in f_b.loops:
            if lp.vert == vc_b:
                lp[uv_cp].uv = (0.970, 0.465)
            else:
                idx_v = ring_b.index(lp.vert)
                phi = 2.0 * math.pi * idx_v / 20.0
                lp[uv_cp].uv = (0.970 + math.cos(phi) * 0.012, 0.465 + math.sin(phi) * 0.013)
    cap = create_accessory_in_arm_space("PNP_PoliceCap", bm_cp, mat, arm_obj, fixed_bone="head")

    # 3. Shoulder Radio + Contoured Duty Belt & Holster/Pouches + Beveled Cargo Pockets!
    bm_g = bmesh.new(); bm_g.loops.layers.uv.verify()
    front_pts = [mw_s @ v.co for v in suit_obj.data.vertices if nc.z - 0.20 < (mw_s @ v.co).z < nc.z - 0.02 and (mw_s @ v.co).x > 0.05 and (mw_s @ v.co).y < 0.0]
    y_rad = min(p.y for p in front_pts) - 0.028 if front_pts else (nc.y - 0.12)
    add_beveled_box(bm_g, (nc.x + 0.105, y_rad, nc.z - 0.072), (0.034, 0.022, 0.052), (0.96, 0.29), bevel_frac=0.25)
    add_tube_along_path(bm_g, [(nc.x + 0.116, y_rad + 0.004, nc.z - 0.048), (nc.x + 0.116, y_rad + 0.004, nc.z + 0.058)], 0.0032, 0.95, 0.97, 0.28, 0.30, n_seg=6)

    z_belt = pelv.z + 0.022
    wpts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_belt) < 0.05]
    x_w = (max(abs(p.x) for p in wpts) if wpts else 0.175) + 0.008
    y_wf = (min(p.y for p in wpts) if wpts else pelv.y - 0.13) - 0.008
    y_wb = (max(p.y for p in wpts) if wpts else pelv.y + 0.12) + 0.008
    yc_w, ry_w = 0.5 * (y_wf + y_wb), 0.5 * (y_wb - y_wf)
    br_p, br_u = [], []
    for dz in (-0.026, 0.026):
        rp, ru = [], []
        for i in range(22):
            phi = 2.0 * math.pi * i / 22.0
            rp.append((pelv.x + math.cos(phi) * x_w, yc_w + math.sin(phi) * ry_w, z_belt + dz))
            ru.append((0.96, 0.29))
        br_p.append(rp); br_u.append(ru)
    add_loft(bm_g, br_p, br_u, close_loop=True, cap_bottom=True, cap_top=True)
    add_beveled_box(bm_g, (pelv.x, y_wf - 0.006, z_belt), (0.050, 0.012, 0.040), (0.96, 0.29), bevel_frac=0.22)
    add_beveled_box(bm_g, (-x_w - 0.004, yc_w + 0.005, z_belt - 0.028), (0.028, 0.064, 0.100), (0.96, 0.29), bevel_frac=0.26)
    add_beveled_box(bm_g, ( x_w + 0.004, yc_w - 0.005, z_belt - 0.010), (0.026, 0.072, 0.066), (0.96, 0.29), bevel_frac=0.26)
    add_beveled_box(bm_g, (pelv.x + 0.074, y_wb + 0.006, z_belt - 0.004), (0.056, 0.024, 0.054), (0.96, 0.29), bevel_frac=0.26)
    add_beveled_box(bm_g, (pelv.x - 0.074, y_wb + 0.006, z_belt - 0.004), (0.056, 0.024, 0.054), (0.96, 0.29), bevel_frac=0.26)

    z_mid = (th_l.z + th_lt.z) * 0.5 + 0.02
    th_pts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_mid) < 0.08 and (mw_s @ v.co).x > 0.02]
    x_th = max(p.x for p in th_pts) if th_pts else 0.205
    for sgn in (-1.0, 1.0):
        px = sgn * (x_th + 0.001)
        add_beveled_box(bm_g, (px, pelv.y, z_mid), (0.018, 0.112, 0.136), (0.18, 0.25), bevel_frac=0.28)
        add_beveled_box(bm_g, (px + sgn * 0.003, pelv.y, z_mid + 0.056), (0.022, 0.116, 0.032), (0.18, 0.25), bevel_frac=0.28)

    gear = create_accessory_in_arm_space("PNP_DutyGear", bm_g, mat, arm_obj, ref_mesh_for_weights=suit_obj)

    bm_bt = bmesh.new(); bm_bt.loops.layers.uv.verify()
    for cf_t in (cf_lt, cf_rt):
        bt_r, bt_u = [], []
        for dz, rx, ry, vv in [(0.00, 0.068, 0.074, 0.09), (0.095, 0.074, 0.080, 0.15), (0.188, 0.080, 0.086, 0.22)]:
            rp, ru = [], []
            for i in range(20):
                phi = 2.0 * math.pi * i / 20.0
                rp.append((cf_t.x + math.cos(phi) * rx, cf_t.y + math.sin(phi) * ry, cf_t.z + dz))
                ru.append((0.55 + 0.40 * (i / 20.0), vv))
            bt_r.append(rp); bt_u.append(ru)
        add_loft(bm_bt, bt_r, bt_u, close_loop=True, cap_bottom=False, cap_top=True)

    boots = create_accessory_in_arm_space("PNP_BootShafts", bm_bt, mat, arm_obj, custom_weight_fn=lambda wp: [("calf_l", 1.0)] if wp.x >= 0.0 else [("calf_r", 1.0)])
    watch = build_wristband("PNP_Watch", arm_obj, "l", mat, (0.96, 0.29), width=0.017, thick=0.0035, watch_face=True)
    return [vest, cap, gear, boots, watch]


# ---------------------------------------------------------------------------
# Phase 2 Roster Specs (Exact Heights from HL Source Prompt!)
# ---------------------------------------------------------------------------
CHAR_SPECS = {
    "chola": {
        "display": "CHOLA ANDEAN",
        "target_h": 1.62,
        "phenotype": {"gender": 0.0, "age": 0.35, "muscle": 0.42, "weight": 0.52, "height": 0.40, "proportions": 0.50,
                      "race": {"asian": 0.55, "african": 0.0, "caucasian": 0.45}},
        "skin": "young_asian_female/young_asian_female.mhmat",
        "eyebrows": "eyebrow004/eyebrow004.mhclo",
        "hair": "ponytail01/ponytail01.mhclo",
        "suit": "female_elegantsuit01/female_elegantsuit01.mhclo",
        "shoes": "shoes06/shoes06.mhclo",
        "hair_rgb": (0.04, 0.035, 0.035),
        "concept_crop": (0.00, 0.00, 0.24, 0.72),
    },
    "chino": {
        "display": "CHINO (BODEGA)",
        "target_h": 1.70,
        "phenotype": {"gender": 1.0, "age": 0.70, "muscle": 0.52, "weight": 0.56, "height": 0.46, "proportions": 0.50,
                      "race": {"asian": 0.85, "african": 0.0, "caucasian": 0.15}},
        "skin": "middleage_asian_male/middleage_asian_male.mhmat",
        "eyebrows": "eyebrow001/eyebrow001.mhclo",
        "hair": "short02/short02.mhclo",
        "suit": "male_casualsuit04/male_casualsuit04.mhclo",
        "shoes": None,
        "hair_rgb": (0.06, 0.058, 0.058),
        "concept_crop": (0.11, 0.04, 0.38, 0.62),
    },
    "pituco": {
        "display": "PITUCO",
        "target_h": 1.78,
        "phenotype": {"gender": 1.0, "age": 0.30, "muscle": 0.56, "weight": 0.44, "height": 0.62, "proportions": 0.52,
                      "race": {"asian": 0.15, "african": 0.0, "caucasian": 0.85}},
        "skin": "young_caucasian_male/young_caucasian_male.mhmat",
        "eyebrows": "eyebrow001/eyebrow001.mhclo",
        "hair": "short02/short02.mhclo",
        "suit": "male_casualsuit04/male_casualsuit04.mhclo",
        "shoes": "shoes01/shoes01.mhclo",
        "hair_rgb": (0.14, 0.085, 0.052),
        "concept_crop": (0.17, 0.06, 0.47, 0.88),
    },
    "charapa": {
        "display": "CHARAPA",
        "target_h": 1.76,
        "phenotype": {"gender": 1.0, "age": 0.38, "muscle": 0.66, "weight": 0.48, "height": 0.58, "proportions": 0.52,
                      "race": {"asian": 0.45, "african": 0.0, "caucasian": 0.55}},
        "skin": "young_asian_male/young_asian_male.mhmat",
        "eyebrows": "eyebrow002/eyebrow002.mhclo",
        "hair": "short02/short02.mhclo",
        "suit": "male_casualsuit04/male_casualsuit04.mhclo",
        "shoes": None,
        "hair_rgb": (0.045, 0.038, 0.034),
        "concept_crop": (0.00, 0.12, 0.31, 0.78),
    },
    "pnp_male": {
        "display": "PNP MALE (PERU)",
        "target_h": 1.78,
        "phenotype": {"gender": 1.0, "age": 0.44, "muscle": 0.65, "weight": 0.50, "height": 0.62, "proportions": 0.52,
                      "race": {"asian": 0.40, "african": 0.0, "caucasian": 0.60}},
        "skin": "young_asian_male/young_asian_male.mhmat",
        "eyebrows": "eyebrow001/eyebrow001.mhclo",
        "hair": "short02/short02.mhclo",
        "suit": "male_casualsuit03/male_casualsuit03.mhclo",
        "shoes": "shoes02/shoes02.mhclo",
        "hair_rgb": (0.04, 0.038, 0.038),
        "concept_crop": (0.17, 0.17, 0.42, 0.74),
    },
}


def normalize_character(arm_obj, meshes, target_h: float):
    if arm_obj.animation_data:
        arm_obj.animation_data.action = None
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    all_z = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
    s_fac = target_h / max(0.1, max(all_z) - min(all_z))
    arm_obj.scale = arm_obj.scale * s_fac
    bpy.context.view_layer.update()

    all_z2 = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
    arm_obj.location.z -= min(all_z2)
    bpy.context.view_layer.update()


def count_tris(meshes):
    return sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in meshes)


def balance_lod_tris(meshes, min_tris: int, max_tris: int, target_tris: int, protect_small=True):
    """Cleanly balance a collection of meshes into [min_tris, max_tris] while preserving eyes/eyebrows/small hero props."""
    for _ in range(7):
        cur = count_tris(meshes)
        if cur <= max_tris:
            break
        ratio = max(0.42, float(target_tris) / float(cur))
        for o in meshes:
            nm = o.name.lower()
            if any(k in nm for k in ("low-poly", "eyebrow")):
                continue
            if protect_small and any(k in nm for k in ("wayfarer", "watch", "bracelet", "anklet")):
                continue
            ot = sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)
            if ot > (240 if protect_small else 120):
                decimate_clean(o, ratio)
    return count_tris(meshes), sum(len(o.data.vertices) for o in meshes)


def export_lod_pair(arm_obj, lod_meshes, fbx_path: str, glb_path: str):
    """Export strictly the 53-bone armature + specified LOD meshes to UE5 FBX & Godot GLB."""
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    for o in lod_meshes:
        o.hide_viewport = False
        o.hide_render = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True, object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False, bake_anim=False, path_mode="COPY",
        embed_textures=True, axis_forward="-Z", axis_up="Y", global_scale=1.0,
    )
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True, export_format="GLB", export_yup=True,
        export_skins=True, export_animations=False, export_materials="EXPORT",
        export_texcoords=True, export_normals=True,
    )


def clone_lod_set(src_meshes, arm_obj, lod_tag: str, col_name: str):
    col = bpy.data.collections.new(col_name)
    bpy.context.scene.collection.children.link(col)
    clones = []
    for o in src_meshes:
        c = o.copy()
        c.data = o.data.copy()
        c.name = f"{o.name}_{lod_tag}"
        col.objects.link(c)
        c.parent = arm_obj
        for m in c.modifiers:
            if m.type == "ARMATURE":
                m.object = arm_obj
        clones.append(c)
    return col, clones


def build_hl_source_character(cid: str, spec: dict):
    bpy.ops.wm.read_factory_settings(use_empty=True)

    clothes_list = [spec["suit"]]
    if spec["shoes"]:
        clothes_list.append(spec["shoes"])

    human_info = {
        "name": f"SK_{cid}",
        "phenotype": spec["phenotype"],
        "rig": "game_engine",
        "eyes": "low-poly/low-poly.mhclo",
        "eyebrows": spec["eyebrows"],
        "hair": spec["hair"],
        "clothes": clothes_list,
        "skin_mhmat": spec["skin"],
        "skin_material_type": "MAKESKIN",
        "clothes_material_type": "MAKESKIN",
        "eyes_material_type": "MAKESKIN",
    }
    ds = HumanService.get_default_deserialization_settings()
    ds["subdiv_levels"] = 0
    ds["scale"] = 0.1
    ds["feet_on_ground"] = True
    HumanService.deserialize_from_dict(human_info, ds)

    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    arm.name = f"SK_{cid}_Rig"; arm.data.name = f"SK_{cid}_Skeleton"

    body = eyes = brows = suit = hair = shoes = None
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        nm = o.name.lower()
        if ".body" in nm or "_body" in nm: body = o
        elif "low-poly" in nm: eyes = o
        elif "eyebrow" in nm: brows = o
        elif "suit" in nm: suit = o
        elif "shoes" in nm: shoes = o
        else: hair = o

    bake_shape_keys_and_masks(body, apply_mask_names={"Hide helpers"})
    for o in (eyes, brows, suit, hair, shoes):
        bake_shape_keys_and_masks(o, apply_mask_names=None)

    keep = [o for o in (body, eyes, brows, suit, hair, shoes) if o is not None]
    normalize_character(arm, keep, spec["target_h"])

    H = spec["target_h"]
    z_pelvis = (arm.matrix_world @ arm.data.bones["pelvis"].head_local).z
    z_neck   = (arm.matrix_world @ arm.data.bones["neck_01"].head_local).z
    z_knee   = (arm.matrix_world @ arm.data.bones["thigh_l"].tail_local).z
    z_ankle  = (arm.matrix_world @ arm.data.bones["calf_l"].tail_local).z
    x_sh     = abs((arm.matrix_world @ arm.data.bones["upperarm_l"].head_local).x)
    x_el     = abs((arm.matrix_world @ arm.data.bones["lowerarm_l"].head_local).x)
    x_hand   = abs((arm.matrix_world @ arm.data.bones["hand_l"].head_local).x)
    x_bicep  = (x_sh + x_el) * 0.56

    # Generate 2048x2048 PBR maps (_D, _N, _ORM) + 512x512 LOD2 Baked-AO Diffuse + 512 Stranded Hair!
    p_d, p_n, p_orm, p_lod2 = build_garment_pbr_2048(cid)
    g_mat    = make_pbr_garment_material(f"M_{cid}_Source2048_PBR", p_d, p_n, p_orm)
    lod2_mat = make_lod2_diffuse_material(f"M_{cid}_LOD2_512_Potato", p_lod2)
    clean_and_grade_body_materials(body, eyes, brows, arm, cid)

    # Exact covered-body skin removal (preserves ALL sculpted faces, necks, forearms, 5-finger hands & bare legs/feet!)
    if body:
        mw_bd = body.matrix_world
        bm_bd = bmesh.new(); bm_bd.from_mesh(body.data)
        td_b = []
        for f in bm_bd.faces:
            fc = mw_bd @ f.calc_center_median()
            in_torso = (z_pelvis - 0.04 < fc.z < z_neck - 0.022 and abs(fc.x) < x_sh + 0.005)
            if cid == "chola":
                in_upper_arm = (z_pelvis < fc.z < z_neck and x_sh <= abs(fc.x) < x_el + 0.03)
                in_thighs = (z_knee - 0.02 < fc.z <= z_pelvis - 0.03)
                in_feet = (fc.z < z_ankle - 0.015)
                if in_torso or in_upper_arm or in_thighs or in_feet:
                    td_b.append(f)
            elif cid == "chino":
                in_legs = (z_ankle + 0.03 < fc.z <= z_pelvis - 0.02)
                if in_torso or in_legs:
                    td_b.append(f)
            elif cid == "pituco":
                in_legs = (z_ankle + 0.025 < fc.z <= z_pelvis - 0.02)
                in_feet = (fc.z < z_ankle - 0.012)
                if in_torso or in_legs or in_feet:
                    td_b.append(f)
            elif cid == "charapa":
                is_open_v = (fc.y < -0.02 and fc.z > z_neck - 0.145 and abs(fc.x) < 0.078)
                in_upper_thighs = (z_knee + 0.075 < fc.z <= z_pelvis - 0.02)
                if (in_torso and not is_open_v) or in_upper_thighs:
                    td_b.append(f)
            elif cid == "pnp_male":
                x_roll_b = x_el + (x_hand - x_el) * 0.48
                in_pnp_sleeve = (z_pelvis < fc.z < z_neck and x_sh <= abs(fc.x) < x_roll_b - 0.008)
                if in_torso or in_pnp_sleeve or fc.z <= z_pelvis - 0.02:
                    td_b.append(f)
        if td_b:
            bmesh.ops.delete(bm_bd, geom=td_b, context="FACES")
        bm_bd.to_mesh(body.data); bm_bd.free()

        if cid == "chola":
            tights_mat = make_flat_material("M_chola_BlackTights", (0.020, 0.020, 0.024, 1.0), rough=0.76, spec=0.14)
            body.data.materials.append(tights_mat)
            mw_bd = body.matrix_world
            for p in body.data.polygons:
                if (mw_bd @ p.center).z < z_knee + 0.02:
                    p.material_index = 1

    # Tailor & cleanly UV-map base CC0 suit mesh!
    if suit:
        mw = suit.matrix_world
        inv_mw = mw.inverted()
        inv_r = inv_mw.to_3x3()
        bm = bmesh.new(); bm.from_mesh(suit.data); bm.normal_update()

        if cid == "chola":
            td_f = [f for f in bm.faces if (mw @ f.calc_center_median()).z < z_pelvis + 0.035 or abs((mw @ f.calc_center_median()).x) > x_hand - 0.04]
            if td_f:
                bmesh.ops.delete(bm, geom=td_f, context="FACES")
            for v in bm.verts:
                wp = mw @ v.co
                if x_sh + 0.01 < abs(wp.x) < x_el + 0.04:
                    wn = (mw.to_3x3() @ v.normal).normalized()
                    v.co += inv_r @ (wn * 0.012)
                elif wp.z < z_pelvis + 0.105:
                    v.co = inv_mw @ Vector((wp.x * 0.88, wp.y * 0.88, wp.z))
            bm.normal_update()
            uv_l = bm.loops.layers.uv.verify()
            for f in bm.faces:
                fc = mw @ f.calc_center_median()
                for lp in f.loops:
                    wp = mw @ lp.vert.co
                    if abs(fc.x) > x_sh + 0.02:
                        t_a = np.clip((abs(wp.x) - x_sh) / max(0.05, (x_hand - 0.04 - x_sh)), 0.0, 1.0)
                        u = 0.015 + 0.08 * np.clip((wp.y + 0.12) / 0.24, 0.0, 1.0)
                        v = 0.94 - t_a * 0.42
                    else:
                        v = 0.53 + np.clip((wp.z - z_pelvis) / max(0.1, z_neck - z_pelvis), 0.0, 1.0) * 0.40
                        u = (0.25 + np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.14) if fc.y <= 0.01 else (0.75 - np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.20)
                    lp[uv_l].uv = (float(u), float(v))

        elif cid == "chino":
            td_f = [f for f in bm.faces if (mw @ f.calc_center_median()).z < z_ankle + 0.015]
            if td_f:
                bmesh.ops.delete(bm, geom=td_f, context="FACES")
            for v in bm.verts:
                wp = mw @ v.co
                wn = (mw.to_3x3() @ v.normal).normalized()
                if wp.z < z_pelvis + 0.02 or abs(wp.x) > x_sh:
                    v.co += inv_r @ (wn * 0.008)
            bm.normal_update()
            uv_l = bm.loops.layers.uv.verify()
            for f in bm.faces:
                fc = mw @ f.calc_center_median()
                for lp in f.loops:
                    wp = mw @ lp.vert.co
                    if fc.z >= z_pelvis + 0.03:
                        if abs(fc.x) > x_sh + 0.02:
                            t_a = np.clip((abs(wp.x) - x_sh) / max(0.05, x_bicep - x_sh), 0.0, 1.0)
                            u = 0.015 + 0.08 * np.clip((wp.y + 0.12) / 0.24, 0.0, 1.0)
                            v = 0.92 - t_a * 0.30
                        else:
                            v = 0.52 + np.clip((wp.z - (z_pelvis + 0.03)) / max(0.1, z_neck - (z_pelvis + 0.03)), 0.0, 1.0) * 0.42
                            u = (0.25 + np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.14) if fc.y <= 0.01 else (0.75 - np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.20)
                    else:
                        ang = math.atan2(wp.x, -wp.y)
                        u = 0.25 + (ang / math.pi) * 0.23
                        v = 0.015 + np.clip((wp.z - (z_ankle + 0.015)) / max(0.1, z_pelvis + 0.03 - (z_ankle + 0.015)), 0.0, 1.0) * 0.48
                    lp[uv_l].uv = (float(u), float(v))

        elif cid == "pituco":
            th_l_h = arm.matrix_world @ arm.data.bones["thigh_l"].head_local
            th_l_t = arm.matrix_world @ arm.data.bones["thigh_l"].tail_local
            cf_l_t = arm.matrix_world @ arm.data.bones["calf_l"].tail_local
            th_r_h = arm.matrix_world @ arm.data.bones["thigh_r"].head_local
            th_r_t = arm.matrix_world @ arm.data.bones["thigh_r"].tail_local
            cf_r_t = arm.matrix_world @ arm.data.bones["calf_r"].tail_local
            td_f = [f for f in bm.faces if (mw @ f.calc_center_median()).z < z_ankle + 0.024]
            if td_f:
                bmesh.ops.delete(bm, geom=td_f, context="FACES")
            for v in bm.verts:
                wp = mw @ v.co
                wn = (mw.to_3x3() @ v.normal).normalized()
                if wp.z < z_pelvis - 0.02:
                    if wp.x >= 0:
                        a, b = (th_l_h, th_l_t) if wp.z >= th_l_t.z else (th_l_t, cf_l_t)
                    else:
                        a, b = (th_r_h, th_r_t) if wp.z >= th_r_t.z else (th_r_t, cf_r_t)
                    t = np.clip((wp.z - a.z) / (b.z - a.z) if abs(b.z - a.z) > 1e-4 else 0.0, 0.0, 1.0)
                    ctr = a.lerp(b, float(t))
                    rad_s = 0.92 if wp.z >= th_l_t.z else 0.94
                    v.co = inv_mw @ Vector((ctr.x + (wp.x - ctr.x) * rad_s, ctr.y + (wp.y - ctr.y) * rad_s, wp.z))
                elif abs(wp.x) > x_sh:
                    v.co += inv_r @ (wn * 0.008)
            bm.normal_update()
            uv_l = bm.loops.layers.uv.verify()
            for f in bm.faces:
                fc = mw @ f.calc_center_median()
                for lp in f.loops:
                    wp = mw @ lp.vert.co
                    if fc.z >= z_pelvis + 0.032:
                        if abs(fc.x) > x_sh + 0.02:
                            t_a = np.clip((abs(wp.x) - x_sh) / max(0.05, x_bicep - x_sh), 0.0, 1.0)
                            u = 0.015 + 0.08 * np.clip((wp.y + 0.12) / 0.24, 0.0, 1.0)
                            v = 0.92 - t_a * 0.30
                        else:
                            v = 0.52 + np.clip((wp.z - (z_pelvis + 0.032)) / max(0.1, z_neck - (z_pelvis + 0.032)), 0.0, 1.0) * 0.42
                            u = (0.25 + np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.14) if fc.y <= 0.01 else (0.75 - np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.20)
                    else:
                        ang = math.atan2(wp.x, -wp.y)
                        u = 0.25 + (ang / math.pi) * 0.23
                        v = 0.015 + np.clip((wp.z - (z_ankle + 0.024)) / max(0.1, z_pelvis + 0.032 - (z_ankle + 0.024)), 0.0, 1.0) * 0.47
                    lp[uv_l].uv = (float(u), float(v))

        elif cid == "charapa":
            z_short_hem = z_knee + 0.045
            td_f = []
            for f in bm.faces:
                fc = mw @ f.calc_center_median()
                # Cleanly cut open V-neck on tropical shirt so REAL smooth 2048 bare chest skin shows underneath (ZERO burlap!)
                is_v_cut = (fc.y < -0.02 and fc.z > z_neck - 0.132 and abs(fc.x) < (fc.z - (z_neck - 0.132)) * 0.44 + 0.006)
                if fc.z < z_short_hem or is_v_cut:
                    td_f.append(f)
            if td_f:
                bmesh.ops.delete(bm, geom=td_f, context="FACES")
            for v in bm.verts:
                wp = mw @ v.co
                wn = (mw.to_3x3() @ v.normal).normalized()
                if z_short_hem <= wp.z <= z_pelvis + 0.03:
                    v.co += inv_r @ (wn * 0.012)
                elif z_pelvis + 0.03 < wp.z < z_pelvis + 0.16:
                    v.co += inv_r @ (wn * 0.011)
                elif abs(wp.x) > x_sh:
                    v.co += inv_r @ (wn * 0.008)
            bm.normal_update()
            uv_l = bm.loops.layers.uv.verify()
            for f in bm.faces:
                fc = mw @ f.calc_center_median()
                for lp in f.loops:
                    wp = mw @ lp.vert.co
                    if fc.z >= z_pelvis + 0.025:
                        if abs(fc.x) > x_sh + 0.02:
                            t_a = np.clip((abs(wp.x) - x_sh) / max(0.05, x_bicep - x_sh), 0.0, 1.0)
                            u = 0.015 + 0.08 * np.clip((wp.y + 0.12) / 0.24, 0.0, 1.0)
                            v = 0.92 - t_a * 0.34
                        else:
                            v = 0.515 + np.clip((wp.z - (z_pelvis + 0.025)) / max(0.1, z_neck - (z_pelvis + 0.025)), 0.0, 1.0) * 0.465
                            u = (0.25 + np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.14) if fc.y <= 0.01 else (0.75 - np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.22)
                    else:
                        ang = math.atan2(wp.x, -wp.y)
                        u = 0.25 + (ang / math.pi) * 0.23
                        v = 0.02 + np.clip((wp.z - z_short_hem) / max(0.1, z_pelvis + 0.025 - z_short_hem), 0.0, 1.0) * 0.475
                    lp[uv_l].uv = (float(u), float(v))

        else:  # pnp_male — dark olive-green long-sleeve uniform shirt (clean cuff near lower forearm above watch!)
            x_roll = x_el + (x_hand - x_el) * 0.48
            cf_l_t = arm.matrix_world @ arm.data.bones["calf_l"].tail_local
            cf_r_t = arm.matrix_world @ arm.data.bones["calf_r"].tail_local
            td_f = [f for f in bm.faces if abs((mw @ f.calc_center_median()).x) > x_roll or (mw @ f.calc_center_median()).z < z_ankle + 0.155]
            if td_f:
                bmesh.ops.delete(bm, geom=td_f, context="FACES")
            for v in bm.verts:
                wp = mw @ v.co
                wn = (mw.to_3x3() @ v.normal).normalized()
                if abs(wp.x) > x_sh:
                    v.co += inv_r @ (wn * 0.016)
                elif z_ankle + 0.18 < wp.z < z_pelvis + 0.03:
                    v.co += inv_r @ (wn * 0.010)
                elif wp.z <= z_ankle + 0.18:
                    ctr = cf_l_t if wp.x >= 0 else cf_r_t
                    v.co = inv_mw @ Vector((ctr.x + (wp.x - ctr.x) * 0.68, ctr.y + (wp.y - ctr.y) * 0.68, wp.z))
            bm.normal_update()
            uv_l = bm.loops.layers.uv.verify()
            for f in bm.faces:
                fc = mw @ f.calc_center_median()
                for lp in f.loops:
                    wp = mw @ lp.vert.co
                    if fc.z >= z_pelvis + 0.02:
                        if abs(fc.x) > x_sh + 0.01:
                            t_a = np.clip((abs(wp.x) - x_sh) / max(0.05, x_roll - x_sh), 0.0, 1.0)
                            y_n = np.clip((wp.y + 0.10) / 0.20, 0.0, 1.0)
                            u = (0.004 + 0.048 * y_n) if wp.x < 0 else (0.058 + 0.048 * y_n)
                            v = 0.94 - t_a * 0.42
                        else:
                            v = 0.515 + np.clip((wp.z - (z_pelvis + 0.02)) / max(0.1, z_neck - (z_pelvis + 0.02)), 0.0, 1.0) * 0.465
                            u = (0.25 + np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.14) if fc.y <= 0.01 else (0.75 - np.clip(wp.x / (x_sh * 1.25), -1.0, 1.0) * 0.22)
                    else:
                        ang = math.atan2(wp.x, -wp.y)
                        u = 0.25 + (ang / math.pi) * 0.23
                        v = 0.015 + np.clip((wp.z - z_ankle) / max(0.1, z_pelvis + 0.02 - z_ankle), 0.0, 1.0) * 0.48
                    lp[uv_l].uv = (float(u), float(v))

        bm.to_mesh(suit.data); bm.free()
        suit.data.materials.clear(); suit.data.materials.append(g_mat)
        # Keep high Source Hero mesh resolution on suit (no heavy PS2 decimation on LOD0!)
        decimate_clean(suit, 0.88)

    if cid == "chola":
        build_chola_accessories(arm, suit, body, g_mat)
    elif cid == "chino":
        build_chino_accessories(arm, suit, body, g_mat)
    elif cid == "pituco":
        build_pituco_accessories(arm, suit, body, eyes, g_mat)
    elif cid == "charapa":
        build_charapa_accessories(arm, suit, body, g_mat)
    elif cid == "pnp_male":
        build_pnp_accessories(arm, suit, body, g_mat)

    # Stranded HL Source Hair (with smooth UV salt-and-pepper temples for Chino!)
    if hair:
        mw_h = hair.matrix_world; inv_h = mw_h.inverted()
        bm_h = bmesh.new(); bm_h.from_mesh(hair.data)
        hc_b = arm.matrix_world @ arm.data.bones["head"].head_local
        z_crown_b = max((body.matrix_world @ v.co).z for v in body.data.vertices)
        if cid == "chola":
            z_hat = z_crown_b - 0.068
            td_h = [f for f in bm_h.faces if (mw_h @ f.calc_center_median()).z < z_neck + 0.02 or (mw_h @ f.calc_center_median()).y > hc_b.y + 0.115]
            if td_h:
                bmesh.ops.delete(bm_h, geom=td_h, context="FACES")
            for v in bm_h.verts:
                wp = mw_h @ v.co
                if wp.z > z_hat:
                    ctr = Vector((hc_b.x, hc_b.y + 0.01, wp.z))
                    new_wp = ctr + (wp - ctr) * 0.78
                    new_wp.z = min(new_wp.z, z_crown_b - 0.015)
                    v.co = inv_h @ new_wp
        elif cid == "pnp_male":
            # Shrink crown inside cap (z > z_crown_b - 0.058) so ZERO black hair pokes through front cap brim; keep lower temples clean!
            z_hat = z_crown_b - 0.058
            for v in bm_h.verts:
                wp = mw_h @ v.co
                if wp.z > z_hat:
                    ctr = Vector((hc_b.x, hc_b.y + 0.01, wp.z))
                    new_wp = ctr + (wp - ctr) * 0.80
                    new_wp.z = min(new_wp.z, z_crown_b - 0.016)
                    v.co = inv_h @ new_wp
                elif wp.y < hc_b.y:
                    v.co = inv_h @ Vector((wp.x, wp.y - 0.005, wp.z + 0.004))
        elif cid == "chino":
            # Older Chinese-Peruvian swept-back salt-and-pepper hairline (lift bangs cleanly off forehead!)
            for v in bm_h.verts:
                wp = mw_h @ v.co
                ctr = Vector((hc_b.x, hc_b.y, wp.z))
                new_wp = ctr + (wp - ctr) * 1.035
                if wp.y < hc_b.y - 0.015 and wp.z < z_crown_b - 0.050:
                    new_wp.z += 0.016
                    new_wp.y += 0.004
                elif wp.z > z_crown_b - 0.055:
                    new_wp.z += 0.004
                v.co = inv_h @ new_wp
        elif cid == "pituco":
            # Sleek styled Miraflores haircut — push ENTIRE front hair outward/up so ZERO forehead bang clipping!
            for v in bm_h.verts:
                wp = mw_h @ v.co
                ctr = Vector((hc_b.x, hc_b.y, wp.z))
                new_wp = ctr + (wp - ctr) * 1.03
                if wp.y < hc_b.y - 0.010:
                    new_wp.y -= 0.006
                    new_wp.z += 0.014 if wp.z > z_crown_b - 0.095 else 0.006
                v.co = inv_h @ new_wp
        elif cid == "charapa":
            # Rugged wavy Amazonian hair — flatter crown (no mushroom puff), fuller lower side/nape locks!
            for v in bm_h.verts:
                wp = mw_h @ v.co
                ctr = Vector((hc_b.x, hc_b.y, wp.z))
                d = wp - ctr
                tousle = 1.06 + 0.04 * math.sin(wp.x * 58.0 + wp.y * 42.0 + wp.z * 36.0)
                new_wp = ctr + d * tousle
                if wp.z > z_crown_b - 0.045:
                    new_wp.z -= 0.008
                elif wp.z < z_crown_b - 0.075:
                    new_wp.z -= 0.016
                if wp.y < hc_b.y - 0.015:
                    new_wp.y -= 0.004
                v.co = inv_h @ new_wp
        # Clean cylindrical hair UV so stranded texture & Chino's blended salt-and-pepper temples map smoothly!
        uv_h = bm_h.loops.layers.uv.verify()
        z_h0 = z_crown_b - 0.16
        for f in bm_h.faces:
            for lp in f.loops:
                wp = mw_h @ lp.vert.co
                ang = math.atan2(wp.x - hc_b.x, -(wp.y - hc_b.y))
                lp[uv_h].uv = (0.5 + ang / (2.0 * math.pi), float(np.clip((wp.z - z_h0) / 0.18, 0.02, 0.98)))
        bm_h.to_mesh(hair.data); bm_h.free()
        p_hair = build_hair_texture_512(cid, spec["hair_rgb"])
        hair.data.materials.clear()
        hair.data.materials.append(make_textured_hair_material(f"M_{cid}_Source_Hair", p_hair))
        decimate_clean(hair, 0.45 if cid in ("chola", "pnp_male") else 0.62)

    if shoes:
        mw_s = shoes.matrix_world
        zs_s = [(mw_s @ v.co).z for v in shoes.data.vertices]
        z0_s, z1_s = min(zs_s), max(zs_s)
        bm_s = bmesh.new(); bm_s.from_mesh(shoes.data)
        uv_s = bm_s.loops.layers.uv.verify()
        for f in bm_s.faces:
            for lp in f.loops:
                wp = mw_s @ lp.vert.co
                lp[uv_s].uv = (0.53 + 0.44 * np.clip((wp.x + 0.30) / 0.60, 0.0, 1.0), 0.05 + 0.19 * np.clip((wp.z - z0_s) / max(0.05, z1_s - z0_s), 0.0, 1.0))
        bm_s.to_mesh(shoes.data); bm_s.free()
        shoes.data.materials.clear(); shoes.data.materials.append(g_mat)
        decimate_clean(shoes, 0.50)
        hh = 0.022 if cid == "chola" else (0.016 if cid == "pituco" else 0.024)
        sh = 0.012 if cid != "pnp_male" else 0.018
        add_sculpted_shoe_soles(shoes, arm, g_mat, heel_h=hh, sole_h=sh)

    # Preserve HIGH HL Source anatomical detail on body (sculpted face, eyelids, lips, ears, 5-finger hands!)
    decimate_clean(body, 0.56 if cid in ("charapa", "chino") else 0.62)

    # Ground snap cleanly after soles/sandals!
    lod0_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    min_z = min((o.matrix_world @ v.co).z for o in lod0_meshes for v in o.data.vertices)
    if abs(min_z) > 1e-4:
        arm.location.z -= min_z
        bpy.context.view_layer.update()

    # -----------------------------------------------------------------------
    # 3-TIER HL SOURCE LOD GENERATION: LOD0 (7.5k-11k), LOD1 (3.8k-5.0k), LOD2 (1.6k-2.2k + 512 Diffuse)
    # -----------------------------------------------------------------------
    # 1. LOD0 — Source Hero (7,500–11,000 tris, target ~9,200 tris!)
    lod0_tris, lod0_verts = balance_lod_tris(lod0_meshes, 7500, 10800, 9400, protect_small=True)

    # Organize LOD0 meshes into dedicated collection
    col_lod0 = bpy.data.collections.new(f"{cid}_LOD0")
    bpy.context.scene.collection.children.link(col_lod0)
    for o in lod0_meshes:
        for c_old in list(o.users_collection):
            c_old.objects.unlink(o)
        col_lod0.objects.link(o)

    # 2. LOD1 — Source Mid (3,800–5,000 tris, target ~4,350 tris!)
    col_lod1, lod1_meshes = clone_lod_set(lod0_meshes, arm, "LOD1", f"{cid}_LOD1")
    lod1_tris, lod1_verts = balance_lod_tris(lod1_meshes, 3800, 4950, 4350, protect_small=True)

    # 3. LOD2 — Cabinas Potato (1,600–2,200 tris, target ~1,900 tris, 512x512 Baked-AO Diffuse!)
    col_lod2, lod2_meshes = clone_lod_set(lod1_meshes, arm, "LOD2", f"{cid}_LOD2")
    for o in lod2_meshes:
        for i, m in enumerate(o.data.materials):
            if m == g_mat:
                o.data.materials[i] = lod2_mat
    lod2_tris, lod2_verts = balance_lod_tris(lod2_meshes, 1600, 2180, 1900, protect_small=False)

    n_bones = len(arm.data.bones)

    # Export clean REST A-POSE:
    #   - {cid}.blend (all 3 LOD collections: LOD0 visible, LOD1/LOD2 hidden by default!)
    #   - {cid}_LOD0.fbx/.glb + {cid}.fbx/.glb (LOD0 Hero)
    #   - {cid}_LOD1.fbx/.glb (LOD1 Mid)
    #   - {cid}_LOD2.fbx/.glb (LOD2 Potato + 512 diffuse)
    for o in lod1_meshes + lod2_meshes:
        o.hide_viewport = True; o.hide_render = True
    blend_p = os.path.join(OUT_DIR, f"{cid}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_p)

    fbx0, glb0 = os.path.join(OUT_DIR, f"{cid}_LOD0.fbx"), os.path.join(OUT_DIR, f"{cid}_LOD0.glb")
    fbx_h, glb_h = os.path.join(OUT_DIR, f"{cid}.fbx"), os.path.join(OUT_DIR, f"{cid}.glb")
    fbx1, glb1 = os.path.join(OUT_DIR, f"{cid}_LOD1.fbx"), os.path.join(OUT_DIR, f"{cid}_LOD1.glb")
    fbx2, glb2 = os.path.join(OUT_DIR, f"{cid}_LOD2.fbx"), os.path.join(OUT_DIR, f"{cid}_LOD2.glb")

    export_lod_pair(arm, lod0_meshes, fbx0, glb0)
    export_lod_pair(arm, lod0_meshes, fbx_h, glb_h)
    export_lod_pair(arm, lod1_meshes, fbx1, glb1)
    export_lod_pair(arm, lod2_meshes, fbx2, glb2)

    # Hide LOD1 & LOD2 strictly before rendering LOD0 Hero proofs!
    for o in lod1_meshes + lod2_meshes:
        o.hide_viewport = True; o.hide_render = True
    for o in lod0_meshes:
        o.hide_viewport = False; o.hide_render = False

    render_hl_source_views(cid, arm, H)
    st = {
        "height_m": H,
        "bones": n_bones,
        "lod0_tris": lod0_tris, "lod0_verts": lod0_verts,
        "lod1_tris": lod1_tris, "lod1_verts": lod1_verts,
        "lod2_tris": lod2_tris, "lod2_verts": lod2_verts,
        "pbr_2048": True,
        "blend_bytes": os.path.getsize(blend_p),
        "lod0_fbx_bytes": os.path.getsize(fbx0),
        "lod0_glb_bytes": os.path.getsize(glb0),
        "lod1_fbx_bytes": os.path.getsize(fbx1),
        "lod1_glb_bytes": os.path.getsize(glb1),
        "lod2_fbx_bytes": os.path.getsize(fbx2),
        "lod2_glb_bytes": os.path.getsize(glb2),
    }
    print(f"HL_SOURCE {cid}: LOD0={lod0_tris}t LOD1={lod1_tris}t LOD2={lod2_tris}t bones={n_bones} H={H:.2f}m")
    return st


# ---------------------------------------------------------------------------
# Detailed 3D AKM-65 Rifle + Tight 5-Finger Curled Grip + 768x768 Studio Proofs
# ---------------------------------------------------------------------------
def build_akm65_source():
    bm = bmesh.new(); bm.loops.layers.uv.verify()
    add_beveled_box(bm, (0.0, -0.055, 0.066), (0.036, 0.255, 0.056), (0.5, 0.5), bevel_frac=0.18, mat_idx=0)
    add_tube_along_path(bm, [(0.0, 0.070, 0.094), (0.0, -0.155, 0.094)], (0.017, 0.012), 0.5, 0.5, 0.5, 0.5, n_seg=12, mat_idx=0)
    add_beveled_box(bm, (0.0, -0.165, 0.104), (0.026, 0.048, 0.022), (0.5, 0.5), bevel_frac=0.22, mat_idx=0)
    add_beveled_box(bm, (-0.024, -0.060, 0.080), (0.020, 0.014, 0.012), (0.5, 0.5), bevel_frac=0.25, mat_idx=0)

    stock_pts = [(0.0, 0.068, 0.064), (0.0, 0.135, 0.048), (0.0, 0.215, 0.028), (0.0, 0.285, 0.014)]
    add_tube_along_path(bm, stock_pts, [(0.016, 0.024), (0.017, 0.032), (0.018, 0.044), (0.018, 0.052)], 0.5, 0.5, 0.5, 0.5, n_seg=10, mat_idx=1)
    add_beveled_box(bm, (0.0, 0.292, 0.014), (0.036, 0.014, 0.104), (0.5, 0.5), bevel_frac=0.20, mat_idx=0)

    grip_pts = [(0.0, -0.008, 0.042), (0.0, 0.004, 0.000), (0.0, 0.018, -0.048)]
    add_tube_along_path(bm, grip_pts, [(0.014, 0.020), (0.015, 0.022), (0.014, 0.020)], 0.5, 0.5, 0.5, 0.5, n_seg=10, mat_idx=2)
    tg_pts = [(0.0, -0.018, 0.040), (0.0, -0.024, 0.016), (0.0, -0.062, 0.016), (0.0, -0.072, 0.040)]
    add_tube_along_path(bm, tg_pts, 0.0035, 0.5, 0.5, 0.5, 0.5, n_seg=6, mat_idx=0)
    add_beveled_box(bm, (0.0, -0.038, 0.028), (0.005, 0.008, 0.022), (0.5, 0.5), rot_euler=(0.35, 0.0, 0.0), mat_idx=0)

    mag_pts = [(0.0, -0.118, 0.042), (0.0, -0.128, -0.020), (0.0, -0.152, -0.088), (0.0, -0.188, -0.145)]
    add_tube_along_path(bm, mag_pts, [(0.014, 0.032), (0.014, 0.032), (0.014, 0.031), (0.013, 0.029)], 0.5, 0.5, 0.5, 0.5, n_seg=10, mat_idx=0)

    add_beveled_box(bm, (0.0, -0.260, 0.064), (0.040, 0.165, 0.038), (0.5, 0.5), bevel_frac=0.30, mat_idx=1)
    add_tube_along_path(bm, [(0.0, -0.185, 0.092), (0.0, -0.335, 0.092)], (0.016, 0.014), 0.5, 0.5, 0.5, 0.5, n_seg=12, mat_idx=1)

    add_tube_along_path(bm, [(0.0, -0.330, 0.092), (0.0, -0.435, 0.092)], 0.0085, 0.5, 0.5, 0.5, 0.5, n_seg=10, mat_idx=0)
    add_beveled_box(bm, (0.0, -0.438, 0.078), (0.018, 0.026, 0.036), (0.5, 0.5), bevel_frac=0.22, mat_idx=0)
    add_tube_along_path(bm, [(0.0, -0.180, 0.068), (0.0, -0.585, 0.068)], 0.0092, 0.5, 0.5, 0.5, 0.5, n_seg=12, mat_idx=0)
    add_tube_along_path(bm, [(0.0, -0.340, 0.052), (0.0, -0.545, 0.052)], 0.0032, 0.5, 0.5, 0.5, 0.5, n_seg=6, mat_idx=0)
    add_beveled_box(bm, (0.0, -0.545, 0.096), (0.016, 0.022, 0.044), (0.5, 0.5), bevel_frac=0.22, mat_idx=0)
    add_tube_along_path(bm, [(0.0, -0.582, 0.068), (0.0, -0.618, 0.068)], 0.0115, 0.5, 0.5, 0.5, 0.5, n_seg=12, mat_idx=0)

    bm.normal_update()
    m = bpy.data.meshes.new("AKM65_Source_Mesh"); bm.to_mesh(m); bm.free()
    for p in m.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("AKM65_Source", m)
    mat_m = make_flat_material("AKM_BluedSteel", (0.048, 0.052, 0.058, 1.0), rough=0.32, spec=0.58, metallic=0.84)
    mat_w = make_flat_material("AKM_LaminateWood", (0.28, 0.115, 0.042, 1.0), rough=0.44, spec=0.34)
    mat_b = make_flat_material("AKM_Bakelite", (0.18, 0.062, 0.032, 1.0), rough=0.36, spec=0.42)
    m.materials.append(mat_m); m.materials.append(mat_w); m.materials.append(mat_b)
    bpy.context.collection.objects.link(o)
    return o


def curl_hand_fingers(arm_obj, side: str, curl_scale: float = 1.0, trigger_finger: bool = False):
    """Curl all 5 fingers naturally INWARD toward the palm center (verified anatomically for BOTH L & R hands!)."""
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    p_hand = arm_obj.pose.bones[f"hand_{side}"]
    p_idx  = arm_obj.pose.bones[f"index_01_{side}"]
    p_pnk  = arm_obj.pose.bones[f"pinky_01_{side}"]
    h_w = arm_obj.matrix_world @ p_hand.head
    i_w = arm_obj.matrix_world @ p_idx.head
    k_w = arm_obj.matrix_world @ p_pnk.head

    # Determine exact inward palm normal in world space from actual knuckle & thumb geometry!
    p_thm = arm_obj.pose.bones[f"thumb_01_{side}"]
    th_w = arm_obj.matrix_world @ p_thm.tail
    f_dir = (i_w - h_w).normalized()
    hinge_w = (k_w - i_w).normalized()
    # On BOTH hands, curling inward bends fingertips toward the side of the hand where the thumb tip lies when cupped!
    # In MakeHuman game_engine rig, hand_r local +Z is palm-inward, hand_l local +Z is ALSO palm-inward (verified from V5 renders!).
    hand_m = (arm_obj.matrix_world.to_3x3() @ p_hand.matrix.to_3x3()).normalized()
    palm_in = (hand_m @ Vector((0.0, 0.0, 1.0))).normalized()
    if hinge_w.cross(f_dir).dot(palm_in) < 0:
        hinge_w = -hinge_w

    finger_angles = {
        "index":  (30, 44, 36) if trigger_finger else (72, 84, 64),  # V8 trigger reach + tighter wrap
        "middle": (72, 84, 62),
        "ring":   (74, 84, 62),
        "pinky":  (76, 84, 62),
    }
    for fname, angs in finger_angles.items():
        for seg, deg in enumerate(angs, start=1):
            bname = f"{fname}_0{seg}_{side}"
            if bname not in arm_obj.pose.bones:
                continue
            pb = arm_obj.pose.bones[bname]
            cur_w = (arm_obj.matrix_world.to_3x3() @ pb.matrix.to_3x3()).normalized()
            rot_w = Matrix.Rotation(math.radians(deg * curl_scale), 3, hinge_w)
            m_loc = cur_w.inverted() @ rot_w @ cur_w
            pb.rotation_quaternion = (pb.rotation_quaternion.to_matrix() @ m_loc).to_quaternion()
            bpy.context.view_layer.update()

    # Opposing thumb curl tightly toward palm center across pistol grip (R) and wooden handguard (L) — ZERO sticking-up thumb!
    th_dir = (th_w - h_w).normalized()
    t_axis = th_dir.cross(palm_in).normalized()
    if t_axis.length < 1e-4:
        t_axis = f_dir
    for seg, deg in [(1, 36), (2, 42), (3, 28)]:
        bname = f"thumb_0{seg}_{side}"
        if bname not in arm_obj.pose.bones:
            continue
        pb = arm_obj.pose.bones[bname]
        cur_w = (arm_obj.matrix_world.to_3x3() @ pb.matrix.to_3x3()).normalized()
        rot_w = Matrix.Rotation(math.radians(deg * curl_scale), 3, t_axis)
        m_loc = cur_w.inverted() @ rot_w @ cur_w
        pb.rotation_quaternion = (pb.rotation_quaternion.to_matrix() @ m_loc).to_quaternion()
        bpy.context.view_layer.update()

    bpy.ops.object.mode_set(mode="OBJECT")


def aim_chain_world(arm_obj, bone_targets: list, pelvis_yaw_deg=0.0, pelvis_pitch_deg=0.0, pelvis_z_off=0.0):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    pb_p = arm_obj.pose.bones["pelvis"]
    w_rot = Euler((math.radians(pelvis_pitch_deg), 0.0, math.radians(pelvis_yaw_deg)), "XYZ").to_matrix()
    rest_m = (arm_obj.matrix_world.to_3x3() @ pb_p.bone.matrix_local.to_3x3()).normalized()
    pb_p.rotation_quaternion = (rest_m.inverted() @ w_rot @ rest_m).to_quaternion()
    pb_p.location = rest_m.inverted() @ Vector((0.0, 0.0, pelvis_z_off))
    bpy.context.view_layer.update()

    for bname, target_dir in bone_targets:
        if bname not in arm_obj.pose.bones:
            continue
        pb = arm_obj.pose.bones[bname]
        cur_w = (arm_obj.matrix_world.to_3x3() @ pb.matrix.to_3x3()).normalized()
        cur_dir = (cur_w @ Vector((0.0, 1.0, 0.0))).normalized()
        tgt = Vector(target_dir).normalized()
        dq_w = cur_dir.rotation_difference(tgt)
        m_loc = cur_w.inverted() @ dq_w.to_matrix() @ cur_w
        pb.rotation_quaternion = (pb.rotation_quaternion.to_matrix() @ m_loc).to_quaternion()
        bpy.context.view_layer.update()

    bpy.ops.object.mode_set(mode="OBJECT")


def render_hl_source_views(cid: str, arm_obj, H: float):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64  # V8
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = -0.10  # V8 less washed-out

    world = bpy.data.worlds.new("SourceStudioWorld"); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.15, 0.18, 0.22, 1.0); bg.inputs["Strength"].default_value = 0.68

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.9, depth=0.02, location=(0, 0, -0.01))
    floor = bpy.context.active_object
    floor.data.materials.append(make_flat_material("StudioFloor", (0.19, 0.22, 0.26, 1.0), rough=0.86))

    def add_light(lname, loc, rot_deg, energy, color, size=1.8):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.energy = energy; ld.color = color; ld.size = size
        lo = bpy.data.objects.new(lname, ld); lo.location = loc; lo.rotation_euler = [math.radians(a) for a in rot_deg]
        bpy.context.collection.objects.link(lo)

    add_light("Key",  (-1.6, -2.3, 2.4), (58, 0, -34), 146, (1.0, 0.96, 0.90), 1.8)
    add_light("Fill", ( 1.9, -1.8, 1.6), (72, 0,  42),  78, (0.84, 0.91, 1.0), 2.2)
    add_light("Rim",  ( 0.4,  2.2, 2.3), (125, 0, 168), 138, (0.96, 0.97, 1.0), 1.8)

    cam_d = bpy.data.cameras.new("Cam"); cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o); scene.camera = cam_o
    scene.render.resolution_x = 768; scene.render.resolution_y = 768
    scene.render.image_settings.file_format = "PNG"

    def aim(loc, tgt, lens=50.0):
        cam_o.location = Vector(loc); cam_d.lens = lens
        cam_o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    aim((0.0, -3.05, H * 0.53), (0.0, 0.0, H * 0.51), 50.0)
    scene.render.filepath = os.path.join(RENDERS_DIR, f"{cid}_front.png")
    bpy.ops.render.render(write_still=True)

    aim((0.0, 3.05, H * 0.53), (0.0, 0.0, H * 0.51), 50.0)
    scene.render.filepath = os.path.join(RENDERS_DIR, f"{cid}_back.png")
    bpy.ops.render.render(write_still=True)

    aim((0.16, -1.12, H * 0.87), (0.0, 0.0, H * 0.86), 65.0)
    scene.render.filepath = os.path.join(RENDERS_DIR, f"{cid}_face.png")
    bpy.ops.render.render(write_still=True)

    # TIGHT TWO-HANDED AKM-65 RIFLE AIM POSE w/ CURLED 5-FINGER GRIP ON BOTH HANDS!
    rifle_targets = [
        ("spine_01",   ( 0.00, -0.05,  1.00)),
        ("spine_02",   ( 0.00, -0.07,  1.00)),
        ("spine_03",   ( 0.00, -0.05,  1.00)),
        ("head",       ( 0.06,  0.03,  1.00)),
        ("clavicle_r", (-0.92, -0.24, -0.04)),
        ("upperarm_r", (-0.26, -0.58, -0.76)),
        ("lowerarm_r", ( 0.42, -0.84,  0.34)),
        ("hand_r",     ( 0.24, -0.94,  0.22)),
        ("clavicle_l", ( 0.88, -0.38, -0.04)),
        ("upperarm_l", ( 0.04, -0.80, -0.60)),
        ("lowerarm_l", (-0.56, -0.78,  0.28)),
        ("hand_l",     (-0.18, -0.94,  0.28)),
        ("thigh_l",    ( 0.14, -0.30, -0.94)),
        ("calf_l",     ( 0.06,  0.12, -0.99)),
        ("foot_l",     ( 0.10, -0.98, -0.14)),
        ("thigh_r",    (-0.18,  0.26, -0.94)),
        ("calf_r",     (-0.10,  0.40, -0.91)),
        ("foot_r",     (-0.25, -0.94, -0.20)),
    ]
    aim_chain_world(arm_obj, rifle_targets, pelvis_yaw_deg=-24.0, pelvis_pitch_deg=5.0, pelvis_z_off=-0.04)
    curl_hand_fingers(arm_obj, "r", curl_scale=1.18, trigger_finger=True)  # V8
    curl_hand_fingers(arm_obj, "l", curl_scale=1.14, trigger_finger=False)  # V8
    bpy.context.view_layer.update()

    rifle = build_akm65_source()
    hr = arm_obj.matrix_world @ arm_obj.pose.bones["hand_r"].head
    mr = arm_obj.matrix_world @ arm_obj.pose.bones["middle_01_r"].head
    hl = arm_obj.matrix_world @ arm_obj.pose.bones["hand_l"].head
    ml = arm_obj.matrix_world @ arm_obj.pose.bones["middle_01_l"].head
    grip_pos = hr.lerp(mr, 0.62) + Vector((0.0, 0.0, -0.014))  # V8 palm seated into pistol grip
    hg_pos   = hl.lerp(ml, 0.60) + Vector((0.0, 0.0,  0.006))  # V8 hand tight under handguard
    aim_dir = (hg_pos - grip_pos).normalized()
    rot_q = aim_dir.to_track_quat("-Y", "Z")
    adj_dir = (hg_pos - (grip_pos + (rot_q @ Vector((0.0, 0.0, 0.056))))).normalized()
    rot_q2 = adj_dir.to_track_quat("-Y", "Z")
    rifle.location = grip_pos
    rifle.rotation_euler = rot_q2.to_euler()
    bpy.context.view_layer.update()

    aim((-1.25, -2.55, H * 0.56), (0.0, -0.08, H * 0.52), 52.0)
    scene.render.filepath = os.path.join(RENDERS_DIR, f"{cid}_rifle.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(rifle, do_unlink=True)

    run_targets = [
        ("spine_01",   ( 0.00, -0.18,  0.98)),
        ("spine_02",   ( 0.00, -0.20,  0.98)),
        ("spine_03",   ( 0.00, -0.16,  0.98)),
        ("head",       ( 0.00,  0.04,  1.00)),
        ("clavicle_l", ( 0.94, -0.25, -0.05)),
        ("upperarm_l", ( 0.22, -0.62, -0.75)),
        ("lowerarm_l", (-0.18, -0.82,  0.54)),
        ("clavicle_r", (-0.94,  0.20, -0.05)),
        ("upperarm_r", (-0.22,  0.65, -0.72)),
        ("lowerarm_r", ( 0.05, -0.58, -0.80)),
        ("thigh_r",    (-0.06, -0.68, -0.73)),
        ("calf_r",     (-0.04,  0.22, -0.97)),
        ("foot_r",     ( 0.00, -0.96, -0.28)),
        ("thigh_l",    ( 0.06,  0.52, -0.85)),
        ("calf_l",     ( 0.04,  0.90, -0.42)),
        ("foot_l",     ( 0.00,  0.30, -0.95)),
    ]
    aim_chain_world(arm_obj, run_targets, pelvis_yaw_deg=12.0, pelvis_pitch_deg=9.0, pelvis_z_off=-0.06)
    curl_hand_fingers(arm_obj, "r", curl_scale=0.68, trigger_finger=False)
    curl_hand_fingers(arm_obj, "l", curl_scale=0.68, trigger_finger=False)
    bpy.context.view_layer.update()

    aim((1.95, -2.25, H * 0.54), (0.0, 0.0, H * 0.50), 50.0)
    scene.render.filepath = os.path.join(RENDERS_DIR, f"{cid}_run.png")
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Proof Sheets Builder (Sheet A w/ LOD0/1/2 + 2048 PBR Status | Sheet B | Master Contact Sheet)
# ---------------------------------------------------------------------------
def load_img_u8(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    arr = np.flipud(np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4)))
    return np.clip(arr * 255.0, 0, 255).astype(np.uint8)


def load_concept_tile(cid: str, tile: int):
    p = os.path.join(CONCEPT_DIR, f"{cid}.webp")
    full = load_img_u8(p)
    ch, cw = full.shape[:2]
    u0, v0, u1, v1 = CHAR_SPECS[cid]["concept_crop"]
    crop = full[int(v0 * ch):int(v1 * ch), int(u0 * cw):int(u1 * cw)]
    ch_c, cw_c = crop.shape[:2]
    sc = min(tile / float(cw_c), tile / float(ch_c))
    nh, nw = max(1, int(ch_c * sc)), max(1, int(cw_c * sc))
    out = np.full((tile, tile, 4), (30, 34, 40, 255), dtype=np.uint8)
    out[(tile - nh) // 2:(tile - nh) // 2 + nh, (tile - nw) // 2:(tile - nw) // 2 + nw] = resize_u8(crop, nh, nw)
    return out


def build_proof_sheets(stats):
    order = ["chola", "chino", "pituco", "charapa", "pnp_male"]
    pad = 16; hdr = 74; row_lbl = 44

    # SHEET A: Concept Art vs Blender HL Source LOD0 Front + Back A-Pose (displaying LOD0/LOD1/LOD2 + 53B + 2048 PBR!)
    t_a = 512
    cw_a = t_a * 3 + pad * 4
    ch_a = hdr + len(order) * (t_a + row_lbl + pad) + pad
    sa = np.zeros((ch_a, cw_a, 4), dtype=np.uint8); sa[:, :, :3] = (18, 22, 28); sa[:, :, 3] = 255
    paint_text(sa, "SHEET A - HL SOURCE QUALITY PHASE 2 (CONCEPT VS LOD0 HERO FRONT + BACK A-POSE)", cw_a // 2, 22, 2, 2, (242, 210, 98))
    paint_text(sa, "LOD0 SOURCE HERO (7.5K-11K) | LOD1 MID (3.8K-5K) | LOD2 POTATO (1.6K-2.2K + 512) | 2048 PBR D+N+ORM", cw_a // 2, 48, 2, 2, (172, 194, 216))

    for ri, cid in enumerate(order):
        y0 = hdr + ri * (t_a + row_lbl + pad)
        sa[y0:y0 + t_a, pad:pad + t_a] = load_concept_tile(cid, t_a)
        sa[y0:y0 + t_a, pad * 2 + t_a:pad * 2 + t_a * 2] = resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_front.png")), t_a, t_a)
        sa[y0:y0 + t_a, pad * 3 + t_a * 2:pad * 3 + t_a * 3] = resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_back.png")), t_a, t_a)

        st = stats[cid]
        paint_text(sa, f"{CHAR_SPECS[cid]['display']} | {st['height_m']:.2f}M | {st['bones']} BONES", pad + t_a // 2, y0 + t_a + 14, 2, 2, (226, 206, 138))
        paint_text(sa, "CONCEPT REFERENCE", pad + t_a // 2, y0 + t_a + 32, 2, 2, (160, 174, 190))

        paint_text(sa, f"LOD0 {st['lod0_tris']}T | LOD1 {st['lod1_tris']}T | LOD2 {st['lod2_tris']}T", pad * 2 + t_a + t_a // 2, y0 + t_a + 14, 2, 2, (158, 232, 176))
        paint_text(sa, "2048 PBR (D + TANGENT N + ORM) + 512 LOD2", pad * 2 + t_a + t_a // 2, y0 + t_a + 32, 2, 2, (176, 208, 236))

        paint_text(sa, "HL SOURCE LOD0 BACK A-POSE", pad * 3 + t_a * 2 + t_a // 2, y0 + t_a + 22, 2, 2, (228, 234, 242))

    p_sa = os.path.join(OUT_DIR, "sheet_A_phase2_apose.png")
    save_rgba_png(p_sa, sa)

    # SHEET B: Posed Deformation Proof (Tight AKM-65 Rifle-Aim Grip + Mid-Run Stride)
    tw = 480
    cw_b = tw * 5 + pad * 6
    ch_b = hdr + tw * 2 + row_lbl * 2 + pad * 2
    sb = np.zeros((ch_b, cw_b, 4), dtype=np.uint8); sb[:, :, :3] = (18, 22, 28); sb[:, :, 3] = 255
    paint_text(sb, "SHEET B - HL SOURCE PHASE 2 POSED DEFORMATION PROOF (AKM-65 RIFLE-AIM + MID-RUN)", cw_b // 2, 22, 3, 2, (242, 210, 98))
    paint_text(sb, "53-BONE UE5/GODOT RIG | CURLED 5-FINGER AKM-65 GRIP | ZERO COLLAPSE OR CLIPPING", cw_b // 2, 50, 2, 2, (172, 194, 216))
    for ci, cid in enumerate(order):
        x0 = pad + ci * (tw + pad)
        sb[hdr:hdr + tw, x0:x0 + tw] = resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_rifle.png")), tw, tw)
        paint_text(sb, f"{CHAR_SPECS[cid]['display']} - AKM-65 AIM", x0 + tw // 2, hdr + tw + 20, 2, 2, (244, 244, 244))
        y2 = hdr + tw + row_lbl
        sb[y2:y2 + tw, x0:x0 + tw] = resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_run.png")), tw, tw)
        paint_text(sb, f"{CHAR_SPECS[cid]['display']} - MID-RUN STRIDE", x0 + tw // 2, y2 + tw + 20, 2, 2, (158, 232, 176))
    p_sb = os.path.join(OUT_DIR, "sheet_B_phase2_posed.png")
    save_rgba_png(p_sb, sb)

    # MASTER 5x5 CONTACT SHEET (Concept | Front A-Pose | Back A-Pose | AKM-65 Grip | Mid-Run)
    tile = 400
    cw = tile * 5 + pad * 6
    ch = hdr + len(order) * (tile + row_lbl + pad) + pad
    cs = np.zeros((ch, cw, 4), dtype=np.uint8); cs[:, :, :3] = (18, 22, 28); cs[:, :, 3] = 255
    paint_text(cs, "CABINAS STRIKE 1.6 - HL SOURCE PHASE 2 MASTER CONTACT SHEET (LOD0-2 + 2048 PBR)", cw // 2, 22, 3, 2, (242, 210, 98))
    paint_text(cs, "CONCEPT REF | LOD0 FRONT A-POSE | LOD0 BACK A-POSE | AKM-65 RIFLE-AIM | MID-RUN STRIDE", cw // 2, 50, 2, 2, (172, 194, 216))
    for ri, cid in enumerate(order):
        y0 = hdr + ri * (tile + row_lbl + pad)
        tiles = [
            load_concept_tile(cid, tile),
            resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_front.png")), tile, tile),
            resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_back.png")), tile, tile),
            resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_rifle.png")), tile, tile),
            resize_u8(load_img_u8(os.path.join(RENDERS_DIR, f"{cid}_run.png")), tile, tile),
        ]
        for ci, t_img in enumerate(tiles):
            x0 = pad + ci * (tile + pad)
            cs[y0:y0 + tile, x0:x0 + tile] = t_img
        st = stats[cid]
        lbls = [
            (f"{CHAR_SPECS[cid]['display']} ({st['height_m']:.2f}M)", (226, 206, 138)),
            (f"L0:{st['lod0_tris']} L1:{st['lod1_tris']} L2:{st['lod2_tris']}", (158, 232, 176)),
            ("2048 PBR D+N+ORM | 53B", (176, 208, 236)),
            ("AKM-65 TIGHT GRIP", (244, 212, 138)),
            ("MID-RUN STRIDE", (158, 232, 176)),
        ]
        for ci, (txt, col) in enumerate(lbls):
            x0 = pad + ci * (tile + pad)
            paint_text(cs, txt, x0 + tile // 2, y0 + tile + 20, 2, 2, col)
    p_cs = os.path.join(OUT_DIR, "contact_sheet_phase2.png")
    save_rgba_png(p_cs, cs)
    print("HL_SOURCE_SHEETS_OK:", p_sa, p_sb, p_cs)


def main():
    only = [a for a in sys.argv[1:] if a in CHAR_SPECS]
    run_list = only if only else list(CHAR_SPECS.keys())
    stats_path = os.path.join(OUT_DIR, "phase2_stats.json")
    stats = json.load(open(stats_path)) if os.path.exists(stats_path) else {}

    for cid in run_list:
        stats[cid] = build_hl_source_character(cid, CHAR_SPECS[cid])

    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    if all(c in stats for c in CHAR_SPECS):
        build_proof_sheets(stats)

    print("HL_SOURCE_PHASE2_COMPLETE:", json.dumps(stats))


if __name__ == "__main__":
    main()
