"""Duck Smash – cắt sẵn khối thành mảnh vỡ (Voronoi) để BlockShatter.cs làm animation vỡ.

Chạy:   python Blender/build_fracture.py
Xuất:   Models/FBX/Props/Prop_<type>_Frac.fbx  ->  Prop_<type>_Frac / { Chunk0, Chunk1, ... }
Mỗi mảnh có pivot ở tâm của nó, màu ngoài giữ nguyên (đã có AO), mặt cắt mang "màu ruột" của vật liệu.
Kích thước giống Prop_<type>.fbx (kích thước chuẩn REF), nên BlockShatter dùng cùng scale với khối gốc.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import build_ducks as D  # noqa: E402
import build_props as P  # noqa: E402

hexc = D.hexc

# loại khối -> (số mảnh, màu ruột ở mặt cắt)
FRAC = {
    "cookie":   (7, hexc("f7d08a")),   # bột bánh
    "gold":     (7, hexc("ffe9a0")),
    "glass":    (8, hexc("1f9e5a")),   # thuỷ tinh xanh đậm
    "vase":     (7, hexc("d9704a")),   # đất nung
    "soap":     (6, hexc("ffc2cc")),
    "bathbomb": (8, hexc("e4d6ff")),
    "crate":    (8, hexc("f3cf98")),   # gỗ mới cắt
    "chest":    (9, hexc("f0b060")),
    "tnt":      (7, hexc("ffd0b0")),
    "boss":     (14, hexc("f7d08a")),
}


def seeds_for(ob, n, rnd):
    lo = Vector(map(min, *[v.co for v in ob.data.vertices]))
    hi = Vector(map(max, *[v.co for v in ob.data.vertices]))
    pts = []
    tries = 0
    size = (hi - lo)
    min_d = max(size.x, size.y) / (n ** 0.5) * 0.55
    while len(pts) < n and tries < 2000:
        tries += 1
        p = Vector((rnd.uniform(lo.x, hi.x), rnd.uniform(lo.y, hi.y), rnd.uniform(lo.z + size.z * 0.25, hi.z - size.z * 0.25)))
        if all((p - q).length > min_d for q in pts):
            pts.append(p)
    return pts, lo, hi


def voronoi_cell(seed, seeds, lo, hi, inner_rgb):
    """Ô Voronoi của seed (lồi), cắt từ một hộp lớn, có màu ruột + đủ UV để join/boolean giữ thuộc tính."""
    c = (lo + hi) / 2
    half = max((hi - lo)) * 1.5
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=half * 2)
    bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    for o in seeds:
        if o is seed:
            continue
        n = (o - seed).normalized()
        res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(o + seed) / 2,
                                     plane_no=n, clear_outer=True)
        edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cell = D.new_obj("cell", bm)
    me = cell.data
    me.uv_layers.new(name="UVMap")
    fl = me.uv_layers.new(name="OutlineFlag")
    for d in fl.data:
        d.uv = (1.0, 0.0)
    D.paint(cell, inner_rgb)
    return cell


def fracture(kind):
    """Chia mặt lưới theo ô Voronoi gần nhất (tâm mặt -> seed gần nhất), rồi vá lỗ hở bằng mặt mang màu ruột.
    Không cần mesh kín (khối ghép từ nhiều phần chồng nhau vẫn cắt được)."""
    n, inner = FRAC[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src_root = P.build_block(kind)
    src = [c for c in src_root.children if c.name == "Mesh"][0]
    rnd = random.Random(sum(map(ord, kind)))   # cố định: chạy lại ra cùng mảnh
    seeds, lo, hi = seeds_for(src, n, rnd)
    inner_lin = (*D.s2l(inner), 1.0)
    root = bpy.data.objects.new(f"Prop_{kind}_Frac", None)
    bpy.context.scene.collection.objects.link(root)
    chunks = []
    for i, sd in enumerate(seeds):
        bm = bmesh.new()
        bm.from_mesh(src.data)
        kill = [f for f in bm.faces if min(range(len(seeds)), key=lambda j: (f.calc_center_median() - seeds[j]).length_squared) != i]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        if len(bm.faces) < 4:
            bm.free()
            continue
        before = set(bm.faces)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        caps = [f for f in bm.faces if f not in before]
        if caps:
            bmesh.ops.triangulate(bm, faces=caps)
            caps = [f for f in bm.faces if f not in before]
            col = bm.loops.layers.float_color.get("Col")
            flag = bm.loops.layers.uv.get("OutlineFlag")
            for f in caps:
                for l in f.loops:
                    if col is not None:
                        l[col] = inner_lin
                    if flag is not None:
                        l[flag].uv = (1.0, 0.0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"Chunk{len(chunks)}")
        bm.to_mesh(me)
        bm.free()
        piece = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(piece)
        c = sum((Vector(v.co) for v in me.vertices), Vector()) / len(me.vertices)
        me.transform(Matrix.Translation(-c))
        piece.location = c
        D.smooth_shade(piece, 35)
        piece.parent = root
        chunks.append(piece)
    for o in list(src_root.children):
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(src_root)
    return root, chunks


def main():
    for k in FRAC:
        root, chunks = fracture(k)
        P.export(root, os.path.join(P.OUT_PROPS, f"Prop_{k}_Frac.fbx"), os.path.join(P.OUT_GLB, f"Prop_{k}_Frac.glb"))
        print(f"frac {k:9s} chunks={len(chunks):2d} tris={sum(D.tri_count(c) for c in chunks)}")


if __name__ == "__main__":
    main()
