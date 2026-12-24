"""
Cabinas Strike 1.6 — BLENDER 4.5 V8 HL-SOURCE POLISH PASS (Phase 1 — El-Roble, LOCAL ONLY)
Target: >= 8.5/10 concept-art & Half-Life 2 / CS:Source hero quality!
Exports to: assets_src/models/characters/blender-v8-2026-12-20/
Proofs to : assets_src/previews/characters/sheet_A_pc6_concept_vs_apose.png & sheet_B_pc6_posed_proof.png

V8 Polish Upgrades Over V6 (6.8/10 -> >=8.5/10):
  1. True HL2 / CS:Source 2048 PBR Surface Grit:
     - Deep sculpted 3D cloth folds (elbows, knees, waists, collars, cuffs) + high-strength 2048 Tangent-Space
       Normal maps (_N, strength=1.35) w/ visible cloth weave, top-stitched seam grooves & hem wear/Lima street AO.
     - Realistic 2048 skin shading w/ T-zone roughness map (_skin_2048_R: shinier nose/forehead/lips vs matte cheeks),
       subtle cheek/nose/eye-socket color variation, micro-pore normal (_skin_2048_N), and crisp cornea catchlights.
     - Crisp directional HL2 studio key/rim lighting so every sculpted fold, stitch seam & facial plane pops.
  2. CHOLO (1.76m): Broader grittier resculpted jawline/brow + distinct goatee/mustache/stubble; wider/thicker
     draped 3D Andean chalina w/ 9 tassels + metallic gold cross; looser boxy GTA SA striped jersey (`QUISPE 10`);
     sharp dark-ink forearm tattoos; flush integrated cargo pockets + LIMA buckle; sharp sneaker tread & laces.
  3. KEIKO FUJIMORI PARODY (1.66m): Warmer, slightly rounder Peruvian-Japanese resculpted face + soft warm smile;
     layered 3D outer hair strand locks breaking up silhouette (zero solid shell, zero collar clipping); sharp
     folded-down notched orange blazer lapels, tailored collar, waist buttons & deep seam shading + sleek slacks/flats.
  4. NEGRO — ALIANZA LIMA (1.79m): Sculpted multi-lobe bumpy Afro silhouette breakup + high-freq coil normal/roughness
     (no smooth sponge); uncompressed razor-sharp 2048 Alianza Lima chest sponsor/stripes/crest + #10 back (ZERO "NEGRO");
     deepened athletic bicep/forearm/calf definition & shading; crisp cleat laces, navy stripes & studded sole.
  5. Sheet B Shoulder-Tucked AKM-65 Aim + Sheet A Close-Up Face Crops:
     - Combat firing stance with AKM-65 walnut buttstock tucked snugly into the right shoulder pocket, cheek/eye
       aligned down the sights, curled 5-finger hands gripping pistol grip & forend, procedural woodgrain + gunmetal AKM-65.
     - Sheet A shows 4 columns: Concept Reference | V8 Front A-Pose | V8 Back A-Pose | Close-Up Face Crop!
"""

import os
import math
import zlib
import struct
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.kdtree import KDTree

V4_BASE = r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\characters"
WORK_DIR = r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\characters\blender-v20-pc6-2026-12-21"
MODELS_DIR = WORK_DIR
PREVIEWS_DIR = os.path.join(WORK_DIR, "previews")
TEX_DIR = os.path.join(WORK_DIR, "textures")
for d in (MODELS_DIR, PREVIEWS_DIR, TEX_DIR):
    os.makedirs(d, exist_ok=True)

CONCEPT_IMG = r"C:\Users\andre\.gemini\antigravity\scratch\cabinas_chars_v4\base\concept-8-individual-1828.jpg"


def save_rgba_png(path: str, img_rgba_u8: np.ndarray):
    h, w, _ = img_rgba_u8.shape
    raw = b"".join(b"\x00" + img_rgba_u8[y].tobytes() for y in range(h))

    def chunk(ctype: bytes, data: bytes) -> bytes:
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def height_to_normal_u8(height_f32: np.ndarray, strength: float = 4.2) -> np.ndarray:
    """High-definition OpenGL/Blender Tangent-Space Normal Map (+X right, +Y up, +Z out) via Sobel gradients."""
    h, w = height_f32.shape
    p = np.pad(height_f32, 1, mode="edge")
    dx = (p[0:h, 2:w+2] + 2.0 * p[1:h+1, 2:w+2] + p[2:h+2, 2:w+2]) - (p[0:h, 0:w] + 2.0 * p[1:h+1, 0:w] + p[2:h+2, 0:w])
    dy = (p[2:h+2, 0:w] + 2.0 * p[2:h+2, 1:w+1] + p[2:h+2, 2:w+2]) - (p[0:h, 0:w] + 2.0 * p[0:h, 1:w+1] + p[0:h, 2:w+2])
    nx = -dx * strength
    ny =  dy * strength
    nz = np.ones_like(nx)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.zeros((h, w, 4), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 3] = 255
    return out


def downsample_box(arr: np.ndarray, factor: int) -> np.ndarray:
    h, w, c = arr.shape
    nh, nw = h // factor, w // factor
    return arr[:nh * factor, :nw * factor].reshape(nh, factor, nw, factor, c).mean(axis=(1, 3))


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
    ":": ["00000","00100","00100","00000","00100","00100","00000"],
    "#": ["01010","11111","01010","01010","11111","01010","00000"],
    " ": ["00000"] * 7,
}


def paint_text(img, text, cx, cy, sx, sy, rgb, outline_rgb=None, bold=0):
    cw = 6 * sx
    ox = int(cx - len(text) * cw * 0.5)
    oy = int(cy - 3.5 * sy)
    h, w, _ = img.shape
    passes = [(outline_rgb, bold + 2)] if outline_rgb is not None else []
    passes.append((rgb, bold))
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


def paint_ellipse(img, cx, cy, rx, ry, color, soft=1.0, alpha=1.0):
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


def uv_to_px(u: float, v: float, S: int = 2048):
    return u * (S - 1), (1.0 - v) * (S - 1)


