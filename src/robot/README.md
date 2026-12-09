# Nhánh Robot · robot đi giữa đám đông

Một robot dịch vụ đi tuần trong sảnh 32 × 24 m có 6 cột. Camera phía trước (1280 × 720, tiêu cự 600 px, cao 1 m) thấy khoảng 8 người mỗi khung. Detector (cho sẵn) trả về mỗi khung: box `[x1, y1, x2, y2]`, điểm tin cậy và một vector ngoại hình 16 chiều. Bạn viết tracker gán **ID ổn định** cho từng người.

Những gì làm cảnh này khó, và ý tưởng nào sửa nó:

| Khó | Biểu hiện | Ý tưởng |
|---|---|---|
| Người che người | box bị che có điểm thấp (0.2–0.5), dễ bị bỏ | ByteTrack: ghép tầng hai bằng detection điểm thấp (TODO 6) |
| Robot quay | cả ảnh trượt ngang vài chục pixel mỗi khung, box dự đoán lệch hẳn khỏi người | bù chuyển động camera bằng homography từ yaw odometry (TODO 8) |
| Hai người đi cắt nhau | box chồng nhau, IoU không phân biệt được | ngoại hình + EMA, luật trộn của BoT-SORT (TODO 7) |
| Người ra khỏi khung rồi quay lại | track đã bị xoá, sinh ID mới | bonus: re-ID dài hạn |
| Hai người mặc giống nhau, ma-nơ-canh bị nhận là người | ngoại hình đánh lừa, FP có điểm vừa phải | không có ý tưởng nào miễn phí: đo và giải thích |

