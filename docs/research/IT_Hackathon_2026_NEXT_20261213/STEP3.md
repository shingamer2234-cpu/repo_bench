# Bước3 — tham số tốt trung bình, chưa qua cổng hồi quy

Nguồn: Sparrow MIT6186a79,jagua-rs MPL2.0; patch CLI tự viết23tham số,không sao chép đối thủ.
Năm test Rust cấu hình đạt; các test controller/fallback chạy bằng giả lập, không solve trên laptop.

Dò DEV40/seed42:160cặp,148cặp đo được/37ca; ba ca không khởi tạo được khối ở cả hai nhánh.
Hồi quy23biến có đủ hạng; quy tắc chọn sáu biến đã khóa trước khi đọc kết quả.
Chọn:proxy epsilon0,005;GLSmax/min1,602278/1,114972;compression shrinkmax0,0018803;focused samples45;compression patience45.
Checker,khe1mm và margin1,0001mm giữ nguyên.

Xác nhận bằng400cặp khối/seed mới,370cặp đo được/37ca:
- Khối ngắn hơn2,0588mm/bộ trung bình theo ca;CI95%[-3,6697;-0,7509],tương đối-0,4995%.
- BTC:280cặp/28ca,ngắn hơn2,3188mm/bộ;CI95%[-3,1966;-1,5406],tương đối-0,5724%.
- Không phát sinh thất bại khi đối chứng thành công. Seed không được coi là ca độc lập.

| Cả pipeline120s | Khối cũ | Tuned | Chênh BTC | Thắng/hòa/thua | Ca thua nhất |
|---|---:|---:|---:|---|---:|
| DEV40 hợp lệ sau sửa đóng gói | 982 | 993 | +2 | 6/30/4 | -1 |
| VAL49 dùng đúng một lần | 1.237 | 1.255 | +7 | 13/30/6 | **-2** |

VAL giảm tổng WA11.834.638mm²;CI95% chênh WA trung bình/ca[-611.287,03;-23.572,64].
Ứng viên49/49hợp lệ và đạt margin;wall lớn nhất103,85s.
**Không giữ:** không qua cổng không có ca thua quá1bộ. Không chỉnh tiếp theo ca VAL.
Hai lượt DEV cho phép đã dùng; lượt đầu của DEV2 thiếu quyền chạy binary và chỉ chạy fallback.
Giữ riêng toàn bộ lỗi;REPAIR1 chỉ sửa quyền thực thi/CLIhelp,bảy hash engine/config/checker không đổi.

Bước4 bắt đầu từ khối cũ; tuned/SIMD/parallel/grow35 đều tắt. Mặc định FINAL chưa đổi.

[Rows xác nhận](../../../results/E2E/STEP3_CONFIRM_ROWS.jsonl) · [CI khối](../../../results/E2E/STEP3_CONFIRM_SUMMARY.json) · [DEV](../../../results/E2E/STEP3_DEV2_REPAIR1_SUMMARY.json) · [VAL](../../../results/E2E/STEP3_VAL_SUMMARY.json) · [Sửa đóng gói](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_NEXT_20261213/runs/STEP3_DEV2_PACKAGING_REPAIR.json).