# ---------------------------------------------------------------------------
# V8 HIGH-GRIT 2048x2048 HL2 / CS:SOURCE PBR GARMENT ATLAS GENERATOR
# Deep directional cloth folds + visible weave + seam grooves + hem dirt/AO!
# ---------------------------------------------------------------------------
def build_v8_pbr_atlas(char_id: str):
    S = 2048
    H2 = S // 2
    Q = S // 4
    rng = np.random.default_rng(abs(hash(char_id + "_hl_source_v8")) % 100000)

    alb = np.zeros((S, S, 4), dtype=np.float32); alb[:, :, 3] = 255.0
    ao  = np.full((S, S), 1.0, dtype=np.float32)
    rgh = np.full((S, S), 0.86, dtype=np.float32)
    met = np.zeros((S, S), dtype=np.float32)
    hgt = np.zeros((S, S), dtype=np.float32)

    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    U = xx / float(S - 1)
    V = 1.0 - (yy / float(S - 1))

    # --- Top Half (0:1024, 0:2048): Organic HL2 Tension Folds + Crisp Subtle Fabric Weave (NO sandpaper/stripes!) ---
    u_top, v_top = U[0:H2, :], V[0:H2, :]
    xx_t, yy_t   = xx[0:H2, :], yy[0:H2, :]
    weave_h = (np.sin(xx_t * 3.4) * np.sin(yy_t * 3.4)) * 0.16 + np.sin((xx_t+yy_t)*0.9)*0.06 + rng.normal(0, 0.045, (H2, S)).astype(np.float32)  # V8.1 fine weave  # V8 grit weave
    df_t = np.minimum(np.abs(u_top - 0.28), np.abs(u_top - 0.72))
    # Organic diagonal HL2 armpit drape + gentle waist gather folds (zero zebra stripes!)
    armpit_h = np.sin(df_t * 28.0 + (v_top - 0.76) * 20.0) * 0.65 * np.exp(-((v_top - 0.74) / 0.14) ** 2) * np.clip(df_t / 0.05, 0.25, 1.0)
    waist_h  = np.sin(v_top * 34.0 + np.sin(u_top * 18.0) * 2.2) * 0.50 * np.exp(-((v_top - 0.56) / 0.10) ** 2)
    collar_h = np.sin(u_top * 36.0) * 0.22 * np.exp(-((v_top - 0.92) / 0.05) ** 2)
    elbow_h  = np.sin((v_top - 0.74) * 52.0) * 0.45 * np.exp(-((v_top - 0.74) / 0.06) ** 2) * (u_top < 0.09)
    folds_t  = (armpit_h + waist_h + collar_h + elbow_h) * 13.0 + weave_h * 4.0  # V8.1  # V8 deeper crease shading
    side_ao  = (np.exp(-((np.abs(u_top - 0.50)) / 0.026) ** 2) + np.exp(-((np.abs(u_top - 0.065)) / 0.020) ** 2) + np.exp(-((np.abs(u_top - 0.935)) / 0.020) ** 2)) * 0.22
    hem_ao   = np.exp(-((v_top - 0.51) / 0.030) ** 2) * 0.18
    col_ao   = np.exp(-((v_top - 0.96) / 0.025) ** 2) * 0.14
    ao[0:H2, :]  = np.clip(1.0 - side_ao*1.05 - hem_ao*1.15 - col_ao*1.05 + armpit_h * 0.08 + waist_h * 0.06 - np.exp(-((v_top-0.52)/0.05)**2)*0.07, 0.52, 1.0)  # V8.1  # V8 dirt/AO
    hgt[0:H2, :] = weave_h * 0.55 + armpit_h * 1.05 + waist_h * 0.85 + collar_h * 0.55 + elbow_h * 0.85  # V8.1  # V8 normal creases

    # --- Bottom-Left (1024:2048, 0:1024): Organic V-Shaped Knee/Ankle Cloth Creases (ZERO horizontal tiger stripes!) ---
    u_lo, v_lo = U[H2:S, 0:H2], V[H2:S, 0:H2]
    xx_l, yy_l = xx[H2:S, 0:H2], yy[H2:S, 0:H2]
    twill_h = np.sin((xx_l + yy_l) * 3.1) * 0.17 + np.sin(xx_l*3.6)*np.sin(yy_l*3.6)*0.07 + rng.normal(0, 0.045, (H2, H2)).astype(np.float32)  # V8.1 cargo twill fine
    # Natural V-angled knee & subtle ankle break folds (realistic cloth bunching, not zebra bands!)
    v_ang   = np.abs(u_lo - 0.25) * 14.0
    knee_h  = np.sin((v_lo - 0.23) * 44.0 + v_ang) * 0.62 * np.exp(-((v_lo - 0.23) / 0.065) ** 2)
    ankle_h = np.sin((v_lo - 0.055) * 54.0 - v_ang * 0.7) * 0.52 * np.exp(-((v_lo - 0.055) / 0.045) ** 2)
    hip_h   = np.sin((v_lo - 0.40) * 38.0 + v_ang * 0.9) * 0.42 * np.exp(-((v_lo - 0.40) / 0.055) ** 2)
    crotch_ao = np.exp(-((v_lo - 0.43) / 0.055) ** 2) * 0.24
    dirt_lo   = np.exp(-((v_lo - 0.018) / 0.038) ** 2) * 0.22
    ao[H2:S, 0:H2]  = np.clip(1.0 - crotch_ao*1.1 - dirt_lo*1.3 + knee_h * 0.07 + ankle_h * 0.06, 0.48, 1.0)  # V8.1
    hgt[H2:S, 0:H2] = twill_h * 0.55 + knee_h * 1.0 + ankle_h * 0.85 + hip_h * 0.7  # V8.1

    u_acc, v_acc = U[H2:H2+Q, H2:S], V[H2:H2+Q, H2:S]
    xx_a, yy_a   = xx[H2:H2+Q, H2:S], yy[H2:H2+Q, H2:S]
    u_sh, v_sh   = U[H2+Q:S, H2:S], V[H2+Q:S, H2:S]

    if char_id == "cholo":
        navy = np.array([16.0, 33.0, 78.0], dtype=np.float32)
        white = np.array([232.0, 229.0, 222.0], dtype=np.float32)
        stripe_f = np.floor((u_top - 0.28 + 0.036) / 0.072).astype(np.int32)
        stripe_b = np.floor((u_top - 0.72 + 0.036) / 0.072).astype(np.int32)
        stripe = np.where(u_top < 0.50, stripe_f, stripe_b)
        tex = np.where((stripe % 2 == 0)[..., None], white[None, None, :], navy[None, None, :])
        back_box = (u_top > 0.57) & (u_top < 0.87) & (v_top > 0.59) & (v_top < 0.92)
        tex[back_box] = white
        tex = np.clip(tex + folds_t[..., None] * 0.85, 0, 255)
        tex[v_top > 0.955] = navy
        # Double stitched jersey hem seam + shoulder seam grooves!
        j_seam = (np.abs(v_top - 0.525) < 0.003) | (np.abs(v_top - 0.945) < 0.003)
        tex[j_seam] *= 0.80; hgt[0:H2, :][j_seam] -= 0.75

        # Sleeves (U < 0.065) -> loose white jersey cuff -> HIGH-CONTRAST Peruvian street forearm tattoos!
        slv_all = u_top < 0.065
        tex[slv_all] = np.clip(white[None, None, :] + folds_t[..., None] * 0.65, 0, 255)[slv_all]
        tex[slv_all & (v_top >= 0.70) & (v_top < 0.745)] = navy
        tex[slv_all & (v_top >= 0.68) & (v_top < 0.70)] = white
        slv_arm = slv_all & (v_top < 0.68)
        bronze = np.array([162.0, 108.0, 72.0], dtype=np.float32)
        # Subtle forearm brachioradialis muscle highlight + sleeve cast shadow
        arm_m = np.sin((u_top / 0.065) * 2.0 * math.pi) * 10.0
        arm_sh = np.clip(bronze[None, None, :] + arm_m[..., None] + rng.normal(0, 2.0, (H2, S, 1)) - np.exp(-((v_top - 0.675) / 0.018) ** 2)[..., None] * 34.0, 0, 255)
        tu = (u_top / 0.065) * 6.0
        tv = (v_top - 0.505) / 0.17
        # Ultra-crisp dark-ink Andean chakana + tribal bands + bold geometric sleeve tattoo!
        tat_bold = slv_arm & (tv > 0.12) & (tv < 0.88) & (
            (np.abs(np.sin(tu * math.pi) * 0.24 + (tv - 0.50)) < 0.085) |
            (np.abs(((tu * 2.0) % 1.0) - 0.5) + np.abs(((tv * 3.0) % 1.0) - 0.5) < 0.38) |
            ((tv > 0.72) & (tv < 0.80)) |
            ((tv > 0.18) & (tv < 0.26))
        )
        arm_sh[tat_bold] = np.array([16.0, 20.0, 26.0])  # ultra-crisp dark street ink!
        tex[slv_arm] = arm_sh[slv_arm]
        alb[0:H2, :, :3] = tex
        rgh[0:H2, :] = np.where(slv_arm, 0.54, 0.82)
        hgt[0:H2, :][slv_arm] = rng.normal(0, 0.08, int(slv_arm.sum())).astype(np.float32)

        cx, cy = uv_to_px(0.365, 0.84, S)
        paint_ellipse(alb, cx, cy, 38, 46, navy, soft=0.5)
        paint_ellipse(alb, cx, cy, 28, 36, white, soft=0.4)
        paint_ellipse(alb, cx, cy, 14, 22, navy, soft=0.4)
        bx, by = uv_to_px(0.72, 0.755, S)
        paint_text(alb, "QUISPE", bx, by - 124, 10, 10, (18, 34, 74), bold=2)
        paint_text(alb, "10", bx, by + 32, 28, 30, (18, 34, 74), bold=3)

        # 2. Baggy Khaki Cargo Pants w/ Natural Twill, Stitched Cargo Seams, Subtle Lima Street Hem Dust & Metallic LIMA Buckle!
        khaki = np.array([146.0, 124.0, 88.0], dtype=np.float32)  # V8.1 cargo
        ptex = np.clip(khaki[None, None, :] + (twill_h * 4.5 + knee_h * 9.0 + ankle_h * 8.0 + hip_h * 6.0)[..., None], 0, 255)  # V8.1
        # Subtle worn Lima concrete dust & scuffs near bottom trouser cuff!
        dust_w = np.exp(-((v_lo - 0.025) / 0.045) ** 2) * 0.22
        ptex = ptex * (1.0 - dust_w[..., None]) + np.array([96.0, 86.0, 68.0]) * dust_w[..., None]
        pk_zone = ((u_lo < 0.118) | (u_lo > 0.382)) & (v_lo > 0.23) & (v_lo < 0.37)
        ptex[pk_zone] *= 0.93
        pk_flap = ((u_lo < 0.118) | (u_lo > 0.382)) & (np.abs(v_lo - 0.345) < 0.008)
        pk_bot  = ((u_lo < 0.118) | (u_lo > 0.382)) & (np.abs(v_lo - 0.235) < 0.006)
        ptex[pk_flap] *= 0.62; ptex[pk_bot] *= 0.68
        hgt[H2:S, 0:H2][pk_zone] += 0.65
        hgt[H2:S, 0:H2][pk_flap] -= 1.10
        st_dash = ((u_lo < 0.118) | (u_lo > 0.382)) & (np.abs(v_lo - 0.356) < 0.003) & (((np.floor(u_lo * 220.0).astype(np.int32)) % 2) == 0)
        ptex[st_dash] = np.array([208.0, 190.0, 150.0])
        hgt[H2:S, 0:H2][st_dash] += 0.65
        # Vertical outer pant seam groove
        leg_seam = (np.abs(u_lo - 0.06) < 0.003) | (np.abs(u_lo - 0.44) < 0.003)
        ptex[leg_seam] *= 0.82; hgt[H2:S, 0:H2][leg_seam] -= 0.70

        belt_m = (v_lo >= 0.450) & (v_lo <= 0.498)
        ptex[belt_m] = np.array([34.0, 24.0, 16.0])
        alb[H2:S, 0:H2, :3] = ptex
        rgh[H2:S, 0:H2] = 0.90
        rgh[H2:S, 0:H2][belt_m] = 0.38
        hgt[H2:S, 0:H2][belt_m] += 0.85

        mx, my = uv_to_px(0.25, 0.474, S)
        paint_ellipse(alb, mx, my, 66, 38, (232, 234, 238), soft=0.25)  # V8.3 buckle
        paint_ellipse(alb, mx, my, 48, 24, (158, 162, 168), soft=0.4)
        paint_text(alb, "LIMA", mx, my, 6, 6, (12, 12, 16), bold=2)  # V8.3 crisp buckle
        yy_b, xx_b = np.mgrid[int(my-36):int(my+37), int(mx-60):int(mx+61)]
        b_mask = (((xx_b - mx) / 58.0) ** 2 + ((yy_b - my) / 34.0) ** 2) <= 1.0
        rgh[int(my-36):int(my+37), int(mx-60):int(mx+61)][b_mask] = 0.22
        met[int(my-36):int(my+37), int(mx-60):int(mx+61)][b_mask] = 0.90
        hgt[int(my-36):int(my+37), int(mx-60):int(mx+61)][b_mask] += 1.20

        # 3. Deep Chunky Knit Chullo + Textured Woven Andean Chalina + Metallic Gold Cross!
        knit_h = np.sin(xx_a * 2.8) * np.cos(yy_a * 2.8) * 0.62 + np.sin(xx_a * 1.4) * 0.30  # V8.1 knit fine
        acc = np.full((Q, H2, 3), 24.0, dtype=np.float32) + knit_h[..., None] * 12.0
        is_ch = u_acc < 0.75; is_sc = u_acc >= 0.75
        rib_brim = is_ch & (v_acc < 0.295)
        rib_h = np.sin(xx_a * 1.40) * 1.65
        acc[rib_brim] = np.clip(22.0 + rib_h[..., None] * 10.0, 0, 255)[rib_brim]
        ch_red = is_ch & (((v_acc >= 0.295) & (v_acc < 0.320)) | ((v_acc > 0.392) & (v_acc < 0.418)) | ((v_acc > 0.450) & (v_acc < 0.468)))
        ch_mid = is_ch & (v_acc >= 0.320) & (v_acc <= 0.392)
        acc[ch_red] = np.array([196.0, 26.0, 30.0])
        acc[ch_mid] = np.array([20.0, 22.0, 26.0])
        du = np.abs(((u_acc * 36.0) % 1.0) - 0.5) * 2.0
        dv = np.abs((v_acc - 0.356) / 0.032)
        acc[ch_mid & (du + dv < 0.96)] = np.array([240.0, 236.0, 228.0])
        acc[ch_mid & (du + dv < 0.52)] = np.array([198.0, 28.0, 32.0])
        acc[ch_mid & (du + dv < 0.20)] = np.array([22.0, 22.0, 26.0])
        ch_up = is_ch & (v_acc >= 0.418) & (v_acc <= 0.450) & (((np.floor(u_acc * 72.0).astype(np.int32)) % 2) == 0)
        acc[ch_up] = np.array([234.0, 230.0, 222.0])

        sc_u_loc = (u_acc - 0.75) / 0.25
        sc_cols = np.array([
            [148, 18, 24], [24, 20, 22], [196, 138, 28], [92, 24, 36],
            [222, 206, 172], [148, 18, 24], [44, 62, 72], [196, 138, 28], [24, 20, 22], [128, 16, 22]  # V8.1 deep Andean
        ], dtype=np.float32)
        sc_idx = np.clip((sc_u_loc * len(sc_cols)).astype(np.int32), 0, len(sc_cols) - 1)
        for ci in range(len(sc_cols)):
            acc[is_sc & (sc_idx == ci)] = sc_cols[ci]
        sc_ctr = is_sc & (sc_u_loc > 0.18) & (sc_u_loc < 0.82)
        dia_s  = sc_ctr & (np.abs(((v_acc * 26.0) % 1.0) - 0.5) * 2.0 + np.abs(((sc_u_loc * 6.0) % 1.0) - 0.5) * 2.0 < 0.64)
        dia_in = sc_ctr & (np.abs(((v_acc * 26.0) % 1.0) - 0.5) * 2.0 + np.abs(((sc_u_loc * 6.0) % 1.0) - 0.5) * 2.0 < 0.28)
        acc[dia_s] = np.array([242.0, 232.0, 206.0])
        acc[dia_in] = np.array([184.0, 24.0, 30.0])
        gold_p = (u_acc > 0.94) & (v_acc > 0.44)
        cord_p = (u_acc > 0.90) & (u_acc <= 0.94) & (v_acc > 0.44)
        acc[gold_p] = np.array([244.0, 198.0, 62.0])
        acc[cord_p] = np.array([30.0, 22.0, 16.0])
        alb[H2:H2+Q, H2:S, :3] = np.clip(acc + knit_h[..., None] * 3.5, 0, 255)  # V8.1
        rgh[H2:H2+Q, H2:S] = 0.92
        rgh[H2:H2+Q, H2:S][gold_p] = 0.16
        met[H2:H2+Q, H2:S][gold_p] = 0.95
        hgt[H2:H2+Q, H2:S] = np.where(rib_brim, rib_h, knit_h)
        hgt[H2:H2+Q, H2:S][gold_p] = 0.0

        # 4. Chunky Street Sneakers w/ Deep Lug Tread, Contrasting Grey Suede Panels & Crisp White/Dark-Eyed Laces!
        stex = np.clip(np.array([232.0, 232.0, 228.0])[None, None, :] + rng.normal(0, 2.5, (Q, H2, 1)), 0, 255)
        tread_m = v_sh < 0.048
        tread_lug = np.sin(u_sh * 200.0) > 0.0
        stex[tread_m] = np.where(tread_lug[tread_m, None], np.array([48.0, 50.0, 54.0]), np.array([24.0, 26.0, 30.0]))
        stex[(v_sh >= 0.048) & (v_sh < 0.092)] = np.array([244.0, 244.0, 240.0])  # thick sculpted midsole
        stex[(v_sh >= 0.092) & (v_sh < 0.104)] = np.array([76.0, 80.0, 86.0])     # crisp midsole welt line
        stex[(v_sh > 0.128) & (v_sh < 0.175)] = np.array([132.0, 136.0, 142.0])   # grey suede overlay
        # Crisp dark tongue groove + bright white raised shoe laces!
        tongue_m = (v_sh > 0.155) & (v_sh < 0.232) & (u_sh < 0.72)
        stex[tongue_m] = np.array([62.0, 64.0, 70.0])
        laces = tongue_m & (((np.floor(v_sh * 115.0).astype(np.int32)) % 2) == 0)
        stex[laces] = np.array([244.0, 244.0, 242.0])
        alb[H2+Q:S, H2:S, :3] = stex
        rgh[H2+Q:S, H2:S] = np.where(tread_m, 0.84, 0.50)
        hgt[H2+Q:S, H2:S] = np.where(tread_m, np.sin(u_sh * 200.0) * 1.25, np.where(laces, 1.15, np.where(tongue_m, -0.45, rng.normal(0, 0.16, (Q, H2)))))

    elif char_id == "keiko":
        orange = np.array([238.0, 76.0, 4.0], dtype=np.float32)  # V8.3 true Fuerza  # V8.1 Fuerza orange, not salmon
        blouse_c = np.array([244.0, 242.0, 238.0], dtype=np.float32)
        is_bl = u_top >= 0.76
        # Deep tailored wool-crepe weave + prominent princess dart seams + waist/elbow fold relief!
        wool_h = (np.sin(xx_t * 3.8) * np.cos(yy_t * 3.8)) * 0.20 + rng.normal(0, 0.06, (H2, S)).astype(np.float32)  # V8.1 tailored wool fine  # V8 tailored wool grit
        tex = np.clip(orange[None, None, :] + folds_t[..., None] * 0.55 + wool_h[..., None] * 4.0, 0, 255)  # V8.1
        waist_ao = np.exp(-((v_top - 0.66) / 0.075) ** 2) * 20.0
        tex = np.clip(tex - waist_ao[..., None], 0, 255)
        # Prominent tailored princess seams, center back seam & shoulder seam top-stitching!
        pr_seam = (~is_bl) & (
            (np.abs(u_top - 0.16) < 0.0028) | (np.abs(u_top - 0.62) < 0.0028) |
            (np.abs(u_top - 0.39) < 0.0032) | (np.abs(u_top - 0.28) < 0.0025) |
            (np.abs(v_top - 0.532) < 0.0030)
        )
        tex[pr_seam] *= 0.62  # V8 deeper princess seams
        # Crisp white silk-cotton blouse w/ vertical pleats & subtle collarbone fold shadow
        bl_pleat = np.sin(u_top * 145.0) * 0.65 + np.sin(v_top * 65.0) * 0.35
        bl_tex = np.clip(blouse_c[None, None, :] + bl_pleat[..., None] * 11.0, 0, 255)
        tex[is_bl] = bl_tex[is_bl]
        alb[0:H2, :, :3] = tex
        rgh[0:H2, :] = np.where(is_bl, 0.88, 0.80)  # V8.3 blouse matte
        hgt[0:H2, :] = np.where(is_bl, bl_pleat * 0.80, wool_h * 0.75 + armpit_h * 0.95 + waist_h * 0.85 + elbow_h * 0.95)
        hgt[0:H2, :][pr_seam] -= 1.05
        # Crisp tailored blazer pocket flaps + welt shadows
        for pu in (0.14, 0.64):
            px, py = uv_to_px(pu, 0.60, S)
            paint_ellipse(alb, px, py, 56, 8, (132, 38, 6), soft=1.0)
            paint_ellipse(alb, px, py - 10, 54, 4, (248, 114, 38), soft=0.8)

        # 2. Refined Tailored Dark-Navy/Black Dress Slacks w/ Crisp Pressed Front Crease & Seam Stitching!
        navy_slacks = np.array([19.0, 23.0, 38.0], dtype=np.float32)
        crease_h = (np.exp(-((np.abs(u_lo - 0.18)) / 0.008) ** 2) + np.exp(-((np.abs(u_lo - 0.32)) / 0.008) ** 2))
        s_seam = (np.abs(u_lo - 0.05) < 0.003) | (np.abs(u_lo - 0.45) < 0.003)
        ptex = np.clip(navy_slacks[None, None, :] + (twill_h * 5.0 + knee_h * 7.0 + ankle_h * 6.0 + crease_h * 11.0)[..., None], 0, 255)
        ptex[s_seam] *= 0.75
        alb[H2:S, 0:H2, :3] = ptex
        rgh[H2:S, 0:H2] = 0.78
        hgt[H2:S, 0:H2] = twill_h * 0.55 + knee_h * 0.85 + ankle_h * 0.75 + crease_h * 0.90
        hgt[H2:S, 0:H2][s_seam] -= 0.85

        # 3. Crisp Folded Orange Blazer Lapels w/ Top-Stitching + Metallic Gold Lapel Pin & Buttons!
        acc = np.clip(orange[None, None, :] * 1.02 + wool_h[:Q, :H2, None] * 3.0, 0, 255)  # V8.1 lapel
        st_l = (np.abs(v_acc - 0.275) < 0.0035) & (((np.floor(u_acc * 260.0).astype(np.int32)) % 2) == 0)
        acc[st_l] *= 0.72
        gold_pin = (u_acc > 0.90) & (v_acc > 0.42)
        btn_dark = (u_acc > 0.84) & (u_acc <= 0.90) & (v_acc > 0.42)
        acc[gold_pin] = np.array([240.0, 198.0, 72.0])
        acc[btn_dark] = np.array([68.0, 28.0, 10.0])
        alb[H2:H2+Q, H2:S, :3] = acc
        rgh[H2:H2+Q, H2:S] = 0.78
        rgh[H2:H2+Q, H2:S][gold_pin] = 0.16; met[H2:H2+Q, H2:S][gold_pin] = 0.94
        rgh[H2:H2+Q, H2:S][btn_dark] = 0.28
        hgt[H2:H2+Q, H2:S] = np.where(st_l, -0.85, wool_h[:Q, :H2] * 0.65)

        # 4. Glossy Shaped Black Leather Flats / Low Heels w/ Subtle Leather Grain!
        alb[H2+Q:S, H2:S, :3] = np.clip(np.array([16.0, 16.0, 20.0])[None, None, :] + rng.normal(0, 1.8, (Q, H2, 1)), 0, 255)
        alb[H2+Q:S, H2:S, :3][v_sh < 0.038] = np.array([38.0, 28.0, 22.0])
        rgh[H2+Q:S, H2:S] = 0.28
        hgt[H2+Q:S, H2:S] = rng.normal(0, 0.12, (Q, H2))

    elif char_id == "negro":  # negro — UNCOMPRESSED RAZOR-SHARP 2048 ALIANZA LIMA KIT + HIGH-FREQ AFRO COILS + DETAILED CLEATS!
        navy = np.array([14.0, 32.0, 90.0], dtype=np.float32)
        white = np.array([240.0, 242.0, 246.0], dtype=np.float32)
        gold = np.array([232.0, 190.0, 48.0], dtype=np.float32)
        skin_leg = np.array([116.0, 74.0, 50.0], dtype=np.float32)

        # Crisp breathable football jersey micro-mesh + deep sculpted folds!
        mesh_h = (np.sin(xx_t * 3.4) * np.sin(yy_t * 3.4)) * 0.20  # V8.1 jersey mesh fine
        # Clean wide balanced stripes (5 vertical stripes across front torso -> centered navy stripe, crisp gold-rimmed crest!)
        stripe_f = np.floor((u_top - 0.28 + 0.040) / 0.080).astype(np.int32)
        stripe_b = np.floor((u_top - 0.72 + 0.040) / 0.080).astype(np.int32)
        stripe = np.where(u_top < 0.50, stripe_f, stripe_b)
        tex = np.where((stripe % 2 == 0)[..., None], navy[None, None, :], white[None, None, :])
        back_box = (u_top > 0.57) & (u_top < 0.87) & (v_top > 0.59) & (v_top < 0.91)
        tex[back_box] = navy
        tex = np.clip(tex + folds_t[..., None] * 0.82, 0, 255)
        tex[v_top > 0.954] = navy
        tex[(v_top > 0.943) & (v_top <= 0.954)] = gold
        # Solid deep navy sleeves (U < 0.085) w/ crisp white cuff stripe + seam groove
        slv_z = u_top < 0.085
        tex[slv_z] = np.clip(navy[None, None, :] + folds_t[..., None] * 0.55, 0, 255)[slv_z]
        tex[slv_z & (v_top > 0.515) & (v_top < 0.568)] = white
        alb[0:H2, :, :3] = tex
        rgh[0:H2, :] = 0.74
        hgt[0:H2, :] = mesh_h * 0.55 + armpit_h * 0.95 + waist_h * 0.80 + collar_h * 0.50  # V8.1

        # 2048 Detailed Alianza Lima Shield Crest + 3 Gold Stars!
        cx, cy = uv_to_px(0.365, 0.848, S)
        paint_ellipse(alb, cx, cy, 42, 52, gold, soft=0.5)
        paint_ellipse(alb, cx, cy, 33, 43, navy, soft=0.4)
        for dx_s in (-12, 12):
            alb[int(cy - 28):int(cy + 30), int(cx + dx_s - 4):int(cx + dx_s + 4), :3] = white
        for sx_off in (-22, 0, 22):
            paint_ellipse(alb, cx + sx_off, cy - 62, 6.5, 6.5, gold, soft=0.4)
        yy_c, xx_c = np.mgrid[int(cy-54):int(cy+55), int(cx-44):int(cx+45)]
        c_m = (((xx_c - cx) / 42.0) ** 2 + ((yy_c - cy) / 52.0) ** 2) <= 1.0
        hgt[int(cy-54):int(cy+55), int(cx-44):int(cx+45)][c_m] += 1.05

        # UNCOMPRESSED, RAZOR-SHARP Front Chest Sponsor Band ("ALIANZA LIMA" — tall clear lettering, ZERO vertical squish!)
        band_f = (u_top > 0.115) & (u_top < 0.445) & (v_top > 0.690) & (v_top < 0.798)
        alb[0:H2, :, :3][band_f] = navy
        alb[0:H2, :, :3][(u_top > 0.115) & (u_top < 0.445) & ((np.abs(v_top - 0.690) < 0.005) | (np.abs(v_top - 0.798) < 0.005))] = gold
        fx, fy = uv_to_px(0.28, 0.744, S)
        paint_text(alb, "ALIANZA LIMA", fx, fy, 9, 10, (250, 252, 255), bold=2)  # V8.3 front sponsor only, MARTINEZ back only  # V8 exact chest text

        # UNCOMPRESSED Back: "ALIANZA LIMA" + bold "10" (L->R, ZERO "NEGRO" text!)
        bx, by = uv_to_px(0.72, 0.750, S)
        paint_text(alb, "MARTINEZ", bx, by - 128, 10, 10, (248, 250, 254), bold=2)  # V8 back name
        paint_text(alb, "10", bx, by + 32, 28, 30, (252, 254, 255), bold=3)

        # 2. Navy Football Shorts + Athletic Shaded Bare Knees/Calves + Ribbed White Socks w/ Double Navy Bands!
        ltex = np.zeros((H2, H2, 3), dtype=np.float32)
        is_shorts = v_lo >= 0.270
        is_knee   = (v_lo >= 0.195) & (v_lo < 0.270)
        is_socks  = v_lo < 0.195

        sh_base = np.clip(navy[None, None, :] + twill_h[..., None] * 12.0 + hip_h[..., None] * 14.0, 0, 255)
        side_w = (u_lo < 0.090) | (u_lo > 0.410) | ((v_lo >= 0.270) & (v_lo < 0.285))
        sh_base[side_w] = white
        ltex[is_shorts] = sh_base[is_shorts]

        # Deepened athletic quad/knee/calf muscle shading (patella highlight + lateral vastus shadow + shorts cast shadow!)
        kn_hi = np.exp(-((v_lo - 0.232) / 0.016) ** 2) * 20.0
        lat_sh = np.abs(np.sin((u_lo - 0.25) * 14.0)) * 16.0
        kn_sh = np.clip(skin_leg[None, None, :] + kn_hi[..., None] - lat_sh[..., None] + rng.normal(0, 1.8, (H2, H2, 1)), 0, 255)
        kn_sh *= (1.0 - np.exp(-((v_lo - 0.270) / 0.018) ** 2)[..., None] * 0.36)
        ltex[is_knee] = kn_sh[is_knee]

        rib_sk = np.sin(xx_l * 1.45) * 1.15
        sk_base = np.clip(white[None, None, :] + rib_sk[..., None] * 6.0 + ankle_h[..., None] * 12.0, 0, 255)
        sk_navy = ((v_lo >= 0.172) & (v_lo < 0.186)) | ((v_lo >= 0.148) & (v_lo < 0.160))
        sk_base[sk_navy] = navy
        ltex[is_socks] = sk_base[is_socks]

        alb[H2:S, 0:H2, :3] = ltex
        rgh[H2:S, 0:H2] = np.where(is_knee, 0.46, 0.80)
        hgt[H2:S, 0:H2] = np.where(is_socks, rib_sk + ankle_h * 0.85, np.where(is_knee, rng.normal(0, 0.08, (H2, H2)), twill_h * 0.70 + hip_h * 0.90))

        # 3. HIGH-FREQUENCY TIGHT-COIL AFRO HAIR NORMAL + ROUGHNESS BREAKUP (NOT A SMOOTH SPONGE!)
        curl_hi = (
            np.sin(xx_a * 2.4 + np.cos(yy_a * 2.4) * 2.6) * 0.95 +
            np.cos(xx_a * 4.8 - np.sin(yy_a * 4.8) * 1.8) * 0.65 +
            rng.normal(0, 0.55, (Q, H2)).astype(np.float32)
        )
        alb[H2:H2+Q, H2:S, :3] = np.clip(np.array([10.0, 8.0, 7.0])[None, None, :] + curl_hi[..., None] * 4.5, 2, 26)  # V8.3 true black Afro  # V8.1 black Afro not grey
        # Varied coil specular sheen so light picks up tight curls instead of flat matte black!
        rgh[H2:H2+Q, H2:S] = np.clip(0.88 - curl_hi * 0.04, 0.78, 0.96)  # V8.3  # V8.1
        hgt[H2:H2+Q, H2:S] = curl_hi * 1.05  # V8.3  # V8.1 Afro coil tuned  # V8 Afro coil normal

        # 4. Detailed White/Navy Athletic Cleats w/ Crisp Dark-Eyed Laces, Bold Double Navy Stripes & Studded Outsole!
        stex = np.clip(white[None, None, :] + rng.normal(0, 2.2, (Q, H2, 1)), 0, 255)
        sole_m = v_sh < 0.050
        stud_m = np.sin(u_sh * 190.0) > 0.0
        stex[sole_m] = np.where(stud_m[sole_m, None], np.array([34.0, 40.0, 54.0]), np.array([14.0, 18.0, 26.0]))
        stex[(v_sh >= 0.050) & (v_sh < 0.068)] = navy
        diag = (u_sh - 0.50) * 1.4 - (v_sh * 2.2)
        st_n = (v_sh >= 0.072) & (v_sh < 0.180) & ((np.abs(diag - 0.18) < 0.044) | (np.abs(diag - 0.30) < 0.044) | (u_sh > 0.87))
        stex[st_n] = navy
        stex[(v_sh >= 0.180) & (v_sh < 0.198) & (u_sh > 0.85)] = gold
        # Crisp navy tongue + bright white raised athletic laces!
        tongue_c = (v_sh > 0.155) & (v_sh < 0.232) & (u_sh < 0.70)
        stex[tongue_c] = navy
        laces_c = tongue_c & (((np.floor(v_sh * 115.0).astype(np.int32)) % 2) == 0)
        stex[laces_c] = white
        alb[H2+Q:S, H2:S, :3] = stex
        rgh[H2+Q:S, H2:S] = np.where(sole_m, 0.78, 0.42)
        hgt[H2+Q:S, H2:S] = np.where(sole_m, np.sin(u_sh * 190.0) * 1.35, np.where(laces_c, 1.25, np.where(st_n, 0.65, rng.normal(0, 0.14, (Q, H2)))))

    else:  # PC6 NEW: chola / chino / pituco (V8.4 primitive-replacement standard, matte cloth/skin)
        def floral_tex(base, petal_cols, scale_u=155.0, scale_v=98.0):
            fu = (u_acc * scale_u) % 1.0; fv = (v_acc * scale_v) % 1.0
            d_fl = np.sqrt((fu - 0.5) ** 2 + (fv - 0.5) ** 2)
            cell = (np.floor(u_acc * scale_u) + np.floor(v_acc * scale_v) * 3).astype(np.int32)
            out = np.clip(base[None, None, :] + folds_t[:Q, :H2, None] * 0.35, 0, 255) if False else np.tile(base[None, None, :].astype(np.float32), (Q, H2, 1))
            for ci, col in enumerate(petal_cols):
                m_p = (cell % len(petal_cols) == ci) & (d_fl < 0.17)
                out[m_p] = np.array(col, dtype=np.float32)
            out[d_fl < 0.075] = np.array([246.0, 196.0, 44.0])
            leaf = (np.abs(fu - 0.5) + np.abs(fv - 0.5) > 0.70) & (d_fl < 0.40)
            out[leaf] = np.array([18.0, 110.0, 92.0])
            stripe_b = ((v_acc * 22.0) % 1.0) < 0.10
            out[stripe_b] = np.array([24.0, 18.0, 34.0])
            return out


        def flag_patch(cx_u, cy_v, w_u=0.052, h_v=0.034):
            # Peruvian flag red-white-red vertical stripes painted on atlas
            x0, y0 = uv_to_px(cx_u - w_u/2, cy_v + h_v/2, S)
            x1, y1 = uv_to_px(cx_u + w_u/2, cy_v - h_v/2, S)
            x0, x1, y0, y1 = int(x0), int(x1), int(y0), int(y1)
            tw_ = max(3, (x1 - x0) // 3)
            alb[y0:y1, x0:x0+tw_, :3] = (196, 16, 32)
            alb[y0:y1, x0+tw_:x0+2*tw_, :3] = (244, 242, 238)
            alb[y0:y1, x0+2*tw_:x1, :3] = (196, 16, 32)
            alb[y0:y0+3, x0:x1, :3] = (30, 30, 34); alb[y1-3:y1, x0:x1, :3] = (30, 30, 34)

        if char_id == "alan":
            navy = np.array([24.0, 30.0, 52.0], dtype=np.float32)
            tex = np.clip(navy[None, None, :] + folds_t[..., None] * 0.55, 0, 255)
            # White dress shirt V + red APRA tie (front center u=0.28)
            shirt = (np.abs(u_top - 0.28) < (0.024 - 0.016*np.clip((v_top-0.72)/0.26,0,1))) & (v_top > 0.70)
            tex[shirt] = np.array([242.0, 240.0, 236.0])
            tie = (np.abs(u_top - 0.28) < 0.0115) & (v_top > 0.60) & (v_top < 0.965)
            tex[tie] = np.array([155.0, 20.0, 24.0])
            knot = (np.abs(u_top - 0.28) < 0.013) & (v_top >= 0.935) & (v_top < 0.972)
            tex[knot] = np.array([150.0, 14.0, 26.0])
            # Lapels: darker angled bands either side of shirt
            lap = (np.abs(np.abs(u_top - 0.28) - (0.045 - 0.028*np.clip((v_top-0.70)/0.28,0,1))) < 0.012) & (v_top > 0.68) & (u_top < 0.50)
            tex[lap] = navy * 0.72
            # Jacket buttons + pocket square
            psq = (u_top > 0.340) & (u_top < 0.362) & (v_top > 0.852) & (v_top < 0.872)
            tex[psq] = navy * 1.02
            slv = u_top < 0.065
            tex[slv & (v_top < 0.545)] = navy * 0.98  # cuff hidden inside sleeve
            tex[slv & (v_top < 0.525)] = navy * 0.95  # sleeve covers forearm, zero skin clip
            alb[0:H2, :, :3] = tex; rgh[0:H2, :] = 0.82
            for bv in (0.665, 0.615):
                bx, by = uv_to_px(0.298, bv, S); paint_ellipse(alb, bx, by, 9, 9, (18, 18, 24), soft=0.3)
            flag_patch(0.318, 0.905, 0.030, 0.020)  # Peruvian flag lapel pin
            # Navy suit trousers + black belt
            ptex = np.clip(navy[None, None, :] * 0.92 + (twill_h * 3.0 + knee_h * 6.0 + ankle_h * 5.0)[..., None], 0, 255)
            crease = (np.exp(-((np.abs(u_lo - 0.155)) / 0.006) ** 2) + np.exp(-((np.abs(u_lo - 0.345)) / 0.006) ** 2))
            ptex = np.clip(ptex + crease[..., None] * 14.0, 0, 255)
            belt_m = (v_lo >= 0.475) & (v_lo <= 0.489)
            ptex[belt_m] = np.array([16.0, 14.0, 16.0])
            alb[H2:S, 0:H2, :3] = ptex; rgh[H2:S, 0:H2] = 0.86
            mx, my = uv_to_px(0.25, 0.475, S)
            paint_ellipse(alb, mx, my, 22, 13, (198, 200, 206), soft=0.3)
            paint_ellipse(alb, mx, my, 13, 7, (16, 14, 16), soft=0.3)
            # Acc: swept grey-black hair | gold watch/ring zone
            strand = np.sin(xx_a * 2.3 + np.sin(yy_a * 0.04) * 2.0) * 9.0
            grey_mix = np.clip((v_acc - 0.42) / 0.08, 0, 1)
            hair_base = np.array([30.0, 28.0, 30.0])[None, None, :] * (1-grey_mix[..., None]*0.55) + np.array([150.0, 148.0, 146.0])[None, None, :] * (grey_mix[..., None]*0.55)
            acc = np.clip(hair_base + strand[..., None], 0, 255)
            gold_z = (u_acc >= 0.90) & (v_acc > 0.44)
            acc[gold_z] = np.array([238.0, 194.0, 66.0])
            alb[H2:H2+Q, H2:S, :3] = acc; rgh[H2:H2+Q, H2:S] = 0.72
            rgh[H2:H2+Q, H2:S][gold_z] = 0.18; met[H2:H2+Q, H2:S][gold_z] = 0.95
            hgt[H2:H2+Q, H2:S] = np.sin(xx_a * 2.3) * 0.5
            # Black dress shoes
            alb[H2+Q:S, H2:S, :3] = np.clip(np.array([18.0, 16.0, 18.0])[None, None, :] + rng.normal(0, 1.8, (Q, H2, 1)), 0, 255)
            alb[H2+Q:S, H2:S, :3][v_sh < 0.040] = np.array([46.0, 34.0, 24.0])
            rgh[H2+Q:S, H2:S] = 0.28

        elif char_id == "papa":
            white = np.array([246.0, 244.0, 238.0], dtype=np.float32)
            tex = np.clip(white[None, None, :] + folds_t[..., None] * 0.38, 0, 255)
            # Cassock button placket down front + white fascia sash at waist
            placket = (np.abs(u_top - 0.28) < 0.004) & (v_top > 0.52) & (v_top < 0.96)
            tex[placket] = np.array([214.0, 210.0, 200.0])
            sash = (v_top > 0.545) & (v_top < 0.600) & (u_top > 0.09) & (u_top < 0.93)
            tex[sash] = np.array([238.0, 234.0, 224.0])
            tex[(np.abs(v_top - 0.600) < 0.003) & (u_top > 0.09)] = np.array([196.0, 190.0, 176.0])
            # Gold embroidery trim at collar
            tex[(v_top > 0.945) & (u_top > 0.09)] = np.array([232.0, 226.0, 210.0])
            slv = u_top < 0.065
            tex[slv & (v_top < 0.545)] = np.array([240.0, 236.0, 226.0])  # cuff
            tex[slv & (v_top < 0.525)] = np.array([240.0, 236.0, 226.0])  # cuff covers wrist
            alb[0:H2, :, :3] = tex; rgh[0:H2, :] = 0.88
            for bv in np.linspace(0.56, 0.93, 9):
                bx, by = uv_to_px(0.28, float(bv), S)
                paint_ellipse(alb, bx, by, 7, 7, (226, 220, 206), soft=0.3)
            # White cassock skirt over legs (long robe to ankles)
            ptex = np.clip(white[None, None, :] * 0.985 + (twill_h * 2.5 + knee_h * 5.0 + ankle_h * 6.0)[..., None], 0, 255)
            fold_v = np.sin(u_lo * 90.0) * 2.2 * np.clip((0.45 - v_lo) / 0.45, 0, 1)
            ptex = np.clip(ptex + fold_v[..., None], 0, 255)
            alb[H2:S, 0:H2, :3] = ptex; rgh[H2:S, 0:H2] = 0.90
            # Acc: white zucchetto/sash | grey hair | gold cross zone
            acc = np.tile(np.array([248.0, 246.0, 240.0], dtype=np.float32)[None, None, :], (Q, H2, 1))
            hair_z = (u_acc >= 0.80) & (u_acc < 0.90)
            strand = np.sin(xx_a * 2.2) * 7.0
            acc[hair_z] = np.clip(np.array([158.0, 154.0, 148.0])[None, None, :] + strand[..., None], 0, 255)[hair_z]
            gold_z = u_acc >= 0.90
            acc[gold_z] = np.array([240.0, 196.0, 64.0])
            alb[H2:H2+Q, H2:S, :3] = acc; rgh[H2:H2+Q, H2:S] = 0.86
            rgh[H2:H2+Q, H2:S][gold_z] = 0.16; met[H2:H2+Q, H2:S][gold_z] = 0.95
            hgt[H2:H2+Q, H2:S] = np.sin(xx_a * 2.0) * 0.35
            # Red papal shoes
            alb[H2+Q:S, H2:S, :3] = np.clip(np.array([74.0, 44.0, 30.0])[None, None, :] + rng.normal(0, 2.0, (Q, H2, 1)), 0, 255)
            alb[H2+Q:S, H2:S, :3][v_sh < 0.040] = np.array([52.0, 36.0, 26.0])
            rgh[H2+Q:S, H2:S] = 0.34

        elif char_id == "pnp_female":
            green = np.array([26.0, 66.0, 44.0], dtype=np.float32)  # PNP dark green
            tex = np.clip(green[None, None, :] + folds_t[..., None] * 0.55, 0, 255)
            # Shirt placket + chest pockets + shoulder epaulettes
            placket = (np.abs(u_top - 0.28) < 0.005) & (v_top > 0.54) & (v_top < 0.95)
            tex[placket] = green * 0.72
            for pu in (0.205, 0.355):
                pk = (np.abs(u_top - pu) < 0.038) & (v_top > 0.735) & (v_top < 0.815)
                tex[pk] = green * 0.88
                tex[(np.abs(u_top - pu) < 0.038) & (v_top >= 0.795) & (v_top < 0.815)] = green * 0.70
            epau = (u_top > 0.09) & (u_top < 0.93) & (v_top > 0.925) & (np.abs(np.abs(u_top - 0.28) - 0.155) < 0.045)
            tex[epau] = green * 0.78
            slv = u_top < 0.065
            tex[slv & (v_top < 0.56)] = np.array([192.0, 140.0, 102.0])  # forearm skin (short sleeve)
            tex[slv & (v_top >= 0.56) & (v_top < 0.60)] = green * 0.75    # sleeve cuff band
            # Hi-vis reflective vest panel front+back (concept)
            vest_f = (u_top > 0.125) & (u_top < 0.435) & (v_top > 0.585) & (v_top < 0.905)
            vest_b = (u_top > 0.565) & (u_top < 0.875) & (v_top > 0.585) & (v_top < 0.905)
            tex[vest_f | vest_b] = np.array([110.0, 140.0, 22.0])
            refl = ((v_top > 0.640) & (v_top < 0.675)) | ((v_top > 0.845) & (v_top < 0.880))
            tex[(vest_f | vest_b) & refl] = np.array([226.0, 230.0, 232.0])
            alb[0:H2, :, :3] = tex; rgh[0:H2, :] = 0.88
            # Chest text + Peruvian flag patch (front), big back text
            tx, ty = uv_to_px(0.28, 0.875, S)
            paint_text(alb, "POLICIA", tx, ty, 6, 5, (22, 44, 30), bold=1)
            tx2, ty2 = uv_to_px(0.240, 0.775, S)
            paint_text(alb, "PNP", tx2, ty2, 5, 4, (22, 44, 30), bold=1)
            flag_patch(0.345, 0.775, 0.048, 0.032)
            bx, by = uv_to_px(0.72, 0.880, S)
            paint_text(alb, "POLICIA", bx, by, 7, 6, (22, 44, 30), bold=2)
            bx2, by2 = uv_to_px(0.72, 0.800, S)
            paint_text(alb, "NACIONAL", bx2, by2, 6, 5, (22, 44, 30), bold=2)
            bx3, by3 = uv_to_px(0.72, 0.730, S)
            paint_text(alb, "DEL PERU", bx3, by3, 6, 5, (160, 16, 28), bold=2)
            flag_patch(0.72, 0.660, 0.090, 0.052)
            # Green cargo trousers + black duty belt
            ptex = np.clip(green[None, None, :] * 0.94 + (twill_h * 4.0 + knee_h * 7.0 + ankle_h * 6.0)[..., None], 0, 255)
            cargo = ((np.abs(u_lo - 0.075) < 0.045) | (np.abs(u_lo - 0.425) < 0.045)) & (v_lo > 0.24) & (v_lo < 0.34)
            ptex[cargo] = green * 0.82
            belt_m = (v_lo >= 0.473) & (v_lo <= 0.489)
            ptex[belt_m] = np.array([18.0, 18.0, 20.0])
            alb[H2:S, 0:H2, :3] = ptex; rgh[H2:S, 0:H2] = 0.90
            mx, my = uv_to_px(0.25, 0.472, S)
            paint_ellipse(alb, mx, my, 24, 14, (204, 206, 212), soft=0.3)
            paint_ellipse(alb, mx, my, 15, 8, (18, 18, 20), soft=0.3)
            # Acc: green cap | black hair bun | gold badge
            acc = np.clip(green[None, None, :] * 0.92 + np.sin(xx_a * 2.4)[..., None] * 3.0, 0, 255)
            acc = np.tile(acc[:Q, :H2], (1, 1, 1)) if acc.shape[0] != Q else acc
            hair_z = (u_acc >= 0.80) & (u_acc < 0.90)
            strand = np.sin(xx_a * 2.6) * 6.0
            acc[hair_z] = np.clip(np.array([20.0, 16.0, 14.0])[None, None, :] + strand[..., None], 0, 255)[hair_z]
            gold_z = u_acc >= 0.90
            acc[gold_z] = np.array([240.0, 198.0, 70.0])
            alb[H2:H2+Q, H2:S, :3] = acc; rgh[H2:H2+Q, H2:S] = 0.88
            rgh[H2:H2+Q, H2:S][gold_z] = 0.20; met[H2:H2+Q, H2:S][gold_z] = 0.92
            hgt[H2:H2+Q, H2:S] = np.sin(xx_a * 2.4) * 0.45
            # Black duty boots
            alb[H2+Q:S, H2:S, :3] = np.clip(np.array([16.0, 16.0, 18.0])[None, None, :] + rng.normal(0, 1.8, (Q, H2, 1)), 0, 255)
            alb[H2+Q:S, H2:S, :3][v_sh < 0.045] = np.array([40.0, 34, 28.0])
            rgh[H2+Q:S, H2:S] = 0.42

        elif char_id == "chola":
            white = np.array([240.0, 236.0, 228.0], dtype=np.float32)
            tex = np.clip(white[None, None, :] + folds_t[..., None] * 0.55, 0, 255)
            # Embroidered floral chest V + lace collar (front center u=0.28)
            emb = (np.abs(u_top - 0.28) < 0.035) & (v_top > 0.66) & (v_top < 0.955)
            emb_col = np.where(((np.floor(v_top * 60.0).astype(np.int32) % 3) == 0)[..., None],
                               np.array([196.0, 20.0, 84.0]), np.array([18.0, 128.0, 116.0]))
            tex[emb] = emb_col[emb]
            tex[(v_top > 0.945)] = np.array([250.0, 248.0, 244.0])
            slv = u_top < 0.065
            tex[slv & (v_top >= 0.515) & (v_top < 0.575)] = np.array([196.0, 20.0, 84.0])  # floral cuff
            tex[slv & (v_top < 0.515)] = np.array([168.0, 112.0, 78.0])  # forearm skin
            alb[0:H2, :, :3] = tex; rgh[0:H2, :] = 0.88
            # Black tights
            alb[H2:S, 0:H2, :3] = np.clip(np.array([20.0, 18.0, 22.0])[None, None, :] + twill_h[..., None] * 3.0, 0, 255)
            rgh[H2:S, 0:H2] = 0.58
            # Acc: floral manta/pollera | montera hat | braid hair
            acc = floral_tex(np.array([104.0, 12.0, 34.0], dtype=np.float32),
                             [(176, 34, 84), (196, 96, 30), (24, 118, 110), (198, 158, 44), (116, 36, 118)])
            hat_z = (u_acc >= 0.76) & (u_acc < 0.88)
            acc[hat_z] = np.array([14.0, 13.0, 15.0])
            band = hat_z & (v_acc >= 0.378) & (v_acc < 0.402)
            acc[band] = np.array([150.0, 20.0, 30.0])
            acc[band & (((np.floor(u_acc * 180.0).astype(np.int32) % 4) == 0))] = np.array([210.0, 150.0, 40.0])
            hair_z = u_acc >= 0.88
            strand = np.sin(xx_a * 2.6 + np.sin(yy_a * 0.05) * 2.0) * 6.0
            acc[hair_z] = np.clip(np.array([16.0, 12.0, 10.0])[None, None, :] + strand[..., None], 0, 255)[hair_z]
            gold_z = (u_acc >= 0.86) & (u_acc < 0.88) & (v_acc > 0.44)
            acc[gold_z] = np.array([240.0, 196.0, 64.0])
            alb[H2:H2+Q, H2:S, :3] = acc; rgh[H2:H2+Q, H2:S] = 0.90
            rgh[H2:H2+Q, H2:S][gold_z] = 0.18; met[H2:H2+Q, H2:S][gold_z] = 0.95
            hgt[H2:H2+Q, H2:S] = np.sin(xx_a * 2.2) * np.cos(yy_a * 2.2) * 0.55
            # Black Mary Jane heels
            alb[H2+Q:S, H2:S, :3] = np.clip(np.array([15.0, 14.0, 17.0])[None, None, :] + rng.normal(0, 1.6, (Q, H2, 1)), 0, 255)
            alb[H2+Q:S, H2:S, :3][v_sh < 0.040] = np.array([52.0, 36.0, 24.0])
            rgh[H2+Q:S, H2:S] = 0.30

        elif char_id == "chino":
            polo = np.array([58.0, 110.0, 165.0], dtype=np.float32)  # concept #3A6EA5
            tex = np.clip(polo[None, None, :] + folds_t[..., None] * 0.70, 0, 255)
            tex[v_top > 0.95] = polo * 0.72  # collar
            placket = (np.abs(u_top - 0.28) < 0.006) & (v_top > 0.80) & (v_top <= 0.95)
            tex[placket] = polo * 0.62
            slv = u_top < 0.065
            tex[slv & (v_top >= 0.78)] = np.clip(polo[None, None, :] + folds_t[..., None] * 0.5, 0, 255)[slv & (v_top >= 0.78)]
            tex[slv & (v_top < 0.78)] = np.array([205.0, 158.0, 116.0])  # forearm skin
            alb[0:H2, :, :3] = tex; rgh[0:H2, :] = 0.86
            # Dark jeans + belt
            jeans = np.array([43.0, 58.0, 94.0], dtype=np.float32)  # concept #2B3A5E
            ptex = np.clip(jeans[None, None, :] + (twill_h * 5.0 + knee_h * 8.0 + ankle_h * 7.0)[..., None], 0, 255)
            leg_seam = (np.abs(u_lo - 0.06) < 0.003) | (np.abs(u_lo - 0.44) < 0.003)
            ptex[leg_seam] *= 0.72
            belt_m = (v_lo >= 0.452) & (v_lo <= 0.498)
            ptex[belt_m] = np.array([44.0, 30.0, 18.0])
            alb[H2:S, 0:H2, :3] = ptex; rgh[H2:S, 0:H2] = 0.90
            # Acc: cream dirty apron w/ crisp red text | hair | keys/gold
            acc = np.tile(np.array([216.0, 208.0, 188.0], dtype=np.float32)[None, None, :], (Q, H2, 1))
            dirt = (np.sin(xx_a * 0.021 + np.sin(yy_a * 0.017) * 3.0) * np.cos(yy_a * 0.019)) * 16.0
            acc = np.clip(acc + dirt[..., None] + rng.normal(0, 3.0, (Q, H2, 1)), 0, 255)
            pk = (u_acc > 0.56) & (u_acc < 0.74) & (v_acc > 0.275) & (v_acc < 0.335)
            acc[pk] *= 0.94
            pk_edge = (u_acc > 0.56) & (u_acc < 0.74) & ((np.abs(v_acc - 0.335) < 0.004) | (np.abs(v_acc - 0.275) < 0.004))
            acc[pk_edge] *= 0.62
            hair_z = (u_acc >= 0.80) & (u_acc < 0.90)
            strand = np.sin(xx_a * 2.4) * 5.0
            acc[hair_z] = np.clip(np.array([20.0, 17.0, 15.0])[None, None, :] + strand[..., None], 0, 255)[hair_z]
            acc[u_acc >= 0.90] = np.array([196.0, 40.0, 36.0])  # red key fob zone
            gold_z = (u_acc >= 0.90) & (v_acc > 0.44)
            acc[gold_z] = np.array([238.0, 194.0, 66.0])
            alb[H2:H2+Q, H2:S, :3] = acc; rgh[H2:H2+Q, H2:S] = 0.92
            rgh[H2:H2+Q, H2:S][gold_z] = 0.18; met[H2:H2+Q, H2:S][gold_z] = 0.95
            hgt[H2:H2+Q, H2:S] = np.sin(xx_a * 2.0) * np.cos(yy_a * 2.0) * 0.4
            ax_, ay_ = uv_to_px(0.65, 0.432, S)
            paint_text(alb, "BODEGA", ax_, ay_, 9, 5, (176, 32, 28), bold=2)
            paint_text(alb, "CHINO", ax_, ay_ + 52, 9, 5, (176, 32, 28), bold=2)
            paint_text(alb, "ABARROTES LIMA", ax_, ay_ + 92, 4, 3, (120, 44, 34), bold=1)
            # Brown sandals + skin toes
            stex = np.clip(np.array([96.0, 64.0, 40.0])[None, None, :] + rng.normal(0, 2.5, (Q, H2, 1)), 0, 255)
            stex[v_sh < 0.045] = np.array([40.0, 30.0, 22.0])
            stex[(v_sh > 0.13) & (v_sh < 0.20)] = np.array([205.0, 158.0, 116.0])
            alb[H2+Q:S, H2:S, :3] = stex; rgh[H2+Q:S, H2:S] = 0.72

        else:  # pituco
            white = np.array([244.0, 243.0, 240.0], dtype=np.float32)
            tex = np.clip(white[None, None, :] + folds_t[..., None] * 0.45, 0, 255)
            tex[v_top > 0.95] = np.array([232.0, 231.0, 228.0])  # polo collar
            placket = (np.abs(u_top - 0.28) < 0.007) & (v_top > 0.82) & (v_top <= 0.95)
            tex[placket] = np.array([214.0, 213.0, 210.0])
            slv = u_top < 0.065
            tex[slv & (v_top >= 0.78)] = np.clip(white[None, None, :] + folds_t[..., None] * 0.4, 0, 255)[slv & (v_top >= 0.78)]
            tex[slv & (v_top < 0.78)] = np.array([216.0, 168.0, 128.0])  # forearm skin
            alb[0:H2, :, :3] = tex; rgh[0:H2, :] = 0.84
            cx, cy = uv_to_px(0.365, 0.845, S)  # small green croc chest logo
            paint_ellipse(alb, cx, cy, 20, 8, (16, 92, 52), soft=0.4)
            paint_ellipse(alb, cx + 22, cy - 4, 10, 5, (16, 92, 52), soft=0.4)
            # Beige chinos + brown belt/buckle
            chino_c = np.array([206.0, 190.0, 160.0], dtype=np.float32)
            crease_h = (np.exp(-((np.abs(u_lo - 0.18)) / 0.008) ** 2) + np.exp(-((np.abs(u_lo - 0.32)) / 0.008) ** 2))
            ptex = np.clip(chino_c[None, None, :] + (twill_h * 4.0 + knee_h * 7.0 + ankle_h * 6.0 + crease_h * 10.0)[..., None], 0, 255)
            belt_m = (v_lo >= 0.452) & (v_lo <= 0.498)
            ptex[belt_m] = np.array([104.0, 64.0, 34.0])
            alb[H2:S, 0:H2, :3] = ptex; rgh[H2:S, 0:H2] = 0.88
            mx, my = uv_to_px(0.25, 0.475, S)
            paint_ellipse(alb, mx, my, 34, 22, (196, 198, 202), soft=0.3)
            paint_ellipse(alb, mx, my, 22, 12, (104, 64, 34), soft=0.3)
            # Acc: navy sweater | sunglasses | brown hair
            knit = np.sin(xx_a * 2.6) * 7.0
            acc = np.clip(np.array([24.0, 36.0, 72.0])[None, None, :] + knit[..., None], 0, 255)
            acc = np.tile(acc[:Q, :H2], (1, 1, 1)) if acc.shape[0] != Q else acc
            sun_z = (u_acc >= 0.78) & (u_acc < 0.88)
            acc[sun_z] = np.array([10.0, 10.0, 13.0])
            hair_z = u_acc >= 0.88
            strand = np.sin(xx_a * 2.5 + np.sin(yy_a * 0.04) * 2.0) * 8.0
            acc[hair_z] = np.clip(np.array([74.0, 48.0, 30.0])[None, None, :] + strand[..., None], 0, 255)[hair_z]
            alb[H2:H2+Q, H2:S, :3] = acc; rgh[H2:H2+Q, H2:S] = 0.90
            rgh[H2:H2+Q, H2:S][sun_z] = 0.14
            hgt[H2:H2+Q, H2:S] = np.sin(xx_a * 2.4) * 0.5
            # Brown loafers
            alb[H2+Q:S, H2:S, :3] = np.clip(np.array([122.0, 76.0, 42.0])[None, None, :] + rng.normal(0, 2.2, (Q, H2, 1)), 0, 255)
            alb[H2+Q:S, H2:S, :3][v_sh < 0.042] = np.array([52.0, 34.0, 22.0])
            alb[H2+Q:S, H2:S, :3][(v_sh > 0.15) & (v_sh < 0.175)] = np.array([88.0, 54.0, 30.0])  # loafer strap
            rgh[H2+Q:S, H2:S] = 0.38


    alb_baked_hero = alb.copy()
    # V8 anti-plastic: micro dirt speckle + stitch-darkening + roughness breakup (all chars)
    grit = rng.normal(0, 2.6, (S, S, 1)).astype(np.float32)  # V8.1 speckle halved
    blotch = (np.sin(xx*0.018+np.sin(yy*0.021)*3.0)*np.cos(yy*0.016))*2.6  # V8.1
    alb[:, :, :3] = np.clip(alb[:, :, :3] + grit + blotch[..., None], 0, 255)
    rgh[:, :] = np.clip(rgh + rng.normal(0, 0.028, (S, S)).astype(np.float32) + (1.0-ao)*0.06, 0.14, 0.97)  # V8.1
    alb_baked_hero[:, :, :3] = np.clip(alb[:, :, :3] * (0.45 + 0.55 * ao[..., None]), 0, 255)  # V8.1 AO bake softer
    alb_baked_potato = alb.copy()
    alb_baked_potato[:, :, :3] = np.clip(alb[:, :, :3] * ao[..., None], 0, 255)

    p_d   = os.path.join(TEX_DIR, f"{char_id}_2048_D.png")
    p_n   = os.path.join(TEX_DIR, f"{char_id}_2048_N.png")
    p_ao  = os.path.join(TEX_DIR, f"{char_id}_2048_AO.png")
    p_r   = os.path.join(TEX_DIR, f"{char_id}_2048_R.png")
    p_orm = os.path.join(TEX_DIR, f"{char_id}_2048_ORM.png")
    p_pot = os.path.join(TEX_DIR, f"{char_id}_512_Potato_D.png")

    save_rgba_png(p_d, alb_baked_hero.astype(np.uint8))
    save_rgba_png(p_n, height_to_normal_u8(hgt, strength=0.65))  # V8.3 Gemini  # V8.3

    ao_u8  = np.clip(ao * 255.0, 0, 255).astype(np.uint8)
    rgh_u8 = np.clip(rgh * 255.0, 0, 255).astype(np.uint8)
    met_u8 = np.clip(met * 255.0, 0, 255).astype(np.uint8)
    save_rgba_png(p_ao,  np.stack([ao_u8, ao_u8, ao_u8, np.full_like(ao_u8, 255)], axis=-1))
    save_rgba_png(p_r,   np.stack([rgh_u8, rgh_u8, rgh_u8, np.full_like(rgh_u8, 255)], axis=-1))
    save_rgba_png(p_orm, np.stack([ao_u8, rgh_u8, met_u8, np.full_like(ao_u8, 255)], axis=-1))
    save_rgba_png(p_pot, np.clip(downsample_box(alb_baked_potato, 4), 0, 255).astype(np.uint8))
    return {"D": p_d, "N": p_n, "AO": p_ao, "R": p_r, "ORM": p_orm, "Potato_D": p_pot}


def make_source_pbr_material(name: str, maps: dict, normal_strength: float = 1.35):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True; mat.use_backface_culling = False
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Specular IOR Level"].default_value = 0.08  # V8.3 low spec, black hair
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.0  # V8.3 sheen off = no grey Afro
    ia = bpy.data.images.load(maps["D"], check_existing=True); ia.pack()
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = ia
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    io = bpy.data.images.load(maps["ORM"], check_existing=True); io.colorspace_settings.name = "Non-Color"; io.pack()
    to = nt.nodes.new("ShaderNodeTexImage"); to.image = io
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    inrm = bpy.data.images.load(maps["N"], check_existing=True); inrm.colorspace_settings.name = "Non-Color"; inrm.pack()
    tnrm = nt.nodes.new("ShaderNodeTexImage"); tnrm.image = inrm
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = normal_strength
    nt.links.new(tnrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_potato_material(name: str, potato_d_path: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True; mat.use_backface_culling = False
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    ia = bpy.data.images.load(potato_d_path, check_existing=True); ia.pack()
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = ia
    nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ---------------------------------------------------------------------------
# V8 FACIAL PROPORTION RESCULPT + 2048 SKIN D/N/R (T-ZONE SPECULAR + COLOR ZONES!)
# ---------------------------------------------------------------------------
def resculpt_face_and_anatomy(body_obj, arm_obj, char_id: str):
    """Directly resculpt head facial planes for stronger likeness + athletic muscle contours!"""
    if not body_obj:
        return
    mw = body_obj.matrix_world; inv_mw = mw.inverted()
    nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
    head_pts = [mw @ v.co for v in body_obj.data.vertices if (mw @ v.co).z > nc.z + 0.05]
    z_crown = max(p.z for p in head_pts)
    z_chin  = min(p.z for p in head_pts if p.y < nc.y - 0.02)
    fh = max(0.16, z_crown - z_chin)

    bm = bmesh.new(); bm.from_mesh(body_obj.data); bm.normal_update()
    for v in bm.verts:
        wp = mw @ v.co
        if wp.z > z_chin - 0.01 and wp.y < nc.y + 0.02:
            tz = (wp.z - z_chin) / fh
            ax = abs(wp.x)
            if char_id == "cholo":
                # Broader, grittier Peruvian street jawline & cheekbones + stronger brow ridge intensity!
                if 0.06 < tz < 0.34 and ax > 0.018:
                    jaw_f = math.sin(np.clip((tz - 0.06) / 0.28, 0.0, 1.0) * math.pi)
                    wp.x *= (1.0 + 0.105 * jaw_f)  # broader squared street jaw!
                if 0.54 < tz < 0.65 and ax < 0.052 and wp.y < nc.y - 0.055:
                    # Stronger forward street brow ridge + slight determined furrow!
                    brow_f = math.exp(-((tz - 0.59) / 0.04) ** 2)
                    wp.y -= 0.0085 * brow_f
                    wp.z -= 0.0022 * brow_f * math.exp(-(ax / 0.028) ** 2)
            elif char_id == "keiko":
                # Warmer, slightly rounder Peruvian-Japanese cheeks + gentle softer chin & subtle warm smile!
                if 0.16 < tz < 0.44 and ax > 0.016 and wp.y < nc.y - 0.025:
                    ck_f = math.exp(-((tz - 0.30) / 0.11) ** 2)
                    wp.x *= (1.0 + 0.052 * ck_f)  # V8 less puffy/clay
                    wp.y -= 0.0038 * ck_f * math.exp(-((ax - 0.042) / 0.022) ** 2)
                if 0.175 < tz < 0.225 and 0.016 < ax < 0.032 and wp.y < nc.y - 0.06:
                    # Subtle lifted mouth corners (warm confident Keiko smile!)
                    wp.z += 0.0030 * math.exp(-((ax - 0.024) / 0.008) ** 2)
            elif char_id == "negro":
                # Defined athletic cheekbones & strong brow/jaw silhouette!
                if 0.28 < tz < 0.45 and 0.028 < ax < 0.065 and wp.y < nc.y - 0.03:
                    wp.x *= 1.035; wp.y -= 0.0030
            elif char_id == "chola":
                if 0.16 < tz < 0.46 and ax > 0.016 and wp.y < nc.y - 0.025:
                    ck_f = math.exp(-((tz - 0.31) / 0.12) ** 2)
                    wp.x *= (1.0 + 0.055 * ck_f); wp.y -= 0.0035 * ck_f
            elif char_id == "chino":
                if 0.06 < tz < 0.32 and ax > 0.018:
                    wp.x *= 0.965  # slimmer older jaw
                if 0.54 < tz < 0.65 and ax < 0.052 and wp.y < nc.y - 0.055:
                    wp.y -= 0.0050 * math.exp(-((tz - 0.59) / 0.04) ** 2)
            elif char_id == "pituco":
                if 0.06 < tz < 0.34 and ax > 0.018:
                    jaw_f = math.sin(np.clip((tz - 0.06) / 0.28, 0.0, 1.0) * math.pi)
                    wp.x *= (1.0 + 0.045 * jaw_f)  # neat square jaw
            elif char_id == "alan":
                if 0.04 < tz < 0.40 and ax > 0.016:
                    jaw_f = math.sin(np.clip((tz - 0.04) / 0.36, 0.0, 1.0) * math.pi)
                    wp.x *= (1.0 + 0.085 * jaw_f)  # heavy 60s jowls/cheeks
                if 0.54 < tz < 0.65 and ax < 0.052 and wp.y < nc.y - 0.055:
                    wp.y -= 0.0060 * math.exp(-((tz - 0.59) / 0.04) ** 2)
            elif char_id == "papa":
                if 0.10 < tz < 0.42 and ax > 0.016 and wp.y < nc.y - 0.02:
                    wp.x *= 1.045  # fuller 60s cheeks
            elif char_id == "pnp_female":
                if 0.16 < tz < 0.44 and ax > 0.016 and wp.y < nc.y - 0.025:
                    ck_f = math.exp(-((tz - 0.30) / 0.11) ** 2)
                    wp.x *= (1.0 + 0.040 * ck_f); wp.y -= 0.0028 * ck_f
            v.co = inv_mw @ wp
    bm.normal_update()
    bm.to_mesh(body_obj.data); bm.free()


def upgrade_face_and_eyes_v8(objs, body_obj, eyes_obj, arm_obj, char_id: str):
    for o in objs:
        if not o or o.type != "MESH":
            continue
        for mat in o.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            if "eyebrow" in o.name.lower():
                bc0 = bsdf.inputs["Base Color"]
                for lk in list(bc0.links):
                    nt.links.remove(lk)
                bc0.default_value = (0.30, 0.30, 0.29, 1.0) if char_id == "papa" else (0.015, 0.013, 0.013, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.88
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.0
                continue
            bc_in = bsdf.inputs["Base Color"]
            linked_tex = bc_in.links[0].from_node if bc_in.is_linked else None
            for n in list(nt.nodes):
                if n.type == "TEX_IMAGE" and n != linked_tex:
                    nt.nodes.remove(n)

            # Crisp HL2 eyeball iris clarity + glossy cornea catchlights!
            if o == eyes_obj:
                if linked_tex and linked_tex.type == "TEX_IMAGE" and linked_tex.image:
                    eimg = linked_tex.image
                    ew, eh = eimg.size[0], eimg.size[1]
                    earr = np.flipud(np.array(eimg.pixels[:], dtype=np.float32).reshape((eh, ew, 4))).copy()
                    # Boost sclera brightness & iris contrast slightly so eyes sparkle!
                    earr[:, :, :3] = np.clip((earr[:, :, :3] - 0.45) * 1.18 + 0.48, 0.0, 1.0)
                    ep = os.path.join(TEX_DIR, f"{char_id}_eye_v8_3.png")
                    save_rgba_png(ep, np.clip(earr * 255.0, 0, 255).astype(np.uint8))
                    eni = bpy.data.images.load(ep, check_existing=False); eni.pack()
                    linked_tex.image = eni
                bsdf.inputs["Roughness"].default_value = 0.06
                bsdf.inputs["Specular IOR Level"].default_value = 0.72
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 1.0
                    bsdf.inputs["Coat Roughness"].default_value = 0.03

            if o == body_obj and linked_tex and linked_tex.type == "TEX_IMAGE" and linked_tex.image:
                img = linked_tex.image
                w0, h0 = img.size[0], img.size[1]
                arr = np.flipud(np.array(img.pixels[:], dtype=np.float32).reshape((h0, w0, 4))).copy()
                if w0 < 2048:
                    arr = arr[np.ix_(np.linspace(0, h0 - 1, 2048).astype(np.int32), np.linspace(0, w0 - 1, 2048).astype(np.int32))]
                h, w = arr.shape[0], arr.shape[1]

                if char_id == "cholo":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.86 + 0.010, 0, 1)  # V8.1 cholo skin less orange
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.74, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.64, 0, 1)
                elif char_id == "keiko":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.92 + 0.014, 0, 1)  # V8.1 keiko skin less orange
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.83, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.74, 0, 1)
                elif char_id == "negro":
                    arr[:, :, 0] = np.clip(np.power(arr[:, :, 0], 0.78) * 1.24, 0, 1)
                    arr[:, :, 1] = np.clip(np.power(arr[:, :, 1], 0.80) * 1.15, 0, 1)
                    arr[:, :, 2] = np.clip(np.power(arr[:, :, 2], 0.82) * 1.05, 0, 1)
                elif char_id == "chola":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.88 + 0.008, 0, 1)
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.76, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.66, 0, 1)
                elif char_id == "chino":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.94 + 0.012, 0, 1)
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.86, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.74, 0, 1)
                elif char_id == "pituco":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.98 + 0.020, 0, 1)
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.92 + 0.008, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.86, 0, 1)
                elif char_id == "alan":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.88 + 0.030, 0, 1)
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.76 + 0.008, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.64, 0, 1)
                elif char_id == "papa":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.90 + 0.006, 0, 1)
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.80, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.70, 0, 1)
                elif char_id == "pnp_female":
                    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.88 + 0.006, 0, 1)
                    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.76, 0, 1)
                    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.66, 0, 1)

                # Base skin roughness map (matte cheeks/arms = 0.58; T-zone nose/forehead/lips = 0.38!)
                rgh_sk = np.full((h, w), 0.58, dtype=np.float32)  # V8.1 matte skin
                rng = np.random.default_rng({"cholo":701,"keiko":802,"negro":903,"chola":1004,"chino":1105,"pituco":1206}.get(char_id, 903))
                pore_h = rng.normal(0, 0.05, (h, w)).astype(np.float32)  # V8.1
                stubble_tex = rng.uniform(0.45, 1.0, (h, w)).astype(np.float32)

                mw = body_obj.matrix_world
                nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
                head_pts = [mw @ v.co for v in body_obj.data.vertices if (mw @ v.co).z > nc.z + 0.05]
                z_crown = max(p.z for p in head_pts)
                z_chin  = min(p.z for p in head_pts if p.y < nc.y - 0.02)
                fh = max(0.16, z_crown - z_chin)
                uv_layer = body_obj.data.uv_layers.active.data

                face_uv_pts, face_3d_info = [], []
                seen_v = set()
                for p in body_obj.data.polygons:
                    pc = mw @ p.center
                    if pc.z < z_chin - 0.015 or pc.y > nc.y + 0.015:
                        continue
                    for li in p.loop_indices:
                        vi = body_obj.data.loops[li].vertex_index
                        if vi in seen_v:
                            continue
                        seen_v.add(vi)
                        wp = mw @ body_obj.data.vertices[vi].co
                        u_v, v_v = uv_layer[li].uv
                        face_uv_pts.append((u_v * (w - 1), (1.0 - v_v) * (h - 1)))
                        face_3d_info.append((abs(wp.x), (wp.z - z_chin) / fh, wp.y - nc.y))

                if face_uv_pts:
                    f_uv = np.array(face_uv_pts, dtype=np.float32)
                    f_3d = np.array(face_3d_info, dtype=np.float32)
                    ux0 = max(0, int(f_uv[:, 0].min()) - 10); ux1 = min(w, int(f_uv[:, 0].max()) + 11)
                    uy0 = max(0, int(f_uv[:, 1].min()) - 10); uy1 = min(h, int(f_uv[:, 1].max()) + 11)
                    uv_kd = KDTree(len(face_uv_pts))
                    for i_u, (px_u, py_u) in enumerate(face_uv_pts):
                        uv_kd.insert(Vector((px_u, py_u, 0.0)), i_u)
                    uv_kd.balance()

                    step_g = 4
                    gy_idx = np.arange(uy0, uy1, step_g); gx_idx = np.arange(ux0, ux1, step_g)
                    gh, gw = len(gy_idx), len(gx_idx)
                    m_dark = np.zeros((gh, gw), dtype=np.float32)
                    m_hi   = np.zeros((gh, gw), dtype=np.float32)
                    m_ao   = np.zeros((gh, gw), dtype=np.float32)
                    m_tzn  = np.zeros((gh, gw), dtype=np.float32)  # T-zone specular gloss mask!
                    m_tint = np.zeros((gh, gw, 3), dtype=np.float32)
                    m_tamt = np.zeros((gh, gw), dtype=np.float32)

                    for yi, py in enumerate(gy_idx):
                        for xi, px in enumerate(gx_idx):
                            _, idx_n, dist_n = uv_kd.find(Vector((float(px), float(py), 0.0)))
                            if dist_n > 30.0:
                                continue
                            ax, tz, py_rel = f_3d[idx_n]
                            if py_rel > -0.015:
                                continue
                            # Realistic human skin T-zone (nose bridge/tip, forehead, lower lip slightly shinier!)
                            tz_nose = math.exp(-((tz - 0.38) / 0.11) ** 2) * math.exp(-(ax / 0.015) ** 2)
                            tz_fore = math.exp(-((tz - 0.66) / 0.07) ** 2) * math.exp(-(ax / 0.036) ** 2) * 0.75
                            tz_lip  = math.exp(-((tz - 0.19) / 0.018) ** 2) * math.exp(-(ax / 0.020) ** 2) * 0.90
                            m_tzn[yi, xi] = min(1.0, max(tz_nose, tz_fore, tz_lip))

                            if char_id == "cholo":
                                # Distinct gritty goatee + mustache + 5-o'clock jaw stubble + warm nose/cheek variation!
                                st_m = math.exp(-((tz - 0.242) / 0.017) ** 2) * math.exp(-(max(0.0, ax - 0.020) / 0.008) ** 2) if py_rel < -0.055 else 0.0
                                gt_m = math.exp(-((tz - 0.088) / 0.058) ** 2) * math.exp(-(max(0.0, ax - 0.022) / 0.012) ** 2) if py_rel < -0.045 else 0.0
                                jw_m = math.exp(-((tz - 0.150) / 0.085) ** 2) * math.exp(-(max(0.0, ax - 0.046) / 0.018) ** 2) * 0.42 if py_rel < -0.020 else 0.0
                                m_dark[yi, xi] = min(0.92, max(st_m * 1.05, gt_m * 1.02, jw_m * 0.62))  # V8.3 goatee +40%  # V8.3 goatee
                                nb_h = math.exp(-((tz - 0.44) / 0.09) ** 2) * math.exp(-(ax / 0.012) ** 2) * 0.14
                                ck_h = math.exp(-((tz - 0.35) / 0.05) ** 2) * math.exp(-((ax - 0.042) / 0.015) ** 2) * 0.10
                                m_hi[yi, xi] = min(0.18, nb_h + ck_h)
                                eye_ao = math.exp(-((tz - 0.51) / 0.034) ** 2) * math.exp(-((ax - 0.030) / 0.015) ** 2) * 0.22
                                naso_ao = math.exp(-((tz - 0.28) / 0.05) ** 2) * math.exp(-((ax - 0.024) / 0.006) ** 2) * 0.12
                                m_ao[yi, xi] = min(0.28, eye_ao + naso_ao)
                                # Subtle warm red blood-flow tint across nose tip & cheeks
                                red_m = math.exp(-((tz - 0.33) / 0.06) ** 2) * math.exp(-(ax / 0.048) ** 2) * 0.10
                                if red_m > 0.02:
                                    m_tint[yi, xi] = (0.64, 0.30, 0.22); m_tamt[yi, xi] = red_m

                            elif char_id == "keiko":
                                # Warm Peruvian-Japanese cheeks + natural soft rose-berry lips + subtle eyelid definition!
                                ck_b  = math.exp(-((tz - 0.34) / 0.060) ** 2) * math.exp(-((ax - 0.040) / 0.018) ** 2) * 0.20 if py_rel < -0.035 else 0.0
                                lip_b = math.exp(-((tz - 0.192) / 0.016) ** 2) * math.exp(-(max(0.0, ax - 0.017) / 0.008) ** 2) * 0.34 if py_rel < -0.065 else 0.0
                                if lip_b > ck_b:
                                    m_tint[yi, xi] = (0.60, 0.23, 0.22); m_tamt[yi, xi] = lip_b
                                elif ck_b > 0.01:
                                    m_tint[yi, xi] = (0.78, 0.42, 0.35); m_tamt[yi, xi] = ck_b
                                m_ao[yi, xi] = math.exp(-((tz - 0.52) / 0.026) ** 2) * math.exp(-((ax - 0.030) / 0.014) ** 2) * 0.12
                                m_hi[yi, xi] = math.exp(-((tz - 0.43) / 0.08) ** 2) * math.exp(-(ax / 0.012) ** 2) * 0.08

                            elif char_id == "negro":
                                # Strong luminous brow/nose/cheekbone specular planes + crisp eye-socket & jaw definition!
                                nb_h = math.exp(-((tz - 0.44) / 0.09) ** 2) * math.exp(-(ax / 0.013) ** 2) * 0.17
                                ck_h = math.exp(-((tz - 0.35) / 0.055) ** 2) * math.exp(-((ax - 0.042) / 0.016) ** 2) * 0.15
                                fh_h = math.exp(-((tz - 0.65) / 0.06) ** 2) * math.exp(-(ax / 0.034) ** 2) * 0.11
                                m_hi[yi, xi] = min(0.22, nb_h + ck_h + fh_h)
                                eye_ao = math.exp(-((tz - 0.51) / 0.032) ** 2) * math.exp(-((ax - 0.030) / 0.014) ** 2) * 0.24
                                m_ao[yi, xi] = eye_ao
                                m_dark[yi, xi] = math.exp(-((tz - 0.082) / 0.050) ** 2) * math.exp(-(max(0.0, ax - 0.018) / 0.010) ** 2) * 0.28 if py_rel < -0.045 else 0.0

                            elif char_id in ("chola", "chino", "pituco"):
                                if char_id == "chola":
                                    ck_b = math.exp(-((tz - 0.34) / 0.060) ** 2) * math.exp(-((ax - 0.040) / 0.018) ** 2) * 0.22 if py_rel < -0.035 else 0.0
                                    lip_b = math.exp(-((tz - 0.192) / 0.016) ** 2) * math.exp(-(max(0.0, ax - 0.017) / 0.008) ** 2) * 0.38 if py_rel < -0.065 else 0.0
                                    if lip_b > ck_b:
                                        m_tint[yi, xi] = (0.62, 0.20, 0.20); m_tamt[yi, xi] = lip_b
                                    elif ck_b > 0.01:
                                        m_tint[yi, xi] = (0.76, 0.38, 0.30); m_tamt[yi, xi] = ck_b
                                elif char_id == "chino":
                                    st_m = math.exp(-((tz - 0.242) / 0.015) ** 2) * math.exp(-(max(0.0, ax - 0.022) / 0.009) ** 2) if py_rel < -0.055 else 0.0
                                    gt_m = math.exp(-((tz - 0.090) / 0.045) ** 2) * math.exp(-(max(0.0, ax - 0.020) / 0.010) ** 2) * 0.55 if py_rel < -0.045 else 0.0
                                    m_dark[yi, xi] = min(0.85, max(st_m, gt_m))
                                    m_ao[yi, xi] = math.exp(-((tz - 0.28) / 0.05) ** 2) * math.exp(-((ax - 0.026) / 0.006) ** 2) * 0.16
                                m_ao[yi, xi] = max(m_ao[yi, xi], math.exp(-((tz - 0.52) / 0.026) ** 2) * math.exp(-((ax - 0.030) / 0.014) ** 2) * 0.12)
                                m_hi[yi, xi] = math.exp(-((tz - 0.43) / 0.08) ** 2) * math.exp(-(ax / 0.012) ** 2) * 0.08

                            elif char_id in ("alan", "papa", "pnp_female"):
                                brow_m = math.exp(-((tz - 0.546) / (0.015 if char_id == "alan" else 0.009)) ** 2) * math.exp(-((ax - 0.031) / (0.020 if char_id == "alan" else 0.014)) ** 2)
                                m_dark[yi, xi] = brow_m * (0.55 if char_id == "papa" else 1.0 if char_id == "alan" else 0.45)
                                if char_id in ("alan", "papa"):
                                    fh_line = 0.45 * (math.exp(-((tz - 0.618) / 0.005) ** 2) + math.exp(-((tz - 0.648) / 0.005) ** 2)) * math.exp(-(ax / 0.034) ** 2) * 0.20
                                    naso = 0.5 * math.exp(-((tz - 0.270) / 0.052) ** 2) * math.exp(-((ax - 0.027) / 0.005) ** 2) * 0.30
                                    crow = 0.5 * math.exp(-((tz - 0.505) / 0.018) ** 2) * math.exp(-((ax - 0.052) / 0.008) ** 2) * 0.22
                                    m_ao[yi, xi] = min(0.34, fh_line + naso + crow)
                                ck_h = math.exp(-((tz - 0.350) / 0.055) ** 2) * math.exp(-((ax - 0.042) / 0.016) ** 2) * 0.10
                                m_hi[yi, xi] = ck_h

                    ys_up = np.clip((np.arange(uy0, uy1) - uy0) // step_g, 0, gh - 1)
                    xs_up = np.clip((np.arange(ux0, ux1) - ux0) // step_g, 0, gw - 1)
                    sub = arr[uy0:uy1, ux0:ux1, :3]
                    md = m_dark[np.ix_(ys_up, xs_up)] * stubble_tex[uy0:uy1, ux0:ux1]
                    mh = m_hi[np.ix_(ys_up, xs_up)]
                    ma = m_ao[np.ix_(ys_up, xs_up)]
                    mtz = m_tzn[np.ix_(ys_up, xs_up)]
                    mt_a = m_tamt[np.ix_(ys_up, xs_up)]
                    mt_c = m_tint[np.ix_(ys_up, xs_up)]

                    sub = sub * (1.0 + mh[..., None] - ma[..., None])
                    sub = sub * (1.0 - md[..., None]) + np.array([0.065, 0.045, 0.036], dtype=np.float32) * md[..., None]
                    sub = sub * (1.0 - mt_a[..., None]) + mt_c * mt_a[..., None]
                    arr[uy0:uy1, ux0:ux1, :3] = np.clip(sub, 0.0, 1.0)
                    # T-zone skin roughness variation (shinier nose/forehead/lips = 0.34, matte jaw/cheeks = 0.60!)
                    rgh_sk[uy0:uy1, ux0:ux1] = np.clip(rgh_sk[uy0:uy1, ux0:ux1] - mtz * 0.24 + md * 0.16, 0.28, 0.78)
                    # Add crisp stubble micro-bump to skin normal map!
                    pore_h[uy0:uy1, ux0:ux1] += md * (stubble_tex[uy0:uy1, ux0:ux1] - 0.5) * 1.4

                if char_id in ("alan", "papa", "pnp_female"):
                    hair_rgb = {"alan": (0.075, 0.070, 0.065), "papa": (0.47, 0.465, 0.44), "pnp_female": (0.045, 0.040, 0.040)}[char_id]
                    hp_all = [mw @ v.co for v in body_obj.data.vertices if (mw @ v.co).z > nc.z + 0.05]
                    y_ctr_h = 0.5 * (min(q.y for q in hp_all) + max(q.y for q in hp_all))
                    uv_l2 = body_obj.data.uv_layers.active.data
                    for poly_h in body_obj.data.polygons:
                        pc_h = mw @ poly_h.center
                        if pc_h.z < nc.z + 0.02:
                            continue
                        lis = list(poly_h.loop_indices)
                        for t_i in range(1, len(lis) - 1):
                            tri = [lis[0], lis[t_i], lis[t_i + 1]]
                            uvs_h = [(uv_l2[li].uv[0] * (w - 1), (1.0 - uv_l2[li].uv[1]) * (h - 1)) for li in tri]
                            wps_h = [mw @ body_obj.data.vertices[body_obj.data.loops[li].vertex_index].co for li in tri]
                            if max(q.z for q in wps_h) < z_crown - 0.125:
                                continue
                            x0h = max(0, int(min(q[0] for q in uvs_h))); x1h = min(w - 1, int(max(q[0] for q in uvs_h)) + 1)
                            y0h = max(0, int(min(q[1] for q in uvs_h))); y1h = min(h - 1, int(max(q[1] for q in uvs_h)) + 1)
                            (axh, ayh), (bxh, byh), (cxh, cyh) = uvs_h
                            den_h = (byh - cyh) * (axh - cxh) + (cxh - bxh) * (ayh - cyh)
                            if abs(den_h) < 1e-6:
                                continue
                            for py_h in range(y0h, y1h + 1):
                                for px_h in range(x0h, x1h + 1):
                                    wa = ((byh - cyh) * (px_h - cxh) + (cxh - bxh) * (py_h - cyh)) / den_h
                                    wb = ((cyh - ayh) * (px_h - cxh) + (axh - cxh) * (py_h - cyh)) / den_h
                                    wc = 1.0 - wa - wb
                                    if wa < -0.02 or wb < -0.02 or wc < -0.02:
                                        continue
                                    qx = wa * wps_h[0].x + wb * wps_h[1].x + wc * wps_h[2].x
                                    qy = wa * wps_h[0].y + wb * wps_h[1].y + wc * wps_h[2].y
                                    qz = wa * wps_h[0].z + wb * wps_h[1].z + wc * wps_h[2].z
                                    ff = min(1.0, max(0.0, (y_ctr_h - 0.005 - qy) / 0.035))
                                    thr_h = z_crown - 0.112 + ff * 0.054
                                    if char_id == "alan":
                                        thr_h += ff * 0.014 * math.exp(-((abs(qx) - 0.056) / 0.020) ** 2)
                                    mk = min(1.0, max(0.0, (qz - thr_h) / 0.009 + 0.5))
                                    if mk <= 0.0:
                                        continue
                                    mk = mk * mk * (3.0 - 2.0 * mk)
                                    strand = 0.94 + 0.12 * (0.5 + 0.5 * math.sin(qx * 260.0 + qz * 60.0))
                                    for ch_h in range(3):
                                        arr[py_h, px_h, ch_h] = arr[py_h, px_h, ch_h] * (1.0 - mk) + hair_rgb[ch_h] * strand * mk
                                    if mk > 0.5:
                                        rgh_sk[py_h, px_h] = max(rgh_sk[py_h, px_h], 0.86)
                    print("V20 SMOOTH TEXTURE HAIR", char_id)

                out_d = os.path.join(TEX_DIR, f"{char_id}_skin_2048_D.png")
                out_n = os.path.join(TEX_DIR, f"{char_id}_skin_2048_N.png")
                out_r = os.path.join(TEX_DIR, f"{char_id}_skin_2048_R.png")
                save_rgba_png(out_d, np.clip(arr * 255.0, 0, 255).astype(np.uint8))
                save_rgba_png(out_n, height_to_normal_u8(pore_h, strength=0.25))  # V8.3 skin
                ru8 = np.clip(rgh_sk * 255.0, 0, 255).astype(np.uint8)
                save_rgba_png(out_r, np.stack([ru8, ru8, ru8, np.full_like(ru8, 255)], axis=-1))

                ni = bpy.data.images.load(out_d, check_existing=False); ni.pack()
                linked_tex.image = ni
                ir_sk = bpy.data.images.load(out_r, check_existing=False); ir_sk.colorspace_settings.name = "Non-Color"; ir_sk.pack()
                tr_sk = nt.nodes.new("ShaderNodeTexImage"); tr_sk.image = ir_sk
                nt.links.new(tr_sk.outputs["Color"], bsdf.inputs["Roughness"])

                in_sk = bpy.data.images.load(out_n, check_existing=False); in_sk.colorspace_settings.name = "Non-Color"; in_sk.pack()
                tn_sk = nt.nodes.new("ShaderNodeTexImage"); tn_sk.image = in_sk
                nm_sk = nt.nodes.new("ShaderNodeNormalMap"); nm_sk.inputs["Strength"].default_value = 0.11 if char_id == "keiko" else 0.16
                nt.links.new(tn_sk.outputs["Color"], nm_sk.inputs["Color"])
                nt.links.new(nm_sk.outputs["Normal"], bsdf.inputs["Normal"])
                bsdf.inputs["Specular IOR Level"].default_value = 0.22 if char_id == "negro" else 0.18  # V8.1 anti-wax  # V8 skin less plastic


def apply_subsurf_clean(obj, levels: int = 1):
    if obj is None or obj.type != "MESH":
        return
    bpy.context.view_layer.objects.active = obj
    sub = obj.modifiers.new("HL2Sub", "SUBSURF")
    sub.levels = levels; sub.render_levels = levels
    bpy.ops.object.modifier_move_to_index(modifier=sub.name, index=0)
    bpy.ops.object.modifier_apply(modifier=sub.name)
    for p in obj.data.polygons:
        p.use_smooth = True


def decimate_clean(obj, ratio: float):
    if obj is None or obj.type != "MESH" or ratio >= 0.99:
        return
    bpy.context.view_layer.objects.active = obj
    dec = obj.modifiers.new("LODDec", "DECIMATE")
    dec.ratio = ratio
    bpy.ops.object.modifier_move_to_index(modifier=dec.name, index=0)
    bpy.ops.object.modifier_apply(modifier=dec.name)
    for p in obj.data.polygons:
        p.use_smooth = True


def count_tris(meshes) -> int:
    return sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in meshes)


def add_loft(bm, rings_pts, rings_uvs, close_loop=True, cap_bottom=False, cap_top=False):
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
                for lp in f.loops:
                    lp[uv_layer].uv = uc if lp.vert == vc else rings_uvs[-1][i if lp.vert == v_rings[-1][i] else j]
            except ValueError:
                pass


def create_accessory_in_arm_space(name: str, bm_world, mat, arm_obj, ref_mesh_for_weights=None, fixed_bone=None):
    inv_arm = arm_obj.matrix_world.inverted()
    bmesh.ops.transform(bm_world, matrix=inv_arm, verts=bm_world.verts)
    bm_world.normal_update()
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm_world.to_mesh(mesh); bm_world.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = arm_obj
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj

    if fixed_bone:
        vg = obj.vertex_groups.new(name=fixed_bone)
        vg.add([v.index for v in obj.data.vertices], 1.0, "REPLACE")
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
            wp = mw_o @ v.co
            found = kd.find_n(wp, 3)
            w_acc = {}
            for _, idx, dist in found:
                fac = 1.0 / (dist + 0.004)
                for g in ref_mesh_for_weights.data.vertices[idx].groups:
                    if g.weight > 0.01:
                        wn = vg_names[g.group]
                        w_acc[wn] = w_acc.get(wn, 0.0) + g.weight * fac
            top4 = sorted(w_acc.items(), key=lambda kv: -kv[1])[:4]
            s4 = sum(val for _, val in top4)
            if s4 > 1e-6:
                for wn, val in top4:
                    obj.vertex_groups[wn].add([v.index], val / s4, "REPLACE")
    return obj


# ---------------------------------------------------------------------------
# CHOLO V8 ACCESSORIES: Wider/Thicker Draped Chalina + 9 Tassels + Gold Cross + Chullo + Flush Cargo Pockets!
# ---------------------------------------------------------------------------
def build_cholo_v8_accessories(arm_obj, suit_obj, body_obj, mat):
    mw_b = body_obj.matrix_world
    nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
    head_pts = [mw_b @ v.co for v in body_obj.data.vertices if (mw_b @ v.co).z > nc.z + 0.06]
    z_crown = max(p.z for p in head_pts)
    x_ctr = 0.5 * (min(p.x for p in head_pts) + max(p.x for p in head_pts))
    y_ctr = 0.5 * (min(p.y for p in head_pts) + max(p.y for p in head_pts)) + 0.008

    # 1. 24-seg Knit Chullo Beanie w/ Thick Ribbed Cuff & Subtle Earflap Dip (NO yellow pom-pom!)
    bm_ch = bmesh.new(); bm_ch.loops.layers.uv.verify()
    z_rim = z_crown - 0.088
    prof = [
        (-0.007, 0.098, 0.115, 0.117, 0.260),
        ( 0.000, 0.104, 0.122, 0.123, 0.278),
        ( 0.022, 0.107, 0.125, 0.126, 0.304),
        ( 0.044, 0.104, 0.122, 0.123, 0.335),
        ( 0.066, 0.097, 0.114, 0.116, 0.372),
        ( 0.090, 0.082, 0.096, 0.100, 0.418),
        ( 0.110, 0.055, 0.063, 0.067, 0.460),
        ( 0.124, 0.018, 0.021, 0.021, 0.492),
    ]
    rp_a, ru_a = [], []
    for dz, rx, ryf, ryb, vv in prof:
        rp, ru = [], []
        for i in range(24):
            phi = 2.0 * math.pi * i / 24.0
            c, s = math.cos(phi), math.sin(phi)
            ear_dip = -0.017 * (abs(c) ** 3) if dz <= 0.002 else 0.0
            rp.append((x_ctr + c * rx, y_ctr + (s * ryf if s < 0 else s * ryb), z_rim + dz + ear_dip))
            ru.append((0.505 + 0.24 * (i / 24.0), vv))
        rp_a.append(rp); ru_a.append(ru)
    add_loft(bm_ch, rp_a, ru_a, close_loop=True, cap_bottom=False, cap_top=True)
    chullo = create_accessory_in_arm_space("Cholo_ChulloBeanie", bm_ch, mat, arm_obj, fixed_bone="head")

    # 2. WIDER & THICKER 3D Draped Andean Chalina (14cm wide sash + plush shoulder cowl + 9 wool tassels + Gold Cross!)
    mw_s = suit_obj.matrix_world
    def surface_front_y(x_q, z_q, offset=0.018):
        pts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).x - x_q) < 0.05 and abs((mw_s @ v.co).z - z_q) < 0.05 and (mw_s @ v.co).y < 0.02]
        return (min(p.y for p in pts) - offset) if pts else (nc.y - 0.155)

    bm_sc = bmesh.new(); uv_sc = bm_sc.loops.layers.uv.verify()
    # Plush draped shoulder/neck wool wrap with real 3D folded ridges!
    sh_r, sh_u = [], []
    for step, (dz, rx, ryf, ryb) in enumerate([
        (-0.105, 0.152, 0.140, 0.128),  # V8.3 cowl flush
        (-0.068, 0.130, 0.122, 0.112),
        (-0.040, 0.118, 0.112, 0.104),
        (-0.014, 0.112, 0.110, 0.105),
        ( 0.010, 0.094, 0.095, 0.092),
        ( 0.022, 0.082, 0.084, 0.084),
    ]):
        rp, ru = [], []
        for i in range(24):
            phi = 2.0 * math.pi * i / 24.0
            c, s = math.cos(phi), math.sin(phi)
            fold_w = 1.0 + 0.045 * math.sin(phi * 4.0 + step * 1.1)
            z_fold = 0.011 * math.cos(phi * 2.0) * (1.0 - step / 5.0)
            rp.append((nc.x + c * rx * fold_w, nc.y - 0.008 + (s * ryf if s < 0 else s * ryb) * fold_w, nc.z + dz + z_fold))
            ru.append((0.76 + 0.16 * (i / 24.0), 0.26 + 0.17 * (step / 5.0)))
        sh_r.append(rp); sh_u.append(ru)
    add_loft(bm_sc, sh_r, sh_u, close_loop=True, cap_bottom=True, cap_top=True)

    # Wide (14cm!), thick contoured 3D Andean sash draping over shoulder diagonally across full chest!
    z_pelvis = (arm_obj.matrix_world @ arm_obj.data.bones["pelvis"].head_local).z
    sash_stations = [
        (nc.x + 0.116, nc.z - 0.028, 0.098, 0.012),
        (nc.x + 0.096, nc.z - 0.098, 0.104, 0.013),
        (nc.x + 0.064, nc.z - 0.175, 0.108, 0.013),
        (nc.x + 0.024, nc.z - 0.258, 0.108, 0.012),
        (nc.x - 0.018, nc.z - 0.342, 0.104, 0.012),
        (nc.x - 0.062, nc.z - 0.425, 0.100, 0.011),
        (nc.x - 0.100, z_pelvis + 0.002, 0.096, 0.010),
    ]
    sr_p, sr_u = [], []
    for k, (sx, sz, hw, th) in enumerate(sash_stations):
        yf_l = surface_front_y(sx - hw, sz, 0.008)
        yf_c = surface_front_y(sx,      sz, 0.010)  # V8.3 flush
        yf_r = surface_front_y(sx + hw, sz, 0.008)
        # Subtle woven wave ripple down the thick wool sash
        rip = 0.004 * math.sin(k * 1.6)
        rp = [
            (sx - hw,        yf_l - th * 0.5 + rip, sz),
            (sx - hw * 0.35, yf_c - th - rip,       sz),
            (sx + hw * 0.35, yf_c - th + rip,       sz),
            (sx + hw,        yf_r - th * 0.5 - rip, sz),
            (sx + hw,        yf_r + th * 0.6,       sz),
            (sx - hw,        yf_l + th * 0.6,       sz),
        ]
        vv = 0.45 - k * 0.030
        sr_p.append(rp); sr_u.append([(0.755, vv), (0.81, vv), (0.87, vv), (0.925, vv), (0.925, vv), (0.755, vv)])
    add_loft(bm_sc, sr_p, sr_u, close_loop=True, cap_bottom=True, cap_top=True)

    # 9 rich woven wool fringe tassels hanging off bottom sash hem!
    tx0, tz0 = nc.x - 0.100, z_pelvis + 0.002
    ty0 = surface_front_y(tx0, tz0, 0.018)
    for fi in range(11):  # V8 wider chalina fringe
        fx = tx0 - 0.070 + fi * 0.014
        ret = bmesh.ops.create_cube(bm_sc, size=1.0, matrix=Matrix.Translation(Vector((fx, ty0 - 0.006, tz0 - 0.040))) @ Matrix.Diagonal((0.006, 0.006, 0.068, 1.0)))
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            for lp in f.loops:
                lp[uv_sc].uv = (0.76 + fi * 0.018, 0.27)

    # Bold metallic 3D Gold Cross Pendant + Dark Cord clearly visible on chest!
    gx = nc.x - 0.018; gz = nc.z - 0.200
    gy = surface_front_y(gx, gz, 0.034)
    for (dx_c, dy_c, dz_c), (sx, sy, sz) in [((0, 0, 0), (0.014, 0.008, 0.066)), ((0, 0, 0.015), (0.044, 0.008, 0.012))]:
        ret = bmesh.ops.create_cube(bm_sc, size=1.0, matrix=Matrix.Translation(Vector((gx + dx_c, gy + dy_c, gz + dz_c))) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            for lp in f.loops:
                lp[uv_sc].uv = (0.968, 0.468)
    for sgn in (-1.0, 1.0):
        p0 = Vector((gx, gy + 0.002, gz + 0.033))
        p1 = Vector((nc.x + sgn * 0.068, nc.y - 0.095, nc.z - 0.032))
        mid = (p0 + p1) * 0.5; dvec = p1 - p0
        rot_q = Vector((0, 0, 1)).rotation_difference(dvec.normalized())
        ret = bmesh.ops.create_cube(bm_sc, size=1.0, matrix=Matrix.Translation(mid) @ rot_q.to_matrix().to_4x4() @ Matrix.Diagonal((0.0045, 0.0045, dvec.length, 1.0)))
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            for lp in f.loops:
                lp[uv_sc].uv = (0.92, 0.468)
    scarf = create_accessory_in_arm_space("Cholo_Chalina_Cross", bm_sc, mat, arm_obj, ref_mesh_for_weights=suit_obj)

    # 3. Flush Integrated Cargo Flap Pockets
    bm_pk = bmesh.new(); bm_pk.loops.layers.uv.verify()
    th_h = arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].head_local
    th_t = arm_obj.matrix_world @ arm_obj.data.bones["thigh_l"].tail_local
    z_mid = (th_h.z + th_t.z) * 0.5 + 0.025
    for sgn in (-1.0, 1.0):
        t_pts = [mw_s @ v.co for v in suit_obj.data.vertices if abs((mw_s @ v.co).z - z_mid) < 0.085 and ((mw_s @ v.co).x * sgn) > 0.05]
        x_out = max(abs(p.x) for p in t_pts) if t_pts else 0.200
        y_mid = 0.5 * (min(p.y for p in t_pts) + max(p.y for p in t_pts)) if t_pts else th_h.y
        pk_r, pk_u = [], []
        for dz, dx_rel, hy in [
            (-0.076, -0.005, 0.050), (-0.068, 0.008, 0.056), (0.042, 0.009, 0.058),
            ( 0.048,  0.012, 0.060), ( 0.078, 0.007, 0.058), (0.082, -0.006, 0.052),
        ]:
            x_in = sgn * (x_out - 0.012); x_ex = sgn * (x_out + dx_rel)
            rp = [(x_in, y_mid - hy, z_mid + dz), (x_ex, y_mid - hy * 0.85, z_mid + dz), (x_ex, y_mid + hy * 0.85, z_mid + dz), (x_in, y_mid + hy, z_mid + dz)]
            if sgn < 0: rp = list(reversed(rp))
            vv_p = 0.25 + (dz + 0.08) * 0.65
            pk_r.append(rp); pk_u.append([(0.06, vv_p), (0.09, vv_p), (0.09, vv_p), (0.06, vv_p)])
        add_loft(bm_pk, pk_r, pk_u, close_loop=True, cap_bottom=True, cap_top=True)
    pockets = create_accessory_in_arm_space("Cholo_CargoPockets", bm_pk, mat, arm_obj, ref_mesh_for_weights=suit_obj)
    return [chullo, scarf, pockets]


