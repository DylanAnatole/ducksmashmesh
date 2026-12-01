using System.Collections.Generic;
using UnityEngine;

// Nạp model vịt FBX (sinh từ Blender/build_ducks.py) thay cho vịt ghép từ khối cầu trong Art.Duck().
// Đặt các file FBX vào  Assets/Resources/DuckMeshes/Duck_<kind>.fbx  (normal, heavy, bomb, zap, rocket, rainbow).
// Không có FBX -> tự quay về Art.Duck() như cũ.
//
// Model giữ đúng cây mà GameController cần:  Duck_<kind> / Body / { BodyMesh, Eye, Eye, Spark? }
// BodyMesh mang màu từng phần trong vertex color -> dùng shader Toon với _UseVC = 1 (giống Art.Bake),
// nên KHÔNG gọi Art.Bake() cho vịt nạp từ FBX (Bake sẽ ghi đè vertex color bằng màu vật liệu).
public static class DuckMeshArt
{
    // Nếu trong Unity vịt quay lưng về hướng bắn, đổi thành 180.
    const float ForwardFixY = 0f;

    static readonly Dictionary<string, Mesh> outlineReady = new Dictionary<string, Mesh>();
    static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    static void ResetStatics() { outlineReady.Clear(); mats.Clear(); }

    // true nếu dùng FBX; false nếu quay về Art.Duck (khi đó vẫn cần Art.Bake như cũ)
    public static bool TryDuck(Transform parent, string kind, float outline, out Transform root, out Transform ring)
    {
        var prefab = Resources.Load<GameObject>("DuckMeshes/Duck_" + kind);
        if (prefab == null) { root = Art.Duck(parent, kind, out ring); return false; }

        var go = Object.Instantiate(prefab, parent, false);
        go.name = "Duck_" + kind;
        root = go.transform;
        root.localPosition = Vector3.zero; root.localScale = Vector3.one;
        root.localRotation = Quaternion.Euler(0, ForwardFixY, 0);

        float gloss = kind == "heavy" ? 0.95f : 0.85f;
        foreach (var t in root.GetComponentsInChildren<Transform>(true))
            if (t.name.StartsWith("Eye")) t.name = "Eye";             // GameController tìm đúng tên "Eye" để chớp mắt

        foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            var mf = mr.GetComponent<MeshFilter>();
            if (mr.name == "Spark")
            {   // phần nhấp nháy (ngòi bom, lửa tên lửa, sao cầu vồng)
                mr.sharedMaterial = Art.Mat(kind == "rainbow" ? Color.white : new Color(1f, 0.83f, 0.3f), 0.5f, 0, 2.5f, 0f);
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                continue;
            }
            bool body = mr.name == "BodyMesh";
            if (body && mf != null) mf.sharedMesh = WithOutlineNormals(mf.sharedMesh, kind);
            mr.sharedMaterial = VcMat(gloss, body ? outline : 0f);
            if (!body) { mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = false; }
        }

        // vòng chọn dưới chân, giống Art.Duck
        ring = Art.Prim(PrimitiveType.Cylinder, root, new Vector3(0, 0.02f, 0), new Vector3(1.45f, 0.01f, 1.45f),
                        Art.RingShared(new Color(0.37f, 0.9f, 0.37f, 0.75f)));
        ring.name = "Ring";
        return true;
    }

    // Toon + vertex color, cùng thông số với Art.BakedMat
    static Material VcMat(float gloss, float outline)
    {
        string key = gloss + "|" + outline;
        if (mats.TryGetValue(key, out var m) && m != null) return m;
        var holder = Resources.Load<Material>(outline > 0f ? "ToonMat" : "ToonFlatMat");
        var sh = holder != null ? holder.shader : Shader.Find(outline > 0f ? "DuckSmash/Toon" : "DuckSmash/ToonFlat");
        m = new Material(sh) { color = Color.white, enableInstancing = true };
        m.SetFloat("_UseVC", 1); m.SetFloat("_Gloss", gloss); m.SetFloat("_Outline", outline); m.SetFloat("_Ground", 1);
        m.SetColor("_OutlineColor", new Color(0.33f, 0.24f, 0.42f)); m.SetColor("_ShadowTint", new Color(0.74f, 0.72f, 0.88f));
        if (outline <= 0f) m.EnableKeyword("NO_OUTLINE");
        mats[key] = m;
        return m;
    }

    // Shader Toon đọc pháp tuyến đã làm mượt cho viền ở uv3.xyz và cờ bật viền ở uv3.w (xem Art.SmoothOutlineNormals)
    static Mesh WithOutlineNormals(Mesh src, string kind)
    {
        if (outlineReady.TryGetValue(kind, out var cached) && cached != null) return cached;
        var mesh = Object.Instantiate(src); mesh.name = src.name + "_outline";
        var verts = mesh.vertices; var norms = mesh.normals;
        var sum = new Dictionary<Vector3Int, Vector3>();
        Vector3Int Key(Vector3 p) => new Vector3Int(Mathf.RoundToInt(p.x * 2000f), Mathf.RoundToInt(p.y * 2000f), Mathf.RoundToInt(p.z * 2000f));
        for (int i = 0; i < verts.Length; i++) { var k = Key(verts[i]); sum.TryGetValue(k, out var s); sum[k] = s + norms[i]; }
        var uv = new List<Vector4>(verts.Length);
        for (int i = 0; i < verts.Length; i++)
        {
            var n = sum[Key(verts[i])]; n = n.sqrMagnitude > 1e-6f ? n.normalized : norms[i];
            uv.Add(new Vector4(n.x, n.y, n.z, 1f));
        }
        mesh.SetUVs(3, uv);
        outlineReady[kind] = mesh;
        return mesh;
    }
}
