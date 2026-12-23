# HYBRID V2 · Kiểm tra 72 ca khó và mini 310

**Giữ HYBRID hiện tại.** Bản thử nghiệm V2 tăng nhẹ trung bình mini, nhưng chưa cải thiện nhóm thấp nhất và có một lượt quá hạn. Chưa dùng lượt 4.010, không mở locked, không thay đổi mặc định.

| Mẫu | Bộ H → V2 | Phủ H → V2 | Δ điểm % | V2 thắng / hòa / thua | Giây TB H → V2 |
|---|---:|---:|---:|---:|---:|
| 72 ca khó | 1.937 → 1.880 | 73,801 → 72,952% | −0,849 | 9 / 51 / 12 | 108,74 → 108,85 |
| 24 BTC thuộc tập khó | 622 → 617 | 84,516 → 83,869% | −0,646 | 0 / 19 / 5 | 113,97 → 113,43 |
| Mini 310 | 7.632 → 7.642 | 73,522 → 73,715% | +0,192 | 25 / 267 / 18 | 106,90 → 107,32 |
| Mini bỏ 36 ca trùng | 6.566 → 6.572 | 73,837 → 73,948% | +0,111 | 19 / 239 / 16 | 106,39 → 106,85 |

H và V2 đều có 382/382 layout qua checker và margin. V2 có 381/382 lượt đạt cả giới hạn thời gian. H đạt 382/382. Cặp lt_bien_nhieu_dinh_062 trên tập khó có 57 bộ cả hai phía nhưng V2 chạy 121,3644 giây, bị tính 0. Tổng 71 ca còn lại bằng nhau. Ở lần xuất hiện riêng trong mini, V2 đạt 57 bộ trong 117,6364 giây. Không thay thế lượt lỗi.

## 10% có độ phủ thấp nhất

Làm tròn lên, xếp theo độ phủ rồi theo ID. Hai phép đo trả lời hai câu hỏi khác nhau.

| Mẫu | Số ca | H thấp nhất | V2 trên chính các ca H thấp | V2 thấp nhất tự chọn |
|---|---:|---:|---:|---:|
| Khó | 8 | 39,986% | 41,393% | 34,041% |
| Mini | 31 | 43,985% | 43,594% | 43,594% |
| Mini không trùng | 28 | 43,986% | 43,857% | 43,648% |

Mini giữ nguyên danh sách 31 ca đáy, V2 thắng 3, hòa 20, thua 8, tổng 583 → 578 bộ. Sáu trong tám ca tụt có tiền tố adv_nfp. Số ca mini dưới 50% tăng 25 → 26, dưới 40% giảm 7 → 6. Đáy mini vẫn là lt_chenh_kich_thuoc_038, 28 bộ, 25,785%. Trên tập khó, tám ca H thấp nhất tăng 2 bộ. Ca timeout mới lọt xuống đáy V2, thay adv_strip_0435 đã từ 7 lên 8 bộ. Ca lt_chenh_kich_thuoc_068 vẫn 24 bộ, phủ 17,189%.

## Ba thay đổi

1. Thư viện khối dùng chung. Hai engine xuất khối nguyên bộ theo tọa độ mm vào thư mục riêng của từng lượt. ULTIMATE nhập khối Vinh ngắn hơn hoặc có k mới sau khi kiểm hình học và margin, ghép lại C2 rồi chuyển cho C3 khi đủ giờ. Một tiến trình khác chạy quy hoạch động theo số bộ, khối cuối và góc 0/180°, tính khe tiếp xúc và chấm lại output. Có 354/382 lượt bộ ghép nhìn thấy cả hai nguồn, 287 lượt ULTIMATE nhập ít nhất một khối Vinh. Trong 147 lượt có đường đi hỗn hợp, không có lượt nào mà ứng viên hỗn hợp từ tiến trình riêng thắng nghiêm ngặt cả hai nhánh. ULTIMATE có thể đã dùng khối nhập bên trong, nên không thể kết luận thư viện không có tác dụng.
2. Phân CPU theo số mảnh, tỷ lệ hình tròn, độ mảnh, chênh kích thước và số đỉnh. Cho các đợt dựng ô tiếp theo dùng lại CPU khi ULTIMATE xong. Phân bổ ban đầu thay đổi ở 209/382 lượt. Đây là luật hình học và chuyển CPU khi rảnh, chưa có bộ dự đoán tốc độ hội tụ.
3. Cứu ca khó bằng raster đa thứ tự và nhiều góc trong tối đa 5 giây khi ứng viên ghép hiện tại phủ dưới 74% hoặc chưa có. 176 lượt kích hoạt. Raster đóng góp nghiệm cuối thắng cả hai nhánh ở một lượt mini. Bộ ghép riêng chỉ thắng thêm một lượt khó nhờ chuỗi toàn khối Vinh.