# ---------------------------------------------------------------------------
# KEIKO V8 SHARP TAILORED ORANGE BLAZER (FOLDED NOTCHED COLLAR/LAPELS + BUTTONS!)
# + LAYERED 3D HAIR STRAND BREAKUP LOCKS!
# ---------------------------------------------------------------------------
def build_keiko_v8_blazer_and_blouse(arm_obj, slacks_ref, mat):
    b = arm_obj.data.bones; mw_a = arm_obj.matrix_world
    p_pelvis = mw_a @ b["pelvis"].head_local; p_sp1 = mw_a @ b["spine_01"].head_local
    p_sp2 = mw_a @ b["spine_02"].head_local;  p_sp3 = mw_a @ b["spine_03"].head_local
    p_neck = mw_a @ b["neck_01"].head_local
    p_ua_l = mw_a @ b["upperarm_l"].head_local; p_la_l = mw_a @ b["lowerarm_l"].head_local; p_ha_l = mw_a @ b["hand_l"].head_local
    p_ua_r = mw_a @ b["upperarm_r"].head_local; p_la_r = mw_a @ b["lowerarm_r"].head_local; p_ha_r = mw_a @ b["hand_r"].head_local

    mw_sl = slacks_ref.matrix_world
    hip_pts = [mw_sl @ v.co for v in slacks_ref.data.vertices if abs((mw_sl @ v.co).z - p_pelvis.z) < 0.05]
    hip_rx = max(abs(p.x) for p in hip_pts) + 0.016 if hip_pts else 0.175
    hip_ry_f = abs(min(p.y for p in hip_pts)) + 0.015 if hip_pts else 0.115
    hip_ry_b = max(p.y for p in hip_pts) + 0.017 if hip_pts else 0.125
    y_ctr = p_pelvis.y

    # 1. INNER FITTED CRISP WHITE V-NECK BLOUSE (smooth curved V-neck!)
    bm_bl = bmesh.new(); bm_bl.loops.layers.uv.verify()
    z_bl_bot = p_pelvis.z - 0.015; z_bl_top = p_neck.z - 0.022
    bl_prof = [
        (0.00, hip_rx * 0.80, hip_ry_f * 0.96, hip_ry_b * 0.74),
        (0.24, hip_rx * 0.72, hip_ry_f * 0.90, hip_ry_b * 0.70),
        (0.46, hip_rx * 0.76, hip_ry_f * 0.98, hip_ry_b * 0.74),
        (0.68, hip_rx * 0.82, hip_ry_f * 1.06, hip_ry_b * 0.76),
        (0.86, hip_rx * 0.82, hip_ry_f * 0.86, hip_ry_b * 0.74),
        (1.00, 0.064,         0.058,           0.062),
    ]
    n_seg = 36  # V8.3 smooth V
    br_p, br_u = [], []
    for tz, rx, ryf, ryb in bl_prof:
        z_cur = z_bl_bot + tz * (z_bl_top - z_bl_bot)
        rp, ru = [], []
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / float(n_seg)
            c, s = math.cos(phi), math.sin(phi)
            z_mod = z_cur
            if tz > 0.78 and s < -0.25:
                v_dip = ((-s - 0.25) / 0.75) ** 1.35
                z_mod -= 0.088 * v_dip * ((tz - 0.78) / 0.22)  # V8.3 clean V
            rp.append((c * rx, y_ctr + (s * ryf if s < 0 else s * ryb), z_mod))
            ru.append((0.78 + 0.20 * (i / float(n_seg)), 0.52 + 0.45 * tz))
        br_p.append(rp); br_u.append(ru)
    add_loft(bm_bl, br_p, br_u, close_loop=True, cap_bottom=True, cap_top=False)

    # 2. SHARP TAILORED OPEN ORANGE BLAZER (Rolled collar, crisp 3D notched lapels, waist buttons, seamless shoulders!)
    bm_bz = bmesh.new(); bm_bz.loops.layers.uv.verify()
    z_hem = p_pelvis.z - 0.135; z_col = p_neck.z - 0.008  # lower neckline so folded collar sits naturally around collarbone!
    bz_prof = [
        (0.00, hip_rx * 1.08, hip_ry_f * 1.07, hip_ry_b * 1.17, 0.40),
        (0.14, hip_rx * 1.06, hip_ry_f * 1.07, hip_ry_b * 1.15, 0.30),
        (0.32, hip_rx * 0.91, hip_ry_f * 1.01, hip_ry_b * 1.05, 0.25),
        (0.50, hip_rx * 0.98, hip_ry_f * 1.14, hip_ry_b * 1.07, 0.28),
        (0.68, hip_rx * 1.08, hip_ry_f * 1.25, hip_ry_b * 1.10, 0.36),
        (0.84, abs(p_ua_l.x) + 0.034, hip_ry_f * 1.07, hip_ry_b * 1.06, 0.48),
        (0.94, 0.118,         0.088,           0.098,           0.58),
        (1.00, 0.084,         0.072,           0.088,           0.70),
    ]
    n_arc = 14
    outer_rings, outer_uvs, inner_rings, inner_uvs = [], [], [], []
    for tz, rx, ryf, ryb, gap in bz_prof:
        z_cur = z_hem + tz * (z_col - z_hem)
        ro, uo, ri, ui = [], [], [], []
        a_start = -math.pi * 0.5 + gap; a_end = math.pi * 1.5 - gap
        for k in range(n_arc):
            frac = k / float(n_arc - 1)
            phi = a_start + frac * (a_end - a_start)
            c, s = math.cos(phi), math.sin(phi)
            z_mod = z_cur + (0.018 * ((1.0 - min(frac, 1.0 - frac) * 6.0) ** 2) if (tz < 0.08 and min(frac, 1.0 - frac) < 0.16) else 0.0)
            px = c * rx; py = y_ctr + (s * ryf if s < 0 else s * ryb)
            ro.append((px, py, z_mod)); uo.append((0.06 + 0.66 * frac, 0.52 + 0.46 * tz))
            ri.append((px * 0.955, y_ctr + (py - y_ctr) * 0.955, z_mod)); ui.append((0.55, 0.35))
        outer_rings.append(ro); outer_uvs.append(uo)
        inner_rings.append(list(reversed(ri))); inner_uvs.append(list(reversed(ui)))
    add_loft(bm_bz, [o + i for o, i in zip(outer_rings, inner_rings)], [o + i for o, i in zip(outer_uvs, inner_uvs)], close_loop=True)

    # Sharp 3D folded-over collar + classic notched lapels (with true notch indent at tz=0.84!)
    uv_bz = bm_bz.loops.layers.uv.verify()
    # Rolled-over back/side collar hugging neck base
    col_r, col_u = [], []
    for dz_c, r_sc in [(-0.010, 1.18), (0.014, 1.08), (0.022, 0.98)]:
        rp, ru = [], []
        for k in range(13):
            ang = -1.75 + 3.50 * (k / 12.0)  # wraps around back (+Y) and sides of neck!
            rp.append((math.sin(ang) * 0.082 * r_sc, y_ctr + math.cos(ang) * 0.084 * r_sc, z_col + dz_c))
            ru.append((0.56 + 0.18 * (k / 12.0), 0.36))
        col_r.append(rp); col_u.append(ru)
    add_loft(bm_bz, col_r, col_u, close_loop=False)

    # Sharp notched 3D lapels flaring outward over bust!
    for sgn in (-1.0, 1.0):
        lp_r, lp_u = [], []
        for tz_l, w_lap in [(0.30, 0.014), (0.48, 0.044), (0.68, 0.064), (0.80, 0.060), (0.86, 0.036), (0.94, 0.044), (1.00, 0.024)]:
            idx = 0
            while idx < len(bz_prof) - 2 and bz_prof[idx + 1][0] < tz_l:
                idx += 1
            t0, rx0, ryf0, _, g0 = bz_prof[idx]; t1, rx1, ryf1, _, g1 = bz_prof[idx + 1]
            al = np.clip((tz_l - t0) / max(1e-4, t1 - t0), 0.0, 1.0)
            rx = rx0 + (rx1 - rx0) * al; ryf = ryf0 + (ryf1 - ryf0) * al; gap = g0 + (g1 - g0) * al
            phi_in = -math.pi * 0.5 + sgn * gap
            phi_out = phi_in + sgn * (w_lap / max(0.08, rx))
            z_l = z_hem + tz_l * (z_col - z_hem)
            p_in  = (math.cos(phi_in) * rx,  y_ctr + math.sin(phi_in) * ryf - 0.010, z_l)
            p_out = (math.cos(phi_out) * (rx + 0.009), y_ctr + math.sin(phi_out) * (ryf + 0.006) - 0.007, z_l)
            rp = [(p_in[0], p_in[1] - 0.005, z_l), (p_out[0], p_out[1] - 0.005, z_l), (p_out[0], p_out[1] + 0.007, z_l), (p_in[0], p_in[1] + 0.007, z_l)]
            if sgn < 0: rp = list(reversed(rp))
            lp_r.append(rp); lp_u.append([(0.58, 0.36)] * 4)
        add_loft(bm_bz, lp_r, lp_u, close_loop=True, cap_bottom=True, cap_top=True)

    # Metallic gold Fuerza-style lapel pin + 2 crisp tailored waist buttons!
    ret_pin = bmesh.ops.create_icosphere(bm_bz, subdivisions=2, radius=0.009, matrix=Matrix.Translation(Vector((0.092, y_ctr - hip_ry_f * 1.22, z_hem + 0.68 * (z_col - z_hem)))))
    for f in {f for v in ret_pin["verts"] for f in v.link_faces}:
        for lp in f.loops: lp[uv_bz].uv = (0.95, 0.46)
    for bz_t in (0.34, 0.22):
        ret_b = bmesh.ops.create_icosphere(bm_bz, subdivisions=1, radius=0.0075, matrix=Matrix.Translation(Vector((-0.056, y_ctr - hip_ry_f * 1.07, z_hem + bz_t * (z_col - z_hem)))) @ Matrix.Diagonal((1.0, 0.45, 1.0, 1.0)))
        for f in {f for v in ret_b["verts"] for f in v.link_faces}:
            for lp in f.loops: lp[uv_bz].uv = (0.87, 0.46)

    # Seamless Tailored Sleeves w/ subtle sculpted elbow fold relief!
    for sgn, p_ua, p_la, p_ha in [(1.0, p_ua_l, p_la_l, p_ha_l), (-1.0, p_ua_r, p_la_r, p_ha_r)]:
        u_dir = (p_la - p_ua).normalized(); l_dir = (p_ha - p_la).normalized()
        stations = [
            (p_ua - u_dir * 0.058 + Vector((0, 0, -0.006)), u_dir, 0.052, 0.050),  # V8.3 shoulder dome
            (p_ua - u_dir * 0.006 + Vector((0, 0, -0.004)), u_dir, 0.058, 0.055),
            (p_ua + u_dir * 0.032 + Vector((0, 0, -0.004)), u_dir, 0.053, 0.050),
            (p_ua.lerp(p_la, 0.48), u_dir, 0.048, 0.046),
            (p_ua.lerp(p_la, 0.84), (u_dir + l_dir).normalized(), 0.046, 0.045),
            (p_la,                  (u_dir + l_dir).normalized(), 0.043, 0.042),
            (p_la.lerp(p_ha, 0.16), (u_dir + l_dir).normalized(), 0.043, 0.042),
            (p_la.lerp(p_ha, 0.58), l_dir, 0.038, 0.037),
            (p_la.lerp(p_ha, 0.92), l_dir, 0.033, 0.032),
        ]
        sl_r, sl_u = [], []
        for si, (ctr, tang, r1, r2) in enumerate(stations):
            up = Vector((0.0, 0.0, 1.0)); side = tang.cross(up).normalized(); up_o = side.cross(tang).normalized()
            rp, ru = [], []
            for k in range(12):
                phi = 2.0 * math.pi * k / 12.0
                pt = ctr + side * (math.cos(phi) * r1) + up_o * (math.sin(phi) * r2)
                rp.append((pt.x, pt.y, pt.z))
                ru.append((0.02 + 0.04 * (k / 12.0), 0.90 - 0.34 * (si / float(len(stations) - 1))))
            sl_r.append(rp); sl_u.append(ru)
        add_loft(bm_bz, sl_r, sl_u, close_loop=True, cap_bottom=True, cap_top=True)

    def bind_smooth_torso_arm_weights(obj, is_blouse=False):
        mw_o = arm_obj.matrix_world
        segs = [
            ("pelvis", p_pelvis - Vector((0, 0, 0.14)), p_sp1), ("spine_01", p_sp1, p_sp2),
            ("spine_02", p_sp2, p_sp3), ("spine_03", p_sp3, p_neck),
            ("clavicle_l", p_sp3 + Vector((0.03, 0, 0.05)), p_ua_l), ("clavicle_r", p_sp3 + Vector((-0.03, 0, 0.05)), p_ua_r),
            ("upperarm_l", p_ua_l, p_la_l), ("lowerarm_l", p_la_l, p_ha_l),
            ("upperarm_r", p_ua_r, p_la_r), ("lowerarm_r", p_la_r, p_ha_r),
        ]
        if is_blouse: segs = segs[:4]
        for bn, _, _ in segs: obj.vertex_groups.new(name=bn)
        for v in obj.data.vertices:
            wp = mw_o @ v.co; scores = []
            for bn, a, b_pt in segs:
                if ("upperarm" in bn or "lowerarm" in bn):
                    if ("_l" in bn and wp.x < p_ua_l.x - 0.04) or ("_r" in bn and wp.x > p_ua_r.x + 0.04): continue
                if ("spine" in bn or "pelvis" in bn) and abs(wp.x) > abs(p_ua_l.x) + 0.05: continue
                ab = b_pt - a
                t = np.clip((wp - a).dot(ab) / max(1e-5, ab.length_squared), 0.0, 1.0)
                d = (wp - (a + ab * float(t))).length
                sigma = 0.085 if ("spine" in bn or "pelvis" in bn) else 0.065
                scores.append((bn, math.exp(-((d / sigma) ** 2))))
            scores.sort(key=lambda kv: -kv[1])
            top4 = scores[:4]; s = sum(val for _, val in top4)
            if s > 1e-6:
                for bn, val in top4: obj.vertex_groups[bn].add([v.index], val / s, "REPLACE")
            else:
                obj.vertex_groups["spine_02"].add([v.index], 1.0, "REPLACE")

    blouse_obj = create_accessory_in_arm_space("Keiko_WhiteBlouse", bm_bl, mat, arm_obj)
    bind_smooth_torso_arm_weights(blouse_obj, is_blouse=True)
    blazer_obj = create_accessory_in_arm_space("Keiko_TailoredBlazer", bm_bz, mat, arm_obj)
    apply_subsurf_clean(blazer_obj, levels=1)
    decimate_clean(blazer_obj, 0.78)
    bind_smooth_torso_arm_weights(blazer_obj, is_blouse=False)
    return blouse_obj, blazer_obj


