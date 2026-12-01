"""Duck Smash – sinh mesh cho các khối (block) và bàn chơi (bồn tắm + thảm) bằng Blender headless.

Chạy:   python Blender/build_props.py            (cần bpy==5.3.0, chạy sau build_ducks.py nếu muốn ảnh có vịt)
        python Blender/build_props.py --no-render

Quy ước giống build_ducks.py: viết tọa độ theo Unity (x, y-lên, z-trước), màu là vertex color sRGB.
- Khối:  Models/FBX/Props/Prop_<type>.fbx  ->  Prop_<type> / { Mesh, + phần riêng: Spark, IceShell, Arrow, Glow, Plate1..3 }
  Mỗi khối dựng ở "kích thước chuẩn" (REF bên dưới, đơn vị Unity); DuckMeshArt.cs scale theo kích thước thật trong màn chơi.
- Bàn chơi: Models/FBX/Board/Board_Tub.fbx (bồn + vòi + xà phòng + bọt, đặt đúng tọa độ thế giới), Board_Rug.fbx (thảm).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

import build_ducks as D  # noqa: E402  (helpers: ellipsoid, cylinder, cone, paint, join, ...)

ROOT = D.ROOT
OUT_PROPS = os.path.join(ROOT, "Models", "FBX", "Props")
OUT_BOARD = os.path.join(ROOT, "Models", "FBX", "Board")
OUT_GLB = os.path.join(ROOT, "Models", "GLB")
OUT_PREV = os.path.join(ROOT, "Previews")
for d in (OUT_PROPS, OUT_BOARD, OUT_GLB, OUT_PREV):
    os.makedirs(d, exist_ok=True)
RENDER = "--no-render" not in sys.argv

hexc, lerp, U, s2l = D.hexc, D.lerp, D.U, D.s2l
ell, cyl, cone, paint, join = D.ellipsoid, D.cylinder, D.cone, D.paint, D.join

K = 0.02  # sim px -> world (GameController.K)

# Kích thước chuẩn của từng loại khối (đơn vị Unity). Tròn: đường kính d. Chữ nhật: (w, h).
# Lấy từ LevelLibrary.B(): r16 -> 0.64, r17 -> 0.68, ring r20, screw r12, boss r58, crate/stone 36x36, chest 50x40 ...
REF = {
    "cookie": 0.64, "gold": 0.64, "glass": 0.64, "soap": 0.64, "ice": 0.64, "laser": 0.64,
    "vase": 0.68, "plates": 0.68, "bathbomb": 0.68, "tnt": 0.68,
    "ring": 0.80, "screw": 0.48, "boss": 2.32,
    "crate": (0.72, 0.72), "stone": (0.72, 0.72), "chest": (1.00, 0.80),
    "domino": (0.20, 0.64), "plank": (2.00, 0.68), "pixel": (0.50, 0.50),
}

# palette (Art.cs)
BEAK = hexc("ff9a1f")
COOKIE_TOP, COOKIE_SIDE, CHIP = hexc("ffbe5c"), hexc("e6913a"), hexc("5a2a12")
WOOD, WOOD_DARK, WOOD_LIGHT = hexc("d99a5a"), hexc("94592a"), hexc("f0bb78")
GOLD, RED, PURPLE = hexc("ffd34d"), hexc("ff4f4f"), hexc("8b5cff")
STONE, STONE_DARK = hexc("9aa5c6"), hexc("6f7aa0")
WHITE = (1.0, 1.0, 1.0)
EYE_INK = hexc("231a33")


# ---------------------------------------------------------------- extra geometry helpers
def finish(ob, color=None, fn=None, smooth=True, angle=50):
    if color is not None or fn is not None:
        paint(ob, color, fn=fn)
    if smooth:
        D.smooth_shade(ob, angle)
    return ob


def rbox(name, pos, size, bevel=0.04, seg=3, rot=(0, 0, 0), color=None, fn=None):
    """Hộp bo cạnh. size = (x, y, z) Unity."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    ob = D.new_obj(name, bm)
    ob.scale = (size[0], size[2], size[1])
    ob.rotation_euler = D.UE(*rot)
    ob.location = U(*pos)
    D.apply_tf(ob)
    if bevel > 0:
        D.modifier_apply(ob, "BEVEL", width=min(bevel, min(size) * 0.49), segments=seg, limit_method="ANGLE")
    return finish(ob, color, fn, angle=35)


def lathe(name, profile, pos=(0, 0, 0), seg=28, color=None, fn=None):
    """Xoay một biên dạng [(bán kính, độ cao)] quanh trục đứng. Đầu/cuối r=0 để kín."""
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0, y)) for r, y in profile]
    for a, b in zip(verts, verts[1:]):
        bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=list(bm.verts) + list(bm.edges), cent=(0, 0, 0), axis=(0, 0, 1),
                   angle=math.tau, steps=seg, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = D.new_obj(name, bm)
    ob.location = U(*pos)
    D.apply_tf(ob)
    return finish(ob, color, fn, angle=40)


