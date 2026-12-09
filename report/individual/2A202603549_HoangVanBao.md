# Day 23 · Báo cáo · nhánh ROBOT

- Họ tên **Hoàng Văn Bảo**
- MSSV **`2A202603549`**
- Nhánh chính **ROBOT**
- Dùng Codex để rà soát và sửa lỗi mã, đề xuất dự đoán và cấu hình thử, chạy kiểm tra và thí nghiệm, đối chiếu số liệu và soạn báo cáo.

## 1. TODO

`python -m pytest -q tests` → `27 passed in 0.66s`.

Lỗi tìm thấy khi rà soát TODO 6 nằm ở bước trả kết quả của ByteTrack. Một track đã được ghép với detection điểm thấp ở tầng hai vẫn có mặt trong danh sách chưa ghép, vì danh sách tạo ở tầng một chỉ được bổ sung. Sau khi sửa, tầng hai nhận đúng các track còn lại của tầng một và trả danh sách chưa ghép mới theo chỉ số gốc. Test cứu track bị che kiểm cả cặp ghép lẫn danh sách còn lại.

## 2. Bộ lọc · thí nghiệm A

**Dự đoán ban đầu.** Tôi dự đoán q=1.2 và r=0.03 sẽ cho HOTA tuning normal cao hơn mặc định. Nhiễu quá trình lớn hơn cho phép box thích nghi nhanh khi người đổi hướng, còn r nhỏ hơn giúp tâm box bám detection mới.

Các số dưới đây lấy từ `results.json`, ở mật độ `normal`, trung bình 4 seed mỗi split. Runner chọn theo HOTA tuning.

| | Cấu hình | HOTA tuning | HOTA eval | NIS_mean eval |
|---|---|---:|---:|---:|
| Mặc định | `q=0.6, r=0.06` | 0.3213 | 0.3033 | 2.3012 |
| Chọn | `q=2.4, r=0.03` | 0.3625 | 0.3346 | 3.1598 |

- Dự đoán đúng ở hướng thay đổi. Ô `q=1.2, r=0.03` đạt HOTA tuning 0.3547, hơn mặc định 0.0334. Ở `r=0.03`, tăng `q` lên 2.4 giúp HOTA tuning tăng thêm 0.0078. `q` lớn hơn làm tăng nhiễu quá trình trong bước predict và cho phép update điều chỉnh trạng thái nhiều hơn. Cấu hình chọn cũng tăng HOTA eval thêm 0.0313.
- NIS của cấu hình chọn thấp hơn kỳ vọng 4 là 0.8402 trên eval. Với các cặp đã update, sai lệch đo nhỏ hơn mức bất định mà bộ lọc khai báo. Gate IoU và phép gán ưu tiên các box chồng lấp, còn các phép đo lệch nhiều thường bị loại khỏi tập update. Vì vậy NIS trung bình của tập này có thể thấp ngay cả khi vẫn có nhiều lần dự đoán sai hoặc mất dấu. Cấu hình gần 4 nhất trên tuning là `q=1.2, r=0.03` với 4.1898.
- Hai ô `q=0.3, r=0.015` và `q=0.6, r=0.03` cùng có `q/r=20` và HOTA tuning 0.3319 ở độ chính xác ghi trong `results.json`. NIS tuning giảm từ 23.9102 xuống 6.3040. Nhân đôi hai độ lệch chuẩn làm `Q` và `R` tăng gấp bốn với cùng chiều cao box. Khi quỹ đạo dự đoán tương tự, mức bất định tuyệt đối trong `S = HPHᵀ + R` vẫn thay đổi, nên `yᵀS⁻¹y` thay đổi rõ. Hiệp phương sai vận tốc khi tạo track còn phụ thuộc chiều cao box, nên tỉ lệ NIS không nhất thiết đúng bằng một phần tư.

## 3. Liên kết · thí nghiệm B

**Dự đoán ban đầu.** Tôi dự đoán bật CMC từ ByteTrack sẽ tăng HOTA eval nhiều nhất trong các cặp chỉ khác một thành phần, ở cả normal và dense. Khi robot quay, bù dịch chuyển của ảnh giúp box dự đoán chồng lên detection đúng và vượt qua gate IoU.