def add_keiko_layered_hair_locks(arm_obj, hair_obj, hmat):
    """Add organic contour-hugging layered dark hair strands framing temples & shoulders (no detached stiff strips!)"""
    nc = arm_obj.matrix_world @ arm_obj.data.bones["neck_01"].head_local
    hc = arm_obj.matrix_world @ arm_obj.data.bones["head"].head_local
    bm = bmesh.new(); bm.loops.layers.uv.verify()
    strand_defs = [
        ((-0.070, -0.054, hc.z + 0.088), (-0.088, -0.044, hc.z - 0.022), (-0.084, -0.030, nc.z - 0.130), 0.020, 0.006),
        (( 0.070, -0.054, hc.z + 0.088), ( 0.088, -0.044, hc.z - 0.022), ( 0.084, -0.030, nc.z - 0.130), 0.020, 0.006),
        ((-0.082, -0.006, hc.z + 0.080), (-0.098,  0.004, hc.z - 0.032), (-0.102,  0.016, nc.z - 0.150), 0.024, 0.007),
        (( 0.082, -0.006, hc.z + 0.080), ( 0.098,  0.004, hc.z - 0.032), ( 0.102,  0.016, nc.z - 0.150), 0.024, 0.007),
        ((-0.068,  0.050, hc.z + 0.080), (-0.088,  0.074, hc.z - 0.038), (-0.088,  0.108, nc.z - 0.160), 0.028, 0.007),
        (( 0.068,  0.050, hc.z + 0.080), ( 0.088,  0.074, hc.z - 0.038), ( 0.088,  0.108, nc.z - 0.160), 0.028, 0.007),
        ((-0.032,  0.082, hc.z + 0.076), (-0.038,  0.108, hc.z - 0.042), (-0.040,  0.132, nc.z - 0.168), 0.032, 0.007),
        (( 0.032,  0.082, hc.z + 0.076), ( 0.038,  0.108, hc.z - 0.042), ( 0.040,  0.132, nc.z - 0.168), 0.032, 0.007),
    ]
    for p0, p1, p2, w_s, th_s in strand_defs:
        v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
        sr_p, sr_u = [], []
        for k in range(6):
            t = k / 5.0
            pt = ((1 - t) ** 2) * v0 + 2 * (1 - t) * t * v1 + (t ** 2) * v2
            w_cur = w_s * 0.82 * (1.0 - 0.72 * (t ** 1.4))  # V8 tapered locks, less shell
            th_cur = th_s * (1.0 - 0.45 * t)
            rad_xy = Vector((pt.x, pt.y, 0.0))
            out_n = rad_xy.normalized() if rad_xy.length > 1e-4 else Vector((0, 1, 0))
            side_n = Vector((-out_n.y, out_n.x, 0.0))
            rp = [
                pt - side_n * w_cur + out_n * th_cur,
                pt + side_n * w_cur + out_n * th_cur,
                pt + side_n * w_cur - out_n * th_cur,
                pt - side_n * w_cur - out_n * th_cur,
            ]
            sr_p.append([(p.x, p.y, p.z) for p in rp])
            sr_u.append([(0.1, 1.0 - t), (0.9, 1.0 - t), (0.9, 1.0 - t), (0.1, 1.0 - t)])
        add_loft(bm, sr_p, sr_u, close_loop=True, cap_bottom=True, cap_top=True)
    return create_accessory_in_arm_space("Keiko_HairLocks", bm, hmat, arm_obj, fixed_bone="head")


