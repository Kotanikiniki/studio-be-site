# Blender -b -P photos.py -- <outdir>
# 伝承ごとの「心霊写真」を numpy で描く。各国 2 枚:
#   <code>_far.png   … 遠くに何かが写っている
#   <code>_near.png  … 消灯のあと、写真の中のそれが近づいている
import bpy, sys, os, math
import numpy as np

OUT = sys.argv[sys.argv.index('--') + 1:][0]
os.makedirs(OUT, exist_ok=True)
S = 512
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S       # 0..1, y は下向き
rng = np.random.default_rng(3)

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def ellipse(cx, cy, rx, ry, rot=0.0, soft=0.004):
    c, s = math.cos(rot), math.sin(rot)
    dx, dy = xx - cx, yy - cy
    u, v = (dx * c + dy * s) / rx, (-dx * s + dy * c) / ry
    d = np.sqrt(u * u + v * v)
    return 1 - sstep(1 - soft / min(rx, ry), 1 + soft / min(rx, ry), d)

def capsule(x0, y0, x1, y1, r, soft=0.003):
    px, py = xx - x0, yy - y0; bx, by = x1 - x0, y1 - y0
    h = np.clip((px * bx + py * by) / (bx * bx + by * by + 1e-9), 0, 1)
    d = np.sqrt((px - bx * h) ** 2 + (py - by * h) ** 2)
    return 1 - sstep(r - soft, r + soft, d)

def poly(pts):
    inside = np.zeros((S, S), bool)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
        cond = (y0 > yy) != (y1 > yy)
        xint = (x1 - x0) * (yy - y0) / (y1 - y0 + 1e-9) + x0
        inside ^= cond & (xx < xint)
    return inside.astype(np.float32)

def blur(a, r):
    r = int(r)
    if r < 1: return a
    k = 2 * r + 1
    for ax in (0, 1):
        c = np.cumsum(np.pad(a, [(r + 1, r)] if False else ([(r + 1, r), (0, 0)] if ax == 0 else [(0, 0), (r + 1, r)]), mode='edge'), axis=ax)
        a = ((c[k:] - c[:-k]) if ax == 0 else (c[:, k:] - c[:, :-k])) / k
    return a