Kết quả eval, trung bình 4 seed cho mỗi mật độ. Các bậc dùng chung `q=2.4, r=0.03` từ A.

| Bậc | HOTA normal | IDF1 normal | IDSW normal | HOTA dense | IDF1 dense | IDSW dense |
|---|---:|---:|---:|---:|---:|---:|
| IoU · greedy · 1 tầng | 0.3274 | 0.3809 | 127.75 | 0.2796 | 0.3353 | 233.25 |
| IoU · Hungarian · 1 tầng | 0.3276 | 0.3821 | 127.75 | 0.2816 | 0.3377 | 230.50 |
| + ByteTrack 2 tầng | 0.3346 | 0.3889 | 127.75 | 0.2882 | 0.3384 | 237.25 |
| + ngoại hình (ReID) | 0.3419 | 0.3973 | 118.25 | 0.2907 | 0.3407 | 223.50 |
| + bù chuyển động camera | 0.3901 | 0.4217 | 92.00 | 0.3465 | 0.3912 | 145.00 |
| + ReID + CMC | 0.3954 | 0.4279 | 82.00 | 0.3483 | 0.3927 | 132.50 |

- Đúng như dự đoán, ByteTrack → ByteTrack + CMC là cặp có mức tăng HOTA eval lớn nhất, +0.0555 ở `normal` và +0.0583 ở `dense`. Khi đã bật ngoại hình, thêm CMC vẫn tăng 0.0535 và 0.0576. Homography theo yaw đưa tâm box về vị trí dự đoán trong ảnh mới, làm tăng cơ hội ghép khi robot quay. Từ ByteTrack sang CMC, DetA tăng từ 0.4876 lên 0.5616 và AssA từ 0.2303 lên 0.2719 ở `normal` eval.
- Đổi greedy sang Hungarian chỉ tăng HOTA eval 0.0002 ở `normal` và 0.0020 ở `dense`. Đếm trên 4 seed tuning với Hungarian một tầng, chỉ 171/22.655 hàng track confirmed ở `normal` và 333/31.258 hàng ở `dense` có từ hai detection qua gate. Khi cấp cùng ma trận có cả hai phía cho hai cách gán, các cặp được chọn chỉ khác ở 2/2.360 ma trận `normal` và 5/2.383 ma trận `dense`. Phép đếm này giữ quỹ đạo Hungarian cố định. Hầu hết hàng track có tối đa một detection qua gate, còn ở cảnh đông có thêm trường hợp Hungarian tránh được xung đột cột.
- Trong `dense`, CMC vẫn là thay đổi đơn có mức tăng lớn nhất. Bật ngoại hình riêng trên ByteTrack tăng HOTA 0.0025 ở `dense` so với 0.0073 ở `normal`. Cost ngoại hình chỉ được dùng cho detection điểm cao đủ gần về IoU, và đặc trưng giống nhau giữa hai người có thể làm phép gán kém phân biệt hơn.

## 4. Vòng đời · thí nghiệm C

**Dự đoán ban đầu.** Tôi dự đoán giảm n_init từ 3 xuống 1 sẽ tăng FP eval normal vì detection nhiễu được xuất ngay, còn tăng max_age từ 30 lên 60 sẽ giảm IDSW khi track cũ sống qua quãng che khuất.

Hai cấu hình dưới đây dùng ngoại hình và CMC từ B. Các metric là trung bình 4 seed `normal` cho mỗi split.

| Cấu hình | HOTA tuning | HOTA eval | FP eval | IDSW eval |
|---|---:|---:|---:|---:|
| Mặc định · `n_init=3, max_age=30` | 0.4297 | 0.3954 | 9.25 | 82.00 |
| Chọn · `n_init=1, max_age=30` | 0.4435 | 0.4053 | 32.00 | 94.00 |