def make_keiko_strand_hair_material():
    """Silky natural jet-black/dark-espresso layered hair (ZERO harsh silver-white glare!)"""
    S = 512
    rng = np.random.default_rng(4242)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    strand_h = np.sin(xx * 1.25 + np.sin(yy * 0.045) * 3.5) * 0.42 + np.sin(xx * 3.2 + yy*0.02) * 0.24 + rng.normal(0, 0.08, (S, S)).astype(np.float32)  # V8.1 fine strands  # V8 strand breakup
    alb = np.zeros((S, S, 4), dtype=np.uint8); alb[:, :, 3] = 255
    alb[:, :, 0] = np.clip(15 + strand_h * 5, 5, 28).astype(np.uint8)
    alb[:, :, 1] = np.clip(11 + strand_h * 4, 4, 22).astype(np.uint8)
    alb[:, :, 2] = np.clip(11 + strand_h * 4, 4, 22).astype(np.uint8)
    p_hd = os.path.join(TEX_DIR, "keiko_hair_512_D.png")
    p_hn = os.path.join(TEX_DIR, "keiko_hair_512_N.png")
    save_rgba_png(p_hd, alb)
    save_rgba_png(p_hn, height_to_normal_u8(strand_h, strength=0.22))  # V8.3 Gemini  # V8.3

    mat = bpy.data.materials.new("M_keiko_V8_StrandHair")
    mat.use_nodes = True; mat.use_backface_culling = False
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.48
    bsdf.inputs["Specular IOR Level"].default_value = 0.18  # V8.3 Gemini hair sleek  # V8.1 hair sheen
    id_i = bpy.data.images.load(p_hd, check_existing=False); id_i.pack()
    td = nt.nodes.new("ShaderNodeTexImage"); td.image = id_i
    nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])
    in_i = bpy.data.images.load(p_hn, check_existing=False); in_i.colorspace_settings.name = "Non-Color"; in_i.pack()
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = in_i
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.85
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------------------
# LOD GENERATOR + EXPORTER (LOD0 Source Hero / LOD1 Mid / LOD2 Potato)
# ---------------------------------------------------------------------------
def build_lod_tier(arm_obj, hero_meshes, tier_name: str, target_min: int, target_max: int, override_mat=None):
    col = bpy.data.collections.new(tier_name)
    bpy.context.scene.collection.children.link(col)
    copies = []
    for o in hero_meshes:
        c = o.copy(); c.data = o.data.copy()
        c.name = f"{o.name}_{tier_name}"
        col.objects.link(c)
        c.parent = arm_obj
        for m in c.modifiers:
            if m.type == "ARMATURE": m.object = arm_obj
        if override_mat is not None:
            nm = o.name.lower()
            if "_body" not in nm and "low-poly" not in nm and "eyebrow" not in nm and "hair" not in nm:
                c.data.materials.clear(); c.data.materials.append(override_mat)
        copies.append(c)

    target_mid = (target_min + target_max) * 0.5
    for _ in range(5):
        cur = count_tris(copies)
        if cur <= target_max: break
        r = max(0.32, float(target_mid) / float(cur))
        for c in copies:
            nm = c.name.lower()
            if "low-poly" in nm or "eyebrow" in nm: continue
            if sum(max(0, len(p.vertices) - 2) for p in c.data.polygons) > 160:
                decimate_clean(c, max(0.28, r))
    return col, copies, count_tris(copies)


def export_lod_set(arm_obj, meshes, out_base_no_ext: str):
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    for o in meshes:
        o.hide_viewport = False; o.hide_render = False; o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.fbx(
        filepath=out_base_no_ext + ".fbx", use_selection=True, object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=True,
        axis_forward="-Z", axis_up="Y", global_scale=1.0,
    )
    bpy.ops.export_scene.gltf(
        filepath=out_base_no_ext + ".glb", use_selection=True, export_format="GLB", export_yup=True,
        export_skins=True, export_animations=False, export_materials="EXPORT",
        export_texcoords=True, export_normals=True,
    )


CHAR_SPECS = {
    "alan": {
        "base_fbx": "SK_alan_garcia.fbx", "display": "ALAN GARCIA", "target_h": 1.85,
        "suit_kw": "male_elegantsuit01", "hair_kw": "zzz_no_hair_mesh", "shoe_kw": "shoes03",
        "concept_crop": (0.00, 0.00, 0.25, 0.50),
    },
    "papa": {
        "base_fbx": "SK_papa_leon.fbx", "display": "PAPA LEON XIV", "target_h": 1.75,
        "suit_kw": "male_elegantsuit01", "hair_kw": "zzz_no_hair_mesh", "shoe_kw": "shoes03",
        "concept_crop": (0.25, 0.00, 0.50, 0.50),
    },
    "pnp_female": {
        "base_fbx": "SK_pnp_female.fbx", "display": "PNP FEMALE", "target_h": 1.65,
        "suit_kw": "male_worksuit01", "hair_kw": "zzz_no_hair_mesh", "shoe_kw": "shoes02",
        "concept_crop": (0.50, 0.00, 0.75, 0.50),
    },
}


