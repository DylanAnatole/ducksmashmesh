using UnityEngine;

// Vỗ cánh cho vịt nạp từ FBX (Wing_L / Wing_R, pivot ở vai). DuckMeshArt.TryDuck tự gắn.
// Chỉ xoay hai cánh: không động vào Body / Eye mà GameController đang điều khiển (nhún, co giãn, chớp mắt),
// và cánh nằm dưới Body nên vẫn co giãn theo hiệu ứng va chạm của game.
//   - Đứng yên: cánh khẽ phập phồng như thở, thỉnh thoảng vỗ nhanh hai cái (ngẫu nhiên 3–7 giây).
//   - Đang bay sau cú bắn: vỗ mạnh và nhanh, mạnh dần theo tốc độ; chậm lại thì cánh hạ về.
// Tắt toàn bộ: DuckIdle.Enabled = false.
public class DuckIdle : MonoBehaviour
{
    public static bool Enabled = true;

    Transform wingL, wingR; Quaternion baseL, baseR;
    Vector3 lastPos; float speed, phase, nextFlap, flapT = -1f;

    void Start()
    {
        foreach (var t in GetComponentsInChildren<Transform>(true))
        {
            if (t.name == "Wing_L") wingL = t;
            else if (t.name == "Wing_R") wingR = t;
        }
        if (wingL) baseL = wingL.localRotation;
        if (wingR) baseR = wingR.localRotation;
        lastPos = transform.position;
        phase = Random.value * 10f;
        nextFlap = Time.time + Random.Range(2f, 6f);
    }

    void Update()
    {
        if (!Enabled || (wingL == null && wingR == null)) return;
        float dt = Mathf.Max(Time.deltaTime, 1e-4f);
        float v = (transform.position - lastPos).magnitude / dt; lastPos = transform.position;
        speed = Mathf.Lerp(speed, v, 1f - Mathf.Exp(-10f * dt));

        float t = Time.time + phase;
        float ang = 3f * Mathf.Sin(t * 1.6f);                                     // thở: ±3°

        if (flapT < 0f && Time.time > nextFlap) flapT = 0f;                       // thỉnh thoảng vỗ hai cái
        if (flapT >= 0f)
        {
            flapT += dt;
            ang += 22f * Mathf.Max(0f, Mathf.Sin(flapT * Mathf.PI * 2f * 3.5f)) * Mathf.Clamp01(1f - flapT / 0.6f);
            if (flapT > 0.6f) { flapT = -1f; nextFlap = Time.time + Random.Range(3f, 7f); }
        }

        float fast = Mathf.Clamp01((speed - 2f) / 8f);                             // ~2 -> 10 đơn vị/giây
        ang += fast * (12f + 26f * (0.5f + 0.5f * Mathf.Sin(Time.time * Mathf.PI * 2f * 7f)));

        // vịt nhìn +Z: xoay dương quanh Z đưa mép dưới cánh phải ra ngoài (+X); cánh trái ngược dấu
        if (wingR) wingR.localRotation = baseR * Quaternion.Euler(0f, 0f, ang);
        if (wingL) wingL.localRotation = baseL * Quaternion.Euler(0f, 0f, -ang);
    }
}
