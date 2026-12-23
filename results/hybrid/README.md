# Kết quả BOLT sau G2

**Mới nhất:** [đủ 5.100 ca](full5100/README.md), 5.100/5.100 hợp lệ, 111.786 bộ và phủ 72,568%. [JSON cho web](full5100/web_summary.json). Các mục full5010 và guard1000 giữ nguyên số liệu nguồn lịch sử.

Tất cả là dữ liệu đã lưu từ các lượt Actions. Lần xuất bản này không chạy lại solver. Mỗi mẫu có mục đích và số lần chạy riêng, không cộng tổng giữa các đợt có ID trùng nhau.

| Thư mục | Nội dung | Rows |
|---|---|---|
| [full5010](full5010/REPORT.md) | HYBRID V1, 1.000 BTC + 4.010 bổ sung, seed 42 | [5.010 rows](full5010/rows.jsonl) |
| [mini310](mini310/REPORT.md) | V1 so ULTIMATE Final, cùng máy, +84 bộ | [620 rows](mini310/rows.jsonl) |
| [hard72](hard72/REPORT.md) | V1, Final và Vinh team trên mẫu khó | [216 rows](hard72/all_rows.jsonl) |
| [v2](v2/REPORT.md) | V2 và V1 trên mini310 và khó72, có 36 ID trùng | [764 rows](v2/rows.jsonl) |
| [contact36](contact36/REPORT.md) | Khởi tạo tiếp xúc, 36 ca × 3 seed | [rows](contact36/rows.jsonl) |
| [stability](stability/STOP_REPORT.md) | Chẩn đoán 260 ca thua, tổng kết dừng | [đối chiếu](stability/comparisons.csv) |
| [rust_r1](rust_r1/REPORT.md) | 260 ca thua + 64 bảo vệ, mỗi ca 3 seed | [rows](rust_r1/rows.jsonl) |
| [adaptive_partial](adaptive_partial/summary.csv) | Đã dừng, 83/160 ID đủ ba seed | [498 rows của 249 cặp](adaptive_partial/rows.jsonl) |

## Full 5.010

Đúng 5.010 ID duy nhất. 5.009 hợp lệ cả checker, margin và thời gian. Một timeout vẫn tính 0 bộ. [Nhóm hình](full5010/groups.csv) · [4.010 ca so G2 lịch sử](full5010/historical_G2.csv) · [lỗi](full5010/invalid.json).

Trên 4.010 ca bổ sung, G2 đạt 85.286 bộ và V1 đạt 89.316 bộ, chênh +4.030. Thắng/hòa/thua là 1.554/2.252/204. Đây là đối chiếu khác thời điểm, chưa phải phép thử cùng runner cho từng cặp. Không có phép đo G2 full BTC tương ứng đã được xác minh để đưa vào bảng này.

BTC set_000125 có 23 bộ đúng hình học nhưng mất 120,8574 giây nên được tính 0. 42 ca mất artifact do shard hết hạn đã được chạy bù đúng phần thiếu, giữ mã gốc.

## Các bản không chọn

V2 tăng 10 bộ trên mini310, CI 95% cho chênh độ phủ [−0,002; +0,409] điểm. Trên khó72 mất 57 bộ gồm một timeout. Bản sửa hạn giờ chỉ có smoke riêng sáu ca, chưa thay các điểm gốc.

Rust R1 tăng 112 bộ trên tập 260 ca thua nhưng giảm 27 bộ trên 64 ca bảo vệ, tính qua ba seed. Bộ chọn thích ứng dừng khi mới đủ 249/480 cặp, chênh −3 bộ, không chạy bù. Dữ liệu thiếu được giữ trong missing.csv và không tính là 0.

Báo cáo nguồn giữ nguyên nội dung lịch sử, kể cả câu “chưa chạy full” tại thời điểm mini. Kết quả tổng hợp mới nhất xem full5100; full5010 và STOP_REPORT là mốc lịch sử. Những đường dẫn tới gói tar và trang EDA riêng trong báo cáo cũ thuộc bản lưu nghiên cứu trên máy. Mã đóng băng đã được tổ chức lại tại [experiments/hybrid_v1](../../experiments/hybrid_v1/README.md).

## Tính lại số liệu

```bash
python results/hybrid/verify.py
```

Chỉ đọc rows, không đọc input, không chạy solver. Các kết quả của đối thủ trong bảng chẩn đoán được phân biệt giữa trùng hash đầu vào và chỉ khớp mã bài/diện tích. Không suy diễn kết quả trên tập khó thành thứ hạng chung.