def torus(name, pos, major, minor, seg=32, mseg=14, color=None, fn=None):
    bm = bmesh.new()
    for i in range(seg):
        a = i / seg * math.tau
        for j in range(mseg):
            b = j / mseg * math.tau
            r = major + minor * math.cos(b)
            bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(b)))
    bm.verts.ensure_lookup_table()
    for i in range(seg):
        for j in range(mseg):
            a, b = i * mseg + j, i * mseg + (j + 1) % mseg
            c, d = ((i + 1) % seg) * mseg + (j + 1) % mseg, ((i + 1) % seg) * mseg + j
            bm.faces.new((bm.verts[a], bm.verts[b], bm.verts[c], bm.verts[d]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = D.new_obj(name, bm)
    ob.location = U(*pos)
    D.apply_tf(ob)
    return finish(ob, color, fn)


def rounded_rect(w, h, r, seg=10):
    """Các điểm (x, z) Unity của hình chữ nhật bo góc, tâm ở gốc, ngược chiều kim đồng hồ."""
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def prism(name, pts, y0, y1, color=None):
    """Đùn một đa giác (x, z) Unity từ độ cao y0 lên y1."""
    bm = bmesh.new()
    vs = [bm.verts.new(U(x, y0, z)) for x, z in pts]
    face = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    top = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=Vector((0, 0, y1 - y0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = D.new_obj(name, bm)
    if color:
        paint(ob, color)
    return ob


def squash_y(ob, y0, f):
    """Nén theo chiều cao quanh mặt phẳng y0 (Unity)."""
    for v in ob.data.vertices:
        v.co.z = y0 + (v.co.z - y0) * f


def boolean(ob, cutter, op="DIFFERENCE"):
    m = ob.modifiers.new("bool", "BOOLEAN")
    m.operation, m.object, m.solver = op, cutter, "EXACT"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter)


def star_prism(name, pos, r_out, r_in, height, color):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append((pos[0] + r * math.cos(a), pos[2] + r * math.sin(a)))
    return prism(name, pts, pos[1], pos[1] + height, color)


def blob_remesh(ob, voxel, smooth_iter=8, noise=0.0, seed=0):
    D.modifier_apply(ob, "REMESH", mode="VOXEL", voxel_size=voxel)
    if noise > 0:
        tex = bpy.data.textures.new(f"n{seed}", "CLOUDS")
        tex.noise_scale = 0.35
        m = ob.modifiers.new("disp", "DISPLACE")
        m.texture, m.strength, m.mid_level = tex, noise, 0.5
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=m.name)
    D.modifier_apply(ob, "SMOOTH", factor=0.7, iterations=smooth_iter)


def vibrance(ob, sat=1.15, top=1.06, bottom=0.94):
    """Màu sống động hơn: tăng bão hòa (màu gần trắng gần như không đổi) + đỉnh sáng nhẹ, chân đậm nhẹ.
    Làm trên vertex color trước khi nướng AO."""
    import colorsys
    me = ob.data
    col = me.color_attributes.get("Col")
    if col is None or not me.vertices:
        return
    zs = [v.co.z for v in me.vertices]
    z0, z1 = min(zs), max(zs)
    for li, d in enumerate(col.data):
        t = (me.vertices[me.loops[li].vertex_index].co.z - z0) / max(1e-6, z1 - z0)
        r, g, b = (max(0.0, x) ** (1 / 2.2) for x in d.color[:3])
        h, s_, v = colorsys.rgb_to_hsv(r, g, b)
        s_ = min(1.0, s_ * sat)
        v = min(1.0, v * (bottom + (top - bottom) * t))
        r, g, b = colorsys.hsv_to_rgb(h, s_, v)
        d.color = (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def decimate_to(ob, tris):
    r = min(1.0, tris / max(1, D.tri_count(ob)))
    if r < 1:
        D.modifier_apply(ob, "DECIMATE", ratio=r)


def height_fn(lo_col, hi_col, y0, y1):
    """Tô chuyển màu theo độ cao (Blender z = Unity y)."""
    def f(co):
        t = max(0.0, min(1.0, (co.z - y0) / max(1e-6, y1 - y0)))
        return lerp(lo_col, hi_col, t)
    return f


# ---------------------------------------------------------------- blocks (mỗi hàm trả về (mesh_parts, kept_objects))
def cookie_body(d, top=COOKIE_TOP, side=COOKIE_SIDE, chips=True, n_chips=5, seed=1):
    base = lathe("cookie", [(0, 0.0), (d * 0.44, 0.0), (d * 0.5, 0.05), (d * 0.5, 0.15), (d * 0.47, 0.21),
                           (d * 0.36, 0.25), (d * 0.18, 0.265), (0, 0.27)], seg=32,
                 fn=height_fn(side, top, 0.12, 0.22))
    parts = [base]
    if chips:
        rnd = random.Random(seed)
        for i in range(n_chips):
            a = i / n_chips * math.tau + rnd.uniform(-0.3, 0.3)
            rr = d * (0.12 + 0.22 * ((i * 7) % 3) / 2)
            parts.append(ell(f"chip{i}", (math.cos(a) * rr, 0.255 - rr * 0.12, math.sin(a) * rr),
                             (d * 0.15, 0.07, d * 0.12), rot=(rnd.uniform(-15, 15), rnd.uniform(0, 180), 0), seg=8, ring=5, color=CHIP))
    return parts


def b_cookie():
    return cookie_body(REF["cookie"]), []


def b_gold():
    d = REF["gold"]
    parts = cookie_body(d, top=GOLD, side=hexc("e8a520"), chips=False)
    parts.append(star_prism("star", (0, 0.255, 0), d * 0.3, d * 0.13, 0.035, hexc("fff3b0")))
    spark = ell("Spark", (0.22 * d, 0.45, 0.2 * d), (0.12 * d,) * 3, seg=10, ring=6, color=WHITE)
    return parts, [spark]


def b_glass():
    d = REF["glass"]
    g, dark = hexc("35d07a"), hexc("1f9e5a")
    prof = [(0, 0.0), (d * 0.34, 0.0), (d * 0.37, 0.04), (d * 0.37, 0.42), (d * 0.33, 0.56), (d * 0.2, 0.66),
            (d * 0.14, 0.72), (d * 0.14, 0.84), (d * 0.17, 0.86), (d * 0.17, 0.92), (d * 0.12, 0.93), (0, 0.93)]
    bottle = lathe("bottle", prof, seg=28, fn=lambda co: dark if co.z < 0.26 or co.z > 0.85 else g)
    label = lathe("label", [(0, 0.24), (d * 0.375, 0.24), (d * 0.375, 0.40), (0, 0.40)], seg=28, color=hexc("fff6e0"))
    glint = rbox("glint", (d * 0.16, 0.42, -d * 0.36), (0.035, 0.3, 0.02), bevel=0.01, color=WHITE)
    return [bottle, label, glint], []


def b_vase():
    d = REF["vase"]
    c = hexc("ff8a5c")   # cam san hô: tách khỏi đỏ của xà phòng / TNT
    prof = [(0, 0.0), (d * 0.28, 0.0), (d * 0.4, 0.08), (d * 0.46, 0.28), (d * 0.42, 0.5), (d * 0.24, 0.62),
            (d * 0.18, 0.7), (d * 0.22, 0.78), (d * 0.27, 0.8), (d * 0.22, 0.81), (d * 0.15, 0.74), (0, 0.72)]
    vase = lathe("vase", prof, seg=30, fn=lambda co: WHITE if 0.31 < co.z < 0.37 else c)
    return [vase], []


def b_soap():
    d = REF["soap"]
    bar = rbox("bar", (0, 0.12, 0), (d * 0.92, 0.2, d * 0.64), bevel=0.07, seg=4,
               fn=height_fn(hexc("ff4f6e"), hexc("ff8597"), 0.05, 0.22))
    rnd = random.Random(4)
    foam = [ell(f"foam{i}", (rnd.uniform(-0.2, 0.2) * d, 0.24 + rnd.uniform(0, 0.04), rnd.uniform(-0.12, 0.12) * d),
                (s * d,) * 3, seg=12, ring=8, color=WHITE) for i, s in enumerate((0.3, 0.24, 0.2, 0.16, 0.12))]
    return [bar] + foam, []


def plate(i, d):
    prof = [(0, 0.0), (d * 0.3, 0.0), (d * 0.34, 0.012), (d * 0.47, 0.04), (d * 0.495, 0.055), (d * 0.48, 0.065),
            (d * 0.43, 0.056), (d * 0.39, 0.048), (d * 0.34, 0.035), (0, 0.03)]
    rim = hexc("3d8bff")
    p = lathe(f"Plate{i}", prof, seg=32, fn=lambda co: rim if 0.38 * d < Vector((co.x, co.y)).length < 0.44 * d and co.z > 0.045 else hexc("fbfaff"))
    p.location = U(0, 0.02 + i * 0.1, 0)
    return p


def b_plates():
    d = REF["plates"]
    return [], [plate(i, d) for i in (1, 2, 3)]


def b_bathbomb():
    d = REF["bathbomb"]
    ball = ell("ball", (0, 0.3, 0), (d * 0.92, d * 0.85, d * 0.92), seg=24, ring=14)
    blob_remesh(ball, 0.012, smooth_iter=4, noise=0.02, seed=3)
    decimate_to(ball, 1400)
    finish(ball, fn=lambda co: hexc("c9a8ff") if math.sin(co.x * 40) * math.sin(co.y * 40) * math.sin(co.z * 40) > 0.6 else hexc("9a63ff"))
    dots = []
    for i in range(6):
        a = i / 6 * math.tau
        yy = 0.3 + math.sin(i * 1.7) * 0.12
        dots.append(ell(f"dot{i}", (math.cos(a) * d * 0.41, yy, math.sin(a) * d * 0.41), (d * 0.12,) * 3, seg=8, ring=6, color=WHITE))
    spark = ell("Spark", (0, 0.3 + d * 0.45, 0), (d * 0.2,) * 3, seg=10, ring=6, color=WHITE)
    return [ball] + dots, [spark]


def b_ring():
    d = REF["ring"]
    red = hexc("ff4a55")

    def stripes(co):
        a = math.atan2(co.y, co.x)
        return red if int((a + math.pi) / (math.tau / 8)) % 2 == 0 else WHITE
    tor = torus("ring", (0, 0.13, 0), d * 0.33, d * 0.17, seg=40, mseg=16, fn=stripes)
    tor.scale.z = 0.85
    D.apply_tf(tor)
    valve = cyl("valve", (d * 0.33, 0.26, 0), 0.06, 0.05, color=WHITE)
    return [tor, valve], []


def b_domino():
    w, h = REF["domino"]
    body = rbox("body", (0, 0.35, 0), (w, 0.7, h), bevel=0.04, seg=3, color=hexc("fff8ea"))
    ink = hexc("4a4570")
    parts = [body, rbox("line", (0, 0.7, 0), (w * 0.8, 0.012, 0.022), bevel=0.0, color=ink)]
    for s in (-1, 1):
        for k in range(s == 1 and 2 or 1):
            off = 0 if s < 0 else (k - 0.5) * h * 0.16
            parts.append(ell(f"pip{s}{k}", (0, 0.7, s * h * 0.25 + off), (0.075, 0.03, 0.075), seg=10, ring=6, color=ink))
    return parts, []


def b_ice():
    d = REF["ice"]
    parts = cookie_body(d)
    shell = rbox("IceShell", (0, 0.25, 0), (d * 1.1, 0.5, d * 1.1), bevel=0.08, seg=4, color=hexc("cdf2ff"))
    glints = [rbox(f"glint{i}", (x, 0.505, z), (0.06, 0.012, l), bevel=0.0, rot=(0, 40, 0), color=WHITE)
              for i, (x, z, l) in enumerate(((-0.14, -0.03, 0.4), (0.04, 0.13, 0.22)))]
    shell = join([shell] + glints, "IceShell")
    return parts, [shell]


def b_crate():
    w, h = REF["crate"]
    t = min(w, h) * 0.14
    parts = [rbox("box", (0, 0.28, 0), (w, 0.56, h), bevel=0.03, color=WOOD)]
    parts.append(rbox("inset", (0, 0.565, 0), (w * 0.74, 0.02, h * 0.74), bevel=0.0, color=WOOD_LIGHT))
    for i, (pos, size) in enumerate(((( 0, 0.575, h / 2 - t / 2), (w, 0.04, t)), ((0, 0.575, -h / 2 + t / 2), (w, 0.04, t)),
                                     ((w / 2 - t / 2, 0.58, 0), (t, 0.04, h)), ((-w / 2 + t / 2, 0.58, 0), (t, 0.04, h)))):
        parts.append(rbox(f"frame{i}", pos, size, bevel=0.012, seg=2, color=WOOD_DARK))
    parts.append(rbox("brace", (0, 0.585, 0), (t, 0.04, math.hypot(w, h) * 0.78), bevel=0.012, seg=2, rot=(0, 45, 0), color=WOOD_DARK))
    # cạnh bên cũng có ván ngang
    for s in (-1, 1):
        parts.append(rbox(f"side{s}", (0, 0.28, s * (h / 2 + 0.006)), (w * 0.96, 0.08, 0.02), bevel=0.0, color=WOOD_DARK))
        parts.append(rbox(f"sideX{s}", (s * (w / 2 + 0.006), 0.28, 0), (0.02, 0.08, h * 0.96), bevel=0.0, color=WOOD_DARK))
    for i, (x, z) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        parts.append(ell(f"nail{i}", (x * (w / 2 - t / 2), 0.6, z * (h / 2 - t / 2)), (0.04, 0.02, 0.04), seg=8, ring=4, color=hexc("e8e8f0")))
    return parts, []


def b_chest():
    w, h = REF["chest"]
    gold = GOLD
    body = rbox("base", (0, 0.24, 0), (w, 0.48, h), bevel=0.04, color=hexc("d9852b"))
    lid = cyl("lid", (0, 0.48, 0), h * 1.0, w * 0.98, rot=(0, 0, 90), seg=28, color=hexc("f29d3a"))
    cut = rbox("cut", (0, 0.24, 0), (w * 1.2, 0.48, h * 1.2), bevel=0.0)
    boolean(lid, cut)
    squash_y(lid, 0.48, 0.8)
    parts = [body, lid]
    for s in (-1, 1):
        band = cyl(f"band{s}", (s * w * 0.32, 0.48, 0), h * 1.06, 0.09, rot=(0, 0, 90), seg=28, color=gold)
        cut2 = rbox("cut2", (s * w * 0.32, 0.24, 0), (0.2, 0.48, h * 1.3), bevel=0.0)
        boolean(band, cut2)
        squash_y(band, 0.48, 0.8)
        parts += [band, rbox(f"strap{s}", (s * w * 0.32, 0.24, 0), (0.09, 0.49, h * 1.03), bevel=0.01, color=gold)]
    parts.append(rbox("lock", (0, 0.42, -h * 0.52), (0.2, 0.24, 0.07), bevel=0.03, color=gold))
    parts.append(ell("keyhole", (0, 0.42, -h * 0.56), (0.05, 0.08, 0.02), seg=8, ring=6, color=hexc("4a2a10")))
    parts.append(ell("gem", (0, 0.48 + h * 0.4 + 0.02, 0), (0.18, 0.14, 0.18), seg=6, ring=4, color=hexc("ff5f9e")))
    return parts, []


def b_tnt():
    d = REF["tnt"]
    s = d * 0.36
    parts = []
    for i, (px, pz) in enumerate(((-0.5, 0.3), (0.5, 0.3), (0, -0.45))):
        stick = lathe(f"stick{i}", [(0, 0), (s * 0.48, 0), (s * 0.5, 0.03), (s * 0.5, 0.5), (s * 0.44, 0.54), (0, 0.55)],
                      pos=(px * s * 1.05, 0, pz * s * 1.05), seg=20,
                      fn=lambda co: hexc("ffe3c2") if co.z > 0.53 else RED)
        parts.append(stick)
    parts.append(torus("strap", (0, 0.3, 0), d * 0.42, 0.035, seg=28, mseg=8, color=hexc("3a2e2a")))
    parts.append(rbox("label", (0, 0.3, -d * 0.46), (0.22, 0.12, 0.02), bevel=0.01, color=hexc("fff3d6")))
    fuse = cyl("fuse", (0, 0.62, 0), 0.05, 0.16, rot=(-12, 0, 0), seg=8, color=hexc("4a3a2a"))
    parts.append(fuse)
    spark = ell("Spark", (0, 0.76, 0.02), (0.14,) * 3, seg=10, ring=6, color=GOLD)
    return parts, [spark]


def b_stone():
    w, h = REF["stone"]
    rock = join([ell("r1", (0, 0.24, 0), (w * 1.05, 0.52, h * 1.05)),
                 ell("r2", (-w * 0.16, 0.38, h * 0.1), (w * 0.6, 0.4, h * 0.55)),
                 ell("r3", (w * 0.2, 0.3, -h * 0.18), (w * 0.5, 0.34, h * 0.48))], "rock")
    blob_remesh(rock, 0.014, smooth_iter=5, noise=0.05, seed=7)
    for v in rock.data.vertices:  # đáy phẳng, nằm trên nền
        v.co.z = max(v.co.z, 0.0)
    decimate_to(rock, 1200)
    # mặt trên sáng hơn, chân tối hơn (đá phiến)
    finish(rock, fn=lambda co: lerp(STONE_DARK, lerp(STONE, WHITE, 0.18), min(1, max(0, (co.z - 0.05) / 0.45))), angle=30)
    pebbles = [ell(f"peb{i}", (x, 0.04, z), (0.1, 0.07, 0.08), seg=8, ring=5, color=STONE_DARK)
               for i, (x, z) in enumerate(((w * 0.5, -h * 0.35), (-w * 0.48, h * 0.4)))]
    return [rock] + pebbles, []


def b_laser():
    d = REF["laser"]
    base = lathe("base", [(0, 0), (d * 0.48, 0), (d * 0.5, 0.04), (d * 0.5, 0.12), (d * 0.44, 0.16), (d * 0.3, 0.17), (0, 0.17)],
                 seg=28, color=hexc("5a3ad6"))
    collar = torus("collar", (0, 0.17, 0), d * 0.3, 0.03, seg=24, mseg=8, color=hexc("c8b8ff"))
    glow = ell("Glow", (0, 0.32, 0), (d * 0.7,) * 3, seg=20, ring=12, color=PURPLE)
    arrow_parts = [rbox("shaft", (0, 0.62, 0), (d * 0.95, 0.05, 0.07), bevel=0.015, color=WHITE)]
    for s in (-1, 1):
        arrow_parts.append(rbox(f"h{s}a", (s * d * 0.38, 0.62, 0.07), (0.22, 0.05, 0.07), bevel=0.015, rot=(0, s * 40, 0), color=WHITE))
        arrow_parts.append(rbox(f"h{s}b", (s * d * 0.38, 0.62, -0.07), (0.22, 0.05, 0.07), bevel=0.015, rot=(0, -s * 40, 0), color=WHITE))
    arrow = join(arrow_parts, "Arrow")
    return [base, collar], [glow, arrow]


def b_screw():
    d = REF["screw"]
    metal = hexc("dfe5ef")
    head = lathe("head", [(0, 0.78), (d * 0.5, 0.78), (d * 0.49, 0.83), (d * 0.42, 0.9), (d * 0.25, 0.94), (0, 0.95)], seg=24,
                 fn=height_fn(hexc("aab3c4"), metal, 0.78, 0.94))
    washer = cyl("washer", (0, 0.77, 0), d * 1.12, 0.03, seg=24, color=hexc("aab3c4"))
    slot = hexc("4a5266")
    slots = [rbox("s1", (0, 0.935, 0), (d * 0.62, 0.03, 0.05), bevel=0.0, color=slot),
             rbox("s2", (0, 0.935, 0), (0.05, 0.03, d * 0.62), bevel=0.0, color=slot)]
    return [head, washer] + slots, []


def b_plank():
    w, h = REF["plank"]
    board = rbox("board", (0, 0.75, 0), (w, 0.16, h), bevel=0.04, seg=3, color=WOOD_LIGHT)
    parts = [board]
    for i in (-1, 0, 1):
        parts.append(rbox(f"grain{i}", (i * 0.3, 0.832, (0.1 if i == 0 else -0.08) * h), (w * 0.62, 0.01, 0.022), bevel=0.0, color=WOOD))
    for i, s in enumerate((-1, 1)):
        parts.append(cyl(f"post{i}", (s * w * 0.45, 0.35, 0), 0.13, 0.7, seg=12, color=WOOD_DARK))
        parts.append(ell(f"knot{i}", (s * w * 0.3, 0.832, h * 0.2 * s), (0.08, 0.012, 0.05), seg=10, ring=4, color=WOOD))
    return parts, []


def b_pixel():
    s = REF["pixel"][0]
    # màu trắng: DuckMeshArt nhân với màu ô pixel (vật liệu), viên gạch đồ chơi + núm tròn
    brick = rbox("brick", (0, 0.14, 0), (s * 0.96, 0.28, s * 0.96), bevel=0.035, seg=3, color=(0.92, 0.92, 0.92))
    stud = lathe("stud", [(0, 0.28), (s * 0.28, 0.28), (s * 0.28, 0.32), (s * 0.26, 0.335), (0, 0.335)], seg=20, color=WHITE)
    return [brick, stud], []


def b_boss():
    d = REF["boss"]
    body = lathe("boss", [(0, 0.0), (d * 0.44, 0.0), (d * 0.5, 0.12), (d * 0.5, 0.48), (d * 0.47, 0.62),
                          (d * 0.36, 0.72), (d * 0.18, 0.77), (0, 0.78)], seg=40, fn=height_fn(COOKIE_SIDE, COOKIE_TOP, 0.4, 0.66))
    parts = [body]
    rnd = random.Random(9)
    for i in range(9):
        a = i / 9 * math.tau + rnd.uniform(-0.2, 0.2)
        rr = d * rnd.uniform(0.1, 0.38)
        y = 0.78 - (rr / d) ** 2 * 0.5
        parts.append(ell(f"chip{i}", (math.cos(a) * rr, y, math.sin(a) * rr), (0.2, 0.08, 0.16), rot=(0, rnd.uniform(0, 180), 0),
                         seg=8, ring=5, color=CHIP))
    brow = hexc("4a2508")
    for s in (-1, 1):  # mắt giận dữ phía trước (+Z)
        parts.append(ell(f"eyeW{s}", (s * d * 0.18, 0.86, d * 0.1), (0.46, 0.24, 0.42), seg=16, ring=8, color=WHITE))
        parts.append(ell(f"pupil{s}", (s * d * 0.16, 0.95, d * 0.15), (0.2, 0.1, 0.2), seg=12, ring=6, color=EYE_INK))
        parts.append(ell(f"shine{s}", (s * d * 0.14, 1.0, d * 0.18), (0.06,) * 3, seg=6, ring=4, color=WHITE))
        parts.append(rbox(f"brow{s}", (s * d * 0.17, 0.97, d * 0.24), (0.38, 0.08, 0.11), bevel=0.03, rot=(0, s * 22, 0), color=brow))
    parts.append(ell("frown", (0, 0.84, -d * 0.24), (0.62, 0.08, 0.16), seg=12, ring=6, color=brow))
    crown_ring = cyl("crown", (0, 1.0, d * 0.4), 0.62, 0.1, seg=24, color=GOLD)
    parts.append(crown_ring)
    for i in range(5):
        a = i / 5 * math.tau
        parts.append(cone(f"tine{i}", (math.cos(a) * 0.26, 1.18, d * 0.4 + math.sin(a) * 0.26), 0.07, 0.02, 0.26, seg=6, color=GOLD))
        parts.append(ell(f"gem{i}", (math.cos(a) * 0.26, 1.32, d * 0.4 + math.sin(a) * 0.26), (0.1,) * 3, seg=8, ring=5, color=RED))
    return parts, []


# khoảng cách AO theo cỡ vật (đơn vị Unity): nhỏ -> chỉ tối ở khe sát nhau
AO_DIST = {"boss": 0.35, "plank": 0.2, "chest": 0.18, "crate": 0.15, "screw": 0.05, "pixel": 0.06}

BLOCKS = {
    "cookie": b_cookie, "gold": b_gold, "glass": b_glass, "vase": b_vase, "soap": b_soap, "plates": b_plates,
    "bathbomb": b_bathbomb, "ring": b_ring, "domino": b_domino, "ice": b_ice, "crate": b_crate, "chest": b_chest,
    "tnt": b_tnt, "stone": b_stone, "laser": b_laser, "screw": b_screw, "plank": b_plank, "pixel": b_pixel, "boss": b_boss,
}


def build_block(kind):
    root = bpy.data.objects.new(f"Prop_{kind}", None)
    bpy.context.scene.collection.objects.link(root)
    parts, kept = BLOCKS[kind]()
    mesh = None
    if parts:
        D.tag_outline(parts)
        mesh = join(parts, "Mesh")
        D.smooth_shade(mesh, 45)
        if kind != "pixel":   # ô pixel trắng, nhân màu ô trong game
            vibrance(mesh)
        D.bake_ao(mesh, distance=AO_DIST.get(kind, 0.12))
        mesh.parent = root
    for k in kept:
        if k.name.startswith("Plate"):
            D.tag_outline([k])
            vibrance(k, top=1.03, bottom=0.97)
            D.bake_ao(k, distance=0.05)
        D.smooth_shade(k, 45)
        if k.name != "Spark" and not k.name.startswith("Plate"):
            k.parent = root
            continue
        # pivot ở tâm để game nhấp nháy / hất văng từng phần
        c = sum((Vector(v.co) for v in k.data.vertices), Vector()) / len(k.data.vertices)
        k.data.transform(__import__("mathutils").Matrix.Translation(-c))
        k.location = k.location + c
        k.parent = root
    return root


# ---------------------------------------------------------------- board (bồn tắm + thảm)
TW, TH, TR = 484 * K, 720 * K, 46 * K   # 9.68 x 14.4, bo góc 0.92 (GameController)
RIM, RIM_H = 0.36, 0.5
PORCELAIN = (0.96, 0.97, 1.0)
TRIM = (0.49, 0.78, 0.96)
CHROME = (0.86, 0.9, 0.96)


def build_tub():
    w, h = TW, TH
    outer = rounded_rect(w + RIM * 2, h + RIM * 2, TR + RIM, seg=12)
    inner = rounded_rect(w, h, TR, seg=12)
    # thành bồn: khối ngoài trừ khối trong, rồi bo tròn mép trên
    wall = prism("wall", outer, -0.35, RIM_H)
    cut = prism("cut", inner, -0.05, RIM_H + 0.5)
    boolean(wall, cut)
    D.modifier_apply(wall, "BEVEL", width=0.14, segments=5, limit_method="ANGLE", angle_limit=math.radians(50))
    paint(wall, None, fn=lambda co: lerp((0.86, 0.88, 0.95), PORCELAIN, min(1, max(0, (co.z + 0.35) / 0.6))))
    # viền màu pastel chạy dọc đỉnh thành (giống trim trong game)
    band_o = rounded_rect(w + RIM + 0.1, h + RIM + 0.1, TR + RIM / 2 + 0.05, seg=12)
    band_i = rounded_rect(w + RIM - 0.1, h + RIM - 0.1, TR + RIM / 2 - 0.05, seg=12)
    band = prism("trim", band_o, RIM_H - 0.02, RIM_H + 0.02, TRIM)
    boolean(band, prism("bc", band_i, RIM_H - 0.5, RIM_H + 0.5))
    D.modifier_apply(band, "BEVEL", width=0.012, segments=2, limit_method="ANGLE")
    paint(band, TRIM)

    parts = [wall, band]
    zt = h / 2 + RIM / 2
    # vòi nước mạ chrome
    parts.append(lathe("faucetBase", [(0, 0.45), (0.2, 0.45), (0.2, 0.52), (0.14, 0.6), (0.11, 0.82), (0, 0.84)], pos=(0, 0, zt), seg=20, color=CHROME))
    spout = cyl("spout", (0, 0.84, zt - 0.28), 0.15, 0.62, rot=(90, 0, 0), seg=16, color=CHROME)
    parts += [spout, ell("spoutCap", (0, 0.84, zt), (0.15, 0.15, 0.15), seg=12, ring=8, color=CHROME),
              ell("elbow", (0, 0.84, zt - 0.59), (0.15, 0.15, 0.15), seg=12, ring=8, color=CHROME),
              cyl("nozzle", (0, 0.76, zt - 0.62), 0.14, 0.12, seg=16, color=CHROME),
              cyl("nozzleIn", (0, 0.70, zt - 0.62), 0.09, 0.02, seg=12, color=(0.5, 0.55, 0.65))]
    for sx, col in ((-1, (1.0, 0.45, 0.45)), (1, (0.45, 0.7, 1.0))):
        parts.append(lathe(f"knobBase{sx}", [(0, 0.45), (0.12, 0.45), (0.1, 0.6), (0.07, 0.66), (0, 0.67)], pos=(sx * 0.55, 0, zt), seg=16, color=CHROME))
        parts.append(ell(f"knob{sx}", (sx * 0.55, 0.72, zt), (0.26, 0.13, 0.26), seg=16, ring=8, color=col))
        parts.append(rbox(f"knobBar{sx}", (sx * 0.55, 0.79, zt), (0.3, 0.05, 0.07), bevel=0.02, color=col))
    # đĩa xà phòng + bánh xà phòng hồng trên thành phải
    xs = w / 2 + RIM / 2
    parts.append(rbox("soapDish", (xs, 0.52, h * 0.18), (0.34, 0.05, 0.56), bevel=0.02, color=CHROME))
    parts.append(rbox("soapBar", (xs, 0.6, h * 0.18), (0.26, 0.12, 0.42), bevel=0.05, seg=3, color=(1.0, 0.72, 0.82)))
    # bọt xà phòng ở 4 góc (cố định, không random mỗi lần chơi)
    rnd = random.Random(11)
    for i, (sx, sz) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        fc = (sx * (w / 2 - 0.35), sz * (h / 2 - 0.35))
        for j in range(7):
            sz_ = rnd.uniform(0.12, 0.28)
            parts.append(ell(f"foam{i}{j}", (fc[0] + rnd.uniform(-0.3, 0.3), 0.0, fc[1] + rnd.uniform(-0.3, 0.3)),
                             (sz_, sz_ * 0.6, sz_), seg=10, ring=6, color=WHITE))
    D.tag_outline(parts, small=0.05)
    tub = join(parts, "Tub")
    D.smooth_shade(tub, 40)
    D.bake_ao(tub, strength=0.35, distance=0.4)
    return tub


def build_rug():
    bottom = -TH / 2 - RIM - 1.3
    edge = prism("edge", rounded_rect(7.6, 2.2, 1.1, seg=14), -0.37, -0.27, (0.84, 0.8, 0.76))
    D.modifier_apply(edge, "BEVEL", width=0.04, segments=2, limit_method="ANGLE")
    top = prism("pile", rounded_rect(7.2, 2.0, 1.0, seg=14), -0.34, -0.22, (0.93, 0.9, 0.86))
    D.modifier_apply(top, "BEVEL", width=0.05, segments=3, limit_method="ANGLE")
    stitch_o = prism("stitch", rounded_rect(6.8, 1.6, 0.8, seg=14), -0.222, -0.214, (0.86, 0.82, 0.78))
    boolean(stitch_o, prism("sc", rounded_rect(6.7, 1.5, 0.75, seg=14), -0.5, 0.0))
    paint(edge, (0.84, 0.8, 0.76))
    paint(top, (0.93, 0.9, 0.86))
    paint(stitch_o, (0.86, 0.82, 0.78))
    D.tag_outline([edge, top, stitch_o], small=0.0)
    rug = join([edge, top, stitch_o], "Rug")
    rug.data.transform(__import__("mathutils").Matrix.Translation(U(0, 0, bottom)))
    D.smooth_shade(rug, 40)
    return rug


def build_board():
    root = bpy.data.objects.new("Board", None)
    bpy.context.scene.collection.objects.link(root)
    tub = build_tub()
    tub.parent = root
    rug = build_rug()
    rug.parent = root
    return root, tub, rug


# ---------------------------------------------------------------- export + preview
def export(root, path_fbx, path_glb):
    bpy.ops.object.select_all(action="DESELECT")
    for o in [root] + list(root.children_recursive):
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=path_fbx, use_selection=True, object_types={"EMPTY", "MESH"},
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, colors_type="SRGB", mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False)
    bpy.ops.export_scene.gltf(filepath=path_glb, use_selection=True, export_format="GLB", export_vertex_color="ACTIVE")


def tris_of(root):
    return sum(D.tri_count(o) for o in root.children_recursive if o.type == "MESH")


def setup_render_scene(sky="bfe6f5"):
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 40
    scn.view_settings.view_transform = "Standard"
    scn.world = bpy.data.worlds.new("W")
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*s2l(hexc(sky)), 1)
    bg.inputs["Strength"].default_value = 0.8
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.active_object
    sun.data.energy = 3.2
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(40), 0, math.radians(30))
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scn.collection.objects.link(cam)
    scn.camera = cam
    tgt = bpy.data.objects.new("T", None)
    scn.collection.objects.link(tgt)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt
    return scn, cam, tgt


