"""Duck Smash – mesh phụ: bumper, bệ lá sen, búa + bóng nước (booster), miệng cống (portal), mảnh vỡ, kệ trang trí.

Chạy:   python Blender/build_extras.py [--no-render]

Cùng quy ước với build_ducks.py / build_props.py (tọa độ Unity, vertex color sRGB).
Xuất:  Models/FBX/Extras/Extra_<name>.fbx   và   Models/FBX/Props/Prop_bumper.fbx
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import build_ducks as D  # noqa: E402
import build_props as P  # noqa: E402

ROOT = D.ROOT
OUT_EX = os.path.join(ROOT, "Models", "FBX", "Extras")
os.makedirs(OUT_EX, exist_ok=True)
RENDER = "--no-render" not in sys.argv

hexc, lerp, U = D.hexc, D.lerp, D.U
ell, cyl, cone, join = D.ellipsoid, D.cylinder, D.cone, D.join
rbox, lathe, torus, prism, rounded_rect = P.rbox, P.lathe, P.torus, P.prism, P.rounded_rect
WHITE = (1.0, 1.0, 1.0)


def recentre(ob):
    """Đưa pivot về tâm hình (cho mảnh vỡ xoay quanh tâm)."""
    c = sum((Vector(v.co) for v in ob.data.vertices), Vector()) / len(ob.data.vertices)
    ob.data.transform(Matrix.Translation(-c))


# ---------------------------------------------------------------- bumper (Art.Bumper): đệm cao su hồng dạng viên thuốc
def x_bumper():
    """Dọc theo Z, dài 1.0, dày 0.3 (DuckMeshArt scale theo w/h thật)."""
    pink, dark = hexc("ff7a9a"), hexc("e0557a")
    L, T = 1.0, 0.3
    body = cyl("body", (0, 0.3, 0), T, L - T, rot=(90, 0, 0), seg=24)
    caps = [ell(f"cap{s}", (0, 0.3, s * (L - T) / 2), (T, T, T), seg=24, ring=12) for s in (-1, 1)]
    pill = join([body] + caps, "pill")
    P.blob_remesh(pill, 0.01, smooth_iter=4)
    P.decimate_to(pill, 900)
    P.finish(pill, fn=lambda co: dark if abs(co.z - 0.3) < 0.02 else pink)
    # gân cao su: torus nằm ngang, xoay để ôm quanh thân
    ribs = []
    for i, z in enumerate((-0.2, 0.0, 0.2)):
        r = torus(f"rib{i}", (0, 0, 0), T * 0.505, 0.02, seg=24, mseg=6, color=dark)
        r.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
        r.data.transform(Matrix.Translation(U(0, 0.3, z)))
        ribs.append(r)
    return [pill] + ribs, []


# ---------------------------------------------------------------- bệ phóng lá sen (BuildDocks): đường kính 1.04
def x_dock():
    green, dark, vein = hexc("8cde8c"), hexc("4f9e6b"), hexc("b8f0b0")
    notch = 0.55  # rad, khe hình chữ V của lá sen
    pts = []
    for i in range(64):
        a = notch / 2 + (math.tau - notch) * i / 63
        pts.append((math.cos(a) * 0.52, math.sin(a) * 0.52))
    pts.append((0.06, 0.0))
    rim = prism("rim", pts, 0.0, 0.03, dark)
    pts2 = [(x * 0.87, z * 0.87) for x, z in pts[:-1]] + [(0.1, 0.0)]
    pad = prism("pad", pts2, 0.0, 0.055, green)
    D.modifier_apply(pad, "BEVEL", width=0.015, segments=2, limit_method="ANGLE")
    D.paint(pad, None, fn=lambda co: green if co.z > 0.05 else dark)
    veins = []
    for i in range(7):
        a = notch / 2 + (math.tau - notch) * (i + 0.5) / 7
        L = 0.36
        veins.append(rbox(f"vein{i}", (math.cos(a) * L / 2 + 0.04, 0.056, math.sin(a) * L / 2), (L, 0.006, 0.02),
                          bevel=0.0, rot=(0, -math.degrees(a), 0), color=vein))
    flower = [ell(f"petal{i}", (-0.24 + math.cos(i / 5 * math.tau) * 0.05, 0.09, 0.16 + math.sin(i / 5 * math.tau) * 0.05),
                  (0.09, 0.05, 0.06), rot=(0, -i * 72, 0), seg=10, ring=6, color=hexc("ffc1dc")) for i in range(5)]
    flower.append(ell("pistil", (-0.24, 0.11, 0.16), (0.05,) * 3, seg=8, ring=5, color=hexc("ffd34d")))
    return [rim, pad] + veins + flower, []


# ---------------------------------------------------------------- búa đồ chơi (booster): cán theo +X, đầu ở x=1.35 như GameController
def x_hammer():
    handle, red, yellow = hexc("9e6b40"), hexc("e65250"), hexc("ffd34d")
    grip = cyl("handle", (0.62, 0, 0), 0.13, 1.1, rot=(0, 0, 90), seg=16, color=handle)
    knob = ell("knob", (0.06, 0, 0), (0.18, 0.18, 0.18), seg=14, ring=8, color=handle)
    wrap = [torus(f"wrap{i}", (0, 0, 0), 0.07, 0.018, seg=16, mseg=6, color=hexc("ffeec2")) for i in range(3)]
    for i, w in enumerate(wrap):
        w.data.transform(Matrix.Rotation(math.radians(90), 4, "Y"))
        w.data.transform(Matrix.Translation(U(0.2 + i * 0.09, 0, 0)))
    head = cyl("head", (1.35, 0, 0), 0.5, 0.74, seg=28, color=red)       # đầu búa trụ đứng (trục Y), đập xuống
    D.modifier_apply(head, "BEVEL", width=0.08, segments=4, limit_method="ANGLE")
    D.paint(head, red)
    bands = [cyl(f"band{s}", (1.35, s * 0.25, 0), 0.52, 0.07, seg=28, color=yellow) for s in (-1, 1)]
    face = cyl("face", (1.35, -0.39, 0), 0.44, 0.05, seg=28, color=hexc("ffb3b3"))
    return [grip, knob, head, face] + wrap + bands, []


# ---------------------------------------------------------------- bóng nước (booster bomb): đường kính 1, tâm ở gốc (game scale 0.7)
def x_balloon():
    blue, light = hexc("4da6ff"), hexc("a8d8ff")
    ball = lathe("balloon", [(0, -0.38), (0.06, -0.37), (0.2, -0.3), (0.33, -0.12), (0.35, 0.05), (0.3, 0.22), (0.18, 0.33), (0, 0.36)],
                 seg=32, fn=lambda co: lerp(blue, light, max(0, min(1, (co.z + 0.1) / 0.5)) * 0.5))
    knot = ell("knot", (0, -0.41, 0), (0.08, 0.07, 0.08), seg=10, ring=6, color=hexc("2f86e0"))
    shine = ell("shine", (-0.12, 0.16, 0.24), (0.1, 0.16, 0.05), rot=(20, 30, 0), seg=10, ring=6, color=WHITE)
    for o in (ball, knot, shine):   # game scale bóng như khối cầu đơn vị -> đưa về đường kính 1
        o.data.transform(Matrix.Scale(1 / 0.7, 4))
    return [ball, knot, shine], []


# ---------------------------------------------------------------- miệng cống (PortalView): vành chrome + nắp lưới; đường kính 1, màu vành nhân theo cặp
def x_drain():
    chrome, dark = (0.86, 0.9, 0.96), hexc("2a3550")
    ring = torus("ring", (0, 0.03, 0), 0.5, 0.06, seg=40, mseg=12, color=WHITE)   # trắng: DuckMeshArt nhân màu cặp vào
    ring.scale.z = 0.6
    D.apply_tf(ring)
    grate = []
    for i in range(4):
        a = i / 4 * math.pi
        grate.append(rbox(f"bar{i}", (0, 0.015, 0), (0.9, 0.025, 0.04), bevel=0.008, rot=(0, math.degrees(a), 0), color=chrome))
    hub = cyl("hub", (0, 0.02, 0), 0.16, 0.04, seg=20, color=chrome)
    hole = cyl("hole", (0, -0.01, 0), 0.92, 0.02, seg=40, color=dark)
    return [ring], [join(grate + [hub, hole], "Grate")]


# ---------------------------------------------------------------- mảnh vỡ (SpawnBit): kích thước đơn vị 1, pivot ở tâm
def shard(name, seed, n=7, flat=0.35, col=WHITE):
    rnd = random.Random(seed)
    import bmesh
    bm = bmesh.new()
    pts = [Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5) * flat)) for _ in range(n)]
    pts += [Vector((0.5, 0, 0)), Vector((-0.45, 0.1, 0)), Vector((0, 0.5, 0.05)), Vector((0.05, -0.48, -0.05))]
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = D.new_obj(name, bm)
    D.paint(ob, col)
    recentre(ob)
    return ob


def x_debris():
    """Bốn kiểu mảnh, cùng nằm trong một file; GameController chọn theo PrimitiveType (xem README)."""
    cube = shard("Shard", 1, flat=0.6)                         # thay Cube: mảnh thủy tinh / gỗ / gạch
    crumb = ell("Crumb", (0, 0, 0), (1.0, 0.8, 0.95), seg=10, ring=7)   # thay Sphere: mẩu bánh / mảnh gốm tròn
    rnd = random.Random(3)
    for v in crumb.data.vertices:
        v.co *= 1 + rnd.uniform(-0.12, 0.12)
    D.paint(crumb, WHITE)
    plate = lathe("PlateShard", [(0, 0.0), (0.5, 0.0), (0.5, 0.08), (0, 0.06)], seg=6, color=WHITE)   # thay Cylinder: mảnh đĩa
    cut = rbox("cut", (0.35, 0.0, 0.35), (0.7, 0.5, 0.7), bevel=0.0, rot=(0, 25, 0))
    P.boolean(plate, cut)
    recentre(plate)
    for o in (cube, crumb, plate):
        D.smooth_shade(o, 20)
    return [], [cube, crumb, plate]


# ---------------------------------------------------------------- kệ trang trí phía sau vòi (tùy chọn): chai dầu gội, cốc bàn chải, khăn, chậu cây
def x_shelf():
    zt = P.TH / 2 + P.RIM + 0.55   # sát mép trên bồn, sau vòi nước
    wood, wood_d = hexc("e2ae72"), hexc("c98f55")
    parts = [rbox("shelf", (0, -0.1, zt), (6.0, 0.14, 0.7), bevel=0.04, color=wood)]
    for s in (-1, 1):
        parts.append(rbox(f"leg{s}", (s * 2.7, -0.25, zt), (0.16, 0.3, 0.5), bevel=0.03, color=wood_d))
    # chai dầu gội
    for i, (x, col, cap) in enumerate(((-2.3, hexc("7fd3c4"), hexc("2f9a8a")), (-1.75, hexc("ffb3c8"), hexc("ff6b8a")), (-1.25, hexc("c9b8ff"), hexc("8b5cff")))):
        hgt = 0.7 + (i % 2) * 0.15
        parts.append(lathe(f"bottle{i}", [(0, 0), (0.2, 0), (0.22, 0.05), (0.22, hgt - 0.12), (0.12, hgt - 0.02), (0.08, hgt), (0, hgt)],
                           pos=(x, -0.03, zt), seg=20, color=col))
        parts.append(cyl(f"cap{i}", (x, hgt - 0.03 + 0.06, zt), 0.17, 0.12, seg=16, color=cap))
        parts.append(rbox(f"label{i}", (x, hgt * 0.45, zt - 0.205), (0.24, 0.22, 0.02), bevel=0.0, color=WHITE))
    # cốc bàn chải
    parts.append(lathe("cup", [(0, 0), (0.16, 0), (0.19, 0.42), (0.17, 0.42), (0.14, 0.05), (0, 0.05)], pos=(1.3, -0.03, zt), seg=20, color=hexc("ffe28a")))
    for i, (dx, col) in enumerate(((-0.05, hexc("4da6ff")), (0.06, hexc("ff7a9a")))):
        parts.append(cyl(f"brush{i}", (1.3 + dx, 0.55, zt), 0.04, 0.6, rot=(0, 0, dx * 120), seg=8, color=col))
        parts.append(rbox(f"bristle{i}", (1.3 + dx * 2.2, 0.86, zt), (0.06, 0.12, 0.05), bevel=0.0, rot=(0, 0, dx * 120), color=WHITE))
    # chồng khăn
    for i, col in enumerate((hexc("9fd8ff"), hexc("fff1fa"), hexc("ffc9a8"))):
        parts.append(rbox(f"towel{i}", (2.1, 0.06 + i * 0.13, zt), (0.9, 0.12, 0.5), bevel=0.05, seg=3, color=col))
    # chậu cây nhỏ
    parts.append(lathe("pot", [(0, 0), (0.16, 0), (0.2, 0.28), (0.22, 0.3), (0, 0.3)], pos=(-0.55, -0.03, zt), seg=20, color=hexc("e8896a")))
    rnd = random.Random(8)
    for i in range(6):
        a = i / 6 * math.tau
        parts.append(ell(f"leaf{i}", (-0.55 + math.cos(a) * 0.1, 0.45 + rnd.uniform(0, 0.12), zt + math.sin(a) * 0.1),
                         (0.12, 0.34, 0.08), rot=(math.sin(a) * 25, -math.degrees(a), -math.cos(a) * 25), seg=10, ring=6, color=hexc("5fbf6a")))
    return parts, []


EXTRAS = {"dock": x_dock, "hammer": x_hammer, "balloon": x_balloon, "drain": x_drain, "debris": x_debris, "shelf": x_shelf}


def build(name, fn, prefix):
    root = bpy.data.objects.new(f"{prefix}_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    parts, kept = fn()
    if parts:
        D.tag_outline(parts)
        m = join(parts, "Mesh")
        D.smooth_shade(m, 40)
        if name not in ("drain", "debris"):   # vành cống và mảnh vỡ trắng, game nhân màu vào
            P.vibrance(m)
        D.bake_ao(m, distance=0.25 if name == "shelf" else 0.1)
        m.parent = root
    for k in kept:
        k.parent = root
    return root


def main():
    out = []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    r = build("bumper", x_bumper, "Prop")
    P.export(r, os.path.join(P.OUT_PROPS, "Prop_bumper.fbx"), os.path.join(P.OUT_GLB, "Prop_bumper.glb"))
    print(f"prop  bumper  tris={P.tris_of(r)}")
    for name, fn in EXTRAS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        r = build(name, fn, "Extra")
        P.export(r, os.path.join(OUT_EX, f"Extra_{name}.fbx"), os.path.join(P.OUT_GLB, f"Extra_{name}.glb"))
        out.append(name)
        print(f"extra {name:8s} tris={P.tris_of(r):5d} parts={sorted(c.name for c in r.children)}")


if __name__ == "__main__":
    main()
