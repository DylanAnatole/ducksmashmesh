"""Duck Smash – sinh mesh vịt bằng Blender (bpy, chạy headless).

Chạy:   pip install bpy==5.3.0   rồi   python Blender/build_ducks.py
  hoặc  blender -b -P Blender/build_ducks.py

Quy ước khớp với Art.Duck() trong game Unity:
  - Đơn vị Unity, đường kính thân ~1, gốc ở đáy-giữa (mặt nước y = 0), vịt nhìn về +Z.
  - Tọa độ trong script viết theo Unity (x, y-lên, z-trước); hàm U() đổi sang Blender.
  - Cây đối tượng:  Duck_<kind> / { BodyMesh, Wing_L, Wing_R, Eye_L, Eye_R, Spark? }   (DuckMeshArt.cs tạo thêm "Body" lúc chạy)
      * BodyMesh: một mesh, màu từng phần nằm trong vertex color (sRGB, đúng mã hex của game)
      * Eye_L / Eye_R: pivot ở tâm mắt (DuckMeshArt.cs đổi tên thành "Eye" để game chớp mắt)
      * Spark: phần phát sáng nhấp nháy (bom, tên lửa, cầu vồng)
Xuất: FBX (Unity), GLB, ảnh preview.
"""
import math
import os
import sys

import bpy  # noqa: I001  (bpy phải import trước bmesh)
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_FBX = os.path.join(ROOT, "Models", "FBX")
OUT_GLB = os.path.join(ROOT, "Models", "GLB")
OUT_PREV = os.path.join(ROOT, "Previews")
for d in (OUT_FBX, OUT_GLB, OUT_PREV):
    os.makedirs(d, exist_ok=True)

RENDER = "--no-render" not in sys.argv and __name__ == "__main__"


# ---------------------------------------------------------------- helpers
def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def U(x, y, z):
    """Unity (x, y up, z forward) -> Blender (x, -z, y). Blender -Y = mặt trước."""
    return Vector((x, -z, y))


def UE(ex, ey, ez):
    """Góc Euler Unity (độ) -> Blender (gần đúng cho xoay quanh từng trục)."""
    return Euler((math.radians(ex), math.radians(-ez), math.radians(-ey)), "XYZ")


