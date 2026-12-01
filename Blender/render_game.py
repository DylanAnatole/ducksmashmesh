"""Render "giống trong game": dựng lại shader DuckSmash/Toon + nước + camera + đèn của Unity trong Blender.

Chạy:   python Blender/render_game.py            -> Previews/game_view.png (cảnh màn chơi, khung 1080 x 1920 như điện thoại)
        python Blender/render_game.py --thumbs   -> thêm Previews/thumbs_toon/<tên>.png + Previews/catalog_toon.png

Mọi phép tính màu làm ở không gian gamma như project Unity (Color Space = Gamma), rồi đổi sang linear cho Blender.
Công thức lấy nguyên từ Assets/Shaders/Toon.shader, Water.shader và Art.WaterTex / EdgeShadeTex / TileTex.
Đọc model từ chính các file FBX đã xuất, nên ảnh là thứ Unity sẽ nhận được.
"""
import glob
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import build_ducks as D  # noqa: E402

ROOT = D.ROOT
PREV = os.path.join(ROOT, "Previews")
K = 0.02
TW, TH, TR = 484 * K, 720 * K, 46 * K
RIM = 0.36

# ---- thông số lấy từ game -------------------------------------------------------------
# App.cs: sun.rotation = Euler(58, -35, 0), color (1, .97, .92), intensity 1.05
_rx, _ry = math.radians(58), math.radians(-35)
_fwd = (math.sin(_ry) * math.cos(_rx), -math.sin(_rx), math.cos(_ry) * math.cos(_rx))   # hướng ánh sáng đi (Unity)
LIGHT_U = Vector((-_fwd[0], -_fwd[1], -_fwd[2])).normalized()                          # hướng tới đèn (Unity)
LIGHT_B = Vector((LIGHT_U.x, -LIGHT_U.z, LIGHT_U.y))                                   # đổi sang Blender
LIGHT_COL = Vector((1.0, 0.97, 0.92)) * 1.05
SHADOW_TINT = (0.74, 0.72, 0.88)          # Art.Mat / BakedMat đặt _ShadowTint
OUTLINE_BAKED = (0.33, 0.24, 0.42)        # BakedMat _OutlineColor
OUTLINE_W = 0.0017                        # GameController.OUTLINE_W (clip-space)


def g2l(c):
    """gamma (giá trị shader Unity) -> linear cho Blender."""
    return tuple(max(0.0, x) ** 2.2 for x in c)


# ---------------------------------------------------------------- node helpers
class NT:
    def __init__(self, mat):
        mat.use_nodes = True
        self.t = mat.node_tree
        for n in list(self.t.nodes):
            self.t.nodes.remove(n)

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, out, inp):
        self.t.links.new(out, inp)

    def feed(self, sock, val):
        if hasattr(val, "is_output"):
            self.link(val, sock)
        else:
            sock.default_value = val

    def m(self, op, a, b=0.0, c=0.0, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            self.feed(n.inputs[i], v)
        return n.outputs[0]

    def v(self, op, a, b=(0, 0, 0), scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.feed(n.inputs[0], a)
        self.feed(n.inputs[1], b)
        if scale is not None:
            self.feed(n.inputs[3], scale)
        out = n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]
        return out

    def mix(self, a, b, fac):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type="MIX", clamp_factor=False, clamp_result=False)
        self.feed(n.inputs["Factor"], fac)
        self.feed(n.inputs[6], (*a, 1) if isinstance(a, tuple) else a)
        self.feed(n.inputs[7], (*b, 1) if isinstance(b, tuple) else b)
        return n.outputs[2]

    def comb(self, s):
        n = self.node("ShaderNodeCombineXYZ")
        for i in range(3):
            self.feed(n.inputs[i], s)
        return n.outputs[0]

    def gamma(self, c, g):
        n = self.node("ShaderNodeGamma")
        self.feed(n.inputs[0], c)
        n.inputs[1].default_value = g
        return n.outputs[0]


