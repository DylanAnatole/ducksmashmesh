# Duck Smash – Mesh vịt

Bộ model 3D cho 6 loại vịt của [Duck Smash](https://github.com/DylanAnatole/ducksmash). Tất cả được sinh tự động bằng Blender từ script `Blender/build_ducks.py`, không có bước dựng tay nào.

![Bộ vịt](Previews/lineup.png)

![Góc camera trong game](Previews/ingame_angle.png)

## Có gì trong repo

| Đường dẫn | Nội dung |
| --- | --- |
| `Models/FBX/Duck_<kind>.fbx` | Model cho Unity: `normal`, `heavy`, `bomb`, `zap`, `rocket`, `rainbow` |
| `Models/GLB/Duck_<kind>.glb` | Cùng model ở dạng glTF (Godot, three.js, web) |
| `Blender/build_ducks.py` | Script sinh toàn bộ model, xuất file và render preview |
| `Blender/ducks.blend` | Cả bộ trong một file Blender để chỉnh tay |
| `Unity/DuckMeshArt.cs` | Nạp FBX vào game, giữ nguyên cơ chế chớp mắt, nhấp nháy và viền toon |
| `Previews/` | Ảnh render |

## Thông số model

- Đơn vị Unity, đường kính thân khoảng 1. Gốc tọa độ ở đáy giữa (mặt nước). Vịt quay mặt về +Z, giống `Art.Duck()`.
- Cây đối tượng: `Duck_<kind> / Body / { BodyMesh, Eye_L, Eye_R, Spark? }`
  - `BodyMesh`: một mesh liền khối (thân, đầu, đuôi được voxel-remesh nên không có đường nối), màu từng phần nằm trong vertex color sRGB, đúng mã hex trong `Art.cs`. Có UV để sau này gắn texture.
  - `Eye_L`, `Eye_R`: pivot ở tâm mắt, nên game scale trục Y là chớp mắt được.
  - `Spark`: phần nhấp nháy (ngòi bom, lửa tên lửa, sao cầu vồng).
- Số tam giác của `BodyMesh`: normal 3.568 · heavy 4.904 · bomb 3.796 · zap 3.714 · rocket 4.522 · rainbow 3.988. Mỗi mắt thêm 464.

## Đưa vào game (Unity)

1. Chép `Models/FBX/*.fbx` vào `Assets/Resources/DuckMeshes/`.
2. Trong Import Settings của các FBX: tab **Model** bật *Read/Write*. Tab **Materials** chọn *Material Creation Mode: None* (script tự gán vật liệu Toon).
3. Chép `Unity/DuckMeshArt.cs` vào `Assets/Scripts/`.
4. Trong `GameController.cs` (khoảng dòng 721), thay 2 dòng tạo vịt:

```csharp
var v = Art.Duck(parent, kind, out _);
Art.Bake(v.Find("Body"), "duck_" + kind, kind == "heavy" ? 0.95f : 0.85f, OUTLINE_W, App.Mobile ? new[] { "Spark" } : new[] { "Spark", "Eye" });
```

bằng:

```csharp
if (!DuckMeshArt.TryDuck(parent, kind, OUTLINE_W, out var v, out _))
    Art.Bake(v.Find("Body"), "duck_" + kind, kind == "heavy" ? 0.95f : 0.85f, OUTLINE_W, App.Mobile ? new[] { "Spark" } : new[] { "Spark", "Eye" });
```

Thiếu file FBX nào thì loại vịt đó tự quay về vịt ghép khối cầu như cũ.

Nếu vịt quay lưng về hướng bắn, đổi `ForwardFixY` trong `DuckMeshArt.cs` thành `180`. Các model chưa được mở thử trong Unity, nên cần kiểm tra hướng này ở lần chạy đầu.

## Sinh lại hoặc chỉnh model

```bash
pip install bpy==5.3.0
```

```bash
python Blender/build_ducks.py
```

Thêm `--no-render` để chỉ xuất model, không render preview (render mất khoảng 2 phút trên CPU).

Muốn đổi thì sửa trong script:

- Màu: bảng `BODY`, `BEAK`, `GOLD`... (đang lấy đúng mã hex trong `Art.cs`).
- Dáng thân: danh sách khối trong `build_shell()`.
- Phụ kiện: các hàm `acc_<kind>()`.
- Độ chi tiết: `BODY_TRIS`.
