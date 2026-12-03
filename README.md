# Duck Smash – Mesh 3D

Bộ model 3D cho [Duck Smash](https://github.com/DylanAnatole/ducksmash): 6 loại vịt, 20 loại khối (kể cả đệm nảy), bàn chơi (bồn tắm + thảm) và 6 mesh phụ (bệ lá sen, búa, bóng nước, miệng cống, mảnh vỡ, kệ trang trí). Toàn bộ được sinh tự động bằng Blender từ các script trong `Blender/`, không có bước dựng tay nào.

![Màn chơi mẫu render bằng shader của game](Previews/game_view.png)

Ảnh trên được render bằng `Blender/render_game.py`: dựng lại đúng shader `DuckSmash/Toon`, nước `Water.shader`, sàn gạch, đèn và camera 9:16 của game, đọc model từ chính các file FBX. Nó gần với thứ bạn sẽ thấy trên điện thoại hơn các ảnh render ánh sáng thật bên dưới.

![Bảng model với shader của game](Previews/catalog_toon.png)

![Bàn chơi (render ánh sáng thật)](Previews/board_ingame.png)

![Bộ vịt](Previews/lineup.png)

![Các khối](Previews/props.png)

![Bảng tổng hợp mọi model](Previews/catalog.png)

## Có gì trong repo

| Đường dẫn | Nội dung |
| --- | --- |
| `Models/FBX/Duck_<kind>.fbx` | Vịt: `normal`, `heavy`, `bomb`, `zap`, `rocket`, `rainbow` |
| `Models/FBX/Props/Prop_<type>.fbx` | Khối: `cookie`, `gold`, `glass`, `vase`, `soap`, `plates`, `bathbomb`, `ring`, `domino`, `ice`, `crate`, `chest`, `tnt`, `stone`, `laser`, `screw`, `plank`, `pixel`, `boss`, `bumper` |
| `Models/FBX/Board/Board.fbx` | Bàn chơi: `Tub` (bồn sứ, viền pastel, vòi chrome, núm nóng/lạnh, đĩa xà phòng, bọt ở 4 góc) và `Rug` (thảm) |
| `Models/FBX/Extras/Extra_<name>.fbx` | Mesh phụ: `dock` (bệ lá sen), `hammer` + `balloon` (booster), `drain` (miệng cống của cổng), `debris` (mảnh vỡ), `shelf` (kệ trang trí sau vòi) |
| `Models/GLB/` | Cùng các model ở dạng glTF (Godot, three.js, web) |
| `Blender/build_ducks.py`, `build_props.py`, `build_extras.py` | Script sinh model, xuất file và render preview |
| `Blender/render_catalog.py` | Render từng model thành ảnh nhỏ (`Previews/thumbs/`) và ghép `Previews/catalog.png` |
| `Blender/render_game.py` | Render kiểu game: `Previews/game_view.png` (màn mẫu 1080 × 1920), với `--thumbs` thêm `Previews/thumbs_toon/` và `Previews/catalog_toon.png` |
| `Blender/ducks.blend`, `Blender/props.blend` | File Blender để chỉnh tay |
| `Unity/DuckMeshArt.cs` | Nạp FBX vào game, giữ nguyên chớp mắt, nhấp nháy, vỡ băng, hất đĩa và viền toon |
| `Unity/PropIdle.cs` | Chuyển động nhẹ lúc khối đứng yên (tự gắn khi nạp khối từ FBX) |
| `Unity/DuckIdle.cs` | Vỗ cánh cho vịt (tự gắn khi nạp vịt từ FBX) |
| `Unity/BlockShatter.cs` | Animation vỡ khối thành mảnh (dùng `Prop_<type>_Frac.fbx`) |
| `Models/FBX/Props/Prop_<type>_Frac.fbx` | Bản cắt sẵn thành mảnh của cookie, gold, glass, vase, soap, bathbomb, crate, chest, tnt, boss (ice dùng chung cookie) |
| `Blender/build_fracture.py` | Cắt khối thành mảnh Voronoi, mặt cắt mang màu ruột |
| `Previews/` | Ảnh render |

## Quy ước chung

- Đơn vị Unity, trục Y hướng lên, mặt trước là +Z, gốc tọa độ ở đáy (mặt nước), đúng như `Art.cs`.
- Màu từng phần nằm trong **vertex color** (sRGB), vẽ bằng shader `DuckSmash/Toon` với `_UseVC = 1`. Mỗi loại chỉ cần một vật liệu, nên vẫn instancing được.
- Màu các khối được làm **sống động hơn**: bảng màu tươi hơn (bánh quy vàng nâu, chai xanh lá tươi, bình san hô, xà phòng hồng đỏ, gỗ ấm), cộng một bước `vibrance()` tăng bão hòa ~15% và làm đỉnh sáng nhẹ, chân đậm nhẹ. Ô `pixel`, vành cống và mảnh vỡ giữ màu trắng vì game nhân màu vào.
- Vertex color đã được **nướng sẵn ambient occlusion** (khe giữa đầu và thân, dưới cánh, quanh mắt, chân phụ kiện tối đi tối đa ~40%). Shader Toon của game không có AO, nên phần này làm vật có chiều sâu mà không tốn gì lúc chạy.
- **Cờ viền mực theo từng phần** nằm ở UV thứ hai `OutlineFlag` (u = 1 có viền, 0 không), tính giống `Art.Bake`: phần nhỏ hơn 22% kích thước phần lớn nhất (mắt, chấm, đinh, ngòi nổ...) không có viền. `DuckMeshArt` đọc cờ này vào `uv3.w` cho shader.
- **Màu thân vịt theo icon vẽ tay** trong `Assets/Resources/Art/duck_<kind>.png` (lấy mẫu vùng thân, chỉnh nhẹ cho shader Toon), để model 3D khớp với icon trên giao diện: normal `ffd83c`, heavy `9fb0c4` (thép), bomb `f24b45`, zap `7ccdf2`, rocket `fca244`, rainbow `c79bea` (tím lavender, bảng cũ trong `Art.cs` là `fff1fa` gần trắng). Màu khối và bàn chơi giữ đúng mã trong `Art.cs`.
- Các phần game cần tìm theo tên được giữ đúng tên:

| Model | Con trực tiếp |
| --- | --- |
| Vịt | `BodyMesh`, `Wing_L`, `Wing_R` (pivot ở vai), `Eye_L`, `Eye_R`, `Spark?`. Lúc chạy, `DuckMeshArt` tạo `Body` rồi gom các phần vào và đổi `Eye_L`/`Eye_R` thành `Eye`, đúng cây `Body / {...}` mà game cần |
| Khối | `Mesh`, cộng tùy loại: `Spark` (gold, bathbomb, tnt), `IceShell` (ice), `Glow` + `Arrow` (laser), `Plate1..3` (plates) |
| Bàn chơi | `Tub`, `Rug` |
| Miệng cống | `Mesh` (vành, nhân màu cặp cổng), `Grate` (nắp lưới) |
| Mảnh vỡ | `Shard` (thay Cube), `Crumb` (thay Sphere), `PlateShard` (thay Cylinder) |

- Khối được dựng ở kích thước chuẩn của màn chơi (r16 = 0,64; r17 = 0,68; ring r20 = 0,8; screw r12 = 0,48; boss r58 = 2,32; crate/stone 0,72 × 0,72; chest 1,0 × 0,8; domino 0,2 × 0,64; plank 2,0 × 0,68; pixel 0,5). `DuckMeshArt.TryBlock` tự scale theo kích thước thật. Domino nằm ngang được xoay 90°, mũi tên laser dọc cũng được xoay.
- Ô `pixel` có màu trắng, được nhân với màu ô trong vật liệu, nên một mesh dùng chung cho mọi màu.

### Số tam giác

| Loại | Tam giác |
| --- | --- |
| Vịt (`BodyMesh`) | 3.568–4.904, mỗi mắt 464 |
| cookie · gold · glass · vase | 704 · 520 · 860 · 600 |
| soap · plates (3 đĩa) · bathbomb · ring | 1.140 · 1.152 · 1.980 · 1.356 |
| domino · ice · crate · chest | 500 · 1.028 · 980 · 1.044 |
| tnt · stone · laser · screw | 1.244 · 1.328 · 2.044 · 308 |
| plank · pixel · boss | 432 · 308 · 2.824 |
| Bàn chơi: Tub · Rug | 8.592 · 2.240 |
| bumper · dock · hammer · balloon | 1.764 · 1.728 · 1.712 · 584 |
| drain · debris (3 mảnh) · shelf | 1.944 · 180 · 2.904 |

## Đưa vào game (Unity)

1. Chép file FBX vào `Assets/Resources/`:
   - `Models/FBX/Duck_*.fbx` vào `Assets/Resources/DuckMeshes/`
   - `Models/FBX/Props/*.fbx` vào `Assets/Resources/PropMeshes/`
   - `Models/FBX/Board/Board.fbx` vào `Assets/Resources/BoardMeshes/`
   - `Models/FBX/Extras/*.fbx` vào `Assets/Resources/ExtraMeshes/`
2. Import Settings của các FBX: tab **Model** bật *Read/Write* (cần để đọc cờ viền và tính pháp tuyến viền lúc chạy). Tab **Materials** chọn *Material Creation Mode: None*.
3. Chép `Unity/DuckMeshArt.cs`, `Unity/PropIdle.cs`, `Unity/DuckIdle.cs` và `Unity/BlockShatter.cs` vào `Assets/Scripts/`. Các file `Prop_*_Frac.fbx` nằm chung thư mục `PropMeshes/` với khối.
4. Sửa `GameController.cs` ở 4 chỗ dưới đây, cộng các chỗ cho mesh phụ ở mục sau nếu muốn dùng.

**Vịt** (`BuildDuckView`, khoảng dòng 721). Thay:

```csharp
var v = Art.Duck(parent, kind, out _);
Art.Bake(v.Find("Body"), "duck_" + kind, kind == "heavy" ? 0.95f : 0.85f, OUTLINE_W, App.Mobile ? new[] { "Spark" } : new[] { "Spark", "Eye" });
```

bằng:

```csharp
if (!DuckMeshArt.TryDuck(parent, kind, OUTLINE_W, out var v, out _))
    Art.Bake(v.Find("Body"), "duck_" + kind, kind == "heavy" ? 0.95f : 0.85f, OUTLINE_W, App.Mobile ? new[] { "Spark" } : new[] { "Spark", "Eye" });
```

**Khối** (`BuildBlockArt`, khoảng dòng 606). Thêm ngay sau dòng `float d = b.r * 2 * K; Transform v = null;`:

```csharp
if (DuckMeshArt.TryBlock(b.type, d, b.w * K, b.h * K, b.dir, b.color, parent, out v)) return v;
```

**Bỏ Bake cho khối FBX** (`MakeViewInner`, khoảng dòng 648). Bọc 3 dòng `Art.Bake(...)` và vòng lặp `Plate`:

```csharp
if (!DuckMeshArt.IsMesh(v))
{
    Art.Bake(v, key, gloss, outline, "Spark", "IceShell", "Arrow", "Glow", "Plate1", "Plate2", "Plate3");
    if (b.type == "plates")
        for (int i = 1; i <= 3; i++) { var pc = v.Find("Plate" + i); if (pc) Art.Bake(pc, "plate_" + Mathf.RoundToInt(b.r * 2), 0.9f, OUTLINE_W); }
}
```

**Bàn chơi** (`BuildTub`, khoảng dòng 465–527). Giữ nguyên sàn gạch, bóng dưới bồn, mặt nước và lớp nước sâu; chỉ bỏ qua phần bồn sứ khi đã có `Board.fbx`:

1. Ngay dưới dòng `// tub base (white porcelain)`, thêm:

   ```csharp
   bool meshBoard = DuckMeshArt.TryBoard(world, OUTLINE_W);
   ```

2. Thêm `if (!meshBoard)` trước dòng `Art.Prim(PrimitiveType.Cube, world, new Vector3(0, -0.2f, 0), ...)` (đế bồn).
3. Bọc toàn bộ đoạn từ `// rim walls` đến hết dòng `// soap bar on the right rim` (và dòng `Art.Prim(PrimitiveType.Capsule, ...)` ngay sau nó) trong `if (!meshBoard) { ... }`.

Đầu hàm `BuildDecor`, ngay sau dòng `float top = ..., bottom = ...;`, thêm:

```csharp
if (DuckMeshArt.IsMesh(world.Find("BoardMesh"))) { rugZ = bottom; DuckMeshArt.TryShelf(world); return; }   // thảm đã có trong Board.fbx; kệ trang trí là tùy chọn
```

### Animation trúng đòn nhưng chưa vỡ (`PropIdle.Hit`)

![Các mức nứt](Previews/block_cracks.png)

- **Mọi khối:** ngả ra xa phía bị đánh (10°, thùng/rương 7°, boss 4°, đá/tấm ván 3°), dẹt xuống rồi bật lại kiểu thạch, tắt dần trong ~0,7 giây.
- **Thùng gỗ, bình gốm, rương, boss:** nứt dần theo máu. Khối được thay bằng chính các mảnh cắt sẵn (`Prop_<type>_Frac`) ghép khít, hé ra màu ruột; máu càng ít khe càng rộng và mảnh càng lệch.
- **Phao:** xẹp dần theo máu (thấp và bè ra) thay vì nứt.

Các hiệu ứng sẵn có của game (phồng và chớp trắng, thùng xoay lệch, bình nghiêng, đĩa bay, vỏ băng vỡ, boss lắc) vẫn chạy song song vì chúng đặt lên gốc `b.view`, còn phần này chỉ động vào các con.

**Thêm vào `GameController.cs`**, hàm `Damage` (khoảng dòng 1110–1120), 2 chỗ:

```csharp
if (b.Hard) { b.hit = 0.12f; if (b.view && b.view.TryGetComponent<PropIdle>(out var ph)) ph.Hit(b.hitDir, 1f, true); return false; }
```

(thay dòng `if (b.Hard) { b.hit = 0.12f; return false; }`), và ngay sau dòng `if (b.hp > 0) Ouch(b, 0.5f);`:

```csharp
if (b.hp > 0 && b.view && b.view.TryGetComponent<PropIdle>(out var pi)) pi.Hit(b.hitDir, (float)b.hp / Mathf.Max(1, b.max));
```

Lưu ý: lúc nứt, khối dùng mảnh không có viền mực, nên trông hơi sáng và mềm hơn bản nguyên vẹn (rõ nhất ở thùng gỗ).

### Animation vỡ khối (`BlockShatter.cs`)

![Mảnh vỡ của các khối](Previews/block_fracture.png)

Mỗi khối dễ vỡ được cắt sẵn thành 6–14 mảnh (`build_fracture.py`). Mặt cắt mang **màu ruột** của vật liệu: bột bánh cho cookie/boss, gỗ mới cắt cho crate/chest, đất nung cho vase, thủy tinh xanh đậm cho glass, ruột hồng cho soap, bột tím nhạt cho bathbomb. Lúc khối vỡ, bản gốc biến mất ngay và các mảnh:

- văng ra theo hướng cú đánh, toả đều và bật lên, vừa bay vừa xoay;
- rơi xuống nước nảy thấp một lần rồi trôi chậm;
- sau 0,55 giây thì nhỏ dần và chìm, biến mất ở giây thứ 1.

Mảnh không có viền mực và không đổ bóng (bay nhanh, nhẹ cho máy). Hiệu ứng cũ của game (vòng sóng, bọt xà phòng, lấp lánh, mảnh vụn, xu) vẫn chạy song song. Khối không có bản cắt (domino, pixel, plates, ring, laser...) giữ kiểu đổ nghiêng / thu nhỏ như cũ.

**Thêm vào `GameController.cs`** (đoạn phá khối, khoảng dòng 1186): đổi dòng `if (b.view)` ngay trước `bool tall = ...` thành:

```csharp
if (b.view && DuckMeshArt.IsMesh(b.view) && BlockShatter.Play(b.type, b.view, b.hitDir))
    dying.Add(new Dying { t = b.view, life = 0.02f, s0 = b.view.localScale });   // bản gốc biến mất, mảnh vỡ thay chỗ
else if (b.view)
```

(giữ nguyên khối `{ bool tall = ... }` phía sau). Tắt toàn bộ bằng `BlockShatter.Enabled = false;`.

### Vỗ cánh cho vịt (`DuckIdle.cs`)

![Ba tư thế cánh](Previews/duck_wing_flap.png)

Hai cánh là mesh riêng (`Wing_L`, `Wing_R`, pivot ở vai). `DuckMeshArt.TryDuck` tự gắn `DuckIdle`:

- **Đứng yên:** cánh khẽ phập phồng ±3° như thở, thỉnh thoảng (ngẫu nhiên 3–7 giây) vỗ nhanh hai cái.
- **Bay sau cú bắn:** cánh vỗ nhanh và mạnh dần theo tốc độ (tới ~38°), chậm lại thì hạ về.

**Va chạm và thắng/thua** (thêm 1 dòng vào `GameController.cs`, vòng cập nhật vịt, ngay sau dòng `d.view.position = W(d.p + lean + jit) + ...;` khoảng dòng 2781):

```csharp
if (d.view.TryGetComponent<DuckIdle>(out var wing)) wing.Feed(d.squash, d.cheer, d.dizzy, state);
```

![Cánh khi va chạm, thắng, choáng](Previews/duck_wing_reactions.png)

| Trạng thái game | Cánh |
| --- | --- |
| `squash` vừa tăng (va vào khối, thành bồn, vịt khác) | Bung ra tới ~48° rồi rung tắt dần trong ~0,6 giây, mạnh theo độ va |
| `dizzy` (đâm mạnh, có sao quay) | Rũ xuống, lắc lư chậm |
| `cheer` (combo lớn) hoặc `state == "win"` | Vẫy luân phiên như giơ tay reo hò, khớp nhịp nhảy của game |
| `state == "lose"` | Rũ, gần như không động |

Không thêm dòng trên thì cánh vẫn tự đoán va chạm khi tốc độ vịt giảm đột ngột, nhưng không biết thắng/thua/choáng.

Script chỉ xoay hai cánh, không động vào `Body` và `Eye` mà game đang điều khiển (nhún, co giãn khi va, nghiêng khi kéo, chớp mắt). Cánh nằm dưới `Body` nên vẫn co giãn theo các hiệu ứng đó. Tắt bằng `DuckIdle.Enabled = false;`.

Màu vịt cũng qua bước `vibrance()` nhẹ hơn khối (bão hòa +10%), mỏ chuyển màu từ cam đậm ở mép lên cam sáng ở đỉnh.

### Animation lúc đứng yên (`PropIdle.cs`)

`DuckMeshArt.TryBlock` / `TryBumper` tự gắn `PropIdle` vào mỗi khối. Chuyển động cố ý nhỏ, để bồn tắm trông sống mà không rối mắt:

| Khối | Chuyển động |
| --- | --- |
| cookie, ice, soap, vase, glass, tnt, plates | Nhấp nhô ~1 cm và nghiêng ~1,5° như đang nổi |
| gold | Xoay chậm (28°/giây) cho ánh kim lướt qua ngôi sao |
| ring | Xoay rất chậm, nhấp nhô cao hơn |
| bathbomb | Phập phồng nhỏ như đang sủi |
| boss | "Thở": phồng dẹt chậm |
| pixel | Gợn sóng rất nhẹ theo vị trí ô |
| bumper | Phồng nhẹ |
| Spark / Glow / Arrow | Tia lửa nhấp nháy, quả cầu laser phập phồng, mũi tên nhấp nhô |
| crate, chest, stone, domino, plank, screw | Đứng yên (vật nặng, cấu trúc) |

Mỗi khối lệch pha theo vị trí, nên một hàng bánh quy nhấp nhô như gợn sóng chứ không đồng loạt. Script chỉ động vào các phần con, không động vào gốc `b.view`, nên không ảnh hưởng vị trí, scale hay hiệu ứng vỡ của game, và bỏ qua bóng `Contact`. Tắt toàn bộ bằng `PropIdle.Enabled = false;`.

### Mesh phụ (tùy chọn)

**Đệm nảy** (khoảng dòng 389). Thay `bu.view = Art.Bumper(world, bd.w * K, bd.h * K);` bằng:

```csharp
if (!DuckMeshArt.TryBumper(world, bd.w * K, bd.h * K, out bu.view)) bu.view = Art.Bumper(world, bd.w * K, bd.h * K);
```

**Bệ lá sen** (`BuildDocks`). Bọc 2 dòng `Art.Prim(PrimitiveType.Cylinder, root, ...)`:

```csharp
if (!DuckMeshArt.TryDock(root)) { /* 2 dòng Art.Prim như cũ */ }
```

**Búa booster** (`BoosterAnim`). Bọc 3 dòng `Art.Prim(...)` dựng cán, đầu và mặt búa:

```csharp
if (!DuckMeshArt.TryHammer(root)) { /* 3 dòng Art.Prim như cũ */ }
```

**Bóng nước booster** (`BoosterAnim`). Ngay sau dòng `var b = Art.Prim(PrimitiveType.Sphere, fx, W(p, 7f), ...);`, thêm:

```csharp
DuckMeshArt.SwapBalloon(b);
```

**Miệng cống** (`PortalView`). Ngay trước `foreach (var t in new[] { hole, swirl, rim, glow })`, thêm (vành 3D nằm trên vòng màu cũ, có thể bỏ quad `rim` nếu muốn):

```csharp
DuckMeshArt.TryDrain(world, W(p, 0.03f), D, c);
```

**Mảnh vỡ** (`SpawnBit` và vòng tạo sẵn trong `EnsureTub`). Ngay sau mỗi dòng `Art.Prim(type, bitRoot, ...)` / `Art.Prim(pt, bitRoot, ...)`, thêm:

```csharp
DuckMeshArt.SwapDebris(tr, type);   // trong EnsureTub dùng pt thay cho type
```

Thiếu file FBX nào thì phần đó tự quay về hình cũ trong `Art.cs`.

**Chưa kiểm tra trong Unity:** các model mới được kiểm tra bằng cách nạp lại vào Blender và render, chưa được mở trong Unity. Ở lần chạy đầu cần xem hướng vịt (nếu quay lưng, đổi `ForwardFixY` thành `180`) và vị trí bồn khớp với vùng nước.

## Biến thể hình dáng (`build_variants.py`)

Các khối "chạm là vỡ" có thêm hình khác nhau, luật chơi giữ nguyên. Mỗi biến thể có bản cắt sẵn `_Frac` để vỡ thành mảnh đúng màu.

| File | Hình | Thuộc nhóm |
| --- | --- | --- |
| `Prop_soap_v1` | Bọt biển hồng, rỗ lỗ | xà phòng |
| `Prop_soap_v2` | Bông tắm lưới hồng, dây treo | xà phòng |
| `Prop_glass_v1` | Chai dầu gội có vòi bơm | chai |
| `Prop_glass_v2` | Tuýp kem đánh răng nằm ngang | chai |
| `Prop_glass_v3` | Cốc xanh với hai bàn chải | chai |

Trong game, `DuckMeshArt.TryBlock(..., variant)` chọn biến thể theo vị trí khối (cố định cho mỗi màn); thiếu file thì dùng hình gốc. `BlockShatter` dùng bản `_Frac` của đúng biến thể.

```bash
python Blender/build_variants.py
```

## Sinh lại hoặc chỉnh model

```bash
pip install bpy==5.3.0
```

```bash
python Blender/build_ducks.py
```

```bash
python Blender/build_props.py
```

```bash
python Blender/build_extras.py
```

```bash
python Blender/build_fracture.py
```

```bash
python Blender/render_catalog.py
```

```bash
python Blender/render_game.py --thumbs
```

Thêm `--no-render` để chỉ xuất model, không render preview (mỗi script render mất khoảng 2 phút trên CPU).

Muốn đổi thì sửa trong script:

- Màu: các hằng màu ở đầu mỗi script (lấy đúng mã hex trong `Art.cs`).
- Dáng vịt: `build_shell()`; phụ kiện: `acc_<kind>()`.
- Từng khối: hàm `b_<type>()` trong `build_props.py`; kích thước chuẩn: `REF` (phải khớp `RoundRef`/`RectRef` trong `DuckMeshArt.cs`).
- Bàn chơi: `build_tub()`, `build_rug()`; kích thước bồn lấy từ `TW`, `TH`, `TR` của `GameController`.
- Mesh phụ: hàm `x_<name>()` trong `build_extras.py`.
- Render lại một vài ảnh nhỏ: `python Blender/render_catalog.py Prop_boss Duck_zap --compose` (bỏ `--compose` nếu không muốn ghép lại `catalog.png`).