def toon_material(name, gloss=0.85, ground=True, tint=(1, 1, 1), emission=0.0, use_vc=True, base=(1, 1, 1)):
    """DuckSmash/Toon (pass 1) dựng bằng node. Kết quả đi vào Emission (không cần đèn Blender)."""
    mat = bpy.data.materials.new(name)
    T = NT(mat)
    geo = T.node("ShaderNodeNewGeometry")
    n, inc, pos = geo.outputs["Normal"], geo.outputs["Incoming"], geo.outputs["Position"]
    if use_vc:
        vc = T.node("ShaderNodeVertexColor", layer_name="Col")
        col = T.v("MULTIPLY", T.gamma(vc.outputs["Color"], 1 / 2.2), tint)     # vertex color lưu linear -> gamma
    else:
        col = T.v("MULTIPLY", T.comb(1.0), base)
    l = tuple(LIGHT_B)
    ndl = T.v("DOT_PRODUCT", n, l)
    wrap = T.m("MULTIPLY_ADD", ndl, 0.55, 0.45, clamp=True)
    lit = T.m("MULTIPLY", T.m("MULTIPLY", wrap, wrap), T.m("SUBTRACT", 3.0, T.m("MULTIPLY", wrap, 2.0)))
    sep = T.node("ShaderNodeSeparateXYZ")
    T.link(n, sep.inputs[0])
    sky = T.m("MULTIPLY_ADD", sep.outputs[2], 0.5, 0.5, clamp=True)
    shade = T.mix(tuple(s * 0.95 for s in SHADOW_TINT), (1.06, 1.05, 1.02), lit)
    shade = T.v("SCALE", shade, scale=T.m("MULTIPLY_ADD", sky, 0.16, 0.9))
    Lk = tuple(0.6 + 0.45 * c for c in LIGHT_COL)
    c = T.v("MULTIPLY", T.v("MULTIPLY", col, shade), Lk)
    # bóng loáng: pow(ndh,18)*.16 + smoothstep(.972,.988,ndh)*.55, * gloss * sat(lit+.2)
    h = T.v("NORMALIZE", T.v("ADD", inc, l))
    ndh = T.m("MAXIMUM", T.v("DOT_PRODUCT", n, h), 0.0)
    mr = T.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
    T.link(ndh, mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.972, 0.988
    spec = T.m("ADD", T.m("MULTIPLY", T.m("POWER", ndh, 18.0), 0.16), T.m("MULTIPLY", mr.outputs[0], 0.55))
    spec = T.m("MULTIPLY", T.m("MULTIPLY", spec, gloss), T.m("ADD", lit, 0.2, clamp=True))
    c = T.v("ADD", c, T.comb(spec))
    # viền sáng mép: pow(1-sat(n.v), 2.6) * (0.16*col + 0.08) * sky
    rim = T.m("POWER", T.m("SUBTRACT", 1.0, T.v("DOT_PRODUCT", n, inc), clamp=True), 2.6)
    rimc = T.v("ADD", T.v("SCALE", col, scale=0.16), (0.08, 0.08, 0.08))
    c = T.v("ADD", c, T.v("SCALE", rimc, scale=T.m("MULTIPLY", rim, sky)))
    if ground:   # chân vật tối dần khi chạm nước: lerp(.68, 1, sat(y*3.2+.08))
        sp = T.node("ShaderNodeSeparateXYZ")
        T.link(pos, sp.inputs[0])
        gk = T.m("MULTIPLY_ADD", T.m("MULTIPLY_ADD", sp.outputs[2], 3.2, 0.08, clamp=True), 0.32, 0.68)
        c = T.v("SCALE", c, scale=gk)
    if emission:
        c = T.v("ADD", c, T.v("SCALE", col, scale=emission))
    em = T.node("ShaderNodeEmission")
    T.link(T.gamma(c, 2.2), em.inputs["Color"])
    out = T.node("ShaderNodeOutputMaterial")
    T.link(em.outputs[0], out.inputs["Surface"])
    return mat


def outline_material(rgb_gamma):
    """Inverted hull: mặt trước của vỏ trong suốt, mặt sau tô màu mực -> chỉ lộ ra ở viền."""
    mat = bpy.data.materials.new("outline")
    T = NT(mat)
    geo = T.node("ShaderNodeNewGeometry")
    tr = T.node("ShaderNodeBsdfTransparent")
    em = T.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*g2l(rgb_gamma), 1)
    mx = T.node("ShaderNodeMixShader")
    T.link(geo.outputs["Backfacing"], mx.inputs[0])
    T.link(tr.outputs[0], mx.inputs[1])
    T.link(em.outputs[0], mx.inputs[2])
    out = T.node("ShaderNodeOutputMaterial")
    T.link(mx.outputs[0], out.inputs["Surface"])
    return mat


