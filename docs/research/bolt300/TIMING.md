# Dữ liệu đi kèm báo cáo 300 giây

[Đọc bản tổng hợp](BOLT_300S_TONG_HOP.md) · [Bảng đối chứng](data/PAIRED_COVERAGE.csv) · [Cấu hình và mã băm](EXPERIMENT.json)

Đội dùng HYBRID V1 gốc, seed 42, ba CPU và kiểm tra khe tối thiểu 1,0001 mm. Chỉ thay các mốc thời gian của hai tệp trong [bản đóng băng](../../../experiments/hybrid_v1/frozen/compare.py). Mốc 300 giây dùng để nghiên cứu. Các con số 120 giây vẫn thuộc cấu hình vòng loại.

| Mốc tính từ lúc khởi động | V1 gốc | Lượt 300 giây |
|---|---:|---:|
| Dựng khối C1 | 60 | 150 |
| Kết thúc nén C3 | 103 | 257,5 |
| Kết thúc engine | 107 | 267,5 |
| Hạn nhánh ô | 113 | 282,5 |
| Kết thúc xử lý bổ sung | 116 | 290 |
| Hạn chờ nhánh ô | 116,5 | 291,25 |

## Kiểm tra lại kết quả

- [Rows](data/rows.jsonl) lưu kết quả cuối và điểm từng nhánh. Tệp [ANALYSIS.json](data/ANALYSIS.json) ghi tổng và những ca giảm.
- [GEOMETRY.csv](GEOMETRY.csv) lưu số đo hình học. Có thể chạy `python ceilings.py` từ thư mục này để kiểm tra các cận. [FRONTIER.csv](FRONTIER.csv) lưu độ dư sau C2.
- Hai chương trình `geometry_audit.py` và `frontier.py` dùng dữ liệu thô theo cấu trúc ban đầu. Khi muốn tạo lại CSV cần khôi phục thư mục `../hv1btc300full1/` gồm rows.jsonl và các thư mục batch chứa bố cục, log. Kho Git chỉ kèm bảng đã tính. Tên tệp ghi bằng chữ đơn cách trong các báo cáo lịch sử có thể thuộc kho lưu trữ của từng đợt.
