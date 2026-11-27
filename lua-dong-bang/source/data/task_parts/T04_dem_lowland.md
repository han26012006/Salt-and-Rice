# Data card: DEM va ti le dien tich thap trung (tuy chon)
- DEM: Topo DEM (Minderhoud et al. 2019) hoac Copernicus DEM GLO-30. [GHI RO file nao + nguon tai + ngay tai]
- Luu y: Copernicus DEM la mo hinh be mat (gom cay/nha), lech duong o ĐBSCL; Topo DEM da hieu chinh lech nay.
- Ranh gioi tinh: [GHI RO nguon: GADM/geoBoundaries... lop 63 tinh cu hay 34 tinh moi]
- Ti le: pixel <= 0.5 / 1 / 2 m tren pixel hop le trong tinh. Tham chieu do cao: [KIEM TRA datum cua DEM]

## Da thuc hien (2026-11-16)
- DEM: Copernicus GLO-30 (DSM, ~30 m, do cao theo EGM2008), tai tu AWS Open Data (copernicus-dem-30m), ghep cac o N08-N11, E104-E107.
- Ranh gioi: geoBoundaries gbOpen VNM ADM1 (63 tinh cu, truoc sap nhap 2025), loc 13 tinh DBSCL.
- Chi so: ti le dien tich pixel co do cao <= 0.5 / 1 / 2 m, do cao TB va trung vi.
- HAN CHE: Copernicus la mo hinh be mat (DSM, gom cay va nha) nen o dong bang co xu huong CAO hon dia hinh that vai chuc cm den ~1-2 m; ti le "thap trung" co the bi danh thap. Da giac ranh gioi gom ca mat nuoc/bai trieu ven bien (do cao ~0), nen cac tinh ven bien (Ca Mau, Bac Lieu, Ben Tre) bi cao hon. An Giang/Kien Giang co nui/dao nen mean >> median, dung median hoac ti le thay mean. Neu nhom co Topo DEM (Minderhoud 2019) nen doi chieu.
