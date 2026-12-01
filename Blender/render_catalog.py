"""Render từng model (FBX đã xuất) thành ảnh vuông + ghép bảng tổng hợp có tên.

Chạy:   python Blender/render_catalog.py          (cần bpy; ghép ảnh dùng Pillow nếu có)
Kết quả: Previews/thumbs/<tên>.png  và  Previews/catalog.png
"""
import glob
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import build_ducks as D  # noqa: E402
import build_props as P  # noqa: E402

ROOT = D.ROOT
THUMBS = os.path.join(ROOT, "Previews", "thumbs")
os.makedirs(THUMBS, exist_ok=True)
SIZE = int(os.environ.get("THUMB", "360"))

ORDER = ["Duck_normal", "Duck_heavy", "Duck_bomb", "Duck_zap", "Duck_rocket", "Duck_rainbow",
         "Prop_cookie", "Prop_gold", "Prop_glass", "Prop_vase", "Prop_soap", "Prop_plates", "Prop_bathbomb", "Prop_ring",
         "Prop_domino", "Prop_ice", "Prop_crate", "Prop_chest", "Prop_tnt", "Prop_stone", "Prop_laser", "Prop_screw",
         "Prop_plank", "Prop_pixel", "Prop_bumper", "Prop_boss",
         "Extra_dock", "Extra_hammer", "Extra_balloon", "Extra_drain", "Extra_debris", "Extra_shelf", "Board"]


def find_fbx(name):
    hits = glob.glob(os.path.join(ROOT, "Models", "FBX", "**", name + ".fbx"), recursive=True)
    return hits[0] if hits else None


def render_one(name):
    path = find_fbx(name)
    if not path:
        return None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    # vật liệu xem trước: vertex color + vài phần đặc biệt
    vc = D.preview_material()
    over = {}
    for o in meshes:
        n = o.name.split(".")[0]
        if n == "IceShell":
            over[o.name] = P.glass_mat(D.hexc("cdf2ff"), 0.5)
        elif n == "Glow":
            over[o.name] = P.emit_mat(P.PURPLE, 1.5)
        elif n == "Spark":
            over[o.name] = P.emit_mat(P.GOLD, 2.0)
        elif n == "Arrow":
            over[o.name] = P.emit_mat(P.WHITE, 0.8)
    for o in meshes:
        o.data.materials.clear()
        o.data.materials.append(over.get(o.name, vc))
    if name == "Prop_pixel":
        red = P.emit_mat(D.hexc("ff4d6d"), 0.0)
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(red)
    if name == "Extra_debris":   # trải 3 mảnh ra cho dễ nhìn
        for i, o in enumerate(sorted(meshes, key=lambda m: m.name)):
            o.location.x += (i - 1) * 1.3
            o.location.z += 0.5
    bpy.context.view_layer.update()

    # khung hình theo hộp bao
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    centre = (lo + hi) / 2
    radius = max((hi - lo).length / 2, 0.05)

    scn, cam, tgt = P.setup_render_scene("eaf6fb")
    scn.cycles.samples = 28
    scn.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy = 2.4
    bpy.ops.mesh.primitive_plane_add(size=radius * 40, location=(centre.x, centre.y, lo.z - 0.001))
    floor = bpy.context.active_object
    fm = bpy.data.materials.new("floor")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*D.s2l(D.hexc("b7dcea")), 1)
    floor.data.materials.append(fm)
    # 3/4 phía trước (mặt trước của model là -Y trong Blender)
    lens = 50
    dist = radius / math.tan(math.atan(18 / lens)) * 1.15
    direction = Vector((0.55, -1.0, 0.75)).normalized()
    P.render(os.path.join(THUMBS, name + ".png"), cam, tgt, centre + direction * dist, centre, lens, SIZE, SIZE)
    return os.path.join(THUMBS, name + ".png")


def compose(names, thumbs=None, out=None):
    thumbs = thumbs or THUMBS
    out = out or os.path.join(ROOT, "Previews", "catalog.png")
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("Pillow chưa cài: bỏ qua bước ghép catalog.png")
        return
    cols = 6
    label_h = 44
    rows = math.ceil(len(names) / cols)
    sheet = Image.new("RGB", (cols * SIZE, rows * (SIZE + label_h)), (250, 252, 255))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    draw = ImageDraw.Draw(sheet)
    for i, n in enumerate(names):
        x, y = (i % cols) * SIZE, (i // cols) * (SIZE + label_h)
        sheet.paste(Image.open(os.path.join(thumbs, n + ".png")).convert("RGB"), (x, y))
        tw = draw.textlength(n, font=font)
        draw.text((x + (SIZE - tw) / 2, y + SIZE + 10), n, fill=(60, 50, 90), font=font)
    sheet.save(out)
    print("catalog:", sheet.size)


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    done = []
    for n in (only or ORDER):
        if render_one(n):
            done.append(n)
            print("thumb", n)
    if not only:
        compose(done)
    elif "--compose" in sys.argv:   # render lại vài ảnh rồi ghép lại cả bảng từ ảnh đã có
        compose([n for n in ORDER if os.path.exists(os.path.join(THUMBS, n + ".png"))])


if __name__ == "__main__":
    main()
