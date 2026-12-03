"""Duck Smash – biến thể hình dáng cho các khối "chạm là vỡ" (không đổi luật chơi, chỉ đổi hình).

Chạy:   python Blender/build_variants.py
Xuất:   Models/FBX/Props/Prop_<type>_v<N>.fbx       (cấu trúc giống Prop_<type>: con "Mesh")
        Models/FBX/Props/Prop_<type>_v<N>_Frac.fbx  (mảnh vỡ cắt sẵn, như build_fracture.py)

Nhóm xà phòng (tông hồng, một chạm là vỡ):  soap_v1 bọt biển · soap_v2 bông tắm
Nhóm chai (tông xanh lá, một chạm là vỡ):   glass_v1 chai dầu gội · glass_v2 tuýp kem đánh răng · glass_v3 cốc bàn chải
Giữ cùng tông màu với khối gốc để người chơi vẫn đọc được "loại này chạm là vỡ".
DuckMeshArt.TryBlock chọn biến thể theo vị trí khối (ổn định, không đổi mỗi lần chơi).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402,F401

import build_ducks as D  # noqa: E402
import build_props as P  # noqa: E402
import build_fracture as F  # noqa: E402

hexc, lerp = D.hexc, D.lerp
ell, cyl, cone, paint = D.ellipsoid, D.cylinder, D.cone, D.paint
rbox, lathe, torus, finish, height_fn = P.rbox, P.lathe, P.torus, P.finish, P.height_fn
WHITE = P.WHITE
d = 0.64   # đường kính chuẩn của soap / glass (REF)


# ---------------------------------------------------------------- nhóm xà phòng (hồng)
def b_ducksoap():
    d = P.REF["soap"]   # duck-shaped guest soap: flat pink body + head, tiny beak, two bubbles
    pink, hi = hexc("f27aa0"), hexc("ffb0c8")
    body = ell("body", (0, 0.13, d * 0.1), (d * 0.95, 0.26, d * 0.7), seg=26, ring=10)
    finish(body, fn=height_fn(pink, hi, 0.0, 0.26))
    head = ell("head", (0, 0.2, -d * 0.3), (d * 0.5, 0.36, d * 0.5), seg=22, ring=10)
    finish(head, fn=height_fn(pink, hi, 0.05, 0.38))
    beak = ell("beak", (0, 0.2, -d * 0.58), (d * 0.24, 0.1, d * 0.14), seg=12, ring=6, color=hexc("ffb347"))
    eyes = [ell(f"eye{s_}", (s_ * d * 0.1, 0.34, -d * 0.42), (0.05, 0.04, 0.05), seg=8, ring=5, color=hexc("8a2f52")) for s_ in (-1, 1)]
    bubbles = [ell(f"bub{i}", (x * d, 0.3, z * d), (r,) * 3, seg=10, ring=6, color=WHITE)
               for i, (x, z, r) in enumerate(((0.34, 0.32, 0.08), (0.44, 0.18, 0.05)))]
    return [body, head, beak] + eyes + bubbles, []


def b_ovalsoap():
    d = P.REF["soap"]   # oval guest soap with a raised heart and a few bubbles (same pink family)
    bar = ell("bar", (0, 0.16, 0), (d * 1.05, 0.32, d * 0.78), seg=28, ring=12)
    finish(bar, fn=height_fn(hexc("f27aa0"), hexc("ffa8c4"), 0.0, 0.32))
    pts = []
    for i in range(32):
        t = i / 32 * math.tau
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 34 * d * 0.42, (z + 2) / 34 * d * 0.42))
    heart = P.prism("heart", pts[::-1], 0.27, 0.345)
    finish(heart, color=hexc("ffd0e0"))
    bubbles = [ell(f"bub{i}", (x * d, 0.3 + yy, z * d), (r,) * 3, seg=10, ring=6, color=WHITE)
               for i, (x, z, yy, r) in enumerate(((0.38, 0.22, 0.02, 0.09), (0.47, 0.08, 0.0, 0.06), (-0.4, -0.2, 0.0, 0.07)))]
    return [bar, heart] + bubbles, []


def b_sponge():
    """Bọt biển hồng, lỗ rỗ trên mặt và hai bên."""
    pink_lo, pink_hi, pore = hexc("ff5f8f"), hexc("ff9cba"), hexc("d63a6c")
    body = rbox("sponge", (0, 0.17, 0), (d * 0.98, 0.32, d * 0.66), bevel=0.09, seg=4, fn=height_fn(pink_lo, pink_hi, 0.02, 0.32))
    rnd = random.Random(21)
    parts = [body]
    for i in range(11):   # lỗ trên mặt
        x, z = rnd.uniform(-0.38, 0.38) * d, rnd.uniform(-0.24, 0.24) * d
        s = rnd.uniform(0.07, 0.12) * d
        parts.append(ell(f"pore{i}", (x, 0.325, z), (s, 0.03, s * rnd.uniform(0.8, 1.2)), seg=10, ring=5, color=pore))
    for i in range(6):    # lỗ ở mặt trước / sau
        x = rnd.uniform(-0.38, 0.38) * d
        zs = 1 if i % 2 == 0 else -1
        s = rnd.uniform(0.06, 0.1) * d
        parts.append(ell(f"sidePore{i}", (x, rnd.uniform(0.08, 0.24), zs * d * 0.33), (s, s, 0.03), seg=10, ring=5, color=pore))
    return parts, []


def b_loofah():
    """Bông tắm lưới: quả cầu xù, hai tông hồng xoắn, có dây treo trắng."""
    lo, hi = hexc("ff6f9f"), hexc("ffb3cc")
    ball = ell("puff", (0, 0.3, 0), (d * 0.95, d * 0.8, d * 0.95), seg=26, ring=16)
    P.blob_remesh(ball, 0.014, smooth_iter=3, noise=0.05, seed=9)
    P.decimate_to(ball, 1500)
    finish(ball, fn=lambda co: hi if math.sin(co.x * 28 + co.z * 18) * math.cos(co.z * 26 - co.y * 14) > 0.15 else lo)
    loop = torus("cord", (0, 0, 0), 0.1, 0.022, seg=24, mseg=8, color=WHITE)
    loop.rotation_euler = D.UE(90, 0, 0)   # standing loop, built at the origin so it turns in place
    D.apply_tf(loop)
    loop.location = D.U(0, 0.66, 0)
    D.apply_tf(loop)
    knot = ell("knot", (0, 0.56, 0), (0.08, 0.06, 0.08), seg=10, ring=6, color=WHITE)
    return [ball, loop, knot], []


# ---------------------------------------------------------------- nhóm chai (xanh lá)
def b_creamjar():
    """Hũ kem dưỡng tròn thấp: thân xanh lá, nắp trắng, nhãn kem."""
    g, dark = hexc("2fcf86"), hexc("1d9c5f")
    body = lathe("jar", [(0, 0.0), (d * 0.4, 0.0), (d * 0.46, 0.04), (d * 0.47, 0.3), (d * 0.42, 0.36), (0, 0.36)], seg=32,
                 fn=height_fn(dark, g, 0.0, 0.3))
    lid = lathe("lid", [(0, 0.34), (d * 0.45, 0.34), (d * 0.48, 0.38), (d * 0.48, 0.5), (d * 0.44, 0.54), (0, 0.55)], seg=32, color=WHITE)
    band = torus("band", (0, 0.2, 0), d * 0.47, 0.03, seg=32, mseg=6, color=hexc("fff6e0"))
    dot = ell("dot", (0, 0.56, 0), (d * 0.3, 0.02, d * 0.3), seg=20, ring=6, color=hexc("ff7aa2"))
    return [body, lid, band, dot], []


def b_shampoo():
    """Chai dầu gội dẹt có vòi bơm."""
    g, dark = hexc("2fcf86"), hexc("1d9c5f")
    body = rbox("bottle", (0, 0.36, 0), (d * 0.66, 0.72, d * 0.44), bevel=0.12, seg=5, fn=height_fn(dark, g, 0.0, 0.35))
    label = rbox("label", (0, 0.36, -d * 0.225), (d * 0.5, 0.34, 0.02), bevel=0.01, color=hexc("fff6e0"))
    stripe = rbox("stripe", (0, 0.41, -d * 0.232), (d * 0.36, 0.06, 0.012), bevel=0.0, color=hexc("ff7aa2"))
    neck = cyl("neck", (0, 0.76, 0), 0.16, 0.1, seg=18, color=WHITE)
    pump = cyl("pump", (0, 0.86, 0), 0.07, 0.14, seg=14, color=WHITE)
    head = rbox("pumpHead", (0, 0.95, -0.05), (0.13, 0.07, 0.24), bevel=0.025, color=WHITE)
    spout = cyl("spout", (0, 0.95, -0.2), 0.045, 0.1, rot=(90, 0, 0), seg=10, color=WHITE)
    glint = rbox("glint", (d * 0.2, 0.42, -d * 0.222), (0.03, 0.3, 0.012), bevel=0.0, color=WHITE)
    return [body, label, stripe, neck, pump, head, spout, glint], []


def b_toothpaste():
    """Tuýp kem đánh răng nằm trên mặt nước: thân xanh–trắng, nắp trắng, đuôi ép dẹt."""
    g, white = hexc("2fcf86"), hexc("f6fbff")
    tube = ell("tube", (0.02, 0.13, 0), (d * 0.78, 0.24, d * 0.46), seg=28, ring=14)   # fits its cell: no overlap in tight piles
    finish(tube, fn=lambda co: g if co.x > 0.06 or co.x < -0.18 else white)   # co.x Blender = x Unity
    crimp = rbox("crimp", (-d * 0.4, 0.13, 0), (0.08, 0.05, d * 0.46), bevel=0.015, color=g)
    shoulder = cone("shoulder", (d * 0.4, 0.13, 0), 0.09, 0.055, 0.08, rot=(0, 0, -90), seg=16, color=white)
    cap = cyl("cap", (d * 0.48, 0.13, 0), 0.12, 0.08, rot=(0, 0, 90), seg=16, color=white)
    stripe = rbox("stripe", (-0.02, 0.252, 0), (0.05, 0.01, d * 0.28), bevel=0.0, color=hexc("ff5f8f"))
    return [tube, crimp, shoulder, cap, stripe], []


def b_cup():
    """Cốc đánh răng xanh lá với hai bàn chải."""
    g, dark = hexc("35d07a"), hexc("1f9e5a")
    prof = [(0, 0.0), (d * 0.3, 0.0), (d * 0.33, 0.03), (d * 0.38, 0.5), (d * 0.36, 0.52), (d * 0.33, 0.5), (d * 0.28, 0.06), (0, 0.06)]
    cup = lathe("cup", prof, seg=28, fn=height_fn(dark, g, 0.0, 0.3))
    band = lathe("band", [(0, 0.3), (d * 0.37, 0.3), (d * 0.375, 0.36), (0, 0.36)], seg=28, color=hexc("fff6e0"))
    parts = [cup, band]
    for i, (col, tilt, yaw, x0) in enumerate(((hexc("ff6f9f"), 16, 20, -0.05), (hexc("4fa8ff"), -14, -30, 0.05))):
        # build the brush upright from y = 0, tip it about its foot, then stand the foot inside the cup
        handle = rbox(f"brush{i}", (0, 0.31, 0), (0.06, 0.62, 0.04), bevel=0.02, color=col)
        head = rbox(f"bristle{i}", (0.02, 0.58, 0), (0.07, 0.14, 0.08), bevel=0.02, color=WHITE)
        for ob in (handle, head):
            ob.rotation_euler = D.UE(0, yaw, tilt)
            D.apply_tf(ob)
            ob.location = D.U(x0, 0.22, 0)
            D.apply_tf(ob)
        parts += [handle, head]
    return parts, []


# ---------------------------------------------------------------- nhóm bình gốm (cam san hô, nứt dần theo máu)
dv = 0.68   # REF vase
CORAL, CORAL_DK = hexc("ff8a5c"), hexc("e0663a")


def b_teapot():
    """Ấm trà tròn: thân bầu, nắp có núm, vòi và quai (cùng tông cam san hô)."""
    prof = [(0, 0.0), (dv * 0.28, 0.0), (dv * 0.42, 0.08), (dv * 0.5, 0.22), (dv * 0.48, 0.36), (dv * 0.38, 0.46), (dv * 0.26, 0.5), (0, 0.5)]
    body = lathe("pot", prof, seg=30, fn=lambda co: WHITE if 0.2 < co.z < 0.26 else (CORAL_DK if co.z < 0.07 else CORAL))
    lid = lathe("lid", [(0, 0.48), (dv * 0.28, 0.48), (dv * 0.24, 0.55), (0, 0.57)], seg=24, color=CORAL_DK)
    knob = ell("knob", (0, 0.61, 0), (0.1, 0.09, 0.1), seg=12, ring=8, color=WHITE)
    spout = cone("spout", (0, 0.32, -dv * 0.5), 0.07, 0.035, 0.26, rot=(-55, 0, 0), seg=12, color=CORAL)
    handle = torus("handle", (0, 0, 0), 0.13, 0.035, seg=24, mseg=8, color=CORAL)
    handle.rotation_euler = D.UE(0, 90, 0)
    D.apply_tf(handle)
    handle.location = D.U(0, 0.28, dv * 0.5)
    D.apply_tf(handle)
    return [body, lid, knob, spout, handle], []


def b_bubblebomb():
    """Chùm 3 viên bom tắm nhỏ dính nhau (tím), có đốm trắng."""
    dd = 0.68
    balls = []
    for i, (x, z, r) in enumerate(((-0.12, 0.08, 0.27), (0.14, 0.06, 0.24), (0.0, -0.16, 0.25))):
        b_ = ell(f"b{i}", (x * dd * 1.4, r * 0.9, z * dd * 1.4), (r * 2 * dd * 1.1,) * 3, seg=20, ring=12)
        finish(b_, fn=lambda co, i=i: hexc(("9a63ff", "b48cff", "8a52f5")[i]) if math.sin(co.x * 50) * math.sin(co.y * 50) < 0.7 else hexc("e4d6ff"))
        balls.append(b_)
    spark = ell("Spark", (0, 0.62, 0), (dd * 0.2,) * 3, seg=10, ring=6, color=WHITE)
    return balls, [spark]


def b_jug():
    """Bình rót có quai và vòi."""
    prof = [(0, 0.0), (dv * 0.3, 0.0), (dv * 0.42, 0.1), (dv * 0.455, 0.26), (dv * 0.46, 0.29), (dv * 0.46, 0.33), (dv * 0.455, 0.36), (dv * 0.4, 0.5), (dv * 0.26, 0.64),
            (dv * 0.24, 0.74), (dv * 0.28, 0.78), (dv * 0.22, 0.79), (dv * 0.17, 0.72), (0, 0.7)]
    body = lathe("jug", prof, seg=30, fn=lambda co: WHITE if 0.28 < co.z < 0.345 else (CORAL_DK if co.z < 0.08 else CORAL))
    spout = cone("spout", (0, 0.72, -dv * 0.3), 0.07, 0.035, 0.18, rot=(-60, 0, 0), seg=12, color=CORAL)
    handle = torus("handle", (0, 0, 0), 0.13, 0.035, seg=24, mseg=8, color=CORAL)
    handle.rotation_euler = D.UE(0, 90, 0)
    D.apply_tf(handle)
    handle.location = D.U(0, 0.46, dv * 0.42)
    D.apply_tf(handle)
    return [body, spout, handle], []


def b_pot():
    """Hũ thấp có nắp và núm."""
    prof = [(0, 0.0), (dv * 0.36, 0.0), (dv * 0.48, 0.12), (dv * 0.5, 0.3), (dv * 0.44, 0.46), (dv * 0.36, 0.5), (0, 0.5)]
    pot = lathe("pot", prof, seg=30, fn=lambda co: WHITE if 0.2 < co.z < 0.26 else (CORAL_DK if co.z < 0.07 else CORAL))
    lid = lathe("lid", [(0, 0.48), (dv * 0.4, 0.48), (dv * 0.38, 0.53), (dv * 0.25, 0.6), (0, 0.62)], seg=28, color=hexc("ffa47a"))
    knob = ell("knob", (0, 0.67, 0), (0.12, 0.09, 0.12), seg=12, ring=8, color=WHITE)
    dots = [ell(f"dot{i}", (math.cos(i / 6 * math.tau) * dv * 0.49, 0.35, math.sin(i / 6 * math.tau) * dv * 0.49), (0.05, 0.05, 0.05), seg=8, ring=5, color=WHITE) for i in range(6)]
    return [pot, lid, knob] + dots, []


def b_flowerpot():
    """Chậu hoa tulip: chậu đất nung loe miệng, thân xanh, hai lá, bông tulip hồng cam."""
    prof = [(0, 0.0), (dv * 0.3, 0.0), (dv * 0.4, 0.34), (dv * 0.46, 0.35), (dv * 0.47, 0.45), (dv * 0.4, 0.46), (0, 0.44)]
    pot = lathe("pot", prof, seg=30, fn=lambda co: CORAL_DK if co.z > 0.335 else (CORAL if co.z > 0.05 else CORAL_DK))
    soil = cyl("soil", (0, 0.445, 0), dv * 0.78, 0.02, seg=24, color=hexc("8a5a3c"))
    stem = cyl("stem", (0, 0.6, 0), 0.05, 0.32, seg=10, color=hexc("4fbf6a"))
    leafL = ell("leafL", (-0.1, 0.56, 0), (0.1, 0.3, 0.05), rot=(0, 0, 28), seg=12, ring=8, color=hexc("62d07c"))
    leafR = ell("leafR", (0.09, 0.53, 0), (0.09, 0.24, 0.05), rot=(0, 0, -32), seg=12, ring=8, color=hexc("62d07c"))
    petals = []
    for i in range(3):
        a = i / 3 * math.tau
        pe = ell(f"petal{i}", (math.cos(a) * 0.05, 0.82, math.sin(a) * 0.05), (0.15, 0.22, 0.15), seg=14, ring=10)
        finish(pe, fn=lambda co: hexc("ff7aa2") if co.z > 0.86 else hexc("ff5c8a"))
        petals.append(pe)
    return [pot, soil, stem, leafL, leafR] + petals, []


def b_flowersoap():
    """Xà phòng hình hoa 6 cánh (hồng), nhụy tròn nhạt và vài bọt."""
    d = P.REF["soap"]
    pts = []
    for i in range(72):
        t = i / 72 * math.tau
        r = 0.33 + 0.13 * abs(math.cos(3 * t)) ** 0.6   # six round petals with soft notches
        pts.append((math.cos(t) * r * d, math.sin(t) * r * d))
    fl = P.prism("flower", pts[::-1], 0.04, 0.27)
    D.modifier_apply(fl, "BEVEL", width=0.06, segments=5, limit_method="ANGLE")
    finish(fl, fn=height_fn(hexc("f27aa0"), hexc("ffa8c4"), 0.04, 0.27))
    mid = ell("mid", (0, 0.27, 0), (d * 0.34, 0.08, d * 0.34), seg=20, ring=8, color=hexc("ffe0ea"))
    bubbles = [ell(f"bub{i}", (x * d, 0.3, z * d), (r,) * 3, seg=10, ring=6, color=WHITE)
               for i, (x, z, r) in enumerate(((0.32, -0.25, 0.08), (0.42, -0.1, 0.05)))]
    return [fl, mid] + bubbles, []


def b_saltflask():
    """Lọ muối tắm tròn (xanh lá): bầu tròn, cổ ngắn, nút bần, nơ hồng."""
    g, dark = hexc("2fcf86"), hexc("1d9c5f")
    body = ell("flask", (0, 0.3, 0), (d * 0.92, 0.6, d * 0.92), seg=26, ring=14)
    finish(body, fn=height_fn(dark, g, 0.0, 0.5))
    neck = cyl("neck", (0, 0.64, 0), 0.17, 0.14, seg=18, color=hexc("7fe8b4"))
    cork = cyl("cork", (0, 0.74, 0), 0.15, 0.1, seg=16, color=hexc("d9a066"))
    ribbon = torus("ribbon", (0, 0.62, 0), 0.095, 0.025, seg=20, mseg=6, color=hexc("ff7aa2"))
    band = cyl("band", (0, 0.3, 0), d * 0.95, 0.14, seg=30, color=hexc("fff6e0"))
    dots = [ell(f"salt{i}", (math.cos(a) * d * 0.476, 0.3, math.sin(a) * d * 0.476), (0.05, 0.05, 0.05), seg=8, ring=5, color=hexc("8fdcff"))
            for i, a in enumerate([k / 8 * math.tau for k in range(8)])]
    return [body, neck, cork, ribbon, band] + dots, []


def b_wateringcan():
    """Bình tưới cây (cam san hô): thân trụ, vòi dài chéo lên, sen tưới, quai cong trên đỉnh."""
    body = lathe("can", [(0, 0.0), (dv * 0.4, 0.0), (dv * 0.42, 0.04), (dv * 0.42, 0.42), (dv * 0.36, 0.5), (0, 0.5)], seg=30,
                 fn=lambda co: WHITE if 0.3 < co.z < 0.35 else (CORAL_DK if co.z < 0.05 else CORAL))
    spout = cone("spout", (-dv * 0.48, 0.38, 0), 0.06, 0.035, 0.42, rot=(0, 0, 50), seg=12, color=CORAL)
    rose = cyl("rose", (-dv * 0.72, 0.53, 0), 0.12, 0.05, rot=(0, 0, 50), seg=16, color=CORAL_DK)
    handle = torus("handle", (0, 0, 0), 0.17, 0.035, seg=28, mseg=8, color=CORAL)
    handle.rotation_euler = D.UE(90, 0, 0)
    D.apply_tf(handle)
    handle.location = D.U(dv * 0.06, 0.5, 0)
    D.apply_tf(handle)
    return [body, spout, rose, handle], []


def b_foamsoap():
    """Bánh xà phòng hồng đang sủi bọt: khối bo tròn, đống bọt trắng trên mặt."""
    d0 = P.REF["soap"]
    bar = rbox("bar", (0, 0.14, 0), (d0 * 0.95, 0.28, d0 * 0.7), bevel=0.08, seg=4, fn=height_fn(hexc("f27aa0"), hexc("ffa8c4"), 0.0, 0.28))
    rnd = random.Random(3)
    foam = []
    for i, (x, z, r) in enumerate(((0, 0, 0.2), (-0.12, 0.04, 0.15), (0.12, -0.03, 0.16), (0.03, 0.1, 0.12), (-0.05, -0.1, 0.12))):
        foam.append(ell(f"foam{i}", (x, 0.3 + r * 0.25, z), (r, r * 0.8, r), seg=12, ring=8, color=WHITE))
    bubbles = [ell(f"bub{i}", (x, 0.45 + y, z), (r,) * 3, seg=10, ring=6, color=hexc("e8f6ff"))
               for i, (x, y, z, r) in enumerate(((0.16, 0.05, 0.05, 0.07), (-0.14, 0.1, -0.04, 0.05)))]
    return [bar] + foam + bubbles, []


def b_mouthwash():
    """Chai nước súc miệng cao (xanh lá trong), nắp trắng to, nhãn sóng."""
    g, dark = hexc("2fcf86"), hexc("1d9c5f")
    body = lathe("bottle", [(0, 0.0), (d * 0.34, 0.0), (d * 0.36, 0.06), (d * 0.36, 0.56), (d * 0.24, 0.68), (d * 0.16, 0.72), (0, 0.72)], seg=26,
                 fn=lambda co: hexc("fff6e0") if 0.22 < co.z < 0.4 else lerp(dark, g, min(1, co.z / 0.5)))
    cap = cyl("cap", (0, 0.79, 0), d * 0.38, 0.14, seg=22, color=WHITE)
    ridge = torus("ridge", (0, 0.79, 0), d * 0.19, 0.012, seg=22, mseg=5, color=hexc("e6eef5"))
    wave = torus("wave", (0, 0.31, 0), d * 0.365, 0.018, seg=26, mseg=5, color=hexc("4fb0ff"))
    return [body, cap, ridge, wave], []


def b_heartmug():
    """Cốc sứ san hô, quai tròn, sọc trắng quanh thân, đầy cacao."""
    body = lathe("mug", [(0, 0.0), (dv * 0.36, 0.0), (dv * 0.4, 0.04), (dv * 0.4, 0.5), (dv * 0.36, 0.52), (dv * 0.33, 0.47), (0, 0.45)], seg=30,
                 fn=lambda co: CORAL_DK if co.z < 0.05 else (WHITE if 0.24 < co.z < 0.31 else CORAL))
    coffee = cyl("coffee", (0, 0.465, 0), dv * 0.68, 0.02, seg=24, color=hexc("7a4a2a"))
    handle = torus("handle", (0, 0, 0), 0.12, 0.035, seg=24, mseg=8, color=CORAL)
    handle.rotation_euler = D.UE(90, 0, 0)
    D.apply_tf(handle)
    handle.location = D.U(dv * 0.42, 0.26, 0)
    D.apply_tf(handle)
    return [body, coffee, handle], []


# ---------------------------------------------------------------- chồng bát (thay chồng đĩa: vẫn 3 phần Plate1..3 để game hất từng cái)
def bowl(i, dd, rim_hex="ff7aa2", body_hex="fbfaff"):
    rim = hexc(rim_hex)
    prof = [(0, 0.0), (dd * 0.22, 0.0), (dd * 0.3, 0.03), (dd * 0.44, 0.1), (dd * 0.48, 0.13), (dd * 0.46, 0.14),
            (dd * 0.41, 0.11), (dd * 0.28, 0.05), (0, 0.04)]
    b = lathe(f"Plate{i}", prof, seg=30, fn=lambda co: rim if co.z > 0.115 else hexc(body_hex))
    b.location = D.U(0, 0.02 + i * 0.09, 0)
    return b


def b_bowls_teal():
    dd = 0.68   # same stack, teal rims on soft-yellow bowls: a second colourway for the plates
    return [], [bowl(i, dd * (1.0 - (i - 1) * 0.08), "2fc4b2", "fff6d6") for i in (1, 2, 3)]


def b_bowls_lilac():
    dd = 0.68
    return [], [bowl(i, dd * (1.0 - (i - 1) * 0.08), "9b6bff", "f6f0ff") for i in (1, 2, 3)]


def b_bowls_peach():
    dd = 0.68   # orange rims on cream bowls
    return [], [bowl(i, dd * (1.0 - (i - 1) * 0.08), "ff8f4f", "fffaf0") for i in (1, 2, 3)]


def b_bowls_mint():
    dd = 0.68
    return [], [bowl(i, dd * (1.0 - (i - 1) * 0.08), "4fd39a", "f2fff6") for i in (1, 2, 3)]


def b_bowls():
    dd = 0.68
    return [], [bowl(i, dd * (1.0 - (i - 1) * 0.08)) for i in (1, 2, 3)]


# ---------------------------------------------------------------- bom tắm hình trái tim (vẫn tím, vẫn có Spark)
def b_heartbomb():
    dd = 0.68
    # classic heart curve, point toward the front (-z = the player), extruded then rounded off
    pts = []
    for i in range(48):
        t = i / 48 * math.tau
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 34 * dd, (z + 2) / 34 * dd))
    heart = P.prism("heart", pts[::-1], 0.06, 0.36)
    D.modifier_apply(heart, "BEVEL", width=0.11, segments=6, limit_method="ANGLE")   # soft pillowy edges
    P.blob_remesh(heart, 0.012, smooth_iter=12, noise=0.008, seed=5)
    P.decimate_to(heart, 1500)
    finish(heart, fn=height_fn(hexc("8a52f5"), hexc("b48cff"), 0.08, 0.36))
    rnd = random.Random(8)
    dots = []
    for i in range(7):   # fizzy white specks like the round bath bomb
        x, z = rnd.uniform(-0.3, 0.3) * dd, rnd.uniform(-0.18, 0.3) * dd
        dots.append(ell(f"dot{i}", (x, 0.37, z), (dd * 0.09, 0.03, dd * 0.09), seg=8, ring=5, color=WHITE))
    spark = ell("Spark", (0, 0.58, 0.06), (dd * 0.2,) * 3, seg=10, ring=6, color=WHITE)
    return [heart] + dots, [spark]


# ---------------------------------------------------------------- bom tắm hình sao (mint, cùng kiểu với tim)
def b_starbomb():
    dd = 0.7
    pts = []
    for i in range(10):   # 5-point star, points rounded off by the bevel + remesh
        t = i / 10 * math.tau + math.pi / 2
        r = 0.5 if i % 2 == 0 else 0.24
        pts.append((math.cos(t) * r * dd, math.sin(t) * r * dd))
    star = P.prism("star", pts[::-1], 0.06, 0.34)
    D.modifier_apply(star, "BEVEL", width=0.08, segments=6, limit_method="ANGLE")
    P.blob_remesh(star, 0.012, smooth_iter=10, noise=0.008, seed=9)
    P.decimate_to(star, 1500)
    finish(star, fn=height_fn(hexc("1fae8a"), hexc("6fe3c0"), 0.08, 0.34))
    rnd = random.Random(12)
    dots = []
    for i in range(6):
        a_ = rnd.uniform(0, math.tau); r_ = rnd.uniform(0.02, 0.14) * dd
        dots.append(ell(f"dot{i}", (math.cos(a_) * r_, 0.35, math.sin(a_) * r_), (dd * 0.08, 0.03, dd * 0.08), seg=8, ring=5, color=WHITE))
    spark = ell("Spark", (0, 0.56, 0), (dd * 0.2,) * 3, seg=10, ring=6, color=WHITE)
    return [star] + dots, [spark]


def b_cloudbomb():
    """Bom tắm đám mây: viền gợn 5 bướu, tím xanh, đốm trắng và một ngôi sao vàng nhỏ."""
    dd = 0.72
    pts = []
    for i in range(80):
        t = i / 80 * math.tau
        r = 0.36 + 0.09 * abs(math.sin(2.5 * t))   # 5 rounded puffs
        pts.append((math.cos(t) * r * dd * 1.12, math.sin(t) * r * dd * 0.86))
    cloud = P.prism("cloud", pts[::-1], 0.06, 0.34)
    D.modifier_apply(cloud, "BEVEL", width=0.09, segments=6, limit_method="ANGLE")
    P.blob_remesh(cloud, 0.012, smooth_iter=12, noise=0.006, seed=21)
    P.decimate_to(cloud, 1500)
    finish(cloud, fn=height_fn(hexc("7a6cf5"), hexc("bdb4ff"), 0.08, 0.34))
    rnd = random.Random(31)
    dots = []
    for i in range(6):
        x, z = rnd.uniform(-0.3, 0.3) * dd, rnd.uniform(-0.18, 0.18) * dd
        dots.append(ell(f"dot{i}", (x, 0.35, z), (dd * 0.08, 0.03, dd * 0.08), seg=8, ring=5, color=WHITE))
    st = []
    for i in range(10):
        t = i / 10 * math.tau + math.pi / 2
        r = 0.09 if i % 2 == 0 else 0.04
        st.append((math.cos(t) * r, math.sin(t) * r))
    star = P.prism("star", st[::-1], 0.3, 0.38)
    star.location = D.U(0.06, 0, 0.02)
    D.apply_tf(star)
    finish(star, fn=lambda co: hexc("ffd23f"))
    spark = ell("Spark", (0, 0.56, 0), (dd * 0.2,) * 3, seg=10, ring=6, color=WHITE)
    return [cloud, star] + dots, [spark]


def b_moonbomb():
    """Bom tắm trăng khuyết (tím) với ngôi sao nhỏ và đốm trắng."""
    dd = 0.72
    pts = []
    for i in range(48):   # outer arc
        t = -math.pi * 0.8 + i / 47 * math.pi * 1.6
        pts.append((math.cos(t) * 0.48 * dd, math.sin(t) * 0.48 * dd))
    ex, ez = math.cos(math.pi * 0.8) * 0.48, math.sin(math.pi * 0.8) * 0.48   # outer arc's top tip
    rb = math.hypot(ex + 0.2, ez); t0 = math.atan2(ez, ex + 0.2)   # bite circle (centred left) passing exactly through both tips
    for i in range(1, 47):   # inner arc, top tip -> bottom tip through the bite's right side (tips not repeated)
        t = t0 - i / 47 * 2 * t0
        pts.append(((-0.2 + math.cos(t) * rb) * dd, math.sin(t) * rb * dd))
    moon = P.prism("moon", pts[::-1], 0.06, 0.34)
    D.modifier_apply(moon, "BEVEL", width=0.07, segments=6, limit_method="ANGLE")
    P.blob_remesh(moon, 0.012, smooth_iter=10, noise=0.006, seed=17)
    P.decimate_to(moon, 1500)
    finish(moon, fn=height_fn(hexc("8a52f5"), hexc("c3a6ff"), 0.08, 0.34))
    st = []
    for i in range(10):
        t = i / 10 * math.tau + math.pi / 2
        r = 0.08 if i % 2 == 0 else 0.035
        st.append((0.33 * dd + math.cos(t) * r, math.sin(t) * r))
    star = P.prism("star", st[::-1], 0.3, 0.38)
    finish(star, fn=lambda co: hexc("ffd23f"))
    rnd = random.Random(5)
    dots = [ell(f"dot{i}", (0.3 * dd + rnd.uniform(-0.04, 0.04), 0.35, (0.2 if i % 2 else -0.2) * dd + rnd.uniform(-0.05, 0.05)), (dd * 0.07, 0.03, dd * 0.07), seg=8, ring=5, color=WHITE) for i in range(4)]
    spark = ell("Spark", (0, 0.56, 0), (dd * 0.2,) * 3, seg=10, ring=6, color=WHITE)
    return [moon, star] + dots, [spark]


# ---------------------------------------------------------------- khối gỗ chữ cái (thùng thứ 2: đồ chơi trẻ em, chữ "A" trên mặt)
def b_toyblock_b():
    w, h = P.REF["crate"]   # red block, mint face, letter "B": a stem and two bumps
    body = rbox("body", (0, 0.3, 0), (w * 0.94, 0.6, h * 0.94), bevel=0.07, seg=3, fn=height_fn(hexc("d93a3a"), hexc("ff6060"), 0.0, 0.6))
    face = rbox("face", (0, 0.61, 0), (w * 0.72, 0.03, h * 0.72), bevel=0.03, seg=2, color=hexc("c6f0dc"))
    ink = hexc("2f6fd0")
    stem = rbox("stem", (0.07, 0.635, 0), (0.06, 0.03, 0.4), bevel=0.0, color=ink)
    bumps = []
    for k, z in enumerate((0.1, -0.1)):
        t = torus(f"bump{k}", (0, 0, 0), 0.085, 0.028, seg=20, mseg=6, color=ink)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(t.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > 0.0], context="VERTS")   # half ring = the bump of the B
        bm.to_mesh(t.data); bm.free()
        t.location = D.U(0.07, 0.635, z)
        D.apply_tf(t)
        bumps.append(t)
    return [body, face, stem] + bumps, []


def b_giftbox():
    """Hộp quà: thân xanh bạc hà, nắp nhô, ruy băng hồng chữ thập và nơ hai cánh."""
    w, h = P.REF["crate"]
    body = rbox("body", (0, 0.25, 0), (w * 0.9, 0.5, h * 0.9), bevel=0.05, seg=3, fn=height_fn(hexc("2fbf9a"), hexc("6fe3c0"), 0.0, 0.5))
    lid = rbox("lid", (0, 0.54, 0), (w * 0.98, 0.12, h * 0.98), bevel=0.04, seg=3, color=hexc("7aeacb"))
    pink, pink_dk = hexc("ff6f9f"), hexc("e8487f")
    rx = rbox("ribX", (0, 0.305, 0), (0.12, 0.62, h * 0.995), bevel=0.01, seg=1, color=pink)
    rz = rbox("ribZ", (0, 0.305, 0), (w * 0.995, 0.62, 0.12), bevel=0.01, seg=1, color=pink)
    loopL = ell("loopL", (-0.11, 0.66, 0), (0.22, 0.14, 0.12), rot=(0, 0, 25), seg=14, ring=8, color=pink)
    loopR = ell("loopR", (0.11, 0.66, 0), (0.22, 0.14, 0.12), rot=(0, 0, -25), seg=14, ring=8, color=pink)
    knot = ell("knot", (0, 0.65, 0), (0.1, 0.1, 0.1), seg=12, ring=8, color=pink_dk)
    return [body, lid, rx, rz, loopL, loopR, knot], []


def b_cardbox():
    """Thùng các-tông dán băng keo, nắp gấp hé, nhãn đỏ."""
    w, h = P.REF["crate"]
    body = rbox("body", (0, 0.27, 0), (w * 0.9, 0.54, h * 0.9), bevel=0.03, seg=2, fn=height_fn(hexc("c08a4e"), hexc("dcae74"), 0.0, 0.54))
    tape = rbox("tape", (0, 0.545, 0), (0.14, 0.02, h * 0.92), bevel=0.005, seg=1, color=hexc("f0d9a8"))
    tapeF = rbox("tapeF", (0, 0.46, -h * 0.455), (0.14, 0.18, 0.012), bevel=0.0, color=hexc("f0d9a8"))
    flapL = rbox("flapL", (-w * 0.3, 0.6, 0), (w * 0.34, 0.025, h * 0.86), bevel=0.01, seg=1, rot=(0, 0, 18), color=hexc("d8a468"))
    label = rbox("label", (w * 0.22, 0.25, -h * 0.455), (0.17, 0.12, 0.012), bevel=0.0, color=hexc("ff5c5c"))
    return [body, tape, tapeF, flapL, label], []


def b_toyblock():
    w, h = P.REF["crate"]
    body = rbox("body", (0, 0.3, 0), (w * 0.94, 0.6, h * 0.94), bevel=0.07, seg=3, fn=height_fn(hexc("2f7fe0"), hexc("5fb0ff"), 0.0, 0.6))
    face = rbox("face", (0, 0.61, 0), (w * 0.72, 0.03, h * 0.72), bevel=0.03, seg=2, color=hexc("ffd34d"))
    red = hexc("ff4f4f")
    legL = rbox("legL", (-0.08, 0.635, 0), (0.07, 0.03, 0.4), bevel=0.0, rot=(0, -20, 0), color=red)
    legR = rbox("legR", (0.08, 0.635, 0), (0.07, 0.03, 0.4), bevel=0.0, rot=(0, 20, 0), color=red)
    bar = rbox("bar", (0, 0.636, 0.05), (0.17, 0.03, 0.06), bevel=0.0, color=red)
    return [body, face, legL, legR, bar], []


# ---------------------------------------------------------------- bánh donut (thay bánh quy: cùng tông bột nâu vàng)
# ---------------------------------------------------------------- macaron (bánh quy thứ 2: hai vỏ pastel + nhân kem)
def b_macaron():
    dc = 0.74
    shell = hexc("ffb3c9")
    bot = ell("bot", (0, 0.1, 0), (dc * 0.48, 0.1, dc * 0.48), seg=24, ring=10, color=shell)
    foot = cyl("foot", (0, 0.13, 0), dc * 0.47, 0.05, seg=24, color=hexc("ff9ab8"))
    cream = cyl("cream", (0, 0.2, 0), dc * 0.43, 0.08, seg=24, color=hexc("fff4e6"))
    top = ell("top", (0, 0.3, 0), (dc * 0.48, 0.13, dc * 0.48), seg=24, ring=12, color=shell)
    return [bot, foot, cream, top], []


def b_cupcake():
    dc = 0.66   # cupcake: striped paper cup, swirl of pink frosting, cherry on top
    cup = lathe("cup", [(0, 0.0), (dc * 0.3, 0.0), (dc * 0.4, 0.22), (0, 0.22)], seg=24,
                fn=lambda co: hexc("4fa8ff") if int((math.atan2(co.y, co.x) + math.pi) / (math.tau / 12)) % 2 == 0 else hexc("9fd0ff"))
    fro1 = torus("fro1", (0, 0.27, 0), dc * 0.3, dc * 0.13, seg=24, mseg=10, color=hexc("ffb3c9"))
    fro2 = torus("fro2", (0, 0.37, 0), dc * 0.19, dc * 0.1, seg=20, mseg=8, color=hexc("ffc7d6"))
    top = ell("top", (0, 0.44, 0), (dc * 0.22, 0.12, dc * 0.22), seg=16, ring=8, color=hexc("ffd6e4"))
    cherry = ell("cherry", (0, 0.53, 0), (0.13, 0.13, 0.13), seg=12, ring=8, color=hexc("ff3b4f"))
    return [cup, fro1, fro2, top, cherry], []


def b_waffle():
    """Bánh waffle vuông: lưới gờ nổi, miếng bơ và giọt mật ong."""
    w = 0.62
    base = rbox("base", (0, 0.07, 0), (w, 0.14, w), bevel=0.05, seg=3, color=hexc("e8a24a"))
    ridges = []
    for i in range(5):
        o = (i - 2) / 2 * w * 0.4
        ridges.append(rbox(f"rx{i}", (o, 0.16, 0), (0.045, 0.06, w * 0.94), bevel=0.018, seg=2, color=hexc("f7c46a")))
        ridges.append(rbox(f"rz{i}", (0, 0.16, o), (w * 0.94, 0.06, 0.045), bevel=0.018, seg=2, color=hexc("f7c46a")))
    butter = rbox("butter", (0.03, 0.22, -0.02), (0.17, 0.07, 0.15), bevel=0.025, seg=2, rot=(0, 18, 0), color=hexc("fff2a8"))
    syrup = [ell(f"syr{i}", (x, 0.19, z), (sx, 0.04, sz), seg=14, ring=6, color=hexc("c9701f"))
             for i, (x, z, sx, sz) in enumerate(((-0.08, 0.07, 0.24, 0.2), (0.12, 0.1, 0.13, 0.12), (-0.14, -0.12, 0.1, 0.1)))]
    return [base, butter] + ridges + syrup, []


def b_pancakes():
    """Chồng 3 bánh pancake, mật ong chảy, miếng bơ và quả dâu."""
    dc = 0.66
    cakes = [cyl(f"cake{i}", (0, 0.06 + i * 0.1, 0), dc * (0.92 - i * 0.04), 0.09, seg=28, color=hexc("e8a24a") if i % 2 == 0 else hexc("f2b45e")) for i in range(3)]
    syrup = cyl("syrup", (0, 0.305, 0), dc * 0.7, 0.03, seg=24, color=hexc("c9701f"))
    drips = [ell(f"drip{i}", (math.cos(a) * dc * 0.4, 0.24, math.sin(a) * dc * 0.4), (0.07, 0.14, 0.07), seg=8, ring=6, color=hexc("c9701f")) for i, a in enumerate((0.4, 2.3, 4.2))]
    butter = rbox("butter", (-0.04, 0.35, 0.02), (0.15, 0.06, 0.13), bevel=0.02, seg=2, rot=(0, 20, 0), color=hexc("fff2a8"))
    berry = ell("berry", (0.1, 0.39, -0.05), (0.13, 0.15, 0.13), seg=12, ring=8, color=hexc("ff3b4f"))
    leaf = ell("leaf", (0.1, 0.47, -0.05), (0.1, 0.03, 0.1), seg=8, ring=4, color=hexc("4fbf6a"))
    return cakes + [syrup, butter, berry, leaf] + drips, []


def b_donut():
    dc = 0.64
    dough = torus("dough", (0, 0.14, 0), dc * 0.3, dc * 0.17, seg=24, mseg=10, fn=height_fn(hexc("d98a3a"), hexc("f0b066"), 0.05, 0.2))
    dough.scale.z = 0.85
    D.apply_tf(dough)
    glaze = torus("glaze", (0, 0, 0), dc * 0.3, dc * 0.165, seg=24, mseg=10, color=hexc("ff8fb8"))
    glaze.scale.z = 0.45   # squash about its own centre, then lift so it sits on the top of the dough
    D.apply_tf(glaze)
    glaze.location = D.U(0, 0.245, 0)
    D.apply_tf(glaze)
    rnd = random.Random(31)
    cols = [hexc("ffffff"), hexc("4fa8ff"), hexc("ffd34d"), hexc("7be07b")]
    sprinkles = []
    for i in range(12):
        a = i / 12 * math.tau + rnd.uniform(-0.2, 0.2)
        r = dc * rnd.uniform(0.22, 0.38)
        sprinkles.append(rbox(f"spr{i}", (math.cos(a) * r, 0.315, math.sin(a) * r), (0.06, 0.02, 0.02), bevel=0.0, rot=(0, rnd.uniform(0, 180), 0), color=cols[i % 4]))
    return [dough, glaze] + sprinkles, []


# ---------------------------------------------------------------- đá: chồng sỏi xám (khối cứng)
def b_mossrock():
    w, h = P.REF["stone"]   # one chunky boulder with a moss cap: still grey = still unbreakable
    lo, hi = P.STONE_DARK, lerp(P.STONE, WHITE, 0.2)
    moss, moss_hi = hexc("6f8f5a"), hexc("8aa874")
    rock = ell("rock", (0, 0.24, 0), (w * 1.0, 0.48, h * 0.95), seg=24, ring=14)
    P.blob_remesh(rock, 0.02, smooth_iter=4, noise=0.04, seed=17)
    P.decimate_to(rock, 1200)

    def col(co):
        if co.z > 0.43 + 0.03 * math.sin(co.x * 18) * math.cos(co.y * 15) and co.x - co.y * 0.6 > -0.05:
            return lerp(moss, moss_hi, min(1, max(0, (co.z - 0.43) / 0.06)))
        return lerp(lo, hi, min(1, max(0, (co.z - 0.02) / 0.4)))
    P.finish(rock, fn=col, angle=40)
    flowers = [ell(f"fl{i}", (x * w, 0.47, z * h), (0.05, 0.03, 0.05), seg=8, ring=5, color=c)
               for i, (x, z, c) in enumerate(((-0.15, 0.1, WHITE), (0.12, -0.05, hexc("ffd34d")), (0.02, 0.18, WHITE)))]
    return [rock] + flowers, []


def b_cairn():
    w, h = P.REF["stone"]   # stacked zen stones, flattest at the bottom (still grey = unbreakable)
    lo, hi = P.STONE_DARK, lerp(P.STONE, WHITE, 0.25)
    stones = []
    y = 0.0
    for i, (sx, sy, sz, dx) in enumerate(((1.0, 0.2, 0.92, 0.0), (0.76, 0.17, 0.7, 0.04), (0.54, 0.15, 0.5, -0.03), (0.34, 0.13, 0.32, 0.02))):
        st = ell(f"s{i}", (dx * w, y + sy / 2, 0), (w * sx, sy, h * sz), seg=22, ring=10)
        P.finish(st, fn=lambda co: lerp(lo, hi, min(1, max(0, (co.z - 0.02) / 0.6))), angle=40)
        stones.append(st); y += sy * 0.85
    return stones, []


def b_pebbles():
    w, h = P.REF["stone"]
    lo, hi = P.STONE_DARK, lerp(P.STONE, WHITE, 0.2)
    stones = [ell("p1", (0, 0.13, 0), (w * 1.0, 0.26, h * 0.9), seg=24, ring=12),
              ell("p2", (w * 0.05, 0.33, h * 0.02), (w * 0.72, 0.2, h * 0.64), rot=(0, 25, 0), seg=22, ring=12),
              ell("p3", (-w * 0.02, 0.48, 0), (w * 0.44, 0.15, h * 0.4), rot=(0, -20, 0), seg=20, ring=10)]
    for st in stones:
        P.finish(st, fn=lambda co: lerp(lo, hi, min(1, max(0, (co.z - 0.02) / 0.55))), angle=40)
    return stones, []


def b_geode():
    """Đá hốc tinh thể: tảng đá xám tròn, trên đỉnh mọc chùm tinh thể tím nhạt."""
    w, h = P.REF["stone"]
    lo, hi = P.STONE_DARK, lerp(P.STONE, WHITE, 0.2)
    rock = ell("rock", (0, 0.2, 0), (w * 0.98, 0.4, h * 0.9), seg=24, ring=12)
    P.finish(rock, fn=lambda co: lerp(lo, hi, min(1, max(0, (co.z - 0.02) / 0.4))), angle=40)
    xs = []
    for i, (x, z, ht, tilt, yaw) in enumerate(((0, 0, 0.22, 0, 0), (0.1, 0.03, 0.16, 26, 30), (-0.09, 0.05, 0.15, 24, 150), (0.02, -0.1, 0.14, 28, 260), (-0.06, -0.06, 0.11, 30, 210))):
        c = cone(f"xtal{i}", (x, 0.38 + ht * 0.4, z), 0.075, 0.035, ht, rot=(tilt, yaw, 0), seg=6, color=lerp(hexc("b48cff"), hexc("e4d6ff"), i / 5))
        xs.append(c)
    return [rock] + xs, []


def b_stoneturtle():
    """Rùa đá: mai vòm xám có vân ô, đầu và bốn chân tròn nhô ra."""
    w, h = P.REF["stone"]
    lo, hi, dk = P.STONE_DARK, lerp(P.STONE, WHITE, 0.25), lerp(P.STONE_DARK, hexc("000000"), 0.35)
    shell = ell("shell", (0, 0.2, 0.02), (w * 0.86, 0.46, h * 0.8), seg=28, ring=14)
    def shell_fn(co):
        a = math.atan2(co.y, co.x); ring = co.z
        seam = abs(math.sin(a * 3)) < 0.2 or 0.29 < ring < 0.33
        return dk if seam and ring > 0.12 else lerp(lo, hi, min(1, max(0, (ring - 0.05) / 0.38)))
    P.finish(shell, fn=shell_fn, angle=40)
    rim = torus("rim", (0, 0.1, 0.02), w * 0.4, 0.04, seg=32, mseg=8, color=lo)
    rim.scale.y = h / w
    D.apply_tf(rim)
    head = ell("head", (0, 0.22, -h * 0.5), (0.26, 0.22, 0.28), seg=16, ring=10, color=hi)
    eyes = [ell(f"eye{i}", (sx * 0.055, 0.25, -h * 0.58), (0.04, 0.05, 0.03), seg=8, ring=5, color=hexc("2a2a3a")) for i, sx in enumerate((-1, 1))]
    feet = [ell(f"foot{i}", (sx * w * 0.36, 0.06, sz * h * 0.3), (0.16, 0.1, 0.16), seg=12, ring=8, color=lerp(lo, hi, 0.5))
            for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]
    return [shell, rim, head] + eyes + feet, []


# ---------------------------------------------------------------- giỏ mây (thay thùng gỗ: cùng tông gỗ, nứt dần theo máu)
def b_basket():
    w, h = P.REF["crate"]
    light, dark = P.WOOD_LIGHT, P.WOOD_DARK
    body = rbox("basket", (0, 0.24, 0), (w * 0.92, 0.48, h * 0.92), bevel=0.08, seg=4, color=P.WOOD)
    parts = [body]
    for i, y in enumerate((0.1, 0.22, 0.34, 0.46)):   # woven bands around the sides, alternating tone
        parts.append(rbox(f"band{i}", (0, y, 0), (w * 0.95, 0.07, h * 0.95), bevel=0.03, seg=2, color=light if i % 2 == 0 else dark))
    t = 0.06
    for i, (pos, size) in enumerate((((0, 0.5, h / 2 - t / 2), (w, 0.06, t)), ((0, 0.5, -h / 2 + t / 2), (w, 0.06, t)),
                                     ((w / 2 - t / 2, 0.5, 0), (t, 0.06, h)), ((-w / 2 + t / 2, 0.5, 0), (t, 0.06, h)))):
        parts.append(rbox(f"rim{i}", pos, size, bevel=0.02, seg=2, color=dark))
    parts.append(rbox("inner", (0, 0.47, 0), (w * 0.82, 0.02, h * 0.82), bevel=0.0, color=hexc("7a4a22")))
    parts.append(rbox("towel", (0.03, 0.53, -0.06), (w * 0.5, 0.12, h * 0.42), bevel=0.05, seg=3, rot=(0, 14, 0), color=hexc("7fd0f0")))
    parts.append(rbox("towelStripe", (0.03, 0.595, -0.06), (w * 0.5, 0.01, 0.045), bevel=0.0, rot=(0, 14, 0), color=WHITE))
    return parts, []


# ---------------------------------------------------------------- phao vịt (thay phao tròn: vẫn sọc đỏ trắng, game làm xẹp dần)
def b_donutring():
    dr = 0.80   # inflatable sprinkle-donut float: pink icing over a tan ring
    tor = torus("ring", (0, 0.13, 0), dr * 0.33, dr * 0.17, seg=32, mseg=12,
                fn=lambda co: hexc("ff8fbf") if co.z > 0.02 else hexc("f2c27a"))
    tor.scale.z = 0.85
    D.apply_tf(tor)
    rnd = random.Random(44)
    cols = [WHITE, hexc("4fa8ff"), hexc("ffd34d"), hexc("7be07b")]
    spr = []
    for i in range(14):
        a_ = i / 14 * math.tau + rnd.uniform(-0.15, 0.15)
        r_ = dr * 0.33 + rnd.uniform(-0.06, 0.06)
        spr.append(rbox(f"spr{i}", (math.cos(a_) * r_, 0.27, math.sin(a_) * r_), (0.07, 0.025, 0.025), bevel=0.0, rot=(0, rnd.uniform(0, 180), 0), color=cols[i % 4]))
    return [tor] + spr, []


def b_lifebuoy():
    """Phao cứu sinh: 4 sọc đỏ / 4 sọc trắng, dây thừng vàng nhạt quấn 4 chỗ."""
    dr = 0.80
    red = hexc("ff4f5e")
    tor = torus("ring", (0, 0.13, 0), dr * 0.33, dr * 0.16, seg=40, mseg=12,
                fn=lambda co: red if int((math.atan2(co.y, co.x) + math.pi) / (math.tau / 8)) % 2 == 0 else WHITE)
    tor.scale.z = 0.85
    D.apply_tf(tor)
    ropes = []
    for i in range(4):
        a_ = (i + 0.5) / 4 * math.tau + math.pi / 8
        rp = torus(f"rope{i}", (0, 0, 0), dr * 0.16, 0.022, seg=16, mseg=6, color=hexc("f2dca0"))
        rp.rotation_euler = D.UE(0, 0, 90)
        D.apply_tf(rp)
        rp.rotation_euler = D.UE(0, -math.degrees(a_), 0)
        D.apply_tf(rp)
        rp.location = D.U(math.cos(a_) * dr * 0.33, 0.13, math.sin(a_) * dr * 0.33)
        D.apply_tf(rp)
        ropes.append(rp)
    return [tor] + ropes, []


def b_melonring():
    """Phao dưa hấu: vỏ xanh ngoài, viền trắng, ruột đỏ phía trong, hạt đen trên mặt."""
    dr = 0.80
    R = dr * 0.33
    def fn(co):
        rr = math.hypot(co.x, co.y)
        return hexc("2fa84f") if rr > R + dr * 0.1 else (hexc("f4fff0") if rr > R + dr * 0.06 else hexc("ff5c6c"))
    tor = torus("ring", (0, 0.13, 0), R, dr * 0.16, seg=40, mseg=12, fn=fn)
    tor.scale.z = 0.85
    D.apply_tf(tor)
    seeds = []
    for i in range(10):
        a_ = i / 10 * math.tau + 0.2
        r_ = R - dr * 0.02 + (0.03 if i % 2 else -0.03)
        seeds.append(ell(f"seed{i}", (math.cos(a_) * r_, 0.25, math.sin(a_) * r_), (0.035, 0.02, 0.055), rot=(0, -math.degrees(a_), 0), seg=8, ring=5, color=hexc("2a1f2a")))
    return [tor] + seeds, []


def b_flamingoring():
    dr = 0.80   # pink flamingo float: plain pink ring, long neck + head with a dark-tipped beak
    pink, deep = hexc("ff8fb8"), hexc("f0609a")
    tor = torus("ring", (0, 0.13, 0), dr * 0.33, dr * 0.17, seg=32, mseg=12, fn=lambda co: deep if co.z < -0.04 else pink)
    tor.scale.z = 0.85
    D.apply_tf(tor)
    neck = cyl("neck", (0, 0.34, -dr * 0.36), 0.085, 0.26, seg=14, color=pink)
    head = ell("head", (0, 0.52, -dr * 0.38), (0.27, 0.24, 0.27), seg=18, ring=12, color=pink)
    beak = ell("beak", (0, 0.48, -dr * 0.38 - 0.17), (0.12, 0.09, 0.17), seg=12, ring=8, color=hexc("fff0e6"))
    tip = ell("tip", (0, 0.45, -dr * 0.38 - 0.25), (0.08, 0.07, 0.08), seg=10, ring=6, color=hexc("3a2a3a"))
    eyes = [ell(f"eye{s_}", (s_ * 0.09, 0.57, -dr * 0.38 - 0.1), (0.05, 0.06, 0.03), seg=8, ring=6, color=hexc("231a33")) for s_ in (-1, 1)]
    return [tor, neck, head, beak, tip] + eyes, []


def b_duckring():
    dr = 0.80
    red = hexc("ff4a55")

    def stripes(co):
        a = math.atan2(co.y, co.x)
        return red if int((a + math.pi) / (math.tau / 8)) % 2 == 0 else WHITE
    tor = torus("ring", (0, 0.13, 0), dr * 0.33, dr * 0.17, seg=32, mseg=12, fn=stripes)
    tor.scale.z = 0.85
    D.apply_tf(tor)
    yellow, beak = hexc("ffd83c"), hexc("ff9a1f")
    head = ell("head", (0, 0.36, -dr * 0.36), (0.26, 0.26, 0.24), seg=18, ring=12, color=yellow)
    bill = ell("bill", (0, 0.33, -dr * 0.36 - 0.14), (0.14, 0.06, 0.12), seg=12, ring=6, color=beak)
    eyes = [ell(f"eye{s_}", (s_ * 0.07, 0.42, -dr * 0.36 - 0.1), (0.05, 0.06, 0.03), seg=8, ring=6, color=hexc("231a33")) for s_ in (-1, 1)]
    tail = cone("tail", (0, 0.24, dr * 0.42), 0.09, 0.01, 0.16, rot=(-60, 0, 0), seg=10, color=yellow)
    return [tor, head, bill, tail] + eyes, []


# ---------------------------------------------------------------- domino pastel (cùng hình, chỉ đổi màu thân: hàng domino bớt đơn điệu)
def domino_colored(body_hex):
    def fn():
        w, h = P.REF["domino"]
        body = rbox("body", (0, 0.35, 0), (w, 0.7, h), bevel=0.04, seg=3, color=hexc(body_hex))
        ink = hexc("4a4570")
        parts = [body, rbox("line", (0, 0.7, 0), (w * 0.8, 0.012, 0.022), bevel=0.0, color=ink)]
        for s_ in (-1, 1):
            for k in range(s_ == 1 and 2 or 1):
                off = 0 if s_ < 0 else (k - 0.5) * h * 0.16
                parts.append(ell(f"pip{s_}{k}", (0, 0.7, s_ * h * 0.25 + off), (0.075, 0.03, 0.075), seg=10, ring=6, color=ink))
        return parts, []
    return fn


VARIANTS = {
    "soap_v1": (b_sponge, 6, hexc("ffc2d4")),
    "soap_v2": (b_loofah, 7, hexc("ffd6e4")),
    "soap_v3": (b_ovalsoap, 6, hexc("ffd6e4")),
    "soap_v4": (b_ducksoap, 6, hexc("ffd6e4")),
    "soap_v5": (b_flowersoap, 6, hexc("ffd6e4")),
    "soap_v6": (b_foamsoap, 6, hexc("ffd6e4")),
    "glass_v1": (b_shampoo, 7, hexc("bff0d8")),
    "glass_v2": (b_toothpaste, 6, hexc("ffffff")),
    "glass_v3": (b_cup, 7, hexc("1f9e5a")),
    "glass_v4": (b_creamjar, 7, hexc("bff0d8")),
    "glass_v5": (b_saltflask, 7, hexc("bff0d8")),
    "glass_v6": (b_mouthwash, 7, hexc("bff0d8")),
    "vase_v1": (b_jug, 7, hexc("d9704a")),
    "vase_v2": (b_pot, 7, hexc("d9704a")),
    "vase_v3": (b_teapot, 7, hexc("d9704a")),
    "vase_v4": (b_flowerpot, 7, hexc("d9704a")),
    "vase_v5": (b_wateringcan, 7, hexc("d9704a")),
    "vase_v6": (b_heartmug, 7, hexc("d9704a")),
    "plates_v1": (b_bowls, 0, None),
    "plates_v2": (b_bowls_teal, 0, None),
    "plates_v3": (b_bowls_lilac, 0, None),
    "plates_v4": (b_bowls_peach, 0, None),
    "plates_v5": (b_bowls_mint, 0, None),
    "bathbomb_v1": (b_heartbomb, 8, hexc("e4d6ff")),
    "cookie_v1": (b_donut, 7, hexc("f7d08a")),
    "cookie_v2": (b_macaron, 6, hexc("fff4e6")),
    "cookie_v3": (b_cupcake, 6, hexc("f7d08a")),
    "cookie_v4": (b_waffle, 6, hexc("f7d08a")),
    "cookie_v5": (b_pancakes, 6, hexc("f7d08a")),
    "stone_v1": (b_pebbles, 0, None),
    "stone_v2": (b_mossrock, 0, None),
    "stone_v3": (b_cairn, 0, None),
    "stone_v4": (b_geode, 0, None),
    "stone_v5": (b_stoneturtle, 0, None),
    "crate_v1": (b_basket, 8, hexc("f3cf98")),
    "crate_v2": (b_toyblock, 8, hexc("cfe6ff")),
    "crate_v3": (b_toyblock_b, 8, hexc("ffd6d6")),
    "crate_v4": (b_giftbox, 8, hexc("d6fff0")),
    "crate_v5": (b_cardbox, 8, hexc("f0d9a8")),
    "ring_v1": (b_duckring, 0, None),
    "ring_v2": (b_donutring, 0, None),
    "ring_v3": (b_flamingoring, 0, None),
    "ring_v4": (b_lifebuoy, 0, None),
    "ring_v5": (b_melonring, 0, None),
    "bathbomb_v2": (b_starbomb, 8, hexc("d6fff0")),
    "bathbomb_v3": (b_bubblebomb, 8, hexc("e4d6ff")),
    "bathbomb_v4": (b_cloudbomb, 8, hexc("e4e0ff")),
    "bathbomb_v5": (b_moonbomb, 8, hexc("e4d6ff")),
    "domino_v1": (domino_colored("ffc7d6"), 0, None),
    "domino_v2": (domino_colored("c6f0dc"), 0, None),
    "domino_v3": (domino_colored("fff0a0"), 0, None),
    "domino_v4": (domino_colored("ddd2ff"), 0, None),
    "domino_v5": (domino_colored("ffd2b0"), 0, None),
}


def main():
    for k, (fn, n, inner) in VARIANTS.items():
        P.BLOCKS[k] = fn
        F.FRAC[k] = (n, inner)
    only = [a for a in sys.argv[1:] if a in VARIANTS]   # optional: build just the named variants
    for k in (only or VARIANTS):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root = P.build_block(k)
        P.export(root, os.path.join(P.OUT_PROPS, f"Prop_{k}.fbx"), os.path.join(P.OUT_GLB, f"Prop_{k}.glb"))
        print(f"variant {k:9s} tris={P.tris_of(root):6d}")
        if VARIANTS[k][1] == 0:   # plates: the game flips each plate, no pre-cut pieces
            continue
        froot, chunks = F.fracture(k)
        P.export(froot, os.path.join(P.OUT_PROPS, f"Prop_{k}_Frac.fbx"), os.path.join(P.OUT_GLB, f"Prop_{k}_Frac.glb"))
        print(f"   frac chunks={len(chunks)}")


if __name__ == "__main__":
    main()
