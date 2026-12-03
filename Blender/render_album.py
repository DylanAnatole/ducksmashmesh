"""Duck Smash – vẽ 3 tranh album còn thiếu (thuyền buồm, mèo cam, cầu vồng) kiểu sticker:
mô hình nhỏ bo tròn, màu tươi, viền nâu đậm dày (Freestyle), nền trắng. Game tách nền giống các icon Gemini.

Chạy:   python Blender/render_album.py <thư mục ra>
Ra:     art_boat.png, art_cat.png, art_rainbow.png (1024 x 1024)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

import build_ducks as D  # noqa: E402
import build_props as P  # noqa: E402

hexc = D.hexc
ell, cyl, cone = D.ellipsoid, D.cylinder, D.cone
rbox, lathe, torus, finish, height_fn = P.rbox, P.lathe, P.torus, P.finish, P.height_fn
WHITE = P.WHITE
OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def boat():
    hull = rbox("hull", (0, 0.25, 0), (2.2, 0.5, 0.9), bevel=0.22, seg=5, fn=height_fn(hexc("8a4e22"), hexc("c97a3c"), 0.0, 0.5))
    stripe = rbox("stripe", (0, 0.42, -0.46), (2.0, 0.08, 0.02), bevel=0.0, color=WHITE)
    mast = cyl("mast", (0, 1.25, 0), 0.08, 1.7, seg=12, color=hexc("6a3a18"))
    sail1 = rbox("sail1", (0.42, 1.25, 0), (0.7, 1.3, 0.05), bevel=0.03, color=hexc("fff6e0"))
    for v in sail1.data.vertices:   # triangle-ish: narrow at the top
        t = (v.co.z - 0.6) / 1.3
        v.co.x = 0.07 + (v.co.x - 0.07) * max(0.05, 1 - t)
    sail2 = rbox("sail2", (-0.32, 1.1, 0), (0.5, 1.0, 0.05), bevel=0.03, color=hexc("ff6f6f"))
    for v in sail2.data.vertices:
        t = (v.co.z - 0.6) / 1.0
        v.co.x = -0.07 + (v.co.x + 0.07) * max(0.05, 1 - t)
    flag = rbox("flag", (0.14, 2.12, 0), (0.24, 0.14, 0.03), bevel=0.01, color=hexc("ffd34d"))
    waves = [ell(f"wave{i}", (x, 0.02, 0), (0.9, 0.22, 1.1), seg=20, ring=10, color=hexc("4fb8f0")) for i, x in enumerate((-0.9, 0, 0.9))]
    return [hull, stripe, mast, sail1, sail2, flag] + waves


def cat():
    o, lo = hexc("ff9a3c"), hexc("e0761c")
    body = ell("body", (0, 0.55, 0), (1.1, 1.1, 0.9), seg=28, ring=18, color=o)
    head = ell("head", (0, 1.35, -0.1), (0.95, 0.8, 0.8), seg=28, ring=18, color=o)
    ears = [cone(f"ear{s}", (s * 0.3, 1.78, -0.1), 0.17, 0.02, 0.32, seg=12, color=lo) for s in (-1, 1)]
    inner = [cone(f"earIn{s}", (s * 0.3, 1.76, -0.16), 0.09, 0.01, 0.22, seg=10, color=hexc("ffb3c4")) for s in (-1, 1)]
    eyes = [ell(f"eye{s}", (s * 0.2, 1.4, -0.48), (0.12, 0.16, 0.06), seg=12, ring=8, color=hexc("231a33")) for s in (-1, 1)]
    shine = [ell(f"shine{s}", (s * 0.2 + 0.03, 1.45, -0.51), (0.04, 0.05, 0.02), seg=8, ring=5, color=WHITE) for s in (-1, 1)]
    nose = ell("nose", (0, 1.27, -0.5), (0.1, 0.07, 0.05), seg=10, ring=6, color=hexc("ff6f8f"))
    muzzle = ell("muzzle", (0, 1.2, -0.44), (0.34, 0.2, 0.12), seg=14, ring=8, color=hexc("fff0dc"))
    stripes = [rbox(f"str{i}", (x, 1.68, -0.15), (0.06, 0.04, 0.3), bevel=0.01, color=lo) for i, x in enumerate((-0.12, 0, 0.12))]
    tail = torus("tail", (0.55, 0.25, 0.2), 0.3, 0.09, seg=24, mseg=8, color=lo)
    paws = [ell(f"paw{s}", (s * 0.25, 0.1, -0.38), (0.28, 0.18, 0.3), seg=14, ring=8, color=hexc("fff0dc")) for s in (-1, 1)]
    return [body, head, muzzle] + ears + inner + eyes + shine + [nose] + stripes + [tail] + paws


def rainbow():
    cols = ["ff4f4f", "ff9a3c", "ffd34d", "5fd36a", "4fa8ff", "9b6bff"]
    arcs = []
    for i, c in enumerate(cols):
        r = 1.6 - i * 0.2
        t = torus(f"band{i}", (0, 0, 0), r, 0.115, seg=56, mseg=10, color=hexc(c))
        t.rotation_euler = D.UE(90, 0, 0)
        D.apply_tf(t)
        import bmesh   # keep the upper half only (an arch); delete, don't flatten: no seam line at the base
        bm = bmesh.new(); bm.from_mesh(t.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context="VERTS")
        bm.to_mesh(t.data); bm.free()
        t.location = D.U(0, 0.2, 0)
        D.apply_tf(t)
        arcs.append(t)
    clouds = []
    for s in (-1, 1):
        for j, (dx, sz) in enumerate(((0, 0.7), (0.34, 0.52), (-0.34, 0.52))):
            clouds.append(ell(f"cloud{s}{j}", (s * 1.08 + dx, 0.28 + (0.12 if j == 0 else 0), -0.15), (sz, sz * 0.85, sz * 0.8), seg=18, ring=10, color=WHITE))
    return arcs + clouds


def mapicon():
    paper, fold = hexc("f2c878"), hexc("dba85a")
    panels = []
    for i in range(3):   # three folded panels, alternating tilt
        p = rbox(f"panel{i}", ((i - 1) * 0.62, 0.05 + (0.06 if i == 1 else 0), 0), (0.62, 0.06, 1.5), bevel=0.02, rot=(0, 0, 8 if i != 1 else -8),
                 color=paper if i != 1 else fold)
        panels.append(p)
    dots = [ell(f"dot{i}", (-0.75 + i * 0.22, 0.14, -0.45 + math.sin(i * 0.9) * 0.3), (0.13, 0.04, 0.13), seg=8, ring=5, color=hexc("2f7fe0")) for i in range(7)]
    x1 = rbox("x1", (0.62, 0.16, 0.35), (0.42, 0.05, 0.1), bevel=0.02, rot=(0, 45, 0), color=hexc("ff4f4f"))
    x2 = rbox("x2", (0.62, 0.16, 0.35), (0.42, 0.05, 0.1), bevel=0.02, rot=(0, -45, 0), color=hexc("ff4f4f"))
    return panels + dots + [x1, x2]


def lockicon():
    gold, dark = hexc("ffd34d"), hexc("c98a12")
    body = rbox("body", (0, 0.45, 0), (1.0, 0.8, 0.45), bevel=0.14, seg=4, fn=height_fn(dark, gold, 0.1, 0.8))
    shackle = torus("shackle", (0, 0, 0), 0.3, 0.08, seg=28, mseg=10, color=hexc("c9d2e3"))
    shackle.rotation_euler = D.UE(90, 0, 0)
    D.apply_tf(shackle)
    for v in shackle.data.vertices:   # keep the top arch, legs go down into the body
        if v.co.z < 0:
            v.co.z = v.co.z * 0.2
    shackle.location = D.U(0, 0.85, 0)
    D.apply_tf(shackle)
    hole = ell("hole", (0, 0.45, -0.23), (0.16, 0.2, 0.05), seg=12, ring=8, color=hexc("5a3a10"))
    slot = rbox("slot", (0, 0.33, -0.23), (0.07, 0.16, 0.04), bevel=0.0, color=hexc("5a3a10"))
    return [body, shackle, hole, slot]


def soundicon():
    # camera looks along +z, so screen-right is -x: box on +x, horn opening toward -x
    blue, dark = hexc("4fa8ff"), hexc("2f6fd0")
    box = rbox("box", (0.36, 0.5, 0), (0.34, 0.44, 0.3), bevel=0.06, seg=3, color=dark)
    horn = cone("horn", (0, 0, 0), 0.2, 0.5, 0.5, seg=24, color=blue)
    horn.rotation_euler = D.UE(0, 0, 90)
    D.apply_tf(horn)
    horn.location = D.U(-0.02, 0.5, 0)
    D.apply_tf(horn)
    waves = []
    for i, r in enumerate((0.5, 0.75)):
        t = torus(f"w{i}", (0, 0, 0), r, 0.055, seg=40, mseg=8, color=hexc("ffd34d"))
        t.rotation_euler = D.UE(90, 0, 0)
        D.apply_tf(t)
        import bmesh   # keep only a short arc on the screen-right side (delete the rest: no flat caps)
        bm = bmesh.new(); bm.from_mesh(t.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > -r * 0.62], context="VERTS")
        bm.to_mesh(t.data); bm.free()
        t.location = D.U(-0.05, 0.5, 0)
        D.apply_tf(t)
        waves.append(t)
    return [box, horn] + waves


def musicicon():
    pink, dark = hexc("ff6f9f"), hexc("d94a7c")
    h1 = ell("h1", (-0.35, 0.22, 0), (0.42, 0.3, 0.3), seg=20, ring=12, color=pink)
    h2 = ell("h2", (0.35, 0.36, 0), (0.42, 0.3, 0.3), seg=20, ring=12, color=pink)
    s1 = rbox("s1", (-0.17, 0.75, 0), (0.08, 1.05, 0.08), bevel=0.02, color=dark)
    s2 = rbox("s2", (0.53, 0.89, 0), (0.08, 1.05, 0.08), bevel=0.02, color=dark)
    beam = rbox("beam", (0.18, 1.36, 0), (0.8, 0.16, 0.1), bevel=0.03, rot=(0, 0, 10), color=dark)
    return [h1, h2, s1, s2, beam]


def vibeicon():
    body = rbox("phone", (0, 0.7, 0), (0.62, 1.15, 0.12), bevel=0.1, seg=4, color=hexc("7b5cff"))
    screen = rbox("screen", (0, 0.74, -0.065), (0.5, 0.86, 0.02), bevel=0.04, color=hexc("bfe6ff"))
    btn = ell("btn", (0, 0.2, -0.07), (0.1, 0.05, 0.02), seg=10, ring=5, color=hexc("e0d8ff"))
    marks = []
    for s_ in (-1, 1):
        for k in range(2):
            marks.append(rbox(f"m{s_}{k}", (s_ * (0.46 + k * 0.14), 0.7, 0), (0.05, 0.42 - k * 0.12, 0.05), bevel=0.02, color=hexc("ffd34d")))
    return [body, screen, btn] + marks


def render(name, parts, cam_loc, look, lens=50, res=1024, transparent=False):
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 24
    scn.view_settings.view_transform = "Standard"
    scn.render.resolution_x = scn.render.resolution_y = res
    scn.render.film_transparent = transparent
    scn.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scn.world = bpy.data.worlds.new("W")
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = 1.0
    # thick dark-brown ink line like the Gemini stickers
    scn.render.use_freestyle = True
    scn.render.line_thickness_mode = "ABSOLUTE"
    scn.render.line_thickness = 3.0 * res / 1024 * (1.6 if transparent else 1)
    ls = scn.view_layers[0].freestyle_settings.linesets[0] if scn.view_layers[0].freestyle_settings.linesets else scn.view_layers[0].freestyle_settings.linesets.new("L")
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("Ink")
    ls.linestyle.color = (0.18, 0.08, 0.04)
    ls.linestyle.thickness = 3.0 * res / 1024 * (1.6 if transparent else 1)
    ls.select_by_visibility = True
    ls.select_by_edge_types = True
    ls.select_silhouette = False
    ls.select_border = False
    ls.select_crease = False
    ls.select_external_contour = True   # outer outline only, like a sticker
    vc = D.preview_material()
    for o in parts:
        o.data.materials.clear()
        o.data.materials.append(vc)
        D.smooth_shade(o, 50)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.active_object
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(35), 0, math.radians(25))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scn.collection.objects.link(cam)
    scn.camera = cam
    tgt = bpy.data.objects.new("T", None)
    scn.collection.objects.link(tgt)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = tgt
    cam.location, tgt.location = cam_loc, look
    cam.data.lens = lens
    scn.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn, loc, look in (("art_boat.png", boat, D.U(1.6, 2.6, -5.2), D.U(0, 0.9, 0)),
                                ("art_cat.png", cat, D.U(0.9, 1.9, -4.6), D.U(0, 0.95, 0)),
                                ("art_rainbow.png", rainbow, D.U(0, 1.3, -5.5), D.U(0, 0.95, 0)),
                                ("icon_map.png", mapicon, D.U(0.3, 3.4, -2.6), D.U(0, 0.05, 0)),
                                ("icon_lock.png", lockicon, D.U(0.9, 1.6, -3.6), D.U(0, 0.6, 0)),
                                ("icon_sound.png", soundicon, D.U(0.0, 0.8, -2.7), D.U(-0.1, 0.5, 0)),
                                ("icon_music.png", musicicon, D.U(0.0, 1.0, -2.6), D.U(0.08, 0.78, 0)),
                                ("icon_vibe.png", vibeicon, D.U(0.0, 0.9, -2.4), D.U(0, 0.7, 0))):
        if len(sys.argv) > 2 and sys.argv[2] not in name:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        tr = name.startswith("icon_s") or name.startswith("icon_m") or name.startswith("icon_v") or name == "art_rainbow.png"
        render(name, fn(), loc, look, res=(512 if name.startswith("art") else 256) if tr else 1024, transparent=tr)
        print("rendered", name)


if __name__ == "__main__":
    main()