- Giảm `n_init` làm FP tăng 22.75 và IDSW tăng 12.00 trên eval, phù hợp với dự đoán về FP. Track mới được xuất ngay nên bắt đầu bám sớm hơn, đồng thời một detection đủ điểm có thể tạo kết quả tức thời dù track chỉ tồn tại ngắn.
- Khi giữ `n_init=1` trên tuning, tăng `max_age` từ 5 lên 30 khung kéo IDSW từ 100.75 xuống 85.75, đổi lại FP từ 0.75 lên 9.75. Tăng tiếp đến 60 khung đưa IDSW lên 86.75, FP lên 12.25 và HOTA giảm từ 0.4435 xuống 0.4409. `max_age=30` cho track thời gian vượt qua nhiều khoảng mất dấu ngắn. Giữ lâu hơn có thể để một dự đoán đã lệch cạnh tranh với detection của người khác. Dự đoán tăng tuổi từ 30 lên 60 sẽ giảm IDSW không được số tuning ủng hộ.

## 5. Lỗi còn lại · diagnose và trình xem

Tổng sự kiện từ `diagnose` với cấu hình chọn ở C trên 4 seed tuning `normal`.

| Tổng đổi ID | `swap_0gap` | `gap_2_29` | `reentry_30plus` | `while_turning` | `lookalike` |
|---:|---:|---:|---:|---:|---:|
| 369 | 42 | 174 | 153 | 228 | 47 |

- `gap_2_29` là nhóm lớn nhất, chiếm 174/369 sự kiện. Các khoảng thiếu detection ngắn, chẳng hạn khi người bị che, để track chạy bằng dự đoán. Nếu box dự đoán trôi đủ xa, phép gán có thể bỏ qua người lúc thấy lại. Cờ `while_turning` xuất hiện ở 228 sự kiện, còn `lookalike` xuất hiện ở 47. Hai cờ có thể trùng nhau và cho biết ngữ cảnh của khoảng mất dấu.
- Trong bản trình xem seed `471304` sinh ngay sau C (`view --index 1`), người `24` ở sát mép phải với ID `23` lúc 29.7 s khi yaw rate là 0.55 rad/s. Dữ liệu mô phỏng xác nhận người này vắng cả trong ground truth vùng chấm lẫn danh sách detection trong 31 khung xen giữa. Khi họ trở lại mép phải lúc 32.9 s với yaw rate −0.37 rad/s, detection có điểm 0.93 và được gán ID `49`. `diagnose` ghi khoảng cách 32 khung giữa hai lần track khớp với ground truth, dài hơn `max_age=30`. Người `24` thuộc cặp có ngoại hình giống nhau `(24, 25)` trong scene.
- Trường hợp quay lại cần nhận dạng được qua các góc nhìn khác nhau. Tracker có thể dùng đặc trưng ổn định theo góc nhìn kết hợp vị trí và hướng đi ước lượng trong hệ world để phân biệt người mặc giống nhau, kể cả sau khi track ảnh đã bị xóa.

## 6. Thí nghiệm D · Bộ nhớ Re-ID

**Dự đoán ban đầu.** Tôi dự đoán reid_memory sẽ tăng IDF1 và HOTA trên tuning normal, đồng thời giảm IDSW khi người quay lại sau lúc track cũ bị xóa. Cửa sổ dài có thể giữ thêm ID đúng trong dense nhưng cũng tăng nguy cơ ghép nhầm người mặc giống nhau.

C đã bật `appearance`. D thay đổi duy nhất `reid_memory`, vốn bằng 0 ở C. Khi track confirmed bị xóa, tracker lưu ID và vector ngoại hình EMA. Với detection sắp tạo track mới, tracker có thể dùng lại ID có khoảng cách cosine nhỏ nhất trong bộ nhớ, nếu khoảng cách `1 − cos` không quá `0.15`.

| Nhãn tuning | Số khung lưu sau khi xóa track | HOTA normal | HOTA dense | IDF1 normal | IDF1 dense | IDSW normal | IDSW dense |
|---|---:|---:|---:|---:|---:|---:|---:|
| `C-chosen` | 0 | 0.4435 | 0.3985 | 0.4851 | 0.4436 | 85.75 | 141.00 |
| `reid-60` | 60 | 0.4673 | 0.4163 | 0.5316 | 0.4846 | 73.00 | 126.00 |
| `reid-150` | 150 | 0.4911 | 0.4398 | 0.5731 | 0.5350 | 66.00 | 111.50 |

