# Checkpoint · Day 23 (3 giờ)

Mỗi mốc có một câu tự kiểm. Trả lời được trong một câu là sẵn sàng đi tiếp. Lệnh chạy trong `src/av/` hoặc `src/robot/`.

| Giờ | Việc | Lệnh | Tự kiểm |
|---|---|---|---|
| 0:00 | Cài đặt (nên làm trước buổi học), xem seed của bạn | `python run_lab.py check --mssv 20241234` (thay MSSV) | Dòng `Seed tuning [...]` hiện 4 số; "chưa làm" ở mọi TODO là bình thường. |
| 0:10 | **TODO 1–2** Kalman predict / update | `python -m pytest -q tests -k "todo1 or todo2"` | Ví dụ trên lớp: dự đoán 10 (phương sai 4), đo 12 (phương sai 1). Vì sao kết quả 11.6 gần phép đo hơn? Phương sai sau update (0.8) nhỏ hơn cả hai bên: vì sao điều đó hợp lý? |
| 0:40 | **TODO 3** cost và gate | `-k todo3` | AV: cùng một khoảng cách 3 m, vì sao track bất định hơn lại cho cost **nhỏ** hơn? Robot: IoU của hai box lệch nửa chiều rộng là bao nhiêu? |
| 0:55 | **TODO 4** Hungarian và greedy | `-k todo4` | Với `[[1, 2], [2, 100]]`, greedy cho tổng bao nhiêu, Hungarian bao nhiêu? |
| 1:05 | **TODO 5–6** vòng đời, ByteTrack | `-k "todo5 or todo6"` | Vì sao detection điểm thấp không được mở track mới? |
| 1:20 | **Dự đoán A → chạy A** (nhiễu Q × R) | `python run_lab.py predict A --mssv 20241234 --text "Tôi đoán ... vì ..."` rồi `python run_lab.py A --mssv 20241234` | NIS của cấu hình được chọn khác số chiều phép đo (AV: 2, Robot: 4) bao nhiêu? HOTA và NIS có chọn cùng một ô không? |
| 1:35 | **TODO 7–8** (Robot: ngoại hình, CMC. AV: kiểm NIS) | `-k "todo7 or todo8"` | Robot: robot quay 0.05 rad, ảnh dời khoảng bao nhiêu pixel? AV: NIS trung bình 2.6 với phép đo 2 chiều nghĩa là gì? |
| 1:50 | **Dự đoán B → chạy B** (bắt đầu sớm nếu xong TODO) | `predict B` rồi `B` | Cặp chỉ khác một thành phần nào tăng HOTA nhiều nhất? Có khớp dự đoán không? |
| 2:00 | **Dự đoán C → chạy C** (vòng đời) | `predict C` rồi `C` | `n_init` nhỏ đổi FP và IDSW thế nào? |
| 2:05 | Phân tích các lần đổi ID còn lại | `diagnose --mssv …`, rồi `view --mssv … --index 0` | Nhóm nào nhiều nhất? Mở một sự kiện trong trình xem. Nếu có 0 sự kiện, chọn một tình huống có nguy cơ đổi ID. |
| 2:15 | **Dự đoán D → thử D → chốt D** (mở) | `cp configs/D-example.json configs/my.json`, đặt một thay đổi chính và thêm khóa phụ nếu cần; `predict D`; `D --config configs/my.json --label thu-1` (lặp tuỳ ý trên tuning); `D --final --label thu-1` | Một thay đổi chính, một giả thuyết, một cơ chế. Chỉ thêm khóa phụ nếu C chưa có điều kiện cần. Eval chỉ chạy một lần. |
| 2:30 | Báo cáo, kiểm cuối | `python verify.py --mssv … --rerun` | Đủ tệp, 0 `FAIL`. Dành ít nhất 15 phút cho lượt kiểm cuối. |

**Kẹt quá 10 phút ở một TODO?** Đọc lại docstring, chạy đúng test của TODO đó với `-x -vv`, in kích thước mảng. Vẫn kẹt thì hỏi Coach, kèm dòng test đỏ.

**Gợi ý ý tưởng cho D** (chọn một, hoặc tự nghĩ):

- Sau khi đã có thành phần X, tham số Y chọn ở A còn tối ưu không? (Q được chọn khi chưa có X đang phải "gánh" cái gì?)
- `output_coast`: xuất cả track đang dự đoán mà chưa có phép đo, đổi Recall lấy Precision.
- `new_thresh`, `high`, `low`: ngưỡng điểm của ByteTrack.
- AV: `cost: "euclid"` với `euclid_gate` khác nhau, so với Mahalanobis khi R đã chỉnh đúng và khi chưa.
- Robot: `min_iou` thấp hơn khi người đi nhanh ở gần camera.
- Bonus tùy chọn của nhánh (ORU hoặc Re-ID dài hạn). Nếu chọn, chạy tuning với bonus trước `D --final`.