def flat_material(name, rgb_gamma, alpha=1.0, image=None):
    """Vật liệu không chiếu sáng (Sprites/Default, UnlitTex): màu gamma, có thể trong suốt / có ảnh."""
    mat = bpy.data.materials.new(name)
    T = NT(mat)
    em = T.node("ShaderNodeEmission")
    out = T.node("ShaderNodeOutputMaterial")
    if image is not None:
        tex = T.node("ShaderNodeTexImage", image=image, interpolation="Linear")
        T.link(tex.outputs["Color"], em.inputs["Color"])
        a = tex.outputs["Alpha"]
    else:
        em.inputs["Color"].default_value = (*g2l(rgb_gamma), 1)
        a = alpha
    if image is not None or alpha < 1:
        tr = T.node("ShaderNodeBsdfTransparent")
        mx = T.node("ShaderNodeMixShader")
        T.feed(mx.inputs[0], a if image is not None else alpha)
        T.link(tr.outputs[0], mx.inputs[1])
        T.link(em.outputs[0], mx.inputs[2])
        T.link(mx.outputs[0], out.inputs["Surface"])
    else:
        T.link(em.outputs[0], out.inputs["Surface"])
    return mat


def image_from(arr, name):
    """arr: H x W x 4, gamma 0..1 -> ảnh Blender sRGB (để Blender tự đổi về linear)."""
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.clip(arr[::-1], 0, 1).astype(np.float32).ravel())
    img.pack()
    return img


# ---------------------------------------------------------------- textures của game (Art.cs) bằng numpy
def hexf(h):
    return np.array(D.hexc(h))


def water_tex(x, y, size=256):
    """Art.WaterTex(256) lấy mẫu tại toạ độ pixel thực (lặp lại)."""
    k = 2 * math.pi / size
    a = np.sin(x * k * 2 + np.sin(y * k * 3) * 1.6) + np.sin(y * k * 2 + np.sin(x * k * 3) * 1.6)
    b = np.sin((x + y) * k * 3 + np.sin(x * k * 1) * 2)
    caustic = (1 - np.clip(np.abs(a * 0.5 + b * 0.25), 0, 1)) ** 6
    shade = 0.5 + 0.5 * np.sin(y * k + np.sin(x * k) * 0.8)
    deep, light, line = hexf("2b8cc4"), hexf("4aa9d8"), hexf("a3d8ef")
    base = deep + (light - deep) * (shade * 0.5)[..., None]
    return base + (line - base) * (caustic * 0.38)[..., None]


def water_image(px_per_unit=110):
    """Water.shader tại t=0 + lớp tối dần sát thành bồn (EdgeShadeTex, chỉ có trên PC)."""
    W, H = int(TW * px_per_unit), int(TH * px_per_unit)
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    U_, V_ = np.meshgrid(u, v)
    tile = np.array([484 / 260, 720 / 260])     # mainTextureScale = (TW/260, TH/260), TW/TH theo px sim
    ua, va = U_ * tile[0], V_ * tile[1]
    a = water_tex(ua * 256, va * 256)
    b = water_tex((ua * 1.31 + 0.37) * 256, (va * 1.31 + 0.37) * 256)
    allpx = water_tex(*np.meshgrid(np.arange(0, 256, 7.0), np.arange(0, 256, 1.0)))
    avg = allpx.reshape(-1, 3).mean(0)
    c = (a + b) * 0.5
    c = avg + (c - avg) * 0.58                   # _Contrast 0.58
    s = np.clip((a[..., 1] + b[..., 1]) - 1.52, 0, 1) * 4.0
    c = c + (s * s * 0.28)[..., None]            # _Sparkle 0.28
    c = c * 1.06                                 # màu nhân 1.06
    # EdgeShadeTex: (0.08,0.32,0.55), alpha = (1 - sat(d/0.2))^1.8 * 0.6, d = khoảng cách tới mép / bề rộng bồn
    d = np.minimum(np.minimum(U_, 1 - U_) * TW, np.minimum(V_, 1 - V_) * TH) / TW
    al = ((1 - np.clip(d / 0.2, 0, 1)) ** 1.8 * 0.6)[..., None]
    c = c * (1 - al) + np.array([0.08, 0.32, 0.55]) * al
    return image_from(np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])]), "water")


