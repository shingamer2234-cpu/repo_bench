# Morph, Adv và ca BTC quá giờ

Phân tích lại rows full5010, không chạy solver mới. [Biểu đồ nhóm](groups.png), [16 nhóm cùng ID thấp nhất](groups.csv), [5 ca thấp nhất mỗi nhóm, 80 ID](lowest5_each.csv).

## Độ phủ

Morph có 1.000 ca, trung bình 76,686%, không ca nào dưới 50%, có 11 ca dưới 60%. Adv có 2.000 ca, trung bình 62,140%, với 435 ca dưới 50% và 718 ca dưới 60%. Mọi ca của hai tập đều hợp lệ, không timeout.

Hai nhóm thấp nhất của Adv là hốc lõm hẹp (250 ca, TB 44,070%) và sao/vòng cung ngưỡng mật độ (250 ca, TB 45,557%). Do các nhóm cùng 250 ca, hai nhóm này chiếm 25% tập và kéo trung bình xuống. Sáu nhóm còn lại trung bình khoảng 67,92%.

Phủ thấp có cả nguyên nhân cấu trúc hình học và bố cục chưa tốt. Không có chứng chỉ tối ưu cho những ca này. Cận trên diện tích bỏ qua hình dạng, nên khoảng cách lớn tới cận chưa chứng minh có thể xếp tăng tương ứng.

- adv_nfp_0682, 12 bộ, phủ 30,526%. Vật liệu chỉ chiếm 28,5% tổng diện tích bao lồi một bộ. Hợp bao lồi sơ đồ chiếm khoảng 82% tấm, cuối tấm dư 245,7 mm. Chỗ trống nằm trong hốc. Chưa có output Minh/Vinh trùng ID đã xác minh.
- adv_nfp_0668, 17 bộ. G2 full 14, Minh cũ 15, Vinh cũ 16. Các lượt khác thời điểm. Một lượt G2 khác từng đạt 17. Không lấy mốc full thấp nhất làm toàn bộ năng lực phương pháp.
- adv_strip_0123, 16 bộ, 37,130%. Minh cũ đạt 17 bộ, 39,45%, và dùng ít chiều dài hơn. Đây là bằng chứng thuật còn bỏ lỡ ít nhất một bộ. C3 chính của mình bị bỏ qua vì độ dư 6,227% vượt ngưỡng 4%. Chưa có bằng chứng mở ngưỡng sẽ thu được bộ đó trong 120 giây.
- Morph thấp nhất là morph_0344, 15 bộ, 55,295%, thuộc nhóm hốc và mảnh chèn. Nhóm sao/đường cong có TB thấp nhất của Morph, 68,551%, min morph_0763 được 6 bộ, 56,311%.

[Bố cục các ca Adv và so đối chứng](LOW3_LAYOUTS.pdf) · [Phân tích hình học cũ](LOW3_REPORT.md). PDF gồm cả nhóm khung U của BoundStress, ID ghi ngay trên trang. Không gọi output đối thủ lịch sử là phiên bản mới nhất.

## Ca BTC set_000125

Cập nhật sau chẩn đoán: time-guard đã qua smoke và xác nhận đủ 1.000 BTC. Xem [kết quả mới](../guard1000/README.md). Các đoạn UNVALIDATED bên dưới ghi trạng thái tại thời điểm chẩn đoán ban đầu.

23 bộ qua checker và margin, khe cận dưới 1,02159 mm. Nhánh khối bị hạn giờ nội bộ. Nhánh ô có 23 bộ, exit 0. Runner V1 chờ nhánh chính tối đa 116 giây, có thời gian dọn tiến trình và chấm lại ứng viên, cuối cùng ghi wall 120,8574 giây. Điểm chính thức của lượt cũ vẫn là 0.

Rows và log xác nhận vượt tổng thời gian. Chưa có phân rã thời gian từng lần chấm, nên chưa quy toàn bộ 0,8574 giây vượt cho riêng checker hoặc dọn tiến trình.

Bản thử time-guard cắt nhánh ô ở 108 giây, nhánh chính 110 giây, chờ ô tới 110,5. Dùng lại kết quả kiểm khi ứng viên trùng byte với checkpoint đã được xác nhận. Không đổi checker hoặc sửa điểm cũ. Đây là bản thay lịch thời gian, có thể ảnh hưởng số bộ, cần smoke trước khi thay V1.

```bash
python experiments/hybrid_v1/run.py --verify-only --variant time-guard
python experiments/hybrid_v1/run.py --input bench/data/btc/set_000125.json --output smoke125.json --variant time-guard
```

Đã kiểm 81 hash V1 và cú pháp bản vá. Chưa chạy smoke Linux. Actions tài khoản repo đã bị chặn bởi thanh toán/hạn mức ở lượt xuất bản trước. Vì chưa có phép chạy xác nhận, trạng thái sửa timeout là UNVALIDATED. Không cam kết giữ đủ 23 bộ hoặc wall ≤120s từ kiểm tĩnh.