> Hướng dẫn tương tác, chọn **Robot** ở thanh bên: [IoU và gate](../../docs/guide/index.html#gate) ·
> [ByteTrack hai tầng](../../docs/guide/index.html#byte) · [ngoại hình + EMA](../../docs/guide/index.html#todo7) ·
> [bù chuyển động camera](../../docs/guide/index.html#cmc) (ví dụ minh hoạ, không phải đáp án).
>
> [![Bù chuyển động camera trong hướng dẫn](../../assets/guide-cmc.jpg)](../../docs/guide/index.html#cmc)

## Tệp

| Tệp | Bạn làm gì |
|---|---|
| `robot_lab/solution.py` | **viết 8 TODO** (+ bonus) |
| `robot_lab/tracker.py` | đọc để hiểu vòng lặp; given |
| `robot_lab/world.py` | mô phỏng cảnh và detector; given |
| `robot_lab/experiments.py` | lưới thí nghiệm A–C, `diagnose`, trình xem; given |
| `run_lab.py`, `verify.py`, `tests/` | given |
| `configs/` | đặt tệp JSON cho thí nghiệm D của bạn |

## Vòng lặp một khung (trong `tracker.py`)

```text
mọi track: kf_predict (TODO 1)            ← dự đoán box khung này
nếu cmc:   cmc_warp(x, H_yaw) (TODO 8)    ← dời box theo cú quay của robot
track confirmed × detection:
    cost = iou_cost (TODO 3) [+ fuse_appearance (TODO 7)]
    two_stage_associate (TODO 6) ─ gọi associate (TODO 4)
track tentative × detection điểm cao còn lại: associate
được ghép: kf_update (TODO 2), ema_update (TODO 7b)
mọi track: lifecycle_step (TODO 5)
detection điểm cao chưa ghép (≥ new_thresh): mở track tentative
```

Trạng thái KF: `x = [cx, cy, w, h, vcx, vcy, vw, vh]`. Độ lệch chuẩn nhiễu tỉ lệ với chiều cao box `h`: gia tốc `σa = q·h` (tâm) và `q·h/4` (kích thước), phép đo `σ = r·h` (mặc định q 0.6, r 0.06). Người ở gần (box cao) thì nhiễu tính bằng pixel lớn hơn. Ngoại hình chỉ dùng và chỉ cập nhật với detection điểm cao (≥ `high`); tầng hai của ByteTrack dùng IoU. Bù chuyển động camera chỉ dời tâm box (xấp xỉ cho cú quay nhỏ).

## Lệnh

```bash
python run_lab.py check --mssv MSSV
python -m pytest -q tests -k todo1                 # test từng TODO
python run_lab.py predict A --mssv MSSV --text "Tôi đoán HOTA cao nhất ở ... vì ..."
python run_lab.py A --mssv MSSV                     # rồi B, C (mỗi cái cần predict trước)
python run_lab.py diagnose --mssv MSSV              # thống kê các lần đổi ID + tệp từng sự kiện
python run_lab.py view --mssv MSSV --index 1         # seed tuning thứ 2; thêm --density dense nếu muốn
cp configs/D-example.json configs/my.json          # sửa một khóa chính và khóa phụ nếu cần (Windows: copy)
python run_lab.py predict D --mssv MSSV --text "Giả thuyết: ... vì ..."
python run_lab.py D --mssv MSSV --config configs/my.json --label thu-1     # chỉ tuning, lặp tuỳ ý
python run_lab.py D --final --mssv MSSV --label thu-1                     # eval, MỘT lần
python run_lab.py status --mssv MSSV
python verify.py --mssv MSSV --rerun
```

## Thí nghiệm

| | Đổi gì | Lưới | Câu hỏi |
|---|---|---|---|
| **A** | nhiễu quá trình `q` × nhiễu đo `r` | 12 cấu hình, `normal` | HOTA tốt nhất ở đâu? NIS ở đó bao nhiêu? |
| **B** | so sánh cấu hình liên kết (dùng q, r chọn ở A) | 6 bậc × `normal` + `dense` | Cặp chỉ khác một thành phần nào tăng HOTA nhiều nhất, và có giống nhau ở `dense` không? |
| **C** | `n_init` × `max_age` | 9 cấu hình | Đổi FP lấy IDSW thế nào? |
| **D** | một thay đổi chính, kèm khóa phụ nếu C chưa có điều kiện cần | thử trên tuning, rồi `--final` một lần trên eval, so với cấu hình chọn ở C, cả `normal` và `dense` | giả thuyết của bạn |

Ở B, so ByteTrack với ReID riêng hoặc CMC riêng để đo hai tác động từ cùng mốc. Để đo khi bật cả hai, so ReID riêng với ReID + CMC, hoặc CMC riêng với ReID + CMC.

Nếu làm bonus Re-ID dài hạn, thử `reid_memory` trong D tuning trước `D --final`. Thêm `"appearance": true` làm khóa phụ nếu C chưa bật ngoại hình.

Mỗi cấu hình chạy 4 seed tuning (60 s mô phỏng, 600 khung mỗi seed). Runner chọn theo HOTA trung bình trên tuning, rồi chạy cấu hình mặc định và cấu hình chọn trên 4 seed eval (B: mọi bậc).

`diagnose` chia các lần đổi ID theo **khoảng mất dấu**: `swap_0gap` (đổi ngay, thường là hai người cắt nhau), `gap_2_29` (bị che ngắn), `reentry_30plus` (mất hơn 3 s, thường là ra khỏi khung khi robot quay rồi quay lại). Hai **cờ ngữ cảnh** đếm riêng và có thể trùng nhau: `while_turning`, `lookalike` (người mặc giống nhau). Từng sự kiện (seed, giây, ID cũ → ID mới) nằm trong `results/diagnose_tuning_events.csv`. Khi có 0 sự kiện, tệp chỉ có dòng tiêu đề. Đây là công cụ chẩn đoán, nên tổng có thể khác cột IDSW một chút.

Người ở rìa vùng chấm (gần hơn 1 m, xa hơn 15 m, hoặc tâm ngoài ảnh) mà detector vẫn thấy được **bỏ qua** khi chấm: track trùng họ không bị tính là FP (giống vùng "ignore" của MOTChallenge).

## Metric (cài đặt khớp TrackEval)

- **HOTA** = √(DetA · AssA), trung bình trên 19 ngưỡng IoU α ∈ {0.05, …, 0.95}. Cân bằng "thấy" và "nối đúng".
- **IDF1**: F1 ở mức từng detection sau khi ghép mỗi người với **một** ID track cho cả chuỗi (ghép toàn cục): cao khi mỗi người giữ một ID xuyên suốt.
- **MOTA** = 1 − (FN + FP + IDSW) / GT ở IoU 0.5. Chủ yếu đo phát hiện; một lần đổi ID chỉ trừ 1.
- **NIS_mean**: trung bình NIS khi update; bộ lọc trung thực cho ≈ 4 (phép đo 4 chiều).
