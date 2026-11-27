# Data card: World Bank CCKP (hinh boi canh)
- Nguon: World Bank Climate Change Knowledge Portal (https://climateknowledgeportal.worldbank.org). CSV tai tay roi chuan hoa ve year/scenario/median[/p10/p90].
- [GHI RO: bien, kich ban SSP, mo hinh/ensemble, vung (VN hay ĐBSCL), ky tham chieu, ngay tai]
- Chi dung lam boi canh mo dau cau chuyen, khong dua vao phan tich dinh luong.

## Da thuc hien (2026-11-16)
- Nguon: World Bank CCKP, kho du lieu cong khai S3 `wbg-cckp` (data/cmip6-x0.25/tas/ensemble-all-{historical,ssp245,ssp585}), file timeseries-tas-annual-mean, thong ke median, p10, p90 cua ensemble CMIP6 (luoi 0.25 do).
- Xu ly: TB khong gian trong khung vi do 8.4-11.0, kinh do 104.4-107.0 (khung bao DBSCL, gom ca bien ven bo); khong phai trung binh theo tinh.
- Ket qua: cckp_tas_delta.csv (year, scenario, median, p10, p90) va cckp_context.png. Historical 1950-2014, SSP2-4.5 va SSP5-8.5 2015-2100. Vung mau = p10-p90 giua cac mo hinh.
- Bien: nhiet do TB nam (tas). Neu nhom muon luong mua thi lap lai voi bien pr.