def noise(scale, octaves=4):
    out = np.zeros((S, S), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        n = int(scale * 2 ** o) + 2
        g = rng.random((n, n)).astype(np.float32)
        # 双一次補間で拡大
        xi = xx * (n - 1); yi = yy * (n - 1)
        x0 = np.floor(xi).astype(int); y0 = np.floor(yi).astype(int)
        x1 = np.minimum(x0 + 1, n - 1); y1 = np.minimum(y0 + 1, n - 1)
        fx = xi - x0; fy = yi - y0
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        v = (g[y0, x0] * (1 - fx) + g[y0, x1] * fx) * (1 - fy) + (g[y1, x0] * (1 - fx) + g[y1, x1] * fx) * fy
        out += v * amp; tot += amp; amp *= 0.5
    return out / tot

def U(*ms):
    r = np.zeros((S, S), np.float32)
    for m in ms: r = np.maximum(r, m)
    return r

# ---------- 背景 ----------
def bg_night(top=0.05, bottom=0.10, fog=0.0, fogy=0.6):
    b = top + (bottom - top) * yy + 0.05 * (noise(3) - 0.5)
    if fog: b += fog * np.exp(-((yy - fogy) / 0.08) ** 2) * (0.6 + 0.8 * noise(4))
    return b

def trees(b, n=9, dark=0.01, seed=0, base=0.72):
    r = np.random.default_rng(seed)
    m = np.zeros((S, S), np.float32)
    for i in range(n):
        x = r.uniform(0, 1); w = r.uniform(0.012, 0.035)
        m = np.maximum(m, capsule(x, -0.1, x + r.uniform(-0.03, 0.03), base + r.uniform(0, 0.2), w))
        for j in range(3):
            y = r.uniform(0.05, 0.5); L = r.uniform(0.06, 0.16); sgn = r.choice([-1, 1])
            m = np.maximum(m, capsule(x, y, x + sgn * L, y - L * 0.6, w * 0.35))
    return b * (1 - m) + dark * m

# ---------- 顔（近づいたほう） ----------
def face(cx, cy, sc, hair='curtain', mouth=0.5, eye_glow=False):
    """白い顔・黒い目の穴・開いた口・髪。返り値: (明るさ, 暗さ) のマスク"""
    f = ellipse(cx, cy, 0.16 * sc, 0.21 * sc)
    eyes = U(ellipse(cx - 0.06 * sc, cy - 0.025 * sc, 0.046 * sc, 0.036 * sc, 0.15, 0.03), ellipse(cx + 0.06 * sc, cy - 0.02 * sc, 0.046 * sc, 0.038 * sc, -0.1, 0.03))
    mo = ellipse(cx + 0.008 * sc, cy + 0.12 * sc, (0.045 + 0.02 * mouth) * sc, (0.006 + 0.022 * mouth) * sc, 0.08, 0.02)
    dark = U(eyes, mo) * f
    if hair == 'curtain':                        # 顔の両側と前に垂れた黒髪
        h = U(ellipse(cx - 0.17 * sc, cy + 0.15 * sc, 0.09 * sc, 0.45 * sc), ellipse(cx + 0.17 * sc, cy + 0.15 * sc, 0.09 * sc, 0.45 * sc),
              ellipse(cx, cy - 0.2 * sc, 0.2 * sc, 0.09 * sc))
        strands = np.zeros_like(h)
        for i in range(26):
            x = cx + (rng.uniform(-0.15, 0.15)) * sc
            strands = np.maximum(strands, capsule(x, cy - 0.2 * sc, x + rng.uniform(-0.03, 0.03) * sc, cy + rng.uniform(0.0, 0.32) * sc, 0.004 * sc + 0.002))
        dark = U(dark, h, strands * 0.95)
    elif hair == 'side':
        h = U(ellipse(cx + 0.12 * sc, cy + 0.05 * sc, 0.12 * sc, 0.5 * sc, -0.3), ellipse(cx, cy - 0.19 * sc, 0.19 * sc, 0.08 * sc))
        dark = U(dark, h)
    shade = np.clip(1 - (((xx - cx) / (0.16 * sc)) ** 2 + ((yy - cy - 0.04 * sc) / (0.24 * sc)) ** 2) * 0.75, 0, 1)
    shade = shade * (0.65 + 0.5 * noise(6))
    light = f * (1 - dark) * shade
    if eye_glow:
        light = U(light, eyes * f * 0.0)
        light = U(light, U(ellipse(cx - 0.058 * sc, cy - 0.03 * sc, 0.008 * sc, 0.008 * sc), ellipse(cx + 0.058 * sc, cy - 0.03 * sc, 0.008 * sc, 0.008 * sc)))
    return light, dark

def ghost_body(cx, top, h, w=0.06):
    """白い服の女（立ち姿・遠景）"""
    head = ellipse(cx, top + h * 0.08, w * 0.42, w * 0.55)
    hair = U(ellipse(cx, top + h * 0.17, w * 0.55, h * 0.2), ellipse(cx, top + h * 0.06, w * 0.48, w * 0.45))
    dress = poly([(cx - w * 0.5, top + h * 0.2), (cx + w * 0.5, top + h * 0.2), (cx + w * 0.95, top + h), (cx - w * 0.95, top + h)])
    arms = U(capsule(cx - w * 0.5, top + h * 0.24, cx - w * 0.62, top + h * 0.6, w * 0.12), capsule(cx + w * 0.5, top + h * 0.24, cx + w * 0.62, top + h * 0.6, w * 0.12))
    light = U(head, dress, arms) * (1 - hair * 0.92)
    return light, hair * 0.9

# ---------- 合成 ----------
def finish(img, name, glow_mask=None, glow=0.0):
    a = img.astype(np.float32)
    if glow_mask is not None and glow:
        a += blur(glow_mask, 14) * glow + blur(glow_mask, 4) * glow * 0.6
    a = blur(a, 3)
    a = np.concatenate([a], 0)
    sh = a.copy()
    for k in (4, 8, 12):
        sh += np.roll(a, k, axis=1) * 0.5
    a = sh / (1 + 1.5)
    # 周辺減光・ブレ・粒子・傷
    v = 1 - 0.75 * np.clip(((xx - 0.5) ** 2 + (yy - 0.5) ** 2) * 2.4, 0, 1)
    a *= v
    a += rng.normal(0, 0.045, (S, S)).astype(np.float32)
    for i in range(2):
        x = rng.uniform(0, 1)
        a = np.maximum(a, capsule(x, rng.uniform(0, .3), x + rng.uniform(-.05, .05), rng.uniform(.6, 1), 0.0012) * rng.uniform(.08, .16))
    for i in range(14):
        a = np.maximum(a, ellipse(rng.uniform(0, 1), rng.uniform(0, 1), .002, .002) * rng.uniform(.3, .7))
    a = np.clip(a * 0.78, 0, 1) ** 1.25
    rgba = np.zeros((S, S, 4), np.float32)
    rgba[..., 0] = a * 0.95; rgba[..., 1] = a * 0.97; rgba[..., 2] = a * 0.88; rgba[..., 3] = 1
    im = bpy.data.images.new(name, S, S, alpha=False)
    im.pixels = rgba[::-1].ravel().tolist()
    im.filepath_raw = os.path.join(OUT, name + '.png'); im.file_format = 'PNG'; im.save()
    print('wrote', name)

def put(base, light, dark, lv=0.62, dv=0.0):
    return base * (1 - np.maximum(light, dark)) + light * lv + dark * dv

# MEX: 夜の川辺に立つ白い服の女
b = bg_night(0.04, 0.06, fog=0.12, fogy=0.62)
river = sstep(0.6, 0.64, yy) * (1 - sstep(0.86, 0.9, yy))
b += river * (0.05 + 0.06 * (np.sin(yy * 260 + noise(6) * 8) > 0.6))
b = trees(b, 6, seed=1, base=0.55)
l, d = ghost_body(0.63, 0.36, 0.28)
refl = np.flipud(np.roll(l, -int(S * 0.36), axis=0)) * river * 0.25
finish(put(b, l, d) + refl, 'MEX_far', l, 0.5)
l, d = face(0.5, 0.48, 1.6, 'curtain', 0.7)
finish(put(bg_night(0.03, 0.05), l, d, 0.6), 'MEX_near', l, 0.35)

# IRL: 荒れ野で泣き叫ぶ長い髪の女
b = bg_night(0.10, 0.05, fog=0.18, fogy=0.66)
b = b * (1 - sstep(0.7, 0.74, yy)) + 0.03 * sstep(0.7, 0.74, yy)
l, d = ghost_body(0.34, 0.42, 0.3, 0.055)
hair = poly([(0.33, 0.42), (0.36, 0.42), (0.52, 0.36), (0.6, 0.47), (0.44, 0.5), (0.37, 0.5)]) * 0.8
d = U(d, hair); l = l * (1 - hair)
finish(put(b, l, d, 0.8), 'IRL_far', l, 0.5)
l, d = face(0.48, 0.47, 1.55, 'side', 1.0)
finish(put(bg_night(0.06, 0.03), l, d, 0.58), 'IRL_near', l, 0.3)

# GRC: 少しだけ開いた戸の隙間から覗く顔
b = np.full((S, S), 0.10, np.float32) + 0.05 * (noise(8) - 0.5)
door = poly([(0.18, 0.05), (0.56, 0.05), (0.56, 0.98), (0.18, 0.98)])
grain = 0.04 * (np.sin(xx * 120 + noise(5) * 6) > 0.3)
b = b * (1 - door) + (0.16 + grain) * door
gap = poly([(0.56, 0.05), (0.62, 0.05), (0.62, 0.98), (0.56, 0.98)])
b = b * (1 - gap) + 0.0 * gap
fc = ellipse(0.595, 0.42, 0.03, 0.045) * gap
eye = ellipse(0.6, 0.41, 0.008, 0.006)
l = fc * (1 - eye); d = eye * fc
fingers = U(*[capsule(0.555, 0.5 + i * 0.022, 0.575, 0.505 + i * 0.022, 0.006) for i in range(4)])
l = U(l, fingers * 0.8)
finish(put(b, l, d, 0.75), 'GRC_far', l, 0.3)
b2 = np.full((S, S), 0.05, np.float32)
door2 = poly([(0.0, 0.0), (0.42, 0.0), (0.42, 1.0), (0.0, 1.0)])
b2 = b2 * (1 - door2) + (0.14 + grain) * door2
l, d = face(0.62, 0.45, 1.35, 'none', 0.3)
l = l * (1 - door2); d = d * (1 - door2)
fingers = U(*[capsule(0.38, 0.4 + i * 0.07, 0.47, 0.42 + i * 0.07, 0.018) for i in range(4)])
l = U(l, fingers * 0.85)
finish(put(b2, l, d, 0.6), 'GRC_near', l, 0.3)

# RUS: 霧の森に、鶏の脚で立つ小屋
b = bg_night(0.16, 0.08, fog=0.15, fogy=0.6)
b = trees(b, 12, dark=0.03, seed=4, base=0.95)
hut = U(poly([(0.38, 0.36), (0.66, 0.36), (0.66, 0.56), (0.38, 0.56)]), poly([(0.34, 0.37), (0.52, 0.22), (0.70, 0.37)]))
legs = U(capsule(0.45, 0.56, 0.42, 0.68, 0.016), capsule(0.42, 0.68, 0.46, 0.8, 0.012),
         capsule(0.59, 0.56, 0.63, 0.68, 0.016), capsule(0.63, 0.68, 0.59, 0.8, 0.012),
         *[capsule(0.46, 0.8, 0.46 + dx, 0.83, 0.005) for dx in (-0.04, 0.0, 0.04)],
         *[capsule(0.59, 0.8, 0.59 + dx, 0.83, 0.005) for dx in (-0.04, 0.0, 0.04)])
win = ellipse(0.52, 0.45, 0.025, 0.025)
dsil = U(hut, legs) * (1 - win)
finish(put(b, win * 0.6, dsil, 0.6, 0.01), 'RUS_far', win, 0.6)
b2 = np.full((S, S), 0.02, np.float32) + 0.03 * noise(10)
frame = poly([(0.2, 0.2), (0.8, 0.2), (0.8, 0.85), (0.2, 0.85)])
cross = U(capsule(0.5, 0.2, 0.5, 0.85, 0.012), capsule(0.2, 0.5, 0.8, 0.5, 0.012))
l, d = face(0.5, 0.52, 1.25, 'none', 0.25)
nose = poly([(0.5, 0.46), (0.47, 0.62), (0.53, 0.62)]) * 0.5
l = (l * frame) * (1 - cross); d = U(d * frame, nose * ellipse(0.5, 0.52, 0.2, 0.26))
glowwin = frame * 0.18 * (1 - cross)
finish(put(b2 + glowwin, l, d, 0.55), 'RUS_near', U(l, glowwin), 0.5)

# THA: 夜の田んぼの上を飛ぶ首と垂れた臓腑
b = bg_night(0.03, 0.08, fog=0.08, fogy=0.75)
b = b * (1 - sstep(0.68, 0.7, yy)) + (0.05 + 0.04 * (np.sin(xx * 200) > 0.8)) * sstep(0.68, 0.7, yy)
head = ellipse(0.42, 0.34, 0.028, 0.036)
guts = U(*[capsule(0.42 + o, 0.37, 0.42 + o + rng.uniform(-0.02, 0.02), 0.37 + rng.uniform(0.07, 0.13), 0.004) for o in (-0.012, -0.004, 0.004, 0.012, 0.0)])
hair = ellipse(0.42, 0.315, 0.03, 0.02)
l = U(head * (1 - hair), guts * 0.9)
finish(put(b, l, hair * 0.8, 0.9), 'THA_far', l, 1.0)
l, d = face(0.5, 0.36, 1.2, 'none', 0.6, True)
guts = U(*[capsule(0.5 + o, 0.58, 0.5 + o + rng.uniform(-0.08, 0.08), rng.uniform(0.85, 1.05), 0.012) for o in (-0.06, -0.03, 0, 0.03, 0.06)])
finish(put(bg_night(0.02, 0.04), U(l, guts * 0.7), d, 0.62), 'THA_near', U(l, guts), 0.6)

# IDN: 大きな木の枝に座る白い服の女
b = bg_night(0.05, 0.04, fog=0.1, fogy=0.8)
trunk = U(capsule(0.25, 1.1, 0.3, 0.25, 0.09), capsule(0.3, 0.35, 0.85, 0.3, 0.03), capsule(0.28, 0.3, 0.05, 0.12, 0.025),
          *[capsule(0.4 + i * 0.1, 0.31, 0.41 + i * 0.1, 0.31 + rng.uniform(0.2, 0.5), 0.004) for i in range(5)])
b = b * (1 - trunk) + 0.015 * trunk
l, d = ghost_body(0.62, 0.17, 0.2, 0.05)
legs = U(capsule(0.6, 0.33, 0.6, 0.43, 0.008), capsule(0.64, 0.33, 0.64, 0.43, 0.008))
hair = ellipse(0.62, 0.27, 0.035, 0.12) * 0.95
l = U(l * (1 - sstep(0.32, 0.33, yy)), legs) * (1 - hair)
finish(put(b, l, U(d, hair), 0.85), 'IDN_far', l, 0.6)
l, d = face(0.5, 0.5, 1.7, 'curtain', 0.2)
finish(put(bg_night(0.02, 0.03), l, d, 0.6), 'IDN_near', l, 0.3)

# PHL: 月夜を飛ぶ、上半身だけの影。地面には下半身が残る
b = bg_night(0.14, 0.06)
moon = ellipse(0.74, 0.2, 0.08, 0.08)
b = b + moon * 0.6 + blur(moon, 30) * 0.4
torso = U(ellipse(0.48, 0.33, 0.03, 0.05), ellipse(0.48, 0.27, 0.02, 0.025))
wings = U(poly([(0.47, 0.3), (0.3, 0.2), (0.22, 0.3), (0.28, 0.32), (0.25, 0.38), (0.34, 0.35), (0.42, 0.4)]),
          poly([(0.49, 0.3), (0.66, 0.2), (0.74, 0.3), (0.68, 0.32), (0.71, 0.38), (0.62, 0.35), (0.54, 0.4)]))
lower = U(capsule(0.5, 0.78, 0.49, 0.9, 0.012), capsule(0.53, 0.78, 0.54, 0.9, 0.012), ellipse(0.515, 0.77, 0.03, 0.02))
ground = sstep(0.89, 0.91, yy)
dk = U(torso, wings, lower, ground)
finish(put(b, np.zeros_like(b), dk, 0, 0.01), 'PHL_far', moon, 0.4)
b2 = bg_night(0.12, 0.05) + blur(ellipse(0.5, 0.1, 0.2, 0.1), 40) * 0.4
wings = U(poly([(0.45, 0.5), (0.0, 0.1), (0.0, 0.7), (0.15, 0.6), (0.1, 0.85), (0.35, 0.7)]), poly([(0.55, 0.5), (1.0, 0.1), (1.0, 0.7), (0.85, 0.6), (0.9, 0.85), (0.65, 0.7)]))
l, d = face(0.5, 0.45, 1.2, 'none', 0.8, True)
finish(put(b2, l, U(wings * (1 - ellipse(0.5, 0.45, 0.2, 0.26)), d), 0.55, 0.01), 'PHL_near', l, 0.3)

# KOR: 闇の中の女。背後に九本の尾
b = bg_night(0.05, 0.03)
b = trees(b, 8, dark=0.015, seed=9, base=0.9)
tails = U(*[capsule(0.5, 0.62, 0.5 + math.sin(a) * 0.26, 0.62 - math.cos(a) * 0.26, 0.022) for a in np.linspace(-1.3, 1.3, 9)])
tails = blur(tails, 2)
l, d = ghost_body(0.5, 0.36, 0.38, 0.06)
eyes = U(ellipse(0.49, 0.385, 0.004, 0.003), ellipse(0.51, 0.385, 0.004, 0.003))
finish(put(b, U(tails * 0.35, eyes), U(l, d) * 0.95, 0.9, 0.02), 'KOR_far', U(tails * 0.4, eyes), 0.8)
l, d = face(0.5, 0.5, 1.35, 'curtain', 0.15, True)
tails = U(*[capsule(0.5, 0.95, 0.5 + math.sin(a) * 0.7, 0.95 - math.cos(a) * 0.7, 0.05) for a in np.linspace(-1.4, 1.4, 9)])
finish(put(bg_night(0.03, 0.02) + blur(tails, 4) * 0.2, l, d, 0.6), 'KOR_near', l, 0.3)
