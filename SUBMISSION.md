# Nộp bài Day 23 · K5 L3–L4 · Track 4

Bài cá nhân. Mỗi học viên nộp một URL kho bài làm (fork). [Cách fork và clone](README.md#bắt-đầu).

## Tên repo

- Nhánh chính AV: `K5-<Level>-Track4-DAY23-HoVaTen-MSSV-StateEstimationTracking-AV`
- Nhánh chính Robot: `K5-<Level>-Track4-DAY23-HoVaTen-MSSV-StateEstimationTracking-ROBOT`

`<Level>` là `L3` hoặc `L4` theo lớp. Họ tên viết liền, không dấu. Ví dụ `K5-L3-Track4-DAY23-NguyenVanAn-20241234-StateEstimationTracking-ROBOT`.

## Tệp nộp

Trong thư mục nhánh (`src/av/` hoặc `src/robot/`):

- `*_lab/solution.py` với lời giải của bạn,
- `results.json`, `results/A.csv`, `results/B.csv`, `results/C.csv`, `results/D_tuning.csv`, `results/D.csv` (sau `D --final`), `results/runs.csv`,
- `results/diagnose_tuning.csv` và `results/diagnose_tuning_events.csv` (từ `run_lab.py diagnose`). Nộp cả tệp sự kiện chỉ có tiêu đề nếu 4 seed tuning đều có 0 lần đổi ID.
- tệp JSON trong `configs/` đã dùng ở lượt tuning của nhãn chốt bằng `D --final`. Dùng tên tệp riêng khi thử cấu hình khác. Giữ nguyên tên và nội dung tệp sẽ chốt.

Ở gốc repo: báo cáo `report/individual/<MSSV>_<HoTen>.md`, dùng đúng MSSV đã truyền vào `--mssv`. [Mẫu báo cáo](report/individual/README.md).

Trình xem HTML trong `results/view_*.html` nặng vài MB: **không commit** (đã có trong `.gitignore`). Ảnh chụp màn hình dùng trong báo cáo thì đặt trong `report/individual/img/`, mỗi ảnh dưới 500 KB.

## Bước kiểm trước khi nộp

```bash
cd src/robot            # hoặc src/av
python verify.py --mssv MSSV --rerun
```

Hoàn thành báo cáo và đủ tệp trước khi chạy. Verifier báo `FAIL` nếu thiếu tệp bắt buộc, CSV sai định dạng hoặc chưa chốt D. `--rerun` đối chiếu CSV và số tổng hợp trong `results.json` cho **mọi lượt D tuning**, kể cả lượt chưa chốt, và phần eval của cấu hình chốt. Mỗi lượt được đối chiếu với `C-chosen` ở cả `normal` và `dense`. Thời gian kiểm tăng theo số cấu hình đã thử. Với `WARN` về ngưỡng, giữ kết quả máy sinh và giải thích trong báo cáo.

Giữ đủ cột chỉ số trong CSV của A, B và C. Verifier báo tên tệp và cột bị thiếu, gồm `FP` dùng trong phần vòng đời ở C và các chỉ số có trong bảng tổng hợp của thí nghiệm ở `results.json`. Với `--rerun`, verifier đối chiếu từng dòng CSV A–C và số tổng hợp trong `results.json` với kết quả chạy lại.

Nếu làm cả hai nhánh: chạy verifier ở cả hai thư mục và thêm mục `# Nhánh phụ` ở cuối cùng tệp báo cáo. Bonus kỹ thuật và điểm nhánh phụ dùng chung trần +10. [Cách tính điểm](RUBRIC.md#điểm-cộng-khi-hoàn-thành-cả-hai-nhánh)

## Gửi link

1. Nếu đang ở `src/av/` hoặc `src/robot/` sau khi chạy verifier, dùng `cd ../..` để về gốc repo. Dùng `git add` chọn lời giải, kết quả và báo cáo, sau đó commit và chạy `git push origin HEAD`.
2. Mở URL gốc của fork trong cửa sổ ẩn danh, kiểm tra thấy commit cuối, báo cáo và các tệp kết quả.
3. Nộp URL vào mục Day 23 Track 4 trên LMS theo thông báo của Key Coach.

**Hạn mặc định 23:59 ngày 09/12/2026 (UTC+7)**, trừ khi Key Coach thông báo mốc khác.
