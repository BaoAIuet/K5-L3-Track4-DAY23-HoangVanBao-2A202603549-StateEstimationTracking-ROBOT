# Rubric · Day 23

Cùng một thang cho hai nhánh. Điểm cơ bản tối đa 100. Bonus kỹ thuật và điểm nhánh phụ dùng chung trần +10. Điểm cuối tối đa 100.

| Mục | Điểm | Đạt khi | Bằng chứng |
|---|---:|---|---|
| **1. TODO qua test** | 30 | Robot: 8 TODO × 3.75. AV: 7 TODO, TODO 1–6 mỗi cái 4, TODO 7 6. Một TODO được điểm khi mọi test `-k todoN` qua. | `python -m pytest -q tests`, verifier mục 1 |
| **2. Thí nghiệm A, B, C** | 15 | Mỗi thí nghiệm 5: có dự đoán trước (40+ ký tự, nêu cơ chế), có kết quả máy sinh, và báo cáo đối chiếu dự đoán với số. | `results.json`, `runs.csv`, báo cáo |
| **3. Thí nghiệm D (mở)** | 15 | 5: giả thuyết rõ, ghi trước. 5: đúng một thay đổi chính, có thể thêm một khóa phụ nếu cấu hình C chưa có điều kiện cần để bật thay đổi đó. Thử trên tuning, rồi `D --final` một lần và báo eval cả `normal` lẫn `dense`. 5: kết luận trung thực, có cơ chế, dùng `diagnose` hoặc trình xem làm bằng chứng. Không cải thiện vẫn được đủ điểm nếu lý giải đúng. | `results/D_tuning.csv`, `results/D.csv`, báo cáo |
| **4. Báo cáo** | 30 | Xem bảng dưới. | `report/individual/<MSSV>_<HoTen>.md` |
| **5. Tái lập** | 10 | `python verify.py --mssv MSSV --rerun` không còn `FAIL`. Lệnh đối chiếu từng dòng CSV và số tổng hợp trong `results.json` cho A–C, mọi lượt D tuning và eval của cấu hình chốt. `WARN` ngưỡng không trừ điểm ở mục này. | đầu ra verifier |

### Báo cáo (30)

| Phần | Điểm | Câu hỏi Coach đọc |
|---|---:|---|
| Bộ lọc | 8 | Q và R được chọn thế nào? NIS trung bình của các lần update đã ghép khác số chiều phép đo bao nhiêu, và gate cùng việc ghép cặp có thể ảnh hưởng tới NIS ra sao? So hai cấu hình có cùng tỉ lệ q / r trên lưới A: HOTA và NIS có đổi không, và vì sao? |
| Liên kết | 8 | Trong các cặp B chỉ khác một thành phần, cặp nào tăng HOTA nhiều nhất trên seed eval, và cơ chế là gì? Robot có thể so ByteTrack với ReID riêng hoặc CMC riêng, hay so ReID riêng với ReID + CMC. Hungarian khác greedy bao nhiêu, và vì sao chỉ chừng đó? Kết quả `dense` có đổi kết luận không? |
| Lỗi còn lại | 8 | Từ `diagnose`: phần lớn lần đổi ID rơi vào nhóm khoảng mất dấu nào, và cờ ngữ cảnh nào hay đi kèm? Một ví dụ cụ thể (seed, giây, ID cũ → ID mới, lấy từ `diagnose_tuning_events.csv`) xem bằng trình xem. Lỗi đó cần thêm thông tin gì mà tracker của bạn chưa có? Nếu có 0 sự kiện, ghi rõ kết quả 4 seed và dùng trình xem phân tích một tình huống có nguy cơ đổi ID. |
| Metric | 6 | Một chỗ MOTA và IDF1 (hoặc HOTA) kể hai câu chuyện khác nhau trong số của bạn, và vì sao. |

## Bonus kỹ thuật (tùy chọn)

Nếu chọn làm bonus của nhánh chính, bật và thử trong D tuning trước khi chạy `D --final` duy nhất.

| Nhánh | Bonus | Điểm |
|---|---|---:|
| AV | `oru_reupdate` qua test, bật `oru=True` trong D, đo trên tuning và eval, và giải thích vì sao giúp hoặc không giúp trong kịch bản này (gợi ý: độ dài quãng bị che thực tế là bao nhiêu bước?) | +10 |
| Robot | `reid_lookup` qua test, bật `reid_memory` trong D, đo IDSW, IDF1, HOTA, và soi trường hợp hai người mặc giống nhau | +10 |

## Điểm cộng khi hoàn thành cả hai nhánh

Coach chấm 100 điểm cơ bản ở nhánh chính. Nhánh phụ cho tối đa **10 điểm cộng** khi nhánh chính không còn `FAIL`. Làm nhánh phụ trong cùng fork, dùng cùng MSSV và tệp báo cáo.

**Điểm cộng = min(10, bonus kỹ thuật nhánh chính + điểm nhánh phụ). Điểm cuối = min(100, điểm cơ bản nhánh chính + điểm cộng).**

| Mục | Điểm | Đạt khi |
|---|---:|---|
| Nhánh phụ chạy đúng | 5 | `verify.py --mssv MSSV --rerun` trong `src/<nhánh phụ>/` không còn `FAIL` |
| Báo cáo nhánh phụ | 3 | Mục `# Nhánh phụ` cuối báo cáo, số khớp tệp kết quả |
| So sánh hai nhánh | 2 | So sánh cặp cấu hình B cải thiện nhiều nhất ở mỗi nhánh, dựa trên các cặp chỉ khác một thành phần. Giải thích cách hai cảnh ảnh hưởng đến kết quả. Trích ít nhất một số từ mỗi nhánh. |

[Trần 60 điểm](RULES.md) áp dụng cho toàn bài khi vi phạm ở bất kỳ nhánh nào.
