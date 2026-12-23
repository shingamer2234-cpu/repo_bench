# MULTI17 • Dữ liệu kiểm định M1 nội bộ

Ngày 17/12/2026. Khổ cố định 6000 × 1500 mm. Không dùng để ước tính điểm chính thức. Không công bố lại dữ liệu nguồn hoặc bản chuyển đổi khi chưa kiểm quyền phân phối.

## Sử dụng

Giải nén vào thư mục mới. Trong môi trường của repo ITHackPackingSolver, chạy `python verify_dataset.py /path/to/ITHackPackingSolver/checker/checker.py` bằng Python 3.12, NumPy 2.3.5 và Shapely 2.1.2. Không bật tùy chọn -O. Lệnh đọc lại các input và nghiệm một bộ, kiểm hash, kiểm nghiệm đúng và cố tình làm hỏng mã một mảnh để kiểm nghiệm sai. Nghiệm một bộ chứng minh đầu vào khả thi, không phải nhãn tối ưu.

Manifest (`manifest.jsonl`) chứa nguồn, family, fold, SHA-256 input và nghiệm mẫu. Tra theo `inputs/<split>/<source>/<id>.json` và `witnesses/<split>/<source>/<id>.json`. Tệp batches.json ghim thứ tự job. Audit chứa danh sách ứng viên và lý do loại. Loại vì không dựng được nghiệm bằng xếp hàng chưa chứng minh bất khả thi.

| Mã nguồn | Số ca | Nguồn và biến đổi |
|---|---:|---|
| btc | 790 | Danh sách đã dùng cho m790. Đọc đúng 790 ID trong prior + other, chuẩn hóa JSON, giữ thứ tự mảnh. |
| fg | 400 | [FittedGenes / GarmentCode-Nesting](https://github.com/fittedgenes/GarmentCode-Nesting/tree/985b4e10198064539f79c832c7b5f0db266e6ae4/nesting-assets). Đảo thứ tự kho 3.450 rập với seed 1712, dừng sau khi đủ 420 ứng viên đạt. |
| gc, gr | 100 + 100 | [GarmentCodeData v2, Korosteleva và cộng sự, ETH Zurich](https://doi.org/10.3929/ethz-b-000690432), CC BY 4.0, qua [bản Parquet](https://huggingface.co/datasets/chibifire/datasource-garmentcodedata-v2-parquet/tree/4c24cf90b078d260f41a874e13bf7096477ba2c3). Lần lượt default_body batch 00 và random_body batch 11, lấy rập specification, kiểm SHA nguồn, dừng ở 230 ứng viên đạt mỗi lô. |
| esi | 100 | [ESICUP 2D irregular](https://github.com/ESICUP/datasets/tree/154a8f006a8e72f65d734f2d1e36777f678f31f8/2d_irregular). 10 nhóm nguồn XML × 10 ca. Giữ lượng mảnh của lot, đổi tỷ lệ đồng nhất theo diện tích mục tiêu, dùng khổ và góc tự do của bài thi. Không so với kỷ lục ESICUP. |
| stress | 300 | 30 ca mỗi nhóm lồng ghép, lõm, mảnh dài, chênh kích thước, lặp, tròn, nhiều đỉnh, sát biên, ít bộ và nhiều bộ. |
| edge | 100 | 20 ca mỗi nhóm một loại, 40 mảnh, 256 đỉnh, độ chính xác 6 chữ số và mảnh cao đúng khổ. |

Rập may là biên panel 2D, cm → mm, chia đường cong theo phương thức upstream ghim phiên bản, dung sai 0,05 mm trước làm tròn, không cộng đường may hay nhập hai panel đối xứng. Không sửa polygon lỗi để cho qua. Giữ ca có nghiệm chứng minh bằng cách xếp hộp bao cách nhau 1,01 mm. Cách lọc này có thể bỏ sót ca khó cần lồng khít mới vừa. Các nguồn may không độc lập vì FittedGenes cũng dùng dữ liệu GarmentCode.

## Chia trước khi đo

- BTC để riêng ở seen, không tái sử dụng làm validation mới. Ca mới dùng năm fold theo family, fold 0 là val, bốn fold còn lại là dev. Seed chọn mẫu 20261217. Không dùng điểm M1 để lọc.
- Ưu tiên FittedGenes khi trùng mã thiết kế hoặc chữ ký hình. Nhóm chung các rập có cùng tập tên panel trên cả ba nguồn may. ESICUP gộp theo thư mục XML gốc, gồm mọi biến thể tỷ lệ. Ca tổng hợp theo chữ ký hình học của từng cấu hình, không dùng biến đổi tư thế để nhân số family.
- Chữ ký chuẩn hóa độ dài cạnh và góc rẽ theo vòng, bỏ nhãn và quantity. Kiểm không giao fold theo chữ ký, nguồn cha, hash và family. Tên panel chỉ đại diện gần đúng cho cấu trúc. Các mẫu tổng hợp khác tham số vẫn dùng chung bộ sinh giữa dev và val. Không gọi đây là đánh giá tổng quát hóa sang bộ sinh mới.
- 1.890 input khác hash, 1.806 chữ ký và 1.403 nhóm theo quy tắc trên. Không coi tất cả là quan sát độc lập. Chỉ 10 nhóm ESICUP, trong đó 2 nhóm ở val.
- Lượt M1 dùng seed 42, 3 CPU, tối đa 120 s mỗi ca, ngưỡng 1%, checker SHA-256 532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b, margin 1,0001 mm. M1.py có SHA-256 b0f790b6bcb4e2a340976a837dcd641da263b0dcd680144ab8718643fa9b72e1. Mã [nghiên cứu](https://github.com/lenamkhanhh/ITHackPackingSolver/tree/ef0e3bd/experiments/m1) dùng nền be1ceda. Không đổi solver mặc định.
- Các script reproduction là bản lưu thao tác cho workspace gốc, không kèm khóa, binary hoặc quyền gửi job. Để đo lại, dùng input đã xuất và phiên bản M1 đã ghim. Giữ nguyên split, budget và seed.