Ba thay đổi chạy cùng nhau. Các số đếm cho biết đường thực thi, không phải đo tách từng thành phần. Đặc biệt không cộng mức tăng trong các nhánh thành tác động nhân quả.

## Độ tin cậy và tệp

Từng cặp cùng hash input, cùng runner, 3 CPU, mỗi bản 120 giây, giữ checker và margin ≥1,0001 mm. ULTIMATE seed 42, nhánh Vinh giữ lịch seed nội bộ. 36 ca trùng được đo riêng, không gộp hai mẫu thành 382 ID độc lập. Cân bằng thứ tự 36/36 và 155/155. Sáu cặp thăm dò nằm trong 72 ca, 376 cặp còn lại chạy với cùng hash. 10.000 lần bootstrap seed 42, lấy mẫu lại theo 31 nhóm ở mini và theo ca ở tập khó. Khoảng 95% mô tả cho Δ phủ mini [−0,002; +0,409] điểm và khó [−3,379; +0,712] điểm, đều chứa 0. Một lần mỗi bản trong từng tập, chưa kiểm độ ổn định nhiều seed.

[Biểu đồ và layout](report.html) · [Từng cặp](paired.csv) · [Ca thấp nhất](tails.csv) · [Nhóm](groups.csv) · [Tổng hợp](summary.csv) · [Nhánh](mechanisms.csv) · [Khoảng 95%](ci.json) · [764 rows](rows.jsonl). H là HYBRID, B là V2. mixed là từng thấy đường ghép trộn hai nguồn, Bwinner là nhánh trả nghiệm cuối. Không dùng mixed như cờ chiến thắng.

Các tệp mới trong nest4100 gồm v2_pool.py, v2_mix.py, v2_stage.py, v2_cloud.py, v2_stats.py, v2_audit.py, v2_view.py, v2_export.py, v2_guard.py, v2_guard_results.py cùng thư mục v2p6a, v2m376a, v2guard6a và V2_RESULTS. Các thư mục job giữ mã đóng băng, plan, hash, mã run, log và layout. Gói HYBRID_V2_PRIVATE.tar.gz là bản đo, nội bộ Linux Python 3.12 x86-64-v3. Đã kiểm tra nội dung, chưa chạy lại wrapper độc lập.

Kiểm tra bằng Get-Content, Get-ChildItem, Select-String, rg, Get-Date, python -B ../pre.py, python -B - và python -B -c. Lệnh gửi Actions đã chạy một lần thành công mỗi đợt bằng python -B -u v2_cloud.py pilot --send, python -B -u v2_cloud.py --send, python -B -u v2_guard.py --send. Phân tích bằng python -B v2_stats.py, python -B v2_audit.py, python -B v2_view.py, python -B v2_export.py và python -B v2_guard_results.py. Không gửi lại các lượt đã ghi nhận.


## Kiểm tra riêng bản sửa hạn giờ

Đã tách bản guard sau khi đóng băng kết quả. Giới hạn thời gian tìm kiếm của nhánh chính còn 112 giây, chờ các tiến trình phụ tới 112,6 giây. Tái sử dụng kết quả kiểm tra cho file trùng byte và bỏ qua ứng viên không thể vượt số bộ đã xác thực dựa trên số mảnh. Mọi output cuối vẫn qua checker gốc và margin. Sáu ca chậm nhất, mỗi ID một lần, đều hợp lệ trong 107,02–112,51 giây. lt_bien_nhieu_dinh_062 đạt 58 bộ trong 107,0162 giây. Đây là smoke riêng, không ghi đè điểm và không chứng minh bản sửa mạnh hơn trên toàn tập. [6 kết quả](guard6.csv) · [Gói sửa hạn giờ](HYBRID_V2_GUARD_PRIVATE.tar.gz). Mã trong gói đã đối chiếu hash, chưa chạy wrapper độc lập.
