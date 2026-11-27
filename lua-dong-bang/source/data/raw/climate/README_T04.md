# T04 · Lớp khí hậu & thủy văn (P12 Salt & Rice)

PIC: Tín · Supporter: V.Minh · Deadline sheet: demo 12h 14/11, final 18h 14/11 (đã qua, cần báo Đ.Minh)

## Cách chạy (Colab hoặc máy cá nhân, cần internet)
```
pip install pandas numpy scipy requests matplotlib
python fetch_climate.py --steps all --out data
```
- Chạy lại lệnh bất cứ lúc nào: script có cache trong `data/raw/`, không gọi lại API cho điểm đã tải.
- Open-Meteo free có hạn mức gọi theo phút/giờ/ngày. Gặp giới hạn theo giờ, script tự chờ 5 phút rồi thử lại (tối đa 4 giờ mỗi điểm). Gặp giới hạn theo ngày, script dừng và chạy lại hôm sau sẽ tiếp tục từ cache.
- Muốn nhẹ hơn: `--start 1991-01-01` (bỏ kiểm độ nhạy baseline 1981-2010 vì cần dữ liệu từ 1981).
- Đổi model: `--model era5_land` (9 km) hoặc `era5_seamless`.

## Output đối chiếu với sheet
| Sheet yêu cầu | File | Trạng thái |
|---|---|---|
| fetch_climate.py | fetch_climate.py | xong, test bằng dữ liệu giả lập |
| climate_monthly.csv | data/processed/ | script tạo (centroid + paddy) |
| climate_season_anom.csv | data/processed/ | script tạo (DX/HT/TD/MUA, anomaly %, °C, ngày ≥35°C, SPEI-3, ONI, baseline 1991-2020 và 1981-2010) |
| oni.csv | data/processed/ | script tạo |
| discharge_dry.csv | data/processed/ | script tạo (Kratie, Tân Châu, T1-T4) |
| elevation_by_province.csv | data/processed/ | cần tải DEM + ranh giới (bên dưới) |
| cckp_context.png | data/processed/ | cần CSV tải tay từ CCKP (bên dưới) |
| data card từng nguồn | data/data_cards/*.md | sườn tự sinh, còn ô [GHI RÕ] |

## Việc bạn cần làm tay (script không tự làm được)
1. **Kiểm tọa độ vùng lúa** trong `data/processed/points_rice.csv` (mỗi tỉnh 3 điểm + centroid). Tọa độ tôi nhập là xấp xỉ trung tâm các huyện lúa chính, chưa kiểm trên bản đồ. Nên đối chiếu với lớp đất lúa hoặc hỏi Thắng/V.Minh, sửa file CSV rồi chạy lại. Có thể thêm điểm lên 5 mỗi tỉnh nhưng tốn thêm hạn mức API.
2. **Chốt cửa sổ vụ** theo lịch thời vụ từ T02/T08. Hiện dùng: ĐX = T11 năm trước đến T3, HT = T4-T8, TĐ = T8-T11 (theo sheet), còn **MUA = T6-T12 là giả định của tôi**, sheet chưa có. Sửa dict `SEASONS` đầu file.
3. **DEM + tỷ lệ thấp trũng**: tải Topo DEM (Minderhoud et al. 2019) hoặc Copernicus DEM GLO-30, và ranh giới 13 tỉnh cũ (GADM hoặc geoBoundaries). Cài `pip install rasterio geopandas` rồi:
   `python fetch_climate.py --steps elevation --dem path/dem.tif --boundaries path/tinh.geojson --name-col <tên cột>`
   Cần ranh giới tỉnh CŨ (trước sáp nhập 2025), nếu không chỉ số không khớp 13 tỉnh trong T03.
4. **Hình CCKP**: tải CSV dự phóng từ World Bank CCKP, chuẩn hóa về cột `year, scenario, median[, p10, p90]`, rồi `python fetch_climate.py --steps cckp --cckp-csv file.csv`. Nhớ sửa tiêu đề và đơn vị trục trong `plot_cckp` cho đúng biến bạn chọn.
5. **Data card**: điền các ô [GHI RÕ] / [KIỂM LẠI] (file DEM, ngày tải, điều khoản sử dụng).

## Kiểm tra sau khi chạy thật (script tự in mục QC)
- SPEI-3 trong kỳ chuẩn phải có mean khoảng 0, sd khoảng 1.
- Lưu lượng mùa khô Kratie/Tân Châu khoảng vài nghìn m³/s. Nếu lệch xa, ô lưới GloFAS có thể không nằm trên dòng chính, đổi toạ độ trong `STATIONS`.
- Anomaly lưu lượng 2016 và 2020 phải âm (sheet yêu cầu kiểm hướng tín hiệu). Nếu dương, kiểm lại trước khi dùng.

## Lưu ý về lưới ERA5 (đã kiểm trên dữ liệu thật)
Open-Meteo tự làm tròn tọa độ về lưới 0.25° (khớp 11/11 phản hồi đã tải). 52 điểm trong `points_rice.csv` chỉ còn **34 ô lưới độc lập**, nên script gọi API theo ô lưới (tiết kiệm hạn mức). Hệ quả: nhiều điểm "paddy" của cùng một tỉnh rơi vào cùng ô và cho chuỗi giống hệt nhau, nên bản "trung bình 3 điểm" chỉ khác bản centroid ở những tỉnh có điểm nằm ở ô khác. Muốn tách điểm tốt hơn cần `--model era5_land` (lưới nhỏ hơn, chưa thử, tốn hạn mức hơn). Ghi rõ điều này trong data card.

## Giới hạn cần ghi vào báo cáo
- ERA5 là lưới 25 km (ERA5-Land 9 km), không phải trạm đo; mưa cực trị bị làm mịn.
- GloFAS là lưu lượng mô phỏng, không phải số đo trạm.
- Cửa sổ vụ chồng lấn tháng 8 (HT/TĐ) và tháng 11 (TĐ/ĐX); mỗi vụ dùng cửa sổ khí hậu riêng.
- SPEI tự cài đặt theo Vicente-Serrano et al. 2010 (log-logistic, PWM), fit trên kỳ chuẩn 1991-2020, không dùng gói R chuẩn. Nên đối chiếu 1-2 điểm với `SPEIbase` hoặc gói `climate_indices` trước khi dùng kết quả cuối.

## Chưa kiểm chứng
Tôi không truy cập được Open-Meteo, NOAA, World Bank từ môi trường làm việc, nên chưa chạy thử với API thật. Phần đã test: toàn bộ pipeline (tổng hợp tháng, vụ, SPEI, ONI, anomaly, lưu lượng, DEM, hình CCKP) bằng dữ liệu giả lập. Khi chạy thật, nếu API báo lỗi tham số (ví dụ `models`), thử `--model era5_seamless` hoặc đối chiếu tên tham số trên trang tài liệu Open-Meteo.