def floor_image(tiles=4, size=256):
    """Art.TileTex(tile, grout) + chiếu sáng toon cho mặt phẳng ngửa lên (gloss 0)."""
    tile, grout = np.array([1.0, 0.93, 0.9]), np.array([0.96, 0.88, 0.87])
    ts = size // tiles
    y, x = np.mgrid[0:size, 0:size]
    lx, ly = x % ts, y % ts
    rnd = np.random.RandomState(3).rand(tiles * tiles) * 0.04
    sh = rnd[(y // ts) * tiles + (x // ts)]
    bevel = np.where((lx < 8) | (ly < 8), 0.03, np.where((lx > ts - 6) | (ly > ts - 6), -0.03, 0.0))
    g = (lx < 3) | (ly < 3)
    c = np.where(g[..., None], grout, tile * (1 - sh + bevel)[..., None])
    # toon cho pháp tuyến hướng lên
    ndl = LIGHT_U.y
    wrap = min(1, max(0, ndl * 0.55 + 0.45))
    lit = wrap * wrap * (3 - 2 * wrap)
    shade = np.array(SHADOW_TINT) * 0.95 * (1 - lit) + np.array([1.06, 1.05, 1.02]) * lit
    shade = shade * 1.06 * (0.6 + 0.45 * np.array(LIGHT_COL))
    c = c * shade
    return image_from(np.dstack([np.clip(c, 0, 1), np.ones(c.shape[:2])]), "floor")


def blob_image(size=64, rect=False, aspect=1.0):
    y, x = np.mgrid[0:size, 0:size]
    dx, dy = (x + 0.5) / size * 2 - 1, (y + 0.5) / size * 2 - 1
    if rect:   # Art.SoftShadowTex
        dd = np.minimum(np.minimum(x, size - 1 - x), np.minimum(y, size - 1 - y)) / size
        a = np.clip(dd / 0.16, 0, 1)
        a = a * a * (3 - 2 * a)
    else:      # GameController.BlobTex
        a = np.clip(1 - np.sqrt(dx * dx + dy * dy), 0, 1)
        a = a * a * (3 - 2 * a)
    return a


def alpha_quad(name, centre_u, sx, sz, rgb, alpha, a_img):
    """Quad nằm ngang (toạ độ Unity) với màu + alpha theo ảnh."""
    arr = np.dstack([np.full(a_img.shape, rgb[0]), np.full(a_img.shape, rgb[1]), np.full(a_img.shape, rgb[2]), a_img * alpha])
    img = image_from(arr, name)
    bpy.ops.mesh.primitive_plane_add(size=1, location=D.U(*centre_u))
    q = bpy.context.active_object
    q.name = name
    q.scale = (sx, sz, 1)
    q.data.materials.append(flat_material(name, rgb, image=img))
    return q


# ---------------------------------------------------------------- áp vật liệu game cho model đã nạp
GLOSS = {"screw": 0.9, "chest": 0.7}
SPARK = {"rainbow": (1, 1, 1), "bathbomb": (1, 1, 1)}


def add_outline(ob, width, rgb):
    """Vỏ phóng ra theo pháp tuyến; bỏ các phần có cờ OutlineFlag = 0 (giống uv3.w trong game)."""
    me = ob.data.copy()
    hull = bpy.data.objects.new(ob.name + "_hull", me)
    bpy.context.scene.collection.objects.link(hull)
    hull.parent = ob.parent
    hull.matrix_world = ob.matrix_world.copy()
    if "OutlineFlag" in me.uv_layers:
        bm = bmesh.new()
        bm.from_mesh(me)
        lay = bm.loops.layers.uv["OutlineFlag"]
        kill = [f for f in bm.faces if f.loops[0][lay].uv.x < 0.5]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(me)
        bm.free()
    me.materials.clear()
    me.materials.append(outline_material(rgb))
    sc = max(hull.matrix_world.to_scale())
    m = hull.modifiers.new("grow", "DISPLACE")
    m.direction, m.mid_level, m.strength = "NORMAL", 0.0, width / max(sc, 1e-6)
    return hull


def dress(root, kind, outline_w, ground=True, tint=(1, 1, 1)):
    """Gán vật liệu theo đúng tên phần như DuckMeshArt.Dress."""
    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    duck = root.name.startswith("Duck_")
    gloss = (0.95 if kind == "heavy" else 0.85) if duck else GLOSS.get(kind, 0.4)
    if root.name == "Board":
        gloss = 0.85
    if root.name.startswith("Extra_") or kind == "bumper":
        gloss = {"dock": 0.45, "hammer": 0.7, "balloon": 0.95, "drain": 0.9, "shelf": 0.5, "bumper": 0.8}.get(kind, 0.5)
    base_mat = toon_material(f"toon_{root.name}", gloss=gloss, ground=ground, tint=tint)
    for o in meshes:
        n = o.name.split(".")[0]
        o.data.materials.clear()
        if n == "Spark":
            o.data.materials.append(toon_material("spark", 0.5, ground, emission=1.5))
        elif n == "Glow":
            o.data.materials.append(toon_material("glow", 1.0, ground, emission=0.72))
        elif n == "Arrow":
            o.data.materials.append(toon_material("arrow", 0.6, ground, emission=0.6))
        elif n == "IceShell":
            o.data.materials.append(flat_material("ice", (0.8, 0.95, 1.0), alpha=0.62))
        elif n.startswith("Eye"):
            o.data.materials.append(toon_material("eye", gloss, ground))
        elif n == "Rug":
            o.data.materials.append(toon_material("rug", 0.2, False))
            add_outline(o, outline_w, OUTLINE_BAKED)
        else:
            o.data.materials.append(base_mat)
            if outline_w > 0:
                add_outline(o, outline_w, OUTLINE_BAKED)


def load(name):
    hits = glob.glob(os.path.join(ROOT, "Models", "FBX", "**", name + ".fbx"), recursive=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=hits[0])
    new = [o for o in bpy.data.objects if o not in before]
    root = [o for o in new if o.parent is None][0]
    return root


# ---------------------------------------------------------------- camera như GameController.FitCamera (màn 9:16)
def game_camera(res=(1080, 1920)):
    W_, H_ = res
    pitch, fov = math.radians(55), math.radians(34)
    fwd = Vector((0, -math.sin(pitch), math.cos(pitch)))
    up = Vector((0, math.cos(pitch), math.sin(pitch)))
    right = Vector((1, 0, 0))
    aspect = W_ / H_
    refH = 1080 * H_ / W_
    bot, top = 224 / refH, 1 - 256 / refH
    w, h = TW / 2 - 0.1, TH / 2 + 0.05
    rugZ = -TH / 2 - RIM - 1.3
    corners = [Vector((-w, 0.5, h)), Vector((w, 0.5, h)), Vector((-w * 0.85, 0, rugZ - 0.75)), Vector((w * 0.85, 0, rugZ - 0.75))]
    focus = Vector((0, 0, -0.25))
    t = math.tan(fov / 2)

    def vp(p, cam):
        d = p - cam
        z = d.dot(fwd)
        return (d.dot(right) / (z * t * aspect) + 1) / 2, (d.dot(up) / (z * t) + 1) / 2

    for _ in range(4):
        dist = 12.0
        while dist < 80:
            cam = focus - fwd * dist
            if all(0.02 <= vp(c, cam)[0] <= 0.98 and bot <= vp(c, cam)[1] <= top for c in corners):
                break
            dist += 0.25
        vt, vb = vp(corners[0], cam)[1], vp(corners[2], cam)[1]
        off = (vt + vb) / 2 - (top + bot) / 2
        if abs(off) < 0.004:
            break
        worldH = 2 * dist * t / math.sin(pitch)
        focus.z += off * worldH
    scn = bpy.context.scene
    cd = bpy.data.cameras.new("GameCam")
    cd.sensor_fit = "VERTICAL"
    cd.angle_y = fov
    camo = bpy.data.objects.new("GameCam", cd)
    scn.collection.objects.link(camo)
    camo.location = D.U(*cam)
    tgt = bpy.data.objects.new("GameCamT", None)
    scn.collection.objects.link(tgt)
    tgt.location = D.U(*(cam + fwd * 10))
    tr = camo.constraints.new("TRACK_TO")
    tr.target, tr.track_axis, tr.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    scn.camera = camo
    scn.render.resolution_x, scn.render.resolution_y = W_, H_
    return dist


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 24
    scn.cycles.max_bounces = 0
    scn.cycles.transparent_max_bounces = 16
    scn.view_settings.view_transform = "Standard"
    scn.world = bpy.data.worlds.new("W")
    scn.world.use_nodes = True
    scn.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*g2l((0.98, 0.9, 0.88)), 1)
    return scn


def build_bath():
    """Sàn gạch, bóng dưới bồn, nước (đúng thứ tự lớp của BuildTub) + Board.fbx."""
    floor_img = floor_image()
    bpy.ops.mesh.primitive_plane_add(size=90, location=D.U(0, -0.35, 0))
    fl = bpy.context.active_object
    mat = flat_material("floorMat", (1, 1, 1), image=floor_img)
    # lặp 22.5 lần như Art.Toon(..., tiling 22.5)
    nodes = mat.node_tree.nodes
    tex = [n for n in nodes if n.type == "TEX_IMAGE"][0]
    uvmap = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (22.5, 22.5, 1)
    mat.node_tree.links.new(uvmap.outputs["UV"], mp.inputs[0])
    mat.node_tree.links.new(mp.outputs[0], tex.inputs[0])
    fl.data.materials.append(mat)
    a = blob_image(96, rect=True)
    alpha_quad("tubShadow", (0.25, -0.33, -0.35), TW + 2.4, TH + 2.4, (0.38, 0.2, 0.36), 0.8, a)
    bpy.ops.mesh.primitive_plane_add(size=1, location=D.U(0, -0.04, 0))
    wq = bpy.context.active_object
    wq.scale = (TW, TH, 1)
    wq.data.materials.append(flat_material("waterMat", (1, 1, 1), image=water_image()))
    # nước là ảnh đặc: tắt alpha
    for n in wq.data.materials[0].node_tree.nodes:
        if n.type == "MIX_SHADER":
            n.inputs[0].default_value = 1.0
            for l in list(n.inputs[0].links):
                wq.data.materials[0].node_tree.links.remove(l)
    board = load("Board")
    dress(board, "board", outline_w=0.014, ground=False)
    return board


def contact(x, z, sx, sz):
    """Bóng tròn dưới khối (GameController: Contact, màu (0.06,0.1,0.3), alpha 0.34, cỡ x1.45)."""
    alpha_quad("contact", (x + 0.04, 0.015, z - 0.04), sx, sz, (0.06, 0.1, 0.3), 0.34, blob_image())


VIS = {"pixel": 1.06, "stone": 1.08, "plank": 1.0, "screw": 1.0, "domino": 1.0, "boss": 1.0}
REF = {"cookie": 0.64, "gold": 0.64, "glass": 0.64, "soap": 0.64, "ice": 0.64, "laser": 0.64, "vase": 0.68, "plates": 0.68,
       "bathbomb": 0.68, "tnt": 0.68, "ring": 0.80, "screw": 0.48, "boss": 2.32}
RECT = {"crate": (0.72, 0.72), "stone": (0.72, 0.72), "chest": (1.0, 0.8), "domino": (0.2, 0.64), "plank": (2.0, 0.68), "pixel": (0.5, 0.5)}


def block(kind, x, z, d=None, w=None, h=None, yaw=0.0, color=None):
    """Đặt một khối như GameController (kích thước sim -> world, x vis)."""
    r = load("Prop_" + kind)
    vis = VIS.get(kind, 1.16)
    if kind in REF:
        s = (d or REF[kind]) / REF[kind] * vis
        r.scale = (s, s, s)
        cs = (d or REF[kind]) * 1.45 * vis
        if kind not in ("screw",):
            contact(x, z, cs, cs)
    else:
        rw, rh = RECT[kind]
        ww, hh = (w or rw), (h or rh)
        r.scale = (ww / rw * vis, vis, hh / rh * vis)   # gốc FBX đã xoay X 90°: trục y cục bộ là trục đứng
        if kind not in ("pixel", "plank"):
            contact(x, z, ww * 1.45 * vis, hh * 1.45 * vis)
    r.location = D.U(x, 0, z)
    r.rotation_euler.z = math.radians(-yaw)
    tint = (1, 1, 1)
    if color is not None:
        tint = tuple(c + (t - c) * 0.1 for c, t in zip(color, (1.0, 0.97, 0.95)))
    dress(r, kind, outline_w=0.0 if kind == "pixel" else 0.011, tint=tint)
    return r


def duck(kind, x, z, yaw=180.0, scale=None):
    r = load("Duck_" + kind)
    s = scale or ((20 if kind == "heavy" else 17) * 2 * K * 1.22)
    r.scale = (s, s, s)
    r.location = D.U(x, 0, z)
    r.rotation_euler.z = math.radians(-yaw)
    contact(x, z, s * 1.05, s * 1.05)
    dress(r, kind, outline_w=0.012)
    return r


def sim(x, y):
    """Toạ độ sim (px, y hướng xuống) -> thế giới Unity (x, z). Bồn: TX=28, TY=150, 484 x 720."""
    return (x - (28 + 242)) * K, -(y - (150 + 360)) * K


def level_scene():
    """Một màn mẫu dùng các khối thật trong game, xếp giống LevelLibrary."""
    build_bath()
    P = []
    # hàng bánh quy + bánh vàng
    for i, x in enumerate(range(110, 440, 40)):
        P.append(("gold" if i == 4 else "cookie", *sim(x, 290)))
    for x, k in zip((130, 190, 250, 310, 370), ("glass", "bathbomb", "soap", "vase", "plates")):
        P.append((k, *sim(x, 338)))
    for (x, y, k) in ((110, 420, "crate"), (190, 405, "tnt"), (270, 420, "chest"), (350, 405, "ring"), (420, 420, "stone")):
        P.append((k, *sim(x, y)))
    for x in (150, 380):
        P.append(("ice", *sim(x, 480)))
    P.append(("laser", *sim(270, 485)))
    for i in range(4):
        P.append(("domino", *sim(205 + i * 14, 540)))
    # boss + tim pixel
    for k, x, z in P:
        block(k, x, z)
    bx, bz = sim(270, 215)
    block("boss", bx, bz)
    heart = ["..RR.RR..", ".RRRRRRR.", ".RRRRRRR.", "..RRRRR..", "...RRR...", "....R...."]
    cell = 22
    for yy, row in enumerate(heart):
        for xx, ch in enumerate(row):
            if ch == "R":
                px, pz = sim(320 + (xx - 4) * cell, 590 + yy * cell)
                block("pixel", px, pz, w=(cell - 2) * K, h=(cell - 2) * K, color=D.hexc("ff4d6d"))
    # tấm ván + ốc
    plx, plz = sim(130, 640)
    block("plank", plx, plz, w=130 * K, h=34 * K)
    for dx in (-49, 49):
        sx, sz = sim(130 + dx, 640)
        block("screw", sx, sz)
    # vịt: một con trên bệ lá sen sẵn sàng bắn, vài con trôi trong bồn, hàng chờ trên thảm
    dock = load("Extra_dock")
    dx_, dz_ = sim(270, 800)
    dock.location = D.U(dx_, 0.07, dz_)
    dress(dock, "dock", outline_w=0.0)
    duck("normal", dx_, dz_, yaw=0)
    duck("zap", *sim(110, 730), yaw=150)
    duck("bomb", *sim(430, 720), yaw=-150)
    rugZ = -TH / 2 - RIM - 1.3
    for i, k in enumerate(("rocket", "heavy", "rainbow", "normal", "normal")):
        duck(k, -2.0 + i * 1.0, rugZ, yaw=180, scale=0.7)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def thumb(name, out_dir, size=360):
    """Ảnh nhỏ một model với shader game, đặt trên mặt nước, góc 3/4 phía trước."""
    setup_scene()
    scn = bpy.context.scene
    r = load(name)
    kind = name.split("_", 1)[-1]
    outline = 0.0 if kind == "pixel" else 0.012
    tint = (1, 1, 1)
    if kind == "pixel":
        tint = tuple(c + (t - c) * 0.1 for c, t in zip(D.hexc("ff4d6d"), (1.0, 0.97, 0.95)))
    dress(r, kind, outline_w=outline, ground=name != "Board", tint=tint)
    if name == "Extra_debris":
        for i, o in enumerate(sorted([c for c in r.children if c.type == "MESH" and not c.name.endswith("_hull")], key=lambda m: m.name)):
            o.location.x += (i - 1) * 1.3
            o.location.z += 0.5
            for h in r.children:
                if h.name == o.name + "_hull":
                    h.location = o.location
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in r.children_recursive:
        if o.type == "MESH" and not o.name.endswith("_hull"):
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    centre, radius = (lo + hi) / 2, max((hi - lo).length / 2, 0.05)
    # nền: mặt nước của game
    bpy.ops.mesh.primitive_plane_add(size=1, location=(centre.x, centre.y, min(lo.z, 0) - 0.04))
    wq = bpy.context.active_object
    wq.scale = (radius * 30, radius * 30, 1)
    wq.data.materials.append(flat_material("w", (1, 1, 1), image=water_image(px_per_unit=90)))
    for n in wq.data.materials[0].node_tree.nodes:
        if n.type == "MIX_SHADER":
            for l in list(n.inputs[0].links):
                wq.data.materials[0].node_tree.links.remove(l)
            n.inputs[0].default_value = 1.0
    if name != "Board":
        contact(centre.x, -centre.y, (hi.x - lo.x) * 1.3, (hi.y - lo.y) * 1.3)
    cd = bpy.data.cameras.new("c")
    cd.lens = 50
    cam = bpy.data.objects.new("c", cd)
    scn.collection.objects.link(cam)
    scn.camera = cam
    dist = radius / math.tan(math.atan(18 / 50)) * 1.12
    cam.location = centre + Vector((0.5, -1.0, 0.95)).normalized() * dist
    tgt = bpy.data.objects.new("t", None)
    scn.collection.objects.link(tgt)
    tgt.location = centre
    tr = cam.constraints.new("TRACK_TO")
    tr.target, tr.track_axis, tr.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    scn.render.resolution_x = scn.render.resolution_y = size
    render(os.path.join(out_dir, name + ".png"))


def main():
    setup_scene()
    level_scene()
    game_camera()
    render(os.path.join(PREV, "game_view.png"))
    if "--thumbs" in sys.argv:
        import render_catalog as RC
        out_dir = os.path.join(PREV, "thumbs_toon")
        os.makedirs(out_dir, exist_ok=True)
        done = []
        for n in RC.ORDER:
            if RC.find_fbx(n):
                thumb(n, out_dir)
                done.append(n)
        RC.compose(done, thumbs=out_dir, out=os.path.join(PREV, "catalog_toon.png"))


if __name__ == "__main__":
    main()