def normalize_character(arm_obj, meshes, target_h: float):
    if arm_obj.animation_data: arm_obj.animation_data.action = None
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    all_z = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
    arm_obj.scale = arm_obj.scale * (target_h / max(0.1, max(all_z) - min(all_z)))
    bpy.context.view_layer.update()

    all_z2 = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
    arm_obj.location.z -= min(all_z2)
    bpy.context.view_layer.update()


def build_v8_character(cid: str, spec: dict):
    # V8 GUI-visible: clear scene WITHOUT factory reset (keeps VIEW_3D context for FBX mode_set poll)
    for _o in list(bpy.data.objects): bpy.data.objects.remove(_o, do_unlink=True)
    for _coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.actions):
        for _x in list(_coll):
            try: _coll.remove(_x)
            except Exception: pass
    bpy.ops.mesh.primitive_cube_add(size=0.01, location=(0,0,-5))
    bpy.ops.import_scene.fbx(filepath=os.path.join(V4_BASE, spec["base_fbx"]))

    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    arm.name = f"SK_{cid}_Rig"; arm.data.name = f"SK_{cid}_Skeleton"

    body = eyes = brows = suit = hair = shoes = None
    to_del = []
    for o in list(bpy.data.objects):
        if o.type != "MESH": continue
        nm = o.name.lower()
        if "_body" in nm: body = o
        elif "low-poly" in nm: eyes = o
        elif "eyebrow" in nm: brows = o
        elif spec["suit_kw"] in nm: suit = o
        elif spec["hair_kw"] in nm: hair = o
        elif spec["shoe_kw"] in nm: shoes = o
        else: to_del.append(o)
    for o in to_del:
        bpy.data.objects.remove(o, do_unlink=True)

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

    # 1) Resculpt facial proportions directly on head mesh BEFORE skin baking!
    resculpt_face_and_anatomy(body, arm, cid)

    # 2) Build V8 High-Grit 2048 PBR maps (D + N + AO + R + ORM + 512 Potato + 2048 Skin D/N/R + Glossy Eyes)!
    pbr_maps = build_v8_pbr_atlas(cid)
    g_mat = make_source_pbr_material(f"M_{cid}_V8_SourcePBR", pbr_maps, normal_strength=0.45)  # V8.3 Gemini cloth normal
    pot_mat = make_potato_material(f"M_{cid}_Potato_512", pbr_maps["Potato_D"])
    upgrade_face_and_eyes_v8([body, eyes, brows], body, eyes, arm, cid)

    if cid == "cholo" and suit:
        mw = suit.matrix_world; inv_r = mw.inverted().to_3x3()
        bm = bmesh.new(); bm.from_mesh(suit.data); bm.normal_update()
        # Baggy GTA SA street jersey + loose flared sleeves + sculpted 3D knee/ankle folds on khaki cargo pants!
        for v in bm.verts:
            wp = mw @ v.co; wn = (mw.to_3x3() @ v.normal).normalized()
            if wp.z < z_pelvis + 0.04:
                bag_off = 0.022 if wp.z > z_ankle + 0.07 else 0.012
                # Real 3D sculpted horizontal stacking folds at knees & ankles!
                k_fold = 0.0045 * math.sin((wp.z - z_knee) * 58.0) * math.exp(-((wp.z - z_knee) / 0.08) ** 2)
                a_fold = 0.0042 * math.sin((wp.z - z_ankle) * 66.0) * math.exp(-((wp.z - (z_ankle + 0.06)) / 0.07) ** 2)
                v.co += inv_r @ (wn * (bag_off + k_fold + a_fold))
            elif abs(wp.x) < x_el:
                # Looser boxy GTA SA street jersey drape & wide short sleeves!
                loose_off = 0.017 if abs(wp.x) > x_sh else 0.012
                w_fold = 0.0035 * math.sin((wp.z - z_pelvis) * 44.0 + wp.x * 16.0) * math.exp(-((wp.z - (z_pelvis + 0.12)) / 0.14) ** 2)
                v.co += inv_r @ (wn * (loose_off + w_fold))
        bm.normal_update()
        uv_l = bm.loops.layers.uv.verify()
        for f in bm.faces:
            fc = mw @ f.calc_center_median()
            for lp in f.loops:
                wp = mw @ lp.vert.co
                if fc.z >= z_pelvis + 0.02:
                    if abs(fc.x) > x_sh + 0.02:
                        t_a = np.clip((abs(wp.x) - x_sh) / max(0.05, (x_hand - x_sh)), 0.0, 1.0)
                        ang_a = math.atan2(wp.z - (z_neck - 0.14), -wp.y)
                        u = 0.004 + 0.056 * ((ang_a + math.pi) / (2.0 * math.pi))
                        v = 0.94 - t_a * 0.43
                    else:
                        v = 0.515 + np.clip((wp.z - (z_pelvis + 0.02)) / max(0.1, (z_neck - z_pelvis - 0.02)), 0.0, 1.0) * 0.465
                        u = (0.28 + np.clip(wp.x / (x_sh * 1.18), -1.0, 1.0) * 0.19) if fc.y <= 0.01 else (0.72 - np.clip(wp.x / (x_sh * 1.18), -1.0, 1.0) * 0.20)
                    lp[uv_l].uv = (float(u), float(v))
                else:
                    u = 0.25 + np.clip(wp.x / 0.23, -1.0, 1.0) * 0.23
                    v = 0.012 + np.clip((wp.z - z_ankle) / max(0.1, (z_pelvis + 0.02 - z_ankle)), 0.0, 1.0) * 0.482
                    lp[uv_l].uv = (float(u), float(v))
        bm.to_mesh(suit.data); bm.free()
        suit.data.materials.clear(); suit.data.materials.append(g_mat)
        for p in suit.data.polygons: p.use_smooth = True
        build_cholo_v8_accessories(arm, suit, body, g_mat)

    elif cid == "keiko" and suit:
        slacks = suit; slacks.name = "Keiko_DressSlacks"
        mw_sl = slacks.matrix_world; inv_sl = mw_sl.inverted()
        bm_sl = bmesh.new(); bm_sl.from_mesh(slacks.data)
        td_sl = [f for f in bm_sl.faces if (mw_sl @ f.calc_center_median()).z > z_pelvis + 0.07]
        if td_sl: bmesh.ops.delete(bm_sl, geom=td_sl, context="FACES")
        th_l_h = arm.matrix_world @ arm.data.bones["thigh_l"].head_local; th_l_t = arm.matrix_world @ arm.data.bones["thigh_l"].tail_local; cf_l_t = arm.matrix_world @ arm.data.bones["calf_l"].tail_local
        th_r_h = arm.matrix_world @ arm.data.bones["thigh_r"].head_local; th_r_t = arm.matrix_world @ arm.data.bones["thigh_r"].tail_local; cf_r_t = arm.matrix_world @ arm.data.bones["calf_r"].tail_local
        for v in bm_sl.verts:
            wp = mw_sl @ v.co
            if wp.z < z_pelvis - 0.03:
                a, b_p = ((th_l_h, th_l_t) if wp.z >= th_l_t.z else (th_l_t, cf_l_t)) if wp.x >= 0 else ((th_r_h, th_r_t) if wp.z >= th_r_t.z else (th_r_t, cf_r_t))
                t = np.clip((wp.z - a.z) / (b_p.z - a.z) if abs(b_p.z - a.z) > 1e-4 else 0.0, 0.0, 1.0)
                ctr = a.lerp(b_p, float(t)); d = wp - ctr
                rad_s = 0.78 if wp.z >= th_l_t.z else 0.70
                v.co = inv_sl @ Vector((ctr.x + d.x * rad_s, ctr.y + d.y * rad_s, wp.z))
            else:
                v.co = inv_sl @ Vector((wp.x * 0.80, wp.y * 0.78, wp.z))
        bmesh.ops.smooth_vert(bm_sl, verts=bm_sl.verts, factor=0.40, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm_sl.normal_update()
        uv_sl = bm_sl.loops.layers.uv.verify()
        for f in bm_sl.faces:
            for lp in f.loops:
                wp = mw_sl @ lp.vert.co
                lp[uv_sl].uv = (0.25 + np.clip(wp.x / 0.28, -1.0, 1.0) * 0.22, 0.015 + np.clip((wp.z - z_ankle) / max(0.1, (z_pelvis + 0.07 - z_ankle)), 0.0, 1.0) * 0.46)
        bm_sl.to_mesh(slacks.data); bm_sl.free()
        slacks.data.materials.clear(); slacks.data.materials.append(g_mat)
        decimate_clean(slacks, 0.42)

        if body:
            mw_bd = body.matrix_world
            bm_bd = bmesh.new(); bm_bd.from_mesh(body.data)
            td_b = [f for f in bm_bd.faces if (mw_bd @ f.calc_center_median()).z < z_pelvis + 0.04]
            if td_b: bmesh.ops.delete(bm_bd, geom=td_b, context="FACES")
            bm_bd.to_mesh(body.data); bm_bd.free()
        build_keiko_v8_blazer_and_blouse(arm, slacks, g_mat)

    elif cid == "negro" and suit:
        if body:
            mw_b = body.matrix_world; inv_rb = mw_b.inverted().to_3x3()
            bm_b = bmesh.new(); bm_b.from_mesh(body.data); bm_b.normal_update()
            td_col = [f for f in bm_b.faces if (mw_b @ f.calc_center_median()).z < z_neck - 0.035 and abs((mw_b @ f.calc_center_median()).x) < x_sh * 0.85]
            if td_col: bmesh.ops.delete(bm_b, geom=td_col, context="FACES")
            bm_b.normal_update()
            for v in bm_b.verts:
                wp = mw_b @ v.co
                # Sculpted athletic bicep/tricep & forearm brachioradialis fullness!
                if x_sh + 0.01 < abs(wp.x) < x_el - 0.015 and wp.z > z_pelvis + 0.25:
                    wn = (mw_b.to_3x3() @ v.normal).normalized()
                    t_bic = math.sin(np.clip((abs(wp.x) - x_sh) / max(0.05, (x_el - x_sh)), 0.0, 1.0) * math.pi)
                    v.co += inv_rb @ (wn * (0.0085 * t_bic))
                elif x_el + 0.01 < abs(wp.x) < x_hand - 0.05:
                    wn = (mw_b.to_3x3() @ v.normal).normalized()
                    t_fa = math.sin(np.clip((abs(wp.x) - x_el) / max(0.05, (x_hand - x_el)), 0.0, 1.0) * math.pi)
                    v.co += inv_rb @ (wn * (0.0045 * t_fa))
            bm_b.to_mesh(body.data); bm_b.free()

        mw = suit.matrix_world; inv_r = mw.inverted().to_3x3()
        bm = bmesh.new(); bm.from_mesh(suit.data); bm.normal_update()
        for v in bm.verts:
            wp = mw @ v.co; wn = (mw.to_3x3() @ v.normal).normalized()
            if wp.z > z_neck - 0.09 and abs(wp.x) < x_sh:
                v.co += inv_r @ (wn * 0.011)
            elif z_knee + 0.03 <= wp.z <= z_pelvis + 0.02:
                v.co += inv_r @ (wn * 0.012)
            elif z_ankle + 0.13 < wp.z < z_knee - 0.02:
                # Deeper athletic gastrocnemius calf fullness!
                calf_bump = 0.0085 if wp.y > 0.0 else -0.003
                v.co += inv_r @ (wn * calf_bump)
            elif wp.z < z_knee + 0.02:
                v.co -= inv_r @ (wn * 0.007)
        bm.normal_update()
        uv_l = bm.loops.layers.uv.verify()
        for f in bm.faces:
            fc = mw @ f.calc_center_median()
            for lp in f.loops:
                wp = mw @ lp.vert.co
                if fc.z >= z_pelvis + 0.01:
                    if abs(fc.x) > x_sh - 0.005:
                        t_sl = np.clip((abs(wp.x) - x_sh) / max(0.05, (x_bicep - x_sh)), 0.0, 1.0)
                        u = 0.008 + 0.068 * np.clip((wp.y + 0.12) / 0.24, 0.0, 1.0)
                        v = 0.66 - t_sl * 0.14
                    else:
                        v = 0.515 + np.clip((wp.z - (z_pelvis + 0.01)) / max(0.1, (z_neck - (z_pelvis + 0.01))), 0.0, 1.0) * 0.465
                        u = (0.28 + np.clip(wp.x / (x_sh * 1.14), -1.0, 1.0) * 0.19) if fc.y <= 0.01 else (0.72 - np.clip(wp.x / (x_sh * 1.14), -1.0, 1.0) * 0.19)
                    lp[uv_l].uv = (float(u), float(v))
                else:
                    u = 0.25 + np.clip(wp.x / 0.22, -1.0, 1.0) * 0.23
                    v = 0.010 + np.clip((wp.z - z_ankle) / max(0.1, (z_pelvis + 0.01 - z_ankle)), 0.0, 1.0) * 0.485
                    lp[uv_l].uv = (float(u), float(v))
        bm.to_mesh(suit.data); bm.free()
        suit.data.materials.clear(); suit.data.materials.append(g_mat)
        apply_subsurf_clean(suit, levels=1)
        decimate_clean(suit, 0.52)

    elif cid in ("alan", "papa", "pnp_female") and suit:
        if cid == "alan":
            dress_suit_generic(cid, suit, arm, g_mat, torso_off=0.016, leg_off=0.006, sleeve_off=0.008)
            build_alan_accessories(arm, suit, body, g_mat); paint_head_hair(arm, body, (0.010, 0.009, 0.010), "Alan_PaintedHair")
        elif cid == "papa":
            dress_suit_generic(cid, suit, arm, g_mat, torso_off=0.012, leg_off=0.020, sleeve_off=0.010)
            build_papa_accessories(arm, suit, body, g_mat); paint_head_hair(arm, body, (0.10, 0.098, 0.092), "Papa_PaintedHair")
        else:
            dress_suit_generic(cid, suit, arm, g_mat, torso_off=0.008, leg_off=0.012, sleeve_off=0.006)
            build_pnp_female_accessories(arm, suit, body, g_mat); paint_head_hair(arm, body, (0.004, 0.003, 0.003), "PNPF_PaintedHair")
    elif cid in ("chola", "chino", "pituco") and suit:
        if cid == "chola":
            dress_suit_generic(cid, suit, arm, g_mat, torso_off=0.010, leg_off=-0.004, sleeve_off=0.016)
            build_chola_accessories(arm, suit, body, g_mat)
        elif cid == "chino":
            dress_suit_generic(cid, suit, arm, g_mat, torso_off=0.008, leg_off=0.006, sleeve_off=0.006)
            build_chino_accessories(arm, suit, body, g_mat)
        else:
            dress_suit_generic(cid, suit, arm, g_mat, torso_off=0.004, leg_off=0.002, sleeve_off=0.004)
            build_pituco_accessories(arm, suit, body, g_mat)

    # Hair Upgrade (Keiko layered 3D hair strands + Negro sculpted bumpy Afro curls!)
    if hair:
        mw_h = hair.matrix_world; inv_h = mw_h.inverted()
        bm_h = bmesh.new(); bm_h.from_mesh(hair.data)
        if cid == "cholo":
            hc_b = arm.matrix_world @ arm.data.bones["head"].head_local
            z_crown_b = max((body.matrix_world @ v.co).z for v in body.data.vertices)
            z_beanie = z_crown_b - 0.090
            for v in bm_h.verts:
                wp = mw_h @ v.co
                if wp.z > z_beanie:
                    ctr = Vector((hc_b.x, hc_b.y + 0.01, wp.z))
                    new_wp = ctr + (wp - ctr) * 0.74
                    new_wp.z = min(new_wp.z, z_crown_b - 0.018)
                    v.co = inv_h @ new_wp
        elif cid == "keiko":
            z_cut = z_neck - 0.165
            td_h = [f for f in bm_h.faces if (mw_h @ f.calc_center_median()).z < z_cut]
            if td_h: bmesh.ops.delete(bm_h, geom=td_h, context="FACES")
            for v in bm_h.verts:
                wp = mw_h @ v.co
                if wp.z < z_neck + 0.068:
                    t_drop = np.clip((z_neck + 0.068 - wp.z) / 0.22, 0.0, 1.0)
                    if wp.y > -0.01: wp.y += 0.032 * t_drop
                    else:
                        wp.x += (0.016 if wp.x >= 0 else -0.016) * t_drop
                        wp.y -= 0.012 * t_drop
                    v.co = inv_h @ wp
        elif cid in ("chino", "pituco"):
            td_h2 = [f for f in bm_h.faces if (mw_h @ f.calc_center_median()).z < z_neck + 0.135]
            if td_h2: bmesh.ops.delete(bm_h, geom=td_h2, context="FACES")
            hc_h = arm.matrix_world @ arm.data.bones["head"].head_local + Vector((0.0, 0.01, 0.07))
            for v in bm_h.verts:
                wp = mw_h @ v.co
                v.co = inv_h @ (hc_h + (wp - hc_h) * 0.97)
        elif cid == "negro":
            # Sculpt FULLER, natural multi-lobe bumpy Afro silhouette breakup (NOT a smooth dark sponge!)
            hc_n = arm.matrix_world @ arm.data.bones["head"].head_local + Vector((0.0, 0.01, 0.096))
            td_n = [f for f in bm_h.faces if (mw_h @ f.calc_center_median()).z < z_neck + 0.095]
            if td_n: bmesh.ops.delete(bm_h, geom=td_n, context="FACES")
            for v in bm_h.verts:
                wp = mw_h @ v.co
                d = wp - hc_n
                if d.length > 0.05:
                    dn = d.normalized()
                    # Natural rounded-crown fuller Afro silhouette + organic curl-cluster bumps!
                    bump = 0.0105 * math.sin(wp.x * 92.0 + wp.y * 84.0) * math.cos(wp.z * 96.0) + 0.004*math.sin(wp.x*170.0)*math.sin(wp.y*160.0)  # V8.1 lobe  # V8 Afro lobe breakup
                    crown_lift = 0.006 * max(0.0, dn.z)  # V8.3 taper boxy crown
                    target_r = min(0.138 + crown_lift, d.length + 0.008 + crown_lift * 0.5) + bump
                    dn2 = Vector((dn.x*0.90, dn.y*0.92, dn.z)).normalized() if dn.z>0.45 else dn  # V8.3 round top corners
                    v.co = inv_h @ (hc_n + dn2 * target_r)
        uv_h = bm_h.loops.layers.uv.verify()
        for f in bm_h.faces:
            for lp in f.loops:
                wp = mw_h @ lp.vert.co
                if cid == "cholo":
                    lp[uv_h].uv = (0.51, 0.265)
                elif cid == "chino":
                    lp[uv_h].uv = (0.85, 0.40)
                elif cid == "pituco":
                    lp[uv_h].uv = (0.94, 0.40)
                elif cid == "alan":
                    lp[uv_h].uv = (0.65, 0.40)
                elif cid in ("papa", "pnp_female"):
                    lp[uv_h].uv = (0.85, 0.40)
                elif cid == "keiko":
                    lp[uv_h].uv = (np.clip((wp.x + 0.16) / 0.32, 0.0, 1.0), np.clip((wp.z - (z_neck - 0.18)) / 0.42, 0.0, 1.0))
                else:
                    lp[uv_h].uv = (0.78 + 0.18 * np.clip((wp.x + 0.18) / 0.36, 0.0, 1.0), 0.28 + 0.19 * np.clip((wp.z - (z_neck - 0.18)) / 0.42, 0.0, 1.0))
        bm_h.to_mesh(hair.data); bm_h.free()
        hair.data.materials.clear()
        if cid == "keiko":
            hmat = make_keiko_strand_hair_material()
            hair.data.materials.append(hmat)
            decimate_clean(hair, 0.34)
            add_keiko_layered_hair_locks(arm, hair, hmat)
        else:
            hair.data.materials.append(g_mat)
            decimate_clean(hair, {"cholo":0.35,"negro":0.92,"chino":0.55,"pituco":0.55}.get(cid, 0.7))

    # Footwear (Full Source Hero detail!)
    if shoes:
        mw_s = shoes.matrix_world
        pts_s = [mw_s @ v.co for v in shoes.data.vertices]
        z0_s, z1_s = min(p.z for p in pts_s), max(p.z for p in pts_s)
        y0_s, y1_s = min(p.y for p in pts_s), max(p.y for p in pts_s)
        bm_s = bmesh.new(); bm_s.from_mesh(shoes.data)
        if cid == "cholo":
            inv_rs = mw_s.inverted().to_3x3(); bm_s.normal_update()
            for v in bm_s.verts:
                wp = mw_s @ v.co
                if wp.z < z0_s + 0.048:
                    wn = (mw_s.to_3x3() @ v.normal).normalized()
                    v.co += inv_rs @ (Vector((wn.x, wn.y, 0.0)) * 0.006)
        uv_s = bm_s.loops.layers.uv.verify()
        for f in bm_s.faces:
            for lp in f.loops:
                wp = mw_s @ lp.vert.co
                lp[uv_s].uv = (float(0.52 + 0.46 * np.clip((wp.y - y0_s) / max(0.05, y1_s - y0_s), 0.0, 1.0)),
                               float(0.01 + 0.22 * np.clip((wp.z - z0_s) / max(0.04, z1_s - z0_s), 0.0, 1.0)))
        bm_s.to_mesh(shoes.data); bm_s.free()
        shoes.data.materials.clear(); shoes.data.materials.append(g_mat)
        decimate_clean(shoes, 0.58)

    # Verify LOD0 strictly inside 7,500–11,000 tris!
    if cid in ("alan", "papa", "pnp_female"):
        for o in list(bpy.data.objects):
            if o.type == "MESH" and any(k in o.name.lower() for k in ("hair", "short", "long", "ponytail", "bun0", "afro", "mohawk")) and "PaintedHair" not in o.name and o.name not in ("PNPF_HairBun",):
                print("DELETE BASE HAIR", o.name)
                bpy.data.objects.remove(o, do_unlink=True)
    with open(os.path.join(WORK_DIR, f"objects_{cid}.txt"), "w") as _f:
        for o in bpy.data.objects:
            _f.write(f"{o.type} {o.name} mats={[m.name if m else None for m in o.data.materials] if o.type=='MESH' else ''}\n")
    hero_meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in hero_meshes:
        for p in o.data.polygons: p.use_smooth = True
    lod0_tris = count_tris(hero_meshes)
    if lod0_tris < 7600 and suit is not None:
        apply_subsurf_clean(suit, levels=1)
        lod0_tris = count_tris(hero_meshes)
    for _guard in range(3):
        if lod0_tris <= 10850:
            break
        r_h = 10200.0 / float(lod0_tris)
        for o in hero_meshes:
            nm = o.name.lower()
            if o == body or "low-poly" in nm or "eyebrow" in nm or "hairlocks" in nm:
                continue
            if sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) > 300:
                decimate_clean(o, max(0.50, r_h))
        lod0_tris = count_tris(hero_meshes)

    col_lod0 = bpy.data.collections.new("LOD0_Hero")
    bpy.context.scene.collection.children.link(col_lod0)
    for o in hero_meshes:
        for old_c in list(o.users_collection): old_c.objects.unlink(o)
        col_lod0.objects.link(o)

    col_lod1, lod1_meshes, lod1_tris = build_lod_tier(arm, hero_meshes, "LOD1_Mid", 3800, 4950, override_mat=None)
    col_lod2, lod2_meshes, lod2_tris = build_lod_tier(arm, hero_meshes, "LOD2_Potato", 1600, 2150, override_mat=pot_mat)
    for o in lod1_meshes + lod2_meshes:
        o.hide_viewport = True; o.hide_render = True

    n_bones = len(arm.data.bones)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS_DIR, f"{cid}.blend"))
    export_lod_set(arm, hero_meshes, os.path.join(MODELS_DIR, f"{cid}"))
    export_lod_set(arm, lod1_meshes, os.path.join(MODELS_DIR, f"{cid}_LOD1"))
    export_lod_set(arm, lod2_meshes, os.path.join(MODELS_DIR, f"{cid}_LOD2_Potato"))

    for o in lod1_meshes + lod2_meshes:
        o.hide_viewport = True; o.hide_render = True
    for o in hero_meshes:
        o.hide_viewport = False; o.hide_render = False

    render_v8_views(cid, arm, H)
    st = {"lod0": lod0_tris, "lod1": lod1_tris, "lod2": lod2_tris, "bones": n_bones, "height_m": H}
    print(f"V8 {cid}: LOD0={lod0_tris} LOD1={lod1_tris} LOD2={lod2_tris} bones={n_bones} H={H:.2f}m")
    return st