Mỗi ô là trung bình 4 seed tuning tại mật độ tương ứng. `reid-150` có HOTA tuning cao nhất ở cả hai mật độ, nên được chọn cho một lượt eval. So với C, IDF1 tuning tăng và IDSW giảm ở cả hai mật độ, phù hợp với dự đoán về khả năng nối lại ID.

Nội dung `configs/reid-150.json`

```json
{
    "reid_memory": 150
}
```

| Cấu hình | HOTA tuning normal | HOTA tuning dense | HOTA eval normal | HOTA eval dense | IDSW eval normal | IDSW eval dense |
|---|---:|---:|---:|---:|---:|---:|
| `C-chosen` | 0.4435 | 0.3985 | 0.4053 | 0.3665 | 94.00 | 150.75 |
| `reid-150` | 0.4911 | 0.4398 | 0.4547 | 0.4128 | 77.25 | 121.50 |

Trên eval, trung bình 4 seed mỗi mật độ, HOTA tăng 0.0494 ở `normal` và 0.0463 ở `dense`. IDF1 tăng từ 0.4271 lên 0.5352 ở `normal` và từ 0.4025 lên 0.4915 ở `dense`. AssA tăng từ 0.2775 lên 0.3486 ở `normal` và từ 0.2489 lên 0.3158 ở `dense`, còn FP và FN tại IoU 0.5 giữ nguyên. Mức cải thiện đến từ việc nối đúng danh tính qua các lần mất dấu, như trường hợp ở mục 5 được phục hồi trong lượt phát lại ở mục 8. Việc tái sử dụng ID vẫn có thể nhầm khi ngoại hình quá giống nhau. [Kết quả D](../../src/robot/results/D.csv)

## 7. Metric

Trong A (tuning, `normal`, trung bình 4 seed), khi giữ `r=0.015` và tăng `q` từ 1.2 lên 2.4, MOTA tăng từ 0.5399 lên 0.5496, trong khi IDF1 giảm từ 0.4300 xuống 0.4219 và HOTA giảm từ 0.3619 xuống 0.3607. MOTA tăng khi FP giảm từ 23.00 xuống 4.75, FN từ 1977.25 xuống 1969.25 và IDSW từ 125.75 xuống 113.75. Tuy nhiên, số detection mang ID đúng sau phép ghép toàn chuỗi (`IDTP`) giảm từ 1531.00 xuống 1494.75. Một lần đổi ID có thể ảnh hưởng nhiều khung sau đó, trong khi MOTA chỉ tính sự kiện đổi ID một lần. Trên cùng phép so sánh, DetA tăng từ 0.4924 lên 0.4944 còn AssA giảm từ 0.2677 xuống 0.2654, phù hợp với mức giảm nhẹ của HOTA.

## 8. Bonus · Re-ID dài hạn

`reid_lookup` đã qua test. Khi phát lại trên tuning `normal`, việc lấy ID từ bộ nhớ được quan sát lúc tạo track mới. Người tương ứng với ID cũ được xác định bằng lần khớp ground truth gần nhất ở IoU ≥ 0.5. Nguồn detection của mô phỏng xác định người nhận ID mới trong lần phân tích này.

- **Giữ đúng ID.** Với seed `471304` và người `24` ở mục 5, `reid-150` giữ ID `21` từ 29.7 s đến lần xuất hiện lại lúc 32.9 s. Đặc trưng được đưa vào bộ nhớ lúc 32.8 s và được tìm lại với khoảng cách cosine 0.0317. Trong cùng cảnh, C đổi ID `23 → 49` ở hai thời điểm đó. Mỗi cấu hình cấp ID theo lịch sử của chính lần chạy.
- **Lấy nhầm ID của người mặc giống nhau.** Với seed `506706`, ID `13` khớp người `25` lần cuối lúc 12.0 s và vào bộ nhớ lúc 15.1 s. Lúc 25.7 s, detection của người `24` được cấp lại ID `13` ở khoảng cách 0.0956, dưới ngưỡng 0.15. Đặc trưng đã nằm trong bộ nhớ khoảng 106 khung, nằm trong cửa sổ 150 khung. Trường hợp này cho thấy cửa sổ dài cho phép cả những lần nối nhầm giữa hai người có ngoại hình gần nhau.