def s2l(c):
    """sRGB -> linear (Blender lưu FLOAT_COLOR ở linear; FBX xuất lại sRGB)."""
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ellipsoid(name, pos, size, rot=(0, 0, 0), seg=24, ring=14, color=None):
    """Ellipsoid theo tọa độ Unity; size = đường kính theo x,y,z Unity."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=0.5)
    ob = new_obj(name, bm)
    ob.scale = (size[0], size[2], size[1])
    ob.rotation_euler = UE(*rot)
    ob.location = U(*pos)
    apply_tf(ob)
    if color:
        paint(ob, color)
    return ob


def cylinder(name, pos, diam, height, rot=(0, 0, 0), seg=20, color=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=0.5, radius2=0.5, depth=1.0)
    ob = new_obj(name, bm)
    ob.scale = (diam, diam, height)
    ob.rotation_euler = UE(*rot)
    ob.location = U(*pos)
    apply_tf(ob)
    if color:
        paint(ob, color)
    return ob


def cone(name, pos, r1, r2, height, rot=(0, 0, 0), seg=12, color=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=height)
    ob = new_obj(name, bm)
    ob.rotation_euler = UE(*rot)
    ob.location = U(*pos)
    apply_tf(ob)
    if color:
        paint(ob, color)
    return ob


def apply_tf(ob):
    ob.data.transform(ob.matrix_basis)
    ob.matrix_basis = Matrix.Identity(4)


def paint(ob, rgb_srgb, fn=None):
    """Tô vertex color (face-corner). fn(pos)->rgb để tô theo vị trí (vd. sọc cầu vồng)."""
    me = ob.data
    attr = me.color_attributes.get("Col") or me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = attr
    for poly in me.polygons:
        for li in poly.loop_indices:
            c = rgb_srgb
            if fn:
                c = fn(me.vertices[me.loops[li].vertex_index].co)
            attr.data[li].color = (*s2l(c), 1.0)


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    return ob


def modifier_apply(ob, mtype, **kw):
    m = ob.modifiers.new(mtype, mtype)
    for k, v in kw.items():
        setattr(m, k, v)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=m.name)


def smooth_shade(ob, angle=60):
    for p in ob.data.polygons:
        p.use_smooth = True
    try:
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception:
        pass


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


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


# ---------------------------------------------------------------- khớp với cách game vẽ (Art.Bake + shader Toon)
def tag_outline(parts, small=0.22):
    """Giống Art.Bake: phần nhỏ hơn 22% kích thước phần lớn nhất (mắt, chấm, đinh...) không có viền mực.
    Cờ lưu ở UV thứ hai "OutlineFlag" (u = 1 có viền, 0 không). UV thứ nhất "UVMap" giữ cho texture.
    Gọi TRƯỚC khi join (join gộp UV theo tên)."""
    sizes = [max(o.dimensions) for o in parts]
    total = max(sizes) if sizes else 1.0
    for o, s in zip(parts, sizes):
        me = o.data
        if "UVMap" not in me.uv_layers:
            me.uv_layers.new(name="UVMap")
        lay = me.uv_layers.get("OutlineFlag") or me.uv_layers.new(name="OutlineFlag")
        flag = 0.0 if s < total * small else 1.0
        for d in lay.data:
            d.uv = (flag, 0.0)
        me.uv_layers.active_index = 0


def bake_ao(ob, strength=0.42, distance=0.18, samples=48):
    """Nướng ambient occlusion vào vertex color "Col" (nhân, giữ màu gốc ở chỗ thoáng).
    Shader Toon của game không có AO -> khe giữa đầu/thân, quanh mắt, dưới cánh tự tối đi, vật có chiều sâu hơn."""
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = samples
    if scn.world is None:
        scn.world = bpy.data.worlds.new("bakeWorld")
    scn.world.light_settings.distance = distance
    me = ob.data
    col = me.color_attributes.get("Col")
    if col is None:
        return
    ao = me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = ao
    tmp_mat = None
    if not me.materials:
        tmp_mat = bpy.data.materials.new("bake_tmp")
        me.materials.append(tmp_mat)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    for i, d in enumerate(col.data):
        a = ao.data[i].color[0]
        f = 1.0 - strength * (1.0 - a)
        c = d.color
        d.color = (c[0] * f, c[1] * f, c[2] * f, 1.0)
    me.color_attributes.remove(me.color_attributes["AO"])
    me.color_attributes.active_color = me.color_attributes["Col"]
    if tmp_mat is not None:
        me.materials.clear()
        bpy.data.materials.remove(tmp_mat)


# ---------------------------------------------------------------- palette (giống Art.cs)
BODY = {
    # Màu thân lấy theo icon vẽ tay của game (Assets/Resources/Art/duck_<kind>.png, vùng thân, trung vị),
    # chỉnh nhẹ cho shader Toon (shader làm sáng ~10% ở mặt hướng đèn). Bảng cũ trong Art.cs ghi ở chú thích.
    "normal": hexc("ffd83c"),   # Art.cs ffd84a, icon fed736
    "heavy": hexc("9fb0c4"),    # Art.cs b9c3d6, icon 6d7d8f (thép)
    "bomb": hexc("f24b45"),     # Art.cs ff6b6b, icon f03f3b
    "zap": hexc("7ccdf2"),      # Art.cs 5fd0ff, icon 8bcfec
    "rocket": hexc("fca244"),   # Art.cs ff9a3d, icon fda53f
    "rainbow": hexc("c79bea"),  # Art.cs fff1fa, icon b983e0 (tím lavender)
}
BEAK = hexc("ff9a1f")
EYE_INK = hexc("231a33")
CHEEK = hexc("ff8fa8")
GOLD = hexc("ffd34d")
WHITE = (1, 1, 1)
RAINBOW = [hexc(h) for h in ("ff6b8a", "ffb347", "ffe066", "6be08a", "6bc8ff", "b38bff")]

BODY_TRIS = 1800  # thân sau khi remesh + decimate (đủ mượt khi phóng to, nhẹ cho mobile)


# ---------------------------------------------------------------- body
def build_shell(color):
    """Thân + đầu + đuôi liền một khối: gộp các khối cầu, voxel remesh, làm mượt chỗ nối, giảm tam giác."""
    parts = [
        ellipsoid("belly", (0, 0.30, -0.06), (0.98, 0.60, 1.10)),
        ellipsoid("chest", (0, 0.40, 0.26), (0.74, 0.58, 0.56)),
        ellipsoid("back", (0, 0.46, -0.40), (0.62, 0.48, 0.50)),
        ellipsoid("tail", (0, 0.58, -0.56), (0.36, 0.30, 0.28), rot=(-35, 0, 0)),
        ellipsoid("tailtip", (0, 0.72, -0.68), (0.17, 0.18, 0.15), rot=(-45, 0, 0)),
        ellipsoid("neck", (0, 0.70, 0.18), (0.50, 0.40, 0.46)),
        ellipsoid("head", (0, 0.98, 0.22), (0.76, 0.72, 0.70)),
        ellipsoid("cheekL", (0.20, 0.88, 0.36), (0.30, 0.26, 0.26)),
        ellipsoid("cheekR", (-0.20, 0.88, 0.36), (0.30, 0.26, 0.26)),
        ellipsoid("tuft", (0, 1.30, 0.14), (0.13, 0.20, 0.13), rot=(-22, 0, 0)),
    ]
    shell = join(parts, "Shell")
    modifier_apply(shell, "REMESH", mode="VOXEL", voxel_size=0.016)
    # đáy hơi phẳng như vịt cao su thật (ngồi trên nước)
    for v in shell.data.vertices:
        if v.co.z < 0.05:
            v.co.z = 0.05 - (0.05 - v.co.z) * 0.35
    modifier_apply(shell, "CORRECTIVE_SMOOTH", factor=0.9, iterations=10, use_only_smooth=True)
    modifier_apply(shell, "SMOOTH", factor=0.6, iterations=6)
    ratio = min(1.0, BODY_TRIS / max(1, tri_count(shell)))
    modifier_apply(shell, "DECIMATE", ratio=ratio)
    paint(shell, color)
    return shell


def build_wings(color):
    dark = lerp(color, (0, 0, 0), 0.12)
    out = []
    for s in (1, -1):
        w = ellipsoid(f"wing{s}", (s * 0.45, 0.40, -0.10), (0.16, 0.34, 0.58), rot=(0, 0, -12 * s), seg=18, ring=10, color=dark)
        f = ellipsoid(f"feather{s}", (s * 0.44, 0.50, -0.34), (0.12, 0.18, 0.26), rot=(-25, 0, -12 * s), seg=12, ring=8, color=dark)
        out += [w, f]
    return out


def build_beak():
    up = ellipsoid("beakTop", (0, 0.85, 0.63), (0.42, 0.15, 0.32), rot=(-6, 0, 0), seg=20, ring=10)
    paint(up, None, fn=lambda co: lerp(hexc("ff8a12"), hexc("ffb347"), max(0.0, min(1.0, (co.z - 0.8) / 0.12))))   # mỏ: đỉnh sáng, mép đậm
    lo = ellipsoid("beakLow", (0, 0.78, 0.59), (0.31, 0.10, 0.25), seg=16, ring=8, color=lerp(BEAK, (0, 0, 0), 0.12))
    cheeks = [ellipsoid(f"blush{s}", (s * 0.31, 0.84, 0.47), (0.14, 0.07, 0.06), seg=10, ring=6, color=CHEEK) for s in (1, -1)]
    return [up, lo] + cheeks


def build_eye(side, parent):
    """Mắt trong khung cục bộ (nhìn +Z), pivot ở tâm, rồi đặt vị trí/xoay như Art.Duck."""
    white = ellipsoid("w", (0, 0, -0.03), (0.24, 0.30, 0.11), seg=14, ring=8, color=WHITE)
    pupil = ellipsoid("p", (0, -0.005, 0.005), (0.18, 0.24, 0.07), seg=14, ring=8, color=EYE_INK)
    sh1 = ellipsoid("s1", (-side * 0.03, 0.07, 0.035), (0.07, 0.07, 0.03), seg=6, ring=4, color=WHITE)
    sh2 = ellipsoid("s2", (side * 0.03, -0.05, 0.04), (0.032, 0.032, 0.015), seg=6, ring=4, color=WHITE)
    eye = join([white, pupil, sh1, sh2], "Eye_L" if side > 0 else "Eye_R")
    smooth_shade(eye)
    eye.location = U(side * 0.18, 1.07, 0.49)
    eye.rotation_euler = UE(-18, side * -14, 0)
    eye.parent = parent
    return eye


# ---------------------------------------------------------------- accessories per kind
def acc_heavy():
    helm = hexc("7d879e")
    p = [
        ellipsoid("helm", (0, 1.10, 0.20), (0.80, 0.42, 0.76), seg=28, ring=14, color=helm),
        cylinder("brim", (0, 1.00, 0.22), 0.82, 0.04, color=helm),
        cylinder("visor", (0, 1.14, 0.50), 0.44, 0.06, rot=(90 - 35, 0, 0), color=lerp(helm, (0, 0, 0), 0.25)),
        cylinder("knob", (0, 1.34, 0.18), 0.07, 0.12, color=helm),
        ellipsoid("knobtop", (0, 1.42, 0.18), (0.13, 0.13, 0.13), seg=10, ring=8, color=helm),
    ]
    for i in range(-1, 2):  # đinh tán
        p.append(ellipsoid(f"rivet{i}", (i * 0.22, 1.02, 0.50 - abs(i) * 0.1), (0.05, 0.05, 0.05), seg=8, ring=6, color=hexc("d9dfeb")))
    return p, None


def acc_bomb():
    fuse = hexc("4a3a2a")
    p = [
        cylinder("cap", (0, 1.28, 0.18), 0.20, 0.08, color=hexc("2d2d3a")),
        cylinder("fuse1", (0, 1.37, 0.17), 0.06, 0.14, rot=(-15, 0, 0), color=fuse),
        cylinder("fuse2", (0, 1.47, 0.13), 0.055, 0.12, rot=(-40, 0, 0), color=fuse),
    ]
    spark = ellipsoid("Spark", (0, 1.55, 0.08), (0.16, 0.16, 0.16), seg=12, ring=8, color=GOLD)
    return p, spark


def acc_zap():
    p = [cylinder("band", (0, 1.24, 0.18), 0.46, 0.08, color=GOLD)]
    for i in range(5):  # vương miện tia sét: 5 gai nghiêng ra ngoài
        a = i / 5 * 2 * math.pi + math.pi / 2
        x, z = math.cos(a) * 0.17, 0.18 + math.sin(a) * 0.17
        p.append(cone(f"spike{i}", (x, 1.38, z), 0.07, 0.0, 0.26, rot=(18 * math.sin(a), 0, -18 * math.cos(a)), seg=4, color=GOLD))
    for s in (1, -1):  # tia sét trên lưng
        p.append(cylinder(f"bolt{s}", (s * 0.06, 0.66, -0.18 - (s < 0) * 0.26), 0.07, 0.36, rot=(90, 32 * s, 0), seg=6, color=GOLD))
    return p, None


def acc_rocket():
    strap = hexc("4a3550")
    red = hexc("ff4d5e")
    p = [cylinder("strap", (0, 1.04, 0.24), 0.80, 0.05, rot=(-8, 0, 0), color=strap)]
    for s in (1, -1):
        p.append(cylinder(f"goggleRim{s}", (s * 0.15, 1.16, 0.46), 0.22, 0.06, rot=(55, 0, 0), color=hexc("8a6a3a")))
        p.append(ellipsoid(f"lens{s}", (s * 0.15, 1.17, 0.48), (0.17, 0.15, 0.08), rot=(-35, 0, 0), seg=14, ring=8, color=hexc("8fe3ff")))
    p += [
        cylinder("hull", (0, 0.92, -0.40), 0.24, 0.48, rot=(-70, 0, 0), color=WHITE),
        cone("nose", (0, 1.16, -0.32), 0.12, 0.0, 0.18, rot=(20, 0, 0), color=red),
        cylinder("ringRed", (0, 1.02, -0.36), 0.25, 0.05, rot=(20, 0, 0), color=red),
    ]
    for s in (1, -1):
        p.append(ellipsoid(f"fin{s}", (s * 0.15, 0.74, -0.48), (0.05, 0.20, 0.16), rot=(0, 0, -25 * s), seg=8, ring=6, color=red))
    spark = ellipsoid("Spark", (0, 0.62, -0.50), (0.18, 0.24, 0.18), seg=12, ring=8, color=GOLD)
    return p, spark


def acc_rainbow():
    gold = GOLD
    p = []
    for i in range(3):  # vương miện sao nhỏ
        p.append(ellipsoid(f"crown{i}", ((i - 1) * 0.13, 1.20 + (0.06 if i == 1 else 0), 0.24), (0.14 if i == 1 else 0.10,) * 3, seg=10, ring=8, color=gold))
    spark = ellipsoid("Spark", (0, 1.38, 0.24), (0.10, 0.10, 0.10), seg=10, ring=8, color=WHITE)
    return p, spark


ACC = {"heavy": acc_heavy, "bomb": acc_bomb, "zap": acc_zap, "rocket": acc_rocket, "rainbow": acc_rainbow}


# ---------------------------------------------------------------- build one duck
def build_duck(kind):
    color = BODY[kind]
    root = bpy.data.objects.new(f"Duck_{kind}", None)
    bpy.context.scene.collection.objects.link(root)
    # Không đặt tầng rỗng "Body" trong FBX: một tầng empty lồng giữa làm phép đổi trục bị áp hai lần (vịt nằm nghiêng).
    # DuckMeshArt.cs tự tạo "Body" lúc chạy và gom BodyMesh/Eye/Spark vào.
    body = root

    shell = build_shell(color)
    parts = [shell] + build_wings(color) + build_beak()
    spark = None
    if kind in ACC:
        acc, spark = ACC[kind]()
        parts += acc
    if kind == "rainbow":  # cánh sọc cầu vồng
        for o in parts:
            if o.name.startswith(("wing", "feather")):
                paint(o, None, fn=lambda co: RAINBOW[min(5, max(0, int((co.z - 0.24) / 0.05)))])
    # cánh tách riêng (Wing_L / Wing_R, pivot ở vai) để DuckIdle.cs vỗ cánh
    wing_parts = [o for o in parts if o.name.startswith(("wing", "feather"))]
    parts = [o for o in parts if o not in wing_parts]
    tag_outline(parts + wing_parts)
    wings = []
    sides = {s_: [o for o in wing_parts if o.name in (f"wing{s_}", f"feather{s_}")] for s_ in (1, -1)}   # trước khi join (join xoá object)
    for s_ in (1, -1):
        w = join(sides[s_], "Wing_R" if s_ > 0 else "Wing_L")   # vịt nhìn +Z: +X là bên phải
        pivot = U(s_ * 0.42, 0.50, 0.12)                   # vai: mép trên phía trước của cánh
        w.data.transform(Matrix.Translation(-pivot))
        w.location = pivot
        smooth_shade(w)
        vibrance(w, sat=1.1, top=1.05, bottom=0.95)
        w.parent = body
        wings.append(w)
    mesh = join(parts, "BodyMesh")
    smooth_shade(mesh)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.parent = body
    vibrance(mesh, sat=1.1, top=1.05, bottom=0.95)

    eyes = [build_eye(s, body) for s in (1, -1)]
    bake_ao(mesh, distance=0.18)   # sau khi có mắt + cánh: hốc mắt, nách cánh tối nhẹ
    for w in wings:
        bake_ao(w, distance=0.12)
    if spark:
        smooth_shade(spark)
        c = sum((Vector(v.co) for v in spark.data.vertices), Vector()) / len(spark.data.vertices)
        spark.data.transform(Matrix.Translation(-c))
        spark.location = c
        spark.parent = body
    return root, mesh, eyes, spark


def preview_material():
    m = bpy.data.materials.get("VC") or bpy.data.materials.new("VC")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if not any(n.type == "VERTEX_COLOR" for n in nt.nodes):
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.4
    return m


def export(root, kind):
    bpy.ops.object.select_all(action="DESELECT")
    for o in [root] + list(root.children_recursive):
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_FBX, f"Duck_{kind}.fbx"), use_selection=True,
        object_types={"EMPTY", "MESH"}, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        colors_type="SRGB", mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
    )
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_GLB, f"Duck_{kind}.glb"), use_selection=True,
                              export_format="GLB", export_vertex_color="ACTIVE")


def render_previews(roots):
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 48
    scn.view_settings.view_transform = "Standard"
    scn.world = bpy.data.worlds.new("W")
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*s2l(hexc("bfe6f5")), 1)
    bg.inputs["Strength"].default_value = 0.8
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.active_object
    sun.data.energy = 3.2
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(40), 0, math.radians(30))
    bpy.ops.mesh.primitive_plane_add(size=60)
    water = bpy.context.active_object
    wm = bpy.data.materials.new("Water")
    wm.use_nodes = True
    wm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*s2l(hexc("8fd6f0")), 1)
    wm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
    water.data.materials.append(wm)

    vc = preview_material()
    for r in roots:
        for o in r.children_recursive:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(vc)

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scn.collection.objects.link(cam)
    scn.camera = cam
    tgt = bpy.data.objects.new("T", None)
    scn.collection.objects.link(tgt)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt

    def shot(path, loc, look, lens, w, h):
        cam.location = loc
        tgt.location = look
        cam_data.lens = lens
        scn.render.resolution_x, scn.render.resolution_y = w, h
        scn.render.filepath = path
        bpy.ops.render.render(write_still=True)

    n = len(roots)
    mid = (n - 1) * 1.6 / 2
    # 1) cả bộ, góc 3/4 phía trước
    shot(os.path.join(OUT_PREV, "lineup.png"), (mid + 2.5, -8.5, 4.2), (mid, 0, 0.55), 38, 1800, 700)
    # 2) góc camera trong game (nhìn xuống ~55°)
    shot(os.path.join(OUT_PREV, "ingame_angle.png"), (mid, -6.4, 9.2), (mid, 0, 0.4), 40, 1800, 900)
    # 3) cận cảnh vịt thường
    shot(os.path.join(OUT_PREV, "closeup_normal.png"), (1.6, -2.6, 1.6), (0, 0, 0.62), 50, 1000, 1000)


def main():
    kinds = ["normal", "heavy", "bomb", "zap", "rocket", "rainbow"]
    # 1) mỗi con dựng trong một cảnh trống riêng -> tên đối tượng đúng y "Body", "Eye", "Spark" (không bị .001)
    for k in kinds:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, mesh, eyes, spark = build_duck(k)
        export(root, k)
        print(f"{k:8s} BodyMesh tris={tri_count(mesh):5d}  eye tris={tri_count(eyes[0])}  spark={'yes' if spark else 'no'}")
    # 2) cả bộ trong một file .blend để chỉnh tay + render preview
    bpy.ops.wm.read_factory_settings(use_empty=True)
    roots = [build_duck(k)[0] for k in kinds]
    for i, r in enumerate(roots):
        r.location.x = i * 1.6
        r.rotation_euler.z = math.radians(-28)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Blender", "ducks.blend"))
    if RENDER:
        render_previews(roots)


if __name__ == "__main__":
    main()