# ---------------------------------------------------------------------------
# HIGH-DETAIL DARK GUNMETAL + OILED WOOD-GRAIN AKM-65 MESH!
# ---------------------------------------------------------------------------
def build_v8_akm65_mesh():
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()

    def add_box(loc, sz, rot_deg=(0, 0, 0), mat_idx=0):
        m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((sz[0], sz[1], sz[2], 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            f.material_index = mat_idx
            for lp in f.loops:
                lp[uv_l].uv = ((lp.vert.co.y + 0.5) * 1.4, (lp.vert.co.z + 0.2) * 2.5)

    def add_cyl(p0, p1, r0, r1=None, segs=12, mat_idx=0):
        if r1 is None: r1 = r0
        d = Vector(p1) - Vector(p0); mid = (Vector(p0) + Vector(p1)) * 0.5
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=d.length, matrix=Matrix.Translation(mid) @ rot)
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            f.material_index = mat_idx

    # Origin (0,0,0) = exact right-hand pistol-grip palm center; muzzle points along -Y!
    add_box((0.0,  0.000, -0.012), (0.027, 0.042, 0.106), (-18, 0, 0), mat_idx=1)  # slanted pistol grip
    add_box((0.0, -0.048,  0.022), (0.014, 0.056, 0.005), (0, 0, 0), mat_idx=0)    # trigger guard
    add_box((0.0, -0.045,  0.042), (0.006, 0.008, 0.028), (18, 0, 0), mat_idx=0)   # trigger
    add_box((0.0, -0.080,  0.072), (0.036, 0.255, 0.058), (0, 0, 0), mat_idx=0)    # stamped receiver
    add_box((0.0, -0.055,  0.106), (0.030, 0.205, 0.022), (0, 0, 0), mat_idx=0)    # ribbed dust cover
    add_box((0.0, -0.175,  0.112), (0.024, 0.042, 0.018), (0, 0, 0), mat_idx=0)    # rear sight block
    add_box((-0.025, -0.105, 0.088), (0.024, 0.012, 0.010), (0, 0, 0), mat_idx=0)  # charging handle
    add_box((0.0,  0.155,  0.042), (0.034, 0.235, 0.082), (10, 0, 0), mat_idx=1)   # walnut buttstock (tucks into shoulder!)
    add_box((0.0,  0.270,  0.020), (0.035, 0.012, 0.098), (8, 0, 0), mat_idx=0)    # steel buttplate
    add_box((0.0, -0.285,  0.068), (0.038, 0.165, 0.046), (0, 0, 0), mat_idx=1)    # lower walnut handguard
    add_box((0.0, -0.280,  0.096), (0.030, 0.145, 0.024), (0, 0, 0), mat_idx=1)    # upper walnut handguard
    add_cyl((0.0, -0.205, 0.100), (0.0, -0.435, 0.100), 0.009, 0.009, 10, mat_idx=0)
    add_box((0.0, -0.438, 0.088), (0.020, 0.026, 0.034), (24, 0, 0), mat_idx=0)
    add_cyl((0.0, -0.205, 0.074), (0.0, -0.590, 0.074), 0.0095, 0.0085, 12, mat_idx=0)
    add_cyl((0.0, -0.365, 0.058), (0.0, -0.545, 0.058), 0.0035, 0.0035, 8, mat_idx=0)
    add_box((0.0, -0.548, 0.102), (0.016, 0.020, 0.052), (0, 0, 0), mat_idx=0)
    add_cyl((0.0, -0.590, 0.074), (0.0, -0.618, 0.074), 0.010, 0.011, 10, mat_idx=0)

    mag_pts = [(0.0, -0.140, 0.044, 0.0), (0.0, -0.146, -0.008, 8.0), (0.0, -0.160, -0.062, 18.0), (0.0, -0.184, -0.114, 28.0), (0.0, -0.216, -0.160, 38.0)]
    mag_rings = []
    for mx, my, mz, pitch_d in mag_pts:
        pr = math.radians(pitch_d); cp, sp = math.cos(pr), math.sin(pr); hx, hy = 0.013, 0.028
        mag_rings.append([
            bm.verts.new(Vector((mx - hx, my - hy * cp, mz - hy * sp))),
            bm.verts.new(Vector((mx + hx, my - hy * cp, mz - hy * sp))),
            bm.verts.new(Vector((mx + hx, my + hy * cp, mz + hy * sp))),
            bm.verts.new(Vector((mx - hx, my + hy * cp, mz + hy * sp))),
        ])
    for ri in range(len(mag_rings) - 1):
        r0, r1 = mag_rings[ri], mag_rings[ri + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])).material_index = 2
    bm.faces.new((mag_rings[-1][0], mag_rings[-1][1], mag_rings[-1][2], mag_rings[-1][3])).material_index = 2

    m = bpy.data.meshes.new("AKM65_V8_Mesh"); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new("AKM65_V8_Prop", m)

    # Procedural brushed dark gunmetal + rich striped oiled AKM laminate wood grain!
    mat_m = bpy.data.materials.new("AKM_DarkSteel"); mat_m.use_nodes = True
    bs = mat_m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.032, 0.036, 0.042, 1.0)
    bs.inputs["Roughness"].default_value = 0.30; bs.inputs["Metallic"].default_value = 0.90

    # Generate 256x256 oiled walnut wood-grain texture!
    yy, xx = np.mgrid[0:256, 0:256].astype(np.float32)
    grain = np.sin(yy * 0.45 + np.sin(xx * 0.06) * 4.0) * 0.5 + 0.5
    w_img = np.zeros((256, 256, 4), dtype=np.uint8); w_img[:, :, 3] = 255
    w_img[:, :, 0] = np.clip(62 + grain * 48, 0, 255).astype(np.uint8)
    w_img[:, :, 1] = np.clip(22 + grain * 20, 0, 255).astype(np.uint8)
    w_img[:, :, 2] = np.clip(8  + grain * 8,  0, 255).astype(np.uint8)
    pw = os.path.join(TEX_DIR, "akm_walnut_grain.png"); save_rgba_png(pw, w_img)
    mat_w = bpy.data.materials.new("AKM_WalnutGrain"); mat_w.use_nodes = True
    ntw = mat_w.node_tree; bsw = ntw.nodes["Principled BSDF"]
    iw = bpy.data.images.load(pw, check_existing=True); iw.pack()
    tw = ntw.nodes.new("ShaderNodeTexImage"); tw.image = iw
    ntw.links.new(tw.outputs["Color"], bsw.inputs["Base Color"])
    bsw.inputs["Roughness"].default_value = 0.42

    mat_g = bpy.data.materials.new("AKM_MagSteel"); mat_g.use_nodes = True
    bg = mat_g.node_tree.nodes["Principled BSDF"]
    bg.inputs["Base Color"].default_value = (0.045, 0.042, 0.044, 1.0)
    bg.inputs["Roughness"].default_value = 0.36; bg.inputs["Metallic"].default_value = 0.78

    m.materials.append(mat_m); m.materials.append(mat_w); m.materials.append(mat_g)
    bpy.context.collection.objects.link(o)
    return o


def aim_chain_world(arm_obj, bone_targets: list, pelvis_yaw_deg=0.0, pelvis_pitch_deg=0.0, pelvis_z_off=0.0, curl_fingers=False):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0); pb.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    pb_p = arm_obj.pose.bones["pelvis"]
    w_rot = Euler((math.radians(pelvis_pitch_deg), 0.0, math.radians(pelvis_yaw_deg)), "XYZ").to_matrix()
    rest_m = (arm_obj.matrix_world.to_3x3() @ pb_p.bone.matrix_local.to_3x3()).normalized()
    pb_p.rotation_quaternion = (rest_m.inverted() @ w_rot @ rest_m).to_quaternion()
    pb_p.location = rest_m.inverted() @ Vector((0.0, 0.0, pelvis_z_off))
    bpy.context.view_layer.update()

    for bname, target_dir in bone_targets:
        if bname not in arm_obj.pose.bones: continue
        pb = arm_obj.pose.bones[bname]
        cur_w = (arm_obj.matrix_world.to_3x3() @ pb.matrix.to_3x3()).normalized()
        cur_dir = (cur_w @ Vector((0.0, 1.0, 0.0))).normalized()
        tgt = Vector(target_dir).normalized()
        dq_w = cur_dir.rotation_difference(tgt)
        m_loc = cur_w.inverted() @ dq_w.to_matrix() @ cur_w
        pb.rotation_quaternion = (pb.rotation_quaternion.to_matrix() @ m_loc).to_quaternion()
        bpy.context.view_layer.update()

    if curl_fingers:
        for side in ("r", "l"):
            for fname, angs in [
                ("index",  (34, 48, 38) if side == "r" else (64, 68, 50)),
                ("middle", (72, 78, 56)), ("ring", (76, 80, 58)), ("pinky", (78, 80, 58)), ("thumb", (44, 36, 28)),
            ]:
                for seg_i, deg in enumerate(angs, start=1):
                    bn = f"{fname}_0{seg_i}_{side}"
                    if bn in arm_obj.pose.bones:
                        pb = arm_obj.pose.bones[bn]; pb.rotation_mode = "XYZ"
                        if fname == "thumb":
                            pb.rotation_euler = (math.radians(deg * 0.6), math.radians(deg * (0.5 if side == "r" else -0.5)), math.radians(deg * (0.4 if side == "r" else -0.4)))
                        else:
                            pb.rotation_euler = (math.radians(deg), 0.0, 0.0)
        bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")


def render_v8_views(cid: str, arm_obj, H: float):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0  # V8.1

    world = bpy.data.worlds.new("V8SourceStudio"); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.12, 0.15, 0.19, 1.0); bg.inputs["Strength"].default_value = 0.52

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.9, depth=0.02, location=(0, 0, -0.01))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("StudioFloor"); fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.17, 0.20, 0.24, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.86
    floor.data.materials.append(fmat)

    def add_light(lname, loc, rot_deg, energy, color, size=0.8):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.energy = energy; ld.color = color; ld.size = size
        lo = bpy.data.objects.new(lname, ld); lo.location = loc; lo.rotation_euler = [math.radians(a) for a in rot_deg]
        bpy.context.collection.objects.link(lo)

    # Crisp directional HL2 / CS:Source raking key + cool fill + warm rim so ALL 2048 normal folds pop!
    add_light("Key",  (-2.2, -1.6, 2.3), (56, 0, -52), 262, (1.0, 0.95, 0.89), 0.75)
    add_light("Fill", ( 2.0, -1.7, 1.5), (74, 0,  46),  68, (0.78, 0.88, 1.0), 1.90)
    add_light("Rim",  ( 0.6,  2.1, 2.2), (124, 0, 164), 158, (0.98, 0.96, 1.0), 1.10)

    cam_d = bpy.data.cameras.new("Cam"); cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o); scene.camera = cam_o
    scene.render.resolution_x = 640; scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"

    def aim(loc, tgt, lens=50.0):
        cam_o.location = Vector(loc); cam_d.lens = lens
        cam_o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    aim((0.0, -3.05, H * 0.53), (0.0, 0.0, H * 0.51), 50.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, f"{cid}_pc6_front.png")
    bpy.ops.render.render(write_still=True)

    aim((0.0, 3.05, H * 0.53), (0.0, 0.0, H * 0.51), 50.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, f"{cid}_pc6_back.png")
    bpy.ops.render.render(write_still=True)

    aim((0.15, -1.02, H * 0.875), (0.0, 0.0, H * 0.858), 72.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, f"{cid}_pc6_face_qa.png")
    bpy.ops.render.render(write_still=True)

    # POSED PROOF A: TRUE SHOULDER-TUCKED CS:SOURCE AKM-65 AIM (Buttstock seated in right shoulder pocket + cheek weld down barrel!)
    # Torso bladed +34 deg (left shoulder forward, right shoulder back), aiming forward-left toward (-0.18, -0.98, 0.02)!
    rifle_targets = [
        ("spine_01",   ( 0.02, -0.10,  0.99)),
        ("spine_02",   ( 0.04, -0.12,  0.99)),
        ("spine_03",   ( 0.04, -0.10,  0.99)),
        # Cheek weld: tilt head slightly right & forward to look right down the AKM sights!
        ("neck_01",    (-0.24, -0.26,  0.93)),
        ("head",       (-0.34, -0.30,  0.89)),  # V8.3 cheek weld tilt down/right
        # Right firing arm tucked tight: elbow down-back, hand_r right in front of right pectoral/collarbone!
        ("clavicle_r", (-0.88,  0.34,  0.10)),
        ("upperarm_r", (-0.28, -0.22, -0.93)),  # V8 elbow tucked down
        ("lowerarm_r", ( 0.22, -0.84,  0.48)),
        ("hand_r",     (-0.12, -0.96,  0.22)),
        # Left support arm extended forward cradling wooden forend along the exact sightline!
        ("clavicle_l", ( 0.82, -0.52,  0.06)),
        ("upperarm_l", (-0.08, -0.82, -0.56)),
        ("lowerarm_l", (-0.42, -0.82,  0.38)),
        ("hand_l",     (-0.22, -0.94,  0.24)),
        # Solid combat firing stance legs
        ("thigh_l",    ( 0.10, -0.44, -0.89)),
        ("calf_l",     ( 0.04,  0.08, -0.99)),
        ("foot_l",     ( 0.05, -0.98, -0.14)),
        ("thigh_r",    (-0.16,  0.32, -0.93)),
        ("calf_r",     (-0.08,  0.44, -0.89)),
        ("foot_r",     (-0.32, -0.92, -0.18)),
    ]
    aim_chain_world(arm_obj, rifle_targets, pelvis_yaw_deg=-36.0, pelvis_pitch_deg=6.0, pelvis_z_off=-0.05, curl_fingers=True)
    rifle = build_v8_akm65_mesh()
    # Compute exact line from RIGHT SHOULDER POCKET -> LEFT HAND FOREND so buttstock sits IN the right shoulder!
    sh_r   = arm_obj.matrix_world @ arm_obj.pose.bones["upperarm_r"].head
    palm_r = arm_obj.matrix_world @ arm_obj.pose.bones["middle_01_r"].head
    palm_l = arm_obj.matrix_world @ arm_obj.pose.bones["middle_01_l"].head
    # Shoulder pocket target is slightly inward & slightly below shoulder head
    pocket_r = sh_r + Vector((0.045, 0.035, -0.020))  # V8.3 Gemini deltoid pocket +back/out  # V8.1 stock in pocket  # V8 stock deeper in shoulder pocket
    aim_dir = (palm_l - pocket_r).normalized()
    # Place AKM pistol grip (local 0,0,0) directly along the shoulder-to-forend axis right at palm_r depth,
    # guaranteeing buttstock (local +Y=0.27) tucks right into pocket_r AND forend (local -Y=0.28) rests in palm_l!
    rifle.location = pocket_r + aim_dir * 0.248 + Vector((0.0, 0.0, -0.010))  # V8.1 buttstock contact  # V8 grip at palm, buttstock contact
    rifle.rotation_euler = aim_dir.to_track_quat("-Y", "Z").to_euler()
    bpy.context.view_layer.update()

    # Heroic CS:Source 3/4 combat camera showing shoulder-tucked stock, cheek weld, both curled hands & barrel!
    aim((-1.75, -2.15, H * 0.60), (-0.06, -0.16, H * 0.54), 52.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, f"{cid}_pc6_rifle.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(rifle, do_unlink=True)

    # POSED PROOF B: Dynamic Mid-Run Stride
    run_targets = [
        ("spine_01",   ( 0.00, -0.18,  0.98)), ("spine_02", (0.00, -0.20, 0.98)),
        ("spine_03",   ( 0.00, -0.16,  0.98)), ("head",     (0.00,  0.04, 1.00)),
        ("clavicle_l", ( 0.94, -0.25, -0.05)), ("upperarm_l", ( 0.22, -0.62, -0.75)), ("lowerarm_l", (-0.18, -0.82,  0.54)),
        ("clavicle_r", (-0.94,  0.20, -0.05)), ("upperarm_r", (-0.22,  0.65, -0.72)), ("lowerarm_r", ( 0.05, -0.58, -0.80)),
        ("thigh_r",    (-0.06, -0.68, -0.73)), ("calf_r", (-0.04,  0.22, -0.97)), ("foot_r", (0.00, -0.96, -0.28)),
        ("thigh_l",    ( 0.06,  0.52, -0.85)), ("calf_l", ( 0.04,  0.90, -0.42)), ("foot_l", (0.00,  0.30, -0.95)),
    ]
    aim_chain_world(arm_obj, run_targets, pelvis_yaw_deg=12.0, pelvis_pitch_deg=9.0, pelvis_z_off=-0.06, curl_fingers=False)
    aim((1.95, -2.25, H * 0.54), (0.0, 0.0, H * 0.50), 50.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, f"{cid}_pc6_run.png")
    bpy.ops.render.render(write_still=True)


def load_img_u8(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    arr = np.flipud(np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4)))
    return np.clip(arr * 255.0, 0, 255).astype(np.uint8)


def resize_u8(arr, out_h, out_w):
    ih, iw = arr.shape[:2]
    return arr[np.ix_(np.linspace(0, ih - 1, out_h).astype(np.int32), np.linspace(0, iw - 1, out_w).astype(np.int32))]


# ---------------------------------------------------------------------------
# PC6 NEW CHARACTERS: chola / chino / pituco (V8.4: duplicate+offset clothing,
# flat tapered ribbons, no floating cones/domes/noodle hair)
# ---------------------------------------------------------------------------
def dress_suit_generic(cid, suit, arm, g_mat, torso_off, leg_off, sleeve_off):
    mw = suit.matrix_world; inv_r = mw.inverted().to_3x3()
    z_pelvis = (arm.matrix_world @ arm.data.bones["pelvis"].head_local).z
    z_neck = (arm.matrix_world @ arm.data.bones["neck_01"].head_local).z
    z_ankle = (arm.matrix_world @ arm.data.bones["calf_l"].tail_local).z
    x_sh = abs((arm.matrix_world @ arm.data.bones["upperarm_l"].head_local).x)
    x_hand = abs((arm.matrix_world @ arm.data.bones["hand_l"].head_local).x)
    bm = bmesh.new(); bm.from_mesh(suit.data); bm.normal_update()
    for v in bm.verts:
        wp = mw @ v.co; wn = (mw.to_3x3() @ v.normal).normalized()
        if wp.z < z_pelvis + 0.04:
            off = leg_off
        elif abs(wp.x) > x_sh:
            off = sleeve_off
        else:
            off = torso_off
            if cid == "chino" and wp.y < -0.05 and wp.z < z_neck - 0.18:
                off += 0.010  # bodega belly under apron
        v.co += inv_r @ (wn * off)
    bm.normal_update()
    for v in bm.verts:
        wp = mw @ v.co
        if abs(wp.x) < x_sh and abs(wp.z - (z_pelvis + 0.035)) < 0.035:
            wp.z = wp.z * 0.45 + (z_pelvis + 0.035) * 0.55
            v.co = mw.inverted() @ wp
    bm.normal_update()
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        fc = mw @ f.calc_center_median()
        for lp in f.loops:
            wp = mw @ lp.vert.co
            if fc.z >= z_pelvis + 0.02:
                if abs(fc.x) > x_sh + 0.02:
                    t_a = np.clip((abs(wp.x) - x_sh) / max(0.05, (x_hand - x_sh)), 0.0, 1.0)
                    ang_a = math.atan2(wp.z - (z_neck - 0.14), -wp.y)
                    u = 0.004 + 0.056 * ((ang_a + math.pi) / (2.0 * math.pi))
                    v = 0.94 - t_a * 0.43
                else:
                    v = 0.515 + np.clip((wp.z - (z_pelvis + 0.02)) / max(0.1, (z_neck - z_pelvis - 0.02)), 0.0, 1.0) * 0.465
                    u = (0.28 + np.clip(wp.x / (x_sh * 1.18), -1.0, 1.0) * 0.19) if fc.y <= 0.01 else (0.72 - np.clip(wp.x / (x_sh * 1.18), -1.0, 1.0) * 0.20)
                lp[uv_l].uv = (float(u), float(v))
            else:
                u = 0.25 + np.clip(wp.x / 0.23, -1.0, 1.0) * 0.23
                v = 0.012 + np.clip((wp.z - z_ankle) / max(0.1, (z_pelvis + 0.02 - z_ankle)), 0.0, 1.0) * 0.482
                lp[uv_l].uv = (float(u), float(v))
    bm.to_mesh(suit.data); bm.free()
    suit.data.materials.clear(); suit.data.materials.append(g_mat)
    for p in suit.data.polygons: p.use_smooth = True


def _head_frame(arm, body):
    mw_b = body.matrix_world
    nc = arm.matrix_world @ arm.data.bones["neck_01"].head_local
    head_pts = [mw_b @ v.co for v in body.data.vertices if (mw_b @ v.co).z > nc.z + 0.05]
    z_crown = max(p.z for p in head_pts)
    x_ctr = 0.5 * (min(p.x for p in head_pts) + max(p.x for p in head_pts))
    y_ctr = 0.5 * (min(p.y for p in head_pts) + max(p.y for p in head_pts))
    y_front = min(p.y for p in head_pts if p.z > nc.z + 0.10)
    return nc, z_crown, x_ctr, y_ctr, y_front


