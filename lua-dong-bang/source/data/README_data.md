# data/ · Hướng dẫn nhanh

Cập nhật 17/11/2026 (T06, Đ.Minh). Mọi chart chỉ đọc từ `data/clean/`. Bảng chính là `master_long.csv`.

## Thư mục

| Đường dẫn | Chứa gì | Ai ghi |
|---|---|---|
| `raw/gso`, `raw/gso_socio`, `raw/faostat` | File tải nguyên gốc của T03 kèm manifest (kích thước, SHA-256). Script tải lại: `notebooks/download_gso.py` | Đ.Minh (T03) |
| `raw/climate` | Output của `notebooks/fetch_climate.py` (T04) và `README_T04.md`. Cache API chưa tải lên | Tín (T04) |
| `raw/events` | `events.xlsx` (bản gốc nhập tay, chỉ Hân sửa) và `events_sources.md` | Hân (T05) |
| `task_parts/` | Data card của từng nguồn do lead từng task viết, addendum T06, `cleaning_log_T03.csv`. Sửa card ở đây | lead từng task |
| `clean/` | Bảng sạch. **Chỉ `01_data.ipynb` được ghi** | 01_data |
| `qa/` | `qa_checks.csv` (19 kiểm tra chặn và 4 cảnh báo), `missingness_master.png`, `clean_manifest.csv` (số dòng, SHA-256 từng bảng), `source_audit_2026-11-17.csv` (đối chiếu với nguồn) | 01_data, audit |
| `data_cards.md`, `data_dictionary.md`, `cleaning_log.csv` | Do 01_data ghép hoặc sinh ra. Không sửa tay | 01_data |
| `derived/` | Kết quả phân tích của `03_structure.ipynb` (nhóm tỉnh, hệ số T16, `risk_rank.csv`). Chỉ notebook đó được ghi | 03_structure |
| `limitations_register.md` | Sổ hạn chế. Sửa tay: thêm dòng khi phát hiện hạn chế mới | cả nhóm |

## Bảng trong `clean/`

| Bảng | Một dòng là | Dùng cho |
|---|---|---|
| `master_long.csv` | tỉnh cũ × vụ (ĐX, HT+TĐ, Mùa) × năm 1995–2025, kèm khí hậu, ENSO, dòng chảy, cờ sự kiện | T11, T12, T15, T16, T17, T20, T22 |
| `climate_season.csv` | tỉnh × phiên bản (centroid / paddy) × cửa sổ vụ × năm | T16 (kiểm độ nhạy), T12 |
| `climate_monthly.csv` | tỉnh × phiên bản × tháng | dashboard, SPEI |
| `enso_discharge.csv` | cửa sổ vụ × năm: ONI, lưu lượng mùa khô Kratie và Tân Châu | H3, T16 |
| `event_panel.csv` | tỉnh × năm, cờ hạn và mặn | C01, C08, T16 |
| `events.csv`, `event_observations.csv`, `event_sources.csv` | bản CSV của 3 sheet trong `events.xlsx` | chú thích, nguồn |
| `province_dim.csv` | 13 tỉnh: tỉnh mới 2025, ven biển, độ cao, tỷ lệ đất thấp | T18, T21 |
| `socio_context.csv` | tỉnh × năm: thu nhập, hộ nghèo, dân số | T18 |
| `gso_rice_long.csv` | mọi dòng GSO, gồm Cả năm, ĐBSCL, cả nước | chuỗi cả năm, quốc gia |
| `gso_rice_new2025.csv` | tỉnh mới 2025 × vụ × năm | C04 treemap, góc nhìn client |
| `faostat_rice_long.csv`, `gso_vs_faostat_check.csv` | FAOSTAT 8 nước, đối chiếu GSO | so sánh khu vực |
| `price_audit.csv` | cửa hàng × loại gạo × đợt (đang trống, chờ T08) | T13 |

## 7 điều cần nhớ khi dùng `master_long`

1. Không có dòng Cả năm, ĐBSCL hay cả nước, nên cộng theo vụ không bị đếm trùng. Chuỗi Cả năm nằm trong `gso_rice_long.csv`.
2. Hè thu và Thu đông là **một** vụ (`season_short = 'HT+TĐ'`), khí hậu lấy cửa sổ T4–T11.
3. Năm 2025 là số sơ bộ (`is_preliminary`): đánh dấu trên chart, không dùng để fit xu hướng.
4. `ev_documented = 0` nghĩa là hồ sơ T05 không ghi nhận, **không** có nghĩa là năm đó không có hạn mặn. Xem `ev_evidence`.
5. `flag_small_area` (dưới 5.000 ha): năng suất dễ nhiễu (Bến Tre vụ ĐX, vụ Mùa ở tỉnh đầu nguồn).
6. Năng suất của nhóm tỉnh = Σ sản lượng / Σ diện tích, không lấy trung bình cộng năng suất.
7. Năm 2015, GSO chuyển diện tích từ vụ Mùa sang HT+TĐ ở Trà Vinh (86.600 ha) và Bạc Liêu (45.800 ha) mà tổng cả năm không đổi. Vì vậy không so mức Mùa hay HT+TĐ trước và sau 2015 ở hai tỉnh này (cột `flag_season_reclass`). Khi phân rã diện tích (C03, H1), dùng ĐX và Cả năm.

## Chạy lại

Mở `notebooks/01_data.ipynb` trên Colab, chọn Runtime > Restart and run all (khoảng 15 giây). Cả 19 kiểm tra QA phải đạt. 4 cảnh báo là lỗi dữ liệu của task khác, ghi trong file review. Sau đó so `qa/clean_manifest.csv` để biết bảng nào thay đổi.