def vc_all(mat_overrides=None):
    vc = D.preview_material()
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append((mat_overrides or {}).get(o.name, vc))


def glass_mat(rgb, alpha=0.45):
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*s2l(rgb), 1)
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Roughness"].default_value = 0.05
    return m


def emit_mat(rgb, strength=3.0):
    m = bpy.data.materials.new("emit")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*s2l(rgb), 1)
    b.inputs["Emission Color"].default_value = (*s2l(rgb), 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def render(path, cam, tgt, loc, look, lens, w, h):
    scn = bpy.context.scene
    cam.location, tgt.location = loc, look
    cam.data.lens = lens
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)


def special_mats():
    over = {}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        if o.name.startswith("IceShell"):
            over[o.name] = glass_mat(hexc("cdf2ff"), 0.5)
        elif o.name.startswith("Glow"):
            over[o.name] = emit_mat(PURPLE, 1.5)
        elif o.name.startswith("Spark"):
            over[o.name] = emit_mat(GOLD, 2.0)
        elif o.name.startswith("Arrow"):
            over[o.name] = emit_mat(WHITE, 0.8)
    return over


def main():
    kinds = list(BLOCKS)
    for k in kinds:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root = build_block(k)
        export(root, os.path.join(OUT_PROPS, f"Prop_{k}.fbx"), os.path.join(OUT_GLB, f"Prop_{k}.glb"))
        print(f"prop {k:9s} tris={tris_of(root):6d}  parts={sorted(c.name for c in root.children)}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    board, tub, rug = build_board()
    export(board, os.path.join(OUT_BOARD, "Board.fbx"), os.path.join(OUT_GLB, "Board.glb"))
    print(f"board tub tris={D.tri_count(tub)}  rug tris={D.tri_count(rug)}")

    # file .blend gồm mọi khối xếp lưới + bàn chơi
    bpy.ops.wm.read_factory_settings(use_empty=True)
    roots = [build_block(k) for k in kinds]
    for i, r in enumerate(roots):
        r.location = U((i % 7) * 1.3 - 3.9, 0, -(i // 7) * 1.5 + 1.5)
    roots[-1].location = U(5.2, 0, -1.2)  # boss
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Blender", "props.blend"))
    if RENDER:
        scn, cam, tgt = setup_render_scene()
        bpy.ops.mesh.primitive_plane_add(size=80)
        floor = bpy.context.active_object
        fm = bpy.data.materials.new("floor")
        fm.use_nodes = True
        fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*s2l(hexc("8fd6f0")), 1)
        floor.data.materials.append(fm)
        vc_all(special_mats())
        floor.data.materials.clear()
        floor.data.materials.append(fm)
        render(os.path.join(OUT_PREV, "props.png"), cam, tgt, U(0.6, 7.2, -8.4), U(0.6, 0.2, 0.2), 34, 1800, 1000)

    # cảnh bàn chơi đầy đủ: bồn + thảm + nước + vài khối + vịt, nhìn từ góc camera game
    if RENDER:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_board()
        water = prism("water", rounded_rect(TW, TH, TR, seg=12), -0.06, -0.04)
        rnd = random.Random(5)
        layout = [("cookie", -2.4, 3.2), ("cookie", -1.6, 3.2), ("cookie", -0.8, 3.2), ("gold", 0.0, 3.2), ("cookie", 0.8, 3.2),
                  ("cookie", 1.6, 3.2), ("cookie", 2.4, 3.2), ("glass", -2.0, 2.2), ("bathbomb", -1.0, 2.2), ("soap", 0.0, 2.2),
                  ("vase", 1.0, 2.2), ("plates", 2.0, 2.2), ("crate", -3.2, 0.8), ("tnt", -1.8, 0.8), ("stone", 0.0, 1.0),
                  ("chest", 1.8, 0.8), ("ring", 3.2, 0.8), ("ice", -2.6, -0.6), ("laser", -1.2, -0.4), ("domino", 0.2, -0.4),
                  ("domino", 0.5, -0.4), ("domino", 0.8, -0.4), ("ice", 2.4, -0.6), ("boss", 0.0, 5.2)]
        for i, (k, x, z) in enumerate(layout):
            r = build_block(k)
            r.location = U(x, 0, z)
            r.rotation_euler.z = math.radians(rnd.uniform(-10, 10))
        # pixel art nhỏ (tim) ghép bằng viên gạch, tô theo màu bảng PAL của game
        heart = ["..RR.RR..", ".RRRRRRR.", ".RRRRRRR.", "..RRRRR..", "...RRR...", "....R...."]
        cell = 0.5
        pix_objs = []
        for yy, row in enumerate(heart):
            for xx, ch in enumerate(row):
                if ch == "R":
                    p = build_block("pixel")
                    p.location = U(-3.2 + xx * cell * 0.6, 0, -2.2 - yy * cell * 0.6)
                    p.scale = (0.6, 0.6, 0.6)
                    pix_objs.append(p)
        sys.argv.append("--no-render")
        duck_roots = []
        for i, k in enumerate(("normal", "bomb", "zap")):
            r = D.build_duck(k)[0]
            r.location = U(-0.9 + i * 0.9, 0, -4.8)
            r.scale = (0.85,) * 3
            duck_roots.append(r)
        r = D.build_duck("rocket")[0]
        r.location = U(2.6, 0, -2.6)
        r.rotation_euler.z = math.radians(30)
        scn, cam, tgt = setup_render_scene("f7ecf2")
        bpy.ops.mesh.primitive_plane_add(size=120, location=U(0, -0.36, 0))
        floor = bpy.context.active_object
        over = special_mats()
        over["water"] = glass_mat(hexc("2b8cc4"), 0.85)
        vc_all(over)
        # gạch pixel màu đỏ (game nhân màu ô vào vật liệu)
        red = bpy.data.materials.new("pixRed")
        red.use_nodes = True
        red.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*s2l(hexc("ff4d6d")), 1)
        for p in pix_objs:
            for c in p.children:
                c.data.materials.clear()
                c.data.materials.append(red)
        fm = bpy.data.materials.new("tiles")
        fm.use_nodes = True
        fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*s2l(hexc("fbe9e4")), 1)
        floor.data.materials.clear()
        floor.data.materials.append(fm)
        render(os.path.join(OUT_PREV, "board_ingame.png"), cam, tgt, U(0, 19.5, -14.8), U(0, 0, -1.0), 36, 1000, 1500)


if __name__ == "__main__":
    main()