def _box(bm, uv_l, loc, sz, uv, rot_euler=None):
    m = Matrix.Translation(Vector(loc))
    if rot_euler:
        m = m @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    m = m @ Matrix.Diagonal((sz[0], sz[1], sz[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in {f for v in ret["verts"] for f in v.link_faces}:
        for lp in f.loops:
            lp[uv_l].uv = uv
    return ret


def build_chola_accessories(arm, suit, body, mat):
    nc, z_crown, x_ctr, y_ctr, y_front = _head_frame(arm, body)
    z_pelvis = (arm.matrix_world @ arm.data.bones["pelvis"].head_local).z
    z_knee = (arm.matrix_world @ arm.data.bones["thigh_l"].tail_local).z
    objs = []
    # 1. Pollera: wide layered floral skirt loft (waist -> below knee, wavy hem)
    bm = bmesh.new(); bm.loops.layers.uv.verify()
    rings, uvs = [], []
    prof = [(0.075, 0.168, 0.150), (0.02, 0.205, 0.185), (-0.06, 0.255, 0.230),
            (-0.14, 0.300, 0.270), (-0.22, 0.332, 0.298), (-0.30, 0.352, 0.316)]
    for ri, (dz, rx, ry) in enumerate(prof):
        rp, ru = [], []
        for i in range(36):
            phi = 2.0 * math.pi * i / 36.0
            wave = 1.0 + 0.035 * math.sin(phi * 12.0 + ri * 0.7)
            z_w = z_pelvis + dz + (0.012 * math.sin(phi * 12.0) if ri == len(prof) - 1 else 0.0)
            rp.append((math.cos(phi) * rx * wave, math.sin(phi) * ry * wave, z_w))
            ru.append((0.51 + 0.24 * (i / 36.0), 0.49 - 0.23 * (ri / float(len(prof) - 1))))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    # inner ruffle layer peeking below hem
    rings2, uvs2 = [], []
    for ri, (dz, rx, ry) in enumerate([(-0.26, 0.318, 0.286), (-0.345, 0.336, 0.302)]):
        rp, ru = [], []
        for i in range(36):
            phi = 2.0 * math.pi * i / 36.0
            rp.append((math.cos(phi) * rx, math.sin(phi) * ry, z_pelvis + dz + 0.010 * math.sin(phi * 12.0 + 0.5)))
            ru.append((0.51 + 0.24 * (i / 36.0), 0.30 - 0.04 * ri))
        rings2.append(rp); uvs2.append(ru)
    add_loft(bm, rings2, uvs2, close_loop=True, cap_bottom=False, cap_top=False)
    objs.append(create_accessory_in_arm_space("Chola_Pollera", bm, mat, arm, ref_mesh_for_weights=suit))
    # 2. Manta shawl: triangular floral drape, points front/back, fringe
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    rings, uvs = [], []
    for ri, (dz, rx, ry, dip) in enumerate([(0.030, 0.088, 0.084, 0.0), (-0.045, 0.168, 0.150, 0.03),
                                            (-0.115, 0.222, 0.200, 0.10), (-0.175, 0.238, 0.218, 0.20)]):
        rp, ru = [], []
        for i in range(36):
            phi = 2.0 * math.pi * i / 36.0
            z_w = nc.z + dz - dip * abs(math.sin(phi))
            rp.append((math.cos(phi) * rx, nc.y - 0.005 + math.sin(phi) * ry, z_w))
            ru.append((0.51 + 0.24 * (i / 36.0), 0.49 - 0.20 * (ri / 3.0)))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=False)
    for i in range(28):
        phi = 2.0 * math.pi * i / 28.0
        fx, fy = math.cos(phi) * 0.238, nc.y - 0.005 + math.sin(phi) * 0.218
        fz = nc.z - 0.175 - 0.20 * abs(math.sin(phi))
        _box(bm, uv_l, (fx, fy, fz - 0.022), (0.006, 0.006, 0.042), (0.53, 0.28))
    objs.append(create_accessory_in_arm_space("Chola_Manta", bm, mat, arm, ref_mesh_for_weights=suit))
    # 3. Montera bowler: flat brim + dome crown + red band + pom + back ribbons
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    z_brim = z_crown - 0.055
    rings, uvs = [], []
    for dz, rx, ry, vv in [(-0.004, 0.163, 0.163, 0.335), (0.004, 0.163, 0.163, 0.345),
                           (0.010, 0.108, 0.112, 0.385), (0.038, 0.106, 0.110, 0.405),
                           (0.075, 0.100, 0.104, 0.440), (0.105, 0.082, 0.086, 0.470),
                           (0.122, 0.045, 0.048, 0.488)]:
        rp, ru = [], []
        for i in range(28):
            phi = 2.0 * math.pi * i / 28.0
            rp.append((x_ctr + math.cos(phi) * rx, y_ctr + 0.008 + math.sin(phi) * ry, z_brim + dz))
            ru.append((0.77 + 0.10 * (i / 28.0), vv))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.021,
          matrix=Matrix.Translation(Vector((x_ctr + 0.112, y_ctr - 0.01, z_brim + 0.030))))
    for f in {f for v in ret["verts"] for f in v.link_faces}:
        for lp in f.loops: lp[uv_l].uv = (0.82, 0.385)
    for sgn in (-1.0, 1.0):  # flat tapered back ribbons
        _box(bm, uv_l, (x_ctr + sgn * 0.045, y_ctr + 0.135, z_brim - 0.075), (0.034, 0.005, 0.150),
             (0.82, 0.385), rot_euler=(math.radians(10.0), 0, math.radians(sgn * 8.0)))
    objs.append(create_accessory_in_arm_space("Chola_Montera", bm, mat, arm, fixed_bone="head"))
    # 4. Hair cap + twin flat tapered braids to waist + gold hoops
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    rings, uvs = [], []
    for ri_c, (dz, rx, ry) in enumerate([(-0.105, 0.094, 0.100), (-0.04, 0.098, 0.104), (0.02, 0.092, 0.098), (0.07, 0.070, 0.076)]):
        rp, ru = [], []
        for i in range(24):
            phi = 2.0 * math.pi * i / 24.0
            front_raise = 0.055 * max(0.0, -math.sin(phi)) ** 2 if ri_c == 0 else 0.0
            rp.append((x_ctr + math.cos(phi) * rx, y_ctr + 0.010 + math.sin(phi) * ry, z_crown + dz + front_raise))
            ru.append((0.89 + 0.10 * (i / 24.0), 0.40))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    for sgn in (-1.0, 1.0):
        sr_p, sr_u = [], []
        p0 = Vector((x_ctr + sgn * 0.082, y_ctr - 0.045, z_crown - 0.10))
        p1 = Vector((sgn * 0.105, nc.y - 0.115, nc.z - 0.16))
        p2 = Vector((sgn * 0.095, nc.y - 0.150, z_pelvis + 0.10))
        for k in range(9):
            t = k / 8.0
            pt = ((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + (t ** 2) * p2
            w_cur = 0.0145 * (1.0 - 0.35 * t) * (1.0 + 0.16 * math.sin(t * 22.0))  # braid segments
            th_cur = 0.008 * (1.0 - 0.30 * t)
            rp = [(pt.x - w_cur, pt.y - th_cur, pt.z), (pt.x + w_cur, pt.y - th_cur, pt.z),
                  (pt.x + w_cur, pt.y + th_cur, pt.z), (pt.x - w_cur, pt.y + th_cur, pt.z)]
            sr_p.append(rp); sr_u.append([(0.90, 0.46 - 0.14 * t)] * 4)
        add_loft(bm, sr_p, sr_u, close_loop=True, cap_bottom=True, cap_top=True)
        _box(bm, uv_l, (p2.x, p2.y, p2.z - 0.015), (0.030, 0.020, 0.028), (0.82, 0.385))  # red tie
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.011,
              matrix=Matrix.Translation(Vector((x_ctr + sgn * 0.088, y_ctr - 0.01, nc.z + 0.085))) @ Matrix.Diagonal((0.45, 1.0, 1.25, 1.0)))
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            for lp in f.loops: lp[uv_l].uv = (0.87, 0.465)
    objs.append(create_accessory_in_arm_space("Chola_Braids", bm, mat, arm, ref_mesh_for_weights=body))
    return objs


def build_chino_accessories(arm, suit, body, mat):
    nc, z_crown, x_ctr, y_ctr, y_front = _head_frame(arm, body)
    z_pelvis = (arm.matrix_world @ arm.data.bones["pelvis"].head_local).z
    z_knee = (arm.matrix_world @ arm.data.bones["thigh_l"].tail_local).z
    mw_s = suit.matrix_world
    def front_y(x_q, z_q, offset=0.014):
        pts = [mw_s @ v.co for v in suit.data.vertices
               if abs((mw_s @ v.co).x - x_q) < 0.06 and abs((mw_s @ v.co).z - z_q) < 0.06 and (mw_s @ v.co).y < 0.02]
        return (min(p.y for p in pts) - offset) if pts else (nc.y - 0.16)
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    # Apron: duplicate-offset front panel, chest -> below knee, solid thickness
    stations = [(nc.z - 0.045, 0.128), (nc.z - 0.16, 0.155), (z_pelvis + 0.10, 0.175),
                (z_pelvis - 0.06, 0.182), ((z_pelvis + z_knee) / 2.0, 0.190), (z_knee - 0.03, 0.192)]
    sr_p, sr_u = [], []
    for k, (sz, hw) in enumerate(stations):
        y_c = front_y(0.0, sz, 0.016); y_l = front_y(-hw, sz, 0.010); y_r = front_y(hw, sz, 0.010)
        rp = [(-hw, y_l, sz), (-hw * 0.4, y_c, sz), (hw * 0.4, y_c, sz), (hw, y_r, sz),
              (hw, y_r + 0.008, sz), (-hw, y_l + 0.008, sz)]
        vv = 0.48 - 0.22 * (k / float(len(stations) - 1))
        sr_p.append(rp)
        sr_u.append([(0.525, vv), (0.60, vv), (0.70, vv), (0.775, vv), (0.775, vv), (0.525, vv)])
    add_loft(bm, sr_p, sr_u, close_loop=True, cap_bottom=True, cap_top=True)
    # neck strap + waist ties (flat ribbons)
    for sgn in (-1.0, 1.0):
        _box(bm, uv_l, (sgn * 0.046, nc.y - 0.062, nc.z + 0.004), (0.012, 0.005, 0.100),
             (0.54, 0.475), rot_euler=(math.radians(38.0), 0, math.radians(sgn * -10.0)))
        _box(bm, uv_l, (sgn * 0.185, 0.055, z_pelvis + 0.055), (0.006, 0.150, 0.024),
             (0.54, 0.34), rot_euler=(0, math.radians(sgn * 12.0), 0))
    # pocket panel + pen + keys at waist
    pk_y = front_y(0.07, z_pelvis - 0.02, 0.026)
    _box(bm, uv_l, (0.070, pk_y, z_pelvis - 0.045), (0.115, 0.008, 0.125), (0.65, 0.305))
    _box(bm, uv_l, (0.045, pk_y - 0.008, z_pelvis + 0.015), (0.009, 0.009, 0.075), (0.93, 0.40))
    _box(bm, uv_l, (-0.155, front_y(-0.155, z_pelvis + 0.02, 0.020), z_pelvis - 0.015), (0.026, 0.010, 0.040), (0.94, 0.36))
    _box(bm, uv_l, (-0.155, front_y(-0.155, z_pelvis - 0.05, 0.018), z_pelvis - 0.075), (0.008, 0.006, 0.055), (0.94, 0.465))
    # gold chain V on chest above apron
    for sgn in (-1.0, 1.0):
        _box(bm, uv_l, (sgn * 0.038, nc.y - 0.105, nc.z - 0.055), (0.005, 0.005, 0.105),
             (0.94, 0.465), rot_euler=(math.radians(8.0), 0, math.radians(sgn * 32.0)))
    apron_obj = create_accessory_in_arm_space("Chino_Apron", bm, mat, arm, ref_mesh_for_weights=suit)
    bm_h = bmesh.new(); bm_h.loops.layers.uv.verify()
    rings, uvs = [], []
    for ri_c, (dz, rx, ry) in enumerate([(-0.085, 0.096, 0.102), (-0.03, 0.100, 0.106), (0.025, 0.094, 0.100), (0.075, 0.072, 0.078)]):
        rp, ru = [], []
        for i in range(24):
            phi = 2.0 * math.pi * i / 24.0
            front_raise = 0.045 * max(0.0, -math.sin(phi)) ** 2 if ri_c == 0 else 0.0
            rp.append((x_ctr + math.cos(phi) * rx, y_ctr + 0.012 + math.sin(phi) * ry, z_crown + dz + front_raise))
            ru.append((0.85, 0.40))
        rings.append(rp); uvs.append(ru)
    add_loft(bm_h, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    hair_obj = create_accessory_in_arm_space("Chino_HairCap", bm_h, mat, arm, fixed_bone="head")
    return [apron_obj, hair_obj]


def build_pituco_accessories(arm, suit, body, mat):
    nc, z_crown, x_ctr, y_ctr, y_front = _head_frame(arm, body)
    z_pelvis = (arm.matrix_world @ arm.data.bones["pelvis"].head_local).z
    objs = []
    # Navy sweater draped over shoulders: cape loft + two hanging sleeve tubes
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    rings, uvs = [], []
    for ri, (dz, rx, ry) in enumerate([(0.035, 0.098, 0.094), (-0.04, 0.188, 0.162), (-0.12, 0.218, 0.186)]):
        rp, ru = [], []
        for i in range(32):
            phi = 2.0 * math.pi * i / 32.0
            # open at front center: pull front edge up/in so polo + croc stay visible
            front = max(0.0, -math.sin(phi)) ** 3
            rp.append((math.cos(phi) * rx * (1.0 - 0.25 * front),
                       nc.y - 0.005 + math.sin(phi) * ry * (1.0 - 0.30 * front),
                       nc.z + dz + 0.075 * front * (ri / 2.0)))
            ru.append((0.52 + 0.25 * (i / 32.0), 0.48 - 0.16 * (ri / 2.0)))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=False)
    for sgn in (-1.0, 1.0):  # hanging sleeves down chest sides
        sr_p, sr_u = [], []
        for k in range(5):
            t = k / 4.0
            cx = sgn * (0.142 - 0.016 * t); cy = nc.y - 0.122 + 0.012 * t; cz = nc.z - 0.085 - 0.235 * t
            r = 0.033 - 0.005 * t
            rp, ru = [], []
            for i in range(10):
                phi = 2.0 * math.pi * i / 10.0
                rp.append((cx + math.cos(phi) * r, cy + math.sin(phi) * r * 0.82, cz))
                ru.append((0.55 + 0.18 * (i / 10.0), 0.40 - 0.10 * t))
            sr_p.append(rp); sr_u.append(ru)
        add_loft(bm, sr_p, sr_u, close_loop=True, cap_bottom=True, cap_top=True)
    objs.append(create_accessory_in_arm_space("Pituco_SweaterDrape", bm, mat, arm, ref_mesh_for_weights=suit))
    # Wayfarer sunglasses: flattened lens shells + bridge + temple arms
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    z_eye = nc.z + 0.155
    for sgn in (-1.0, 1.0):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
              matrix=Matrix.Translation(Vector((x_ctr + sgn * 0.037, y_front - 0.004, z_eye))) @ Matrix.Diagonal((0.037, 0.009, 0.021, 1.0)))
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            for lp in f.loops: lp[uv_l].uv = (0.83, 0.42)
        _box(bm, uv_l, (x_ctr + sgn * 0.082, y_ctr - 0.015, z_eye + 0.008), (0.006, 0.115, 0.008), (0.83, 0.42))
    _box(bm, uv_l, (x_ctr, y_front - 0.006, z_eye + 0.010), (0.026, 0.008, 0.007), (0.83, 0.42))
    objs.append(create_accessory_in_arm_space("Pituco_Sunglasses", bm, mat, arm, fixed_bone="head"))
    # Steel watch on left wrist
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    ha_l = arm.matrix_world @ arm.data.bones["hand_l"].head_local
    la_l = arm.matrix_world @ arm.data.bones["lowerarm_l"].head_local
    wrist = la_l.lerp(ha_l, 0.88)
    _box(bm, uv_l, (wrist.x, wrist.y, wrist.z + 0.032), (0.034, 0.040, 0.012), (0.83, 0.30))
    objs.append(create_accessory_in_arm_space("Pituco_Watch", bm, mat, arm, ref_mesh_for_weights=body))
    return objs




def _hair_cap(bm, uv_l, arm, body, uv, back_drop=0.0, front_raise_amt=0.045):
    nc, z_crown, x_ctr, y_ctr, y_front = _head_frame(arm, body)
    mw_b = body.matrix_world
    head_pts = [mw_b @ v.co for v in body.data.vertices if (mw_b @ v.co).z > nc.z + 0.05]
    hrx = (max(p.x for p in head_pts) - min(p.x for p in head_pts)) / 2.0 + 0.004
    hry = (max(p.y for p in head_pts) - min(p.y for p in head_pts)) / 2.0 + 0.004
    rings, uvs = [], []
    for ri_c, (dz, sc) in enumerate([(-0.095 - back_drop, 1.02), (-0.060, 1.03), (-0.030, 0.98), (-0.002, 0.82), (0.014, 0.48)]):
        rp, ru = [], []
        for i in range(28):
            phi = 2.0 * math.pi * i / 28.0
            fr = front_raise_amt * max(0.0, -math.sin(phi)) ** 2 if ri_c == 0 else 0.0
            rp.append((x_ctr + math.cos(phi) * hrx * sc, y_ctr + 0.006 + math.sin(phi) * hry * sc, z_crown + dz + fr))
            ru.append((uv[0] + (i / 28.0 - 0.5) * 0.10, uv[1] + ri_c * 0.020))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    return nc, z_crown, x_ctr, y_ctr, y_front


def make_hair_mat(name, rgb, solid=False):
    mat = bpy.data.materials.new(name); mat.use_nodes = True; mat.use_backface_culling = False
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    if solid:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        return mat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 320.0; wave.inputs["Distortion"].default_value = 2.0; wave.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (rgb[0] * 0.70, rgb[1] * 0.70, rgb[2] * 0.70, 1.0)
    ramp.color_ramp.elements[1].color = (min(1.0, rgb[0] * 1.25), min(1.0, rgb[1] * 1.25), min(1.0, rgb[2] * 1.25), 1.0)
    nt.links.new(tc.outputs["UV"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.002
    nt.links.new(wave.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def paint_head_hair(arm, body, rgb, name):
    # V20: hair painted smooth into 2048 skin diffuse (see upgrade_face_and_eyes_v8); no polygon split
    print("TEXTURE HAIR", name)


def build_alan_accessories(arm, suit, body, mat):
    objs = []
    nc, z_crown, x_ctr, y_ctr, y_front = _head_frame(arm, body)  # V20 no dome, painted hair
    # Gold watch left wrist + ring hint
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    ha_l = arm.matrix_world @ arm.data.bones["hand_l"].head_local
    la_l = arm.matrix_world @ arm.data.bones["lowerarm_l"].head_local
    wrist = la_l.lerp(ha_l, 0.88)
    _box(bm, uv_l, (wrist.x, wrist.y, wrist.z + 0.034), (0.036, 0.042, 0.013), (0.94, 0.465))
    objs.append(create_accessory_in_arm_space("Alan_Watch", bm, mat, arm, ref_mesh_for_weights=body))
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    for sgn in (-1.0, 1.0):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
              matrix=Matrix.Translation(Vector((x_ctr + sgn * 0.033, y_front + 0.026, z_crown - 0.100))) @ Euler((0, 0, math.radians(sgn * -6.0)), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.027, 0.007, 0.0055, 1.0)))
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            for lp in f.loops: lp[uv_l].uv = (0.85, 0.40)
    objs.append(create_accessory_in_arm_space("Alan_Brows", bm, make_hair_mat("Alan_BrowMat", (0.008, 0.007, 0.007), solid=True), arm, fixed_bone="head"))
    return objs


def build_papa_accessories(arm, suit, body, mat):
    objs = []
    # Grey side hair cap (lower at back/sides)
    nc, z_crown, x_ctr, y_ctr, y_front = _head_frame(arm, body)  # V20 no beanie, painted grey hair
    # White zucchetto skullcap on crown
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    rings, uvs = [], []
    for dz, rx, ry in [(-0.004, 0.066, 0.070), (0.002, 0.068, 0.072), (0.009, 0.058, 0.062), (0.014, 0.038, 0.041), (0.016, 0.020, 0.022)]:
        rp, ru = [], []
        for i in range(24):
            phi = 2.0 * math.pi * i / 24.0
            rp.append((x_ctr + math.cos(phi) * rx, y_ctr + 0.014 + math.sin(phi) * ry, z_crown + dz))
            ru.append((0.65, 0.42))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    objs.append(create_accessory_in_arm_space("Papa_Zucchetto", bm, mat, arm, fixed_bone="head"))
    # Gold pectoral cross on chain over chest
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    z_pelvis = (arm.matrix_world @ arm.data.bones["pelvis"].head_local).z
    cy = nc.y - 0.150
    for sgn in (-1.0, 1.0):
        _box(bm, uv_l, (sgn * 0.042, cy + 0.012, nc.z - 0.085), (0.005, 0.005, 0.150),
             (0.94, 0.42), rot_euler=(math.radians(6.0), 0, math.radians(sgn * 30.0)))
    _box(bm, uv_l, (0.0, cy - 0.004, nc.z - 0.205), (0.016, 0.008, 0.105), (0.94, 0.42))
    _box(bm, uv_l, (0.0, cy - 0.004, nc.z - 0.182), (0.068, 0.008, 0.016), (0.94, 0.42))
    objs.append(create_accessory_in_arm_space("Papa_Cross", bm, mat, arm, ref_mesh_for_weights=suit))
    # Long cassock skirt loft waist -> ankles (robe silhouette, not trousers)
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    z_ankle = (arm.matrix_world @ arm.data.bones["calf_l"].tail_local).z
    rings, uvs = [], []
    for ri, (zz, rx, ry) in enumerate([(z_pelvis + 0.16, 0.185, 0.150), (z_pelvis + 0.02, 0.200, 0.165),
                                        ((z_pelvis + z_ankle) / 2.0, 0.222, 0.185), (z_ankle + 0.10, 0.238, 0.198),
                                        (z_ankle + 0.035, 0.244, 0.204)]):
        rp, ru = [], []
        for i in range(32):
            phi = 2.0 * math.pi * i / 32.0
            wave = 1.0 + 0.022 * math.sin(phi * 10.0 + ri * 0.6)
            rp.append((math.cos(phi) * rx * wave, math.sin(phi) * ry * wave, zz))
            ru.append((0.60 + 0.12 * (i / 32.0), 0.48 - 0.025 * ri))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    objs.append(create_accessory_in_arm_space("Papa_CassockSkirt", bm, mat, arm, ref_mesh_for_weights=suit))
    return objs


def build_pnp_female_accessories(arm, suit, body, mat):
    objs = []
    # Black hair cap pulled back + bun
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    nc, z_crown, x_ctr, y_ctr, y_front = _head_frame(arm, body)  # V20 bun only, painted hair
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.034,
          matrix=Matrix.Translation(Vector((x_ctr, y_ctr + 0.100, z_crown - 0.075))) @ Matrix.Diagonal((1.0, 0.85, 1.05, 1.0)))
    for f in {f for v in ret["verts"] for f in v.link_faces}:
        for lp in f.loops: lp[uv_l].uv = (0.85, 0.40)
    objs.append(create_accessory_in_arm_space("PNPF_HairBun", bm, make_hair_mat("PNPF_HairMat", (0.004, 0.003, 0.003)), arm, fixed_bone="head"))
    # Green PNP cap: crown loft + front brim + gold badge
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    z_brim = z_crown - 0.064
    rings, uvs = [], []
    for dz, rx, ry in [(-0.010, 0.098, 0.102), (0.012, 0.096, 0.100), (0.036, 0.088, 0.092), (0.054, 0.068, 0.072)]:
        rp, ru = [], []
        for i in range(24):
            phi = 2.0 * math.pi * i / 24.0
            rp.append((x_ctr + math.cos(phi) * rx, y_ctr + 0.010 + math.sin(phi) * ry, z_brim + dz))
            ru.append((0.65, 0.42))
        rings.append(rp); uvs.append(ru)
    add_loft(bm, rings, uvs, close_loop=True, cap_bottom=False, cap_top=True)
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
          matrix=Matrix.Translation(Vector((x_ctr, y_front - 0.045, z_brim + 0.002))) @ Euler((math.radians(-8.0), 0, 0), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.074, 0.052, 0.006, 1.0)))
    for f in {f for v in ret["verts"] for f in v.link_faces}:
        for lp in f.loops: lp[uv_l].uv = (0.65, 0.42)
    _box(bm, uv_l, (x_ctr, y_front - 0.010, z_brim + 0.026), (0.028, 0.008, 0.030), (0.94, 0.42))
    objs.append(create_accessory_in_arm_space("PNPF_Cap", bm, mat, arm, fixed_bone="head"))
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    for sgn in (-1.0, 1.0):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
              matrix=Matrix.Translation(Vector((x_ctr + sgn * 0.030, y_front + 0.024, z_crown - 0.098))) @ Euler((0, 0, math.radians(sgn * -5.0)), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.024, 0.006, 0.0045, 1.0)))
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            for lp in f.loops: lp[uv_l].uv = (0.85, 0.40)
    objs.append(create_accessory_in_arm_space("PNPF_Brows", bm, make_hair_mat("PNPF_BrowMat", (0.006, 0.005, 0.005), solid=True), arm, fixed_bone="head"))
    # Duty belt pouches + holster at waist sides
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    z_pelvis = (arm.matrix_world @ arm.data.bones["pelvis"].head_local).z
    for sgn in (-1.0, 1.0):
        _box(bm, uv_l, (sgn * 0.178, 0.010, z_pelvis + 0.012), (0.042, 0.072, 0.092), (0.65, 0.36))
    _box(bm, uv_l, (0.120, -0.135, z_pelvis + 0.015), (0.070, 0.045, 0.085), (0.65, 0.36))
    _box(bm, uv_l, (-0.120, -0.135, z_pelvis + 0.015), (0.070, 0.045, 0.085), (0.65, 0.36))
    objs.append(create_accessory_in_arm_space("PNPF_DutyBelt", bm, mat, arm, ref_mesh_for_weights=suit))
    return objs


def build_v8_proof_sheets(stats):
    order = ["alan", "papa", "pnp_female"]
    pad = 14; hdr = 68; row_lbl = 36; tile = 420

    # SHEET A: 4 COLUMNS -> Concept Reference | V8 Front A-Pose | V8 Back A-Pose | Close-Up Face Crop!
    concept_full = load_img_u8(CONCEPT_IMG)
    ch_full, cw_full = concept_full.shape[:2]
    concept_by_cid = {}
    for _cid in order:
        _p = os.path.join(PREVIEWS_DIR, f"concept_{_cid}.png")
        if os.path.exists(_p):
            concept_by_cid[_cid] = load_img_u8(_p)
    cw_a = tile * 4 + pad * 5
    ch_a = hdr + len(order) * (tile + row_lbl + pad) + pad
    sa = np.zeros((ch_a, cw_a, 4), dtype=np.uint8); sa[:, :, :3] = (16, 20, 26); sa[:, :, 3] = 255
    paint_text(sa, "SHEET A - PC6 V20 ALAN GARCIA PAPA LEON XIV PNP FEMALE", cw_a // 2, 22, 2, 2, (238, 206, 98))
    paint_text(sa, "COL 1 CONCEPT | COL 2 LOD0 FRONT | COL 3 LOD0 BACK | COL 4 FACE + 2048 PBR", cw_a // 2, 48, 2, 2, (176, 192, 210))

    for ri, cid in enumerate(order):
        y0 = hdr + ri * (tile + row_lbl + pad)
        if cid in concept_by_cid:
            crop = concept_by_cid[cid]
        else:
            u0, v0, u1, v1 = CHAR_SPECS[cid]["concept_crop"]
            crop = concept_full[int(v0 * ch_full):int(v1 * ch_full), int(u0 * cw_full):int(u1 * cw_full)]
        ch_c, cw_c = crop.shape[:2]
        sc_f = min(tile / float(cw_c), tile / float(ch_c))
        nh, nw = max(1, int(ch_c * sc_f)), max(1, int(cw_c * sc_f))
        c_tile = np.full((tile, tile, 4), (26, 30, 36, 255), dtype=np.uint8)
        c_tile[(tile - nh) // 2:(tile - nh) // 2 + nh, (tile - nw) // 2:(tile - nw) // 2 + nw] = resize_u8(crop, nh, nw)

        fr_rs = resize_u8(load_img_u8(os.path.join(PREVIEWS_DIR, f"{cid}_pc6_front.png")), tile, tile)
        bk_rs = resize_u8(load_img_u8(os.path.join(PREVIEWS_DIR, f"{cid}_pc6_back.png")), tile, tile)
        fc_rs = resize_u8(load_img_u8(os.path.join(PREVIEWS_DIR, f"{cid}_pc6_face_qa.png")), tile, tile)

        sa[y0:y0 + tile, pad:pad + tile] = c_tile
        sa[y0:y0 + tile, pad * 2 + tile:pad * 2 + tile * 2] = fr_rs
        sa[y0:y0 + tile, pad * 3 + tile * 2:pad * 3 + tile * 3] = bk_rs
        sa[y0:y0 + tile, pad * 4 + tile * 3:pad * 4 + tile * 4] = fc_rs

        st = stats[cid]
        paint_text(sa, "CONCEPT REFERENCE", pad + tile // 2, y0 + tile + 17, 2, 2, (215, 200, 140))
        paint_text(sa, f"{CHAR_SPECS[cid]['display']} | L0:{st['lod0']} L1:{st['lod1']} L2:{st['lod2']}", pad * 2 + tile + tile // 2, y0 + tile + 17, 1, 2, (162, 224, 176))
        paint_text(sa, f"53 BONES | {st['height_m']:.2f}M | 2048 D+N+ORM", pad * 3 + tile * 2 + tile // 2, y0 + tile + 17, 1, 2, (226, 234, 244))
        paint_text(sa, "FACE + SKIN PBR CLOSE-UP", pad * 4 + tile * 3 + tile // 2, y0 + tile + 17, 2, 2, (240, 212, 130))

    p_sa = os.path.join(PREVIEWS_DIR, "sheet_A_pc6_concept_vs_apose.png")
    save_rgba_png(p_sa, sa)

    # SHEET B: Shoulder-Tucked AKM-65 Aim + Mid-Run Stride Proof!
    tw = 512; cw_b = tw * 3 + pad * 4; ch_b = hdr + tw * 2 + row_lbl * 2 + pad * 2
    sb = np.zeros((ch_b, cw_b, 4), dtype=np.uint8); sb[:, :, :3] = (16, 20, 26); sb[:, :, 3] = 255
    paint_text(sb, "SHEET B - PC6 V20 POSED PROOF (SHOULDER-TUCKED AKM-65 AIM + MID-RUN)", cw_b // 2, 22, 2, 3, (238, 206, 98))
    paint_text(sb, "LOD0 SOURCE HERO | BUTTSTOCK IN RIGHT SHOULDER + CHEEK WELD | CURLED 5-FINGER GRIP", cw_b // 2, 48, 2, 2, (176, 192, 210))
    for ci, cid in enumerate(order):
        x0 = pad + ci * (tw + pad)
        sb[hdr:hdr + tw, x0:x0 + tw] = resize_u8(load_img_u8(os.path.join(PREVIEWS_DIR, f"{cid}_pc6_rifle.png")), tw, tw)
        lbl_s = CHAR_SPECS[cid]["display"]
        paint_text(sb, f"{lbl_s} - AKM-65 AIM", x0 + tw // 2, hdr + tw + 17, 2, 2, (244, 244, 244))
        y2 = hdr + tw + row_lbl
        sb[y2:y2 + tw, x0:x0 + tw] = resize_u8(load_img_u8(os.path.join(PREVIEWS_DIR, f"{cid}_pc6_run.png")), tw, tw)
        paint_text(sb, f"{lbl_s} - MID-RUN STRIDE", x0 + tw // 2, y2 + tw + 17, 2, 2, (162, 224, 176))
    p_sb = os.path.join(PREVIEWS_DIR, "sheet_B_pc6_posed_proof.png")
    save_rgba_png(p_sb, sb)
    print("PC6_SHEETS_OK:", p_sa, p_sb)



def build_pc6_combined_sheet(stats):
    pad = 14; hdr = 68; tile = 400
    old_dir = r"C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\models\characters\blender-v8-3-2026-12-21\previews"
    six = [("cholo", "CHOLO", os.path.join(old_dir, "cholo_v8_3_front.png")),
           ("keiko", "KEIKO FUJIMORI", os.path.join(old_dir, "keiko_v8_3_front.png")),
           ("negro", "NEGRO (ALIANZA LIMA)", os.path.join(old_dir, "negro_v8_3_front.png")),
           ("alan", "ALAN GARCIA", os.path.join(PREVIEWS_DIR, "alan_pc6_front.png")),
           ("papa", "PAPA LEON XIV", os.path.join(PREVIEWS_DIR, "papa_pc6_front.png")),
           ("pnp_female", "PNP FEMALE", os.path.join(PREVIEWS_DIR, "pnp_female_pc6_front.png"))]
    cw = tile * 3 + pad * 4; ch = hdr + 2 * (tile + 36 + pad) + pad
    sa = np.zeros((ch, cw, 4), dtype=np.uint8); sa[:, :, :3] = (16, 20, 26); sa[:, :, 3] = 255
    paint_text(sa, "EL-ROBLE PC TOTAL 6 - CABINAS STRIKE 1.6", cw // 2, 22, 2, 3, (238, 206, 98))
    paint_text(sa, "TOP CHOLO KEIKO NEGRO | BOTTOM ALAN PAPA PNP FEMALE - PC SIX", cw // 2, 48, 2, 2, (176, 192, 210))
    for idx, (cid, label, path) in enumerate(six):
        ri, ci = divmod(idx, 3)
        x0 = pad + ci * (tile + pad); y0 = hdr + ri * (tile + 36 + pad)
        if os.path.exists(path):
            sa[y0:y0 + tile, x0:x0 + tile] = resize_u8(load_img_u8(path), tile, tile)
        paint_text(sa, label, x0 + tile // 2, y0 + tile + 17, 2, 2, (240, 240, 240))
    p = os.path.join(PREVIEWS_DIR, "sheet_pc6_combined_6_fronts.png")
    save_rgba_png(p, sa)
    print("PC6_COMBINED_OK:", p)


def main():
    import json, time
    only = os.environ.get("CABINAS_ONLY", "").strip().lower()
    stats = {}
    for cid, spec in CHAR_SPECS.items():
        if only and cid != only: continue
        print(f"PC6_START {cid} {time.strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
        stats[cid] = build_v8_character(cid, spec)
        with open(os.path.join(WORK_DIR, "pc6_stats.json"), "w") as f: json.dump(stats, f, indent=2)
    if len(stats) == 3:
        build_v8_proof_sheets(stats)
        build_pc6_combined_sheet(stats)
    try:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(MODELS_DIR, "alan.blend"))
    except Exception as e:
        print("PC6 reopen alan failed", e)
    print("PC6_COMPLETE:", stats, flush=True)


if __name__ == "__main__":
    main()
