using UnityEngine;

// Chuyển động nhẹ lúc khối đứng yên, để bồn tắm trông "sống" mà không rối mắt.
// DuckMeshArt.TryBlock tự gắn vào khối nạp từ FBX. Chỉ động vào các con (Mesh, Spark, Glow, Arrow, Plate1..3),
// không động vào gốc, nên không đụng tới vị trí / scale / hiệu ứng vỡ mà GameController đặt cho b.view.
// Mỗi khối lệch pha theo vị trí -> không nhúc nhích đồng loạt. Tắt toàn bộ: PropIdle.Enabled = false.
public class PropIdle : MonoBehaviour
{
    public static bool Enabled = true;
    public string Kind;

    Transform[] parts; Vector3[] basePos; Quaternion[] baseRot; Vector3[] baseScale;
    float phase;

    void Start()
    {
        int n = transform.childCount;
        parts = new Transform[n]; basePos = new Vector3[n]; baseRot = new Quaternion[n]; baseScale = new Vector3[n];
        for (int i = 0; i < n; i++)
        {
            var c = transform.GetChild(i);
            parts[i] = c; basePos[i] = c.localPosition; baseRot[i] = c.localRotation; baseScale[i] = c.localScale;
        }
        var p = transform.position;
        phase = p.x * 1.7f + p.z * 1.3f;   // lệch pha theo vị trí: một hàng bánh quy nhấp nhô như sóng
    }

    void Update()
    {
        if (!Enabled || parts == null) return;
        float t = Time.time + phase;
        for (int i = 0; i < parts.Length; i++)
        {
            var c = parts[i]; if (c == null) continue;   // đĩa bị hất, vỏ băng vỡ: đã bị huỷ
            string n = c.name;
            if (n == "Contact" || n == "Ring" || n == "__mesh") continue;   // bóng tròn dưới khối, vòng chọn, marker: đứng yên
            Vector3 pos = basePos[i]; Quaternion rot = baseRot[i]; Vector3 sc = baseScale[i];

            if (n == "Spark")
            {   // tia lửa ngòi nổ / lấp lánh: nhấp nháy nhanh, nhỏ
                float f = 1f + 0.18f * Mathf.Sin(t * 19f) * Mathf.Sin(t * 7.3f);
                sc *= f;
            }
            else if (n == "Glow")
            {   // quả cầu laser phập phồng chậm
                sc *= 1f + 0.06f * Mathf.Sin(t * 2.6f);
            }
            else if (n == "Arrow")
            {
                pos.y += 0.02f * Mathf.Sin(t * 2.6f + 0.6f);
            }
            else
            {
                Bob(ref pos, ref rot, ref sc, t, i);
            }
            c.localPosition = pos; c.localRotation = rot; c.localScale = sc;
        }
    }

    void Bob(ref Vector3 pos, ref Quaternion rot, ref Vector3 sc, float t, int i)
    {
        switch (Kind)
        {
            case "cookie": case "ice": case "soap": case "vase": case "glass": case "tnt": case "plates":
                // nổi lềnh bềnh: nhấp nhô 1 cm + nghiêng 1.5 độ
                pos.y += 0.012f * Mathf.Sin(t * 1.6f + i * 0.5f);
                rot = Quaternion.Euler(1.5f * Mathf.Sin(t * 1.1f), 0, 1.5f * Mathf.Sin(t * 1.3f + 1f)) * rot;
                break;
            case "gold":
                // bánh vàng xoay chậm cho ánh kim lướt qua ngôi sao
                pos.y += 0.012f * Mathf.Sin(t * 1.6f);
                rot = Quaternion.Euler(0, Time.time * 28f, 0) * rot;
                break;
            case "ring":
                // phao tròn xoay rất chậm, nhấp nhô cao hơn (vật nổi nhẹ)
                pos.y += 0.02f * Mathf.Sin(t * 1.4f);
                rot = Quaternion.Euler(2f * Mathf.Sin(t * 1.2f), Time.time * 10f, 0) * rot;
                break;
            case "bathbomb":
                // viên sủi: phập phồng nhỏ như đang sủi bọt
                float f = 1f + 0.025f * Mathf.Sin(t * 3.2f);
                sc = new Vector3(sc.x * f, sc.y * (2f - f), sc.z * f);
                pos.y += 0.008f * Mathf.Sin(t * 1.6f);
                break;
            case "boss":
                // trùm bánh quy "thở": phồng dẹt chậm
                float b = Mathf.Sin(t * 1.25f);
                sc = new Vector3(sc.x * (1f - 0.012f * b), sc.y * (1f + 0.025f * b), sc.z * (1f - 0.012f * b));
                break;
            case "pixel":
                // tranh pixel gợn sóng rất nhẹ theo vị trí ô
                pos.y += 0.006f * Mathf.Sin(t * 2f);
                break;
            case "bumper":
                // đệm cao su phồng nhẹ
                sc *= 1f + 0.015f * Mathf.Sin(t * 2.2f);
                break;
            // crate, chest, stone, domino, plank, screw, laser base: vật nặng / cấu trúc -> đứng yên
        }
    }
}
