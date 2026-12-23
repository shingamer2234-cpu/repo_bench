# SCOUT ABC • Kết quả ba vòng

**Giữ C0.** A chưa cho thấy lợi ích rộng, B không tăng bộ, C mới có lỗi thời gian ở bản đo. Bản sửa C mới chỉ kiểm tra lại trên 5 ca seed 42, chưa được xác nhận trên GUARD62. Không đổi mặc định.

## So với cùng một nghiệm C0

C0 là GEO53 C, dùng bản bổ sung khi có đĩa. Mỗi cặp đầu vào và seed chạy C0 một lần trên 3 CPU, sau đó chạy ba nhánh riêng biệt từ cùng đầu ra. Mỗi nhánh cộng cả thời gian C0 vào trần 120 giây. Nếu không đủ cả bộ và khe 1,0001 mm thì giữ nghiệm cũ. Quá giờ bị tính 0 kể cả khi file dự phòng còn hợp lệ. A lấp hốc, B thử góc và hàng lệch pha, C mới ghép nhiều loại mảnh.

| Vòng | Bản | Hợp lệ | Bộ | Δ bộ | Thắng/hòa/thua | Δ điểm % phủ (CI 95%) | Giây tăng TB |
|---|---|---:|---:|---:|---:|---:|---:|
|QUICK12|C0|12/12|270|0|0/12/0|0.0 [0.0, 0.0]|0.0|
|QUICK12|cavity|12/12|270|0|0/12/0|0.0 [0.0, 0.0]|6.363|
|QUICK12|angular|12/12|270|0|0/12/0|0.0 [0.0, 0.0]|1.38|
|QUICK12|hetero|11/12|244|-26|1/10/1|-6.12078 [-19.46793, 1.10558]|6.334|
|DEV40|C0|120/120|2402|0|0/120/0|0.0 [0.0, 0.0]|0.0|
|DEV40|cavity|120/120|2403|1|1/119/0|0.00921 [0.0, 0.02764]|4.76|
|DEV40|angular|120/120|2402|0|0/120/0|0.0 [0.0, 0.0]|1.032|
|DEV40|hetero|114/120|2169|-233|3/111/6|-3.80851 [-9.75575, 0.22112]|4.77|
|GUARD62|C0|186/186|5229|0|0/186/0|0.0 [0.0, 0.0]|0.0|
|GUARD62|cavity|186/186|5232|3|3/183/0|0.01397 [0.0, 0.04191]|4.201|
|GUARD62|angular|186/186|5229|0|0/186/0|0.0 [0.0, 0.0]|1.209|
|GUARD62|hetero|164/186|4313|-916|1/163/22|-9.73105 [-16.33648, -3.96908]|9.954|

QUICK12 dùng seed 42 và nằm trong DEV40. DEV40 và GUARD62 dùng seed 42/43/44. Không cộng kết quả các vòng. CI theo bootstrap 10.000 lần lấy mẫu ID ca, giữ các seed của một ca cùng nhau. Không suy rộng thành mức tăng toàn bộ NestBench. Ba nhánh dùng chung tiền tố, nên không mất bộ nếu nhánh kết thúc bình thường và không nhận nghiệm mới.

## Quan sát

- A tăng 84 lên 85 ở lt_dinh_thang_hang_086 seed 42. GUARD62 tăng 110 lên 111 ở lt_dinh_thang_hang_095 cả ba seed. Dù có lúc đặt được mảnh trong 82/186 lượt GUARD, chỉ 3 lượt đủ bộ. CI có chứa 0.
- B không thêm bộ. B vẫn xếp dải riêng theo loại nên chưa giải quyết được tương tác giữa nhiều loại. Đây là giới hạn của bản triển khai đã thử.
- C mới tăng 84 lên 88 ở lt_dinh_thang_hang_086 cả ba seed DEV. Trên GUARD chỉ tăng 22 lên 23 ở lt_rang_long_085 seed 44. Cả ba vòng có 1, 6 và 22 lượt quá giờ. Đoạn trừ vùng trống của sơ đồ cũ thiếu kiểm tra đồng hồ, còn bước lọc hình chữ nhật bị chứa phải so sánh nhiều cặp. Sáu ứng viên khác bị loại vì định dạng tọa độ. Điểm trong bảng giữ nguyên mọi lỗi.

## Smoke bản sửa tách riêng

Bổ sung kiểm tra deadline khi loại vùng trống và khi duyệt lựa chọn, ép tọa độ sang số thực Python. Lần gửi smoke đầu thiếu import trong gói chạy nên không lấy điểm. Lần sau chạy lại riêng phần tiếp nối trên checkpoint seed 42, cộng thời gian C0 cũ. Không chạy lại GUARD62.

| ID | C0 | Bản sửa | Tổng giây |
|---|---:|---:|---:|
|disk_0088|30|30|73.62|
|adv_nfp_0309|6|7|104.70|
|lt_dinh_thang_hang_086|84|88|59.52|
|adv_strip_0865|35|35|75.36|
|lt_bien_nhieu_dinh_030|46|46|83.82|

## Hồ sơ chạy

GitHub Actions 6 repo geo-sweeps, 2 job mỗi repo ở QUICK12 và 20 job mỗi repo cho từng vòng sau. Mỗi repo chuyển từ DEV sang GUARD khi job DEV trên repo đó xong, không đợi kết quả toàn cục. GUARD là đối chiếu chẩn đoán mã đóng băng. Không dùng test_locked. Các tệp *_actions.csv ghi commit và run. Dữ liệu từng lượt ở *.jsonl và *_pairs.csv.

Các bước chính dùng python -B scout_run.py QUICK12 --send, scout_cloud.py, scout_resume.py, scout_eval.py, scout_fix.py send, scout_final.py. Không gửi lại khi chỉ đọc. Máy cục bộ chỉ chạy smoke tổng hợp, kiểm tra tệp và tổng hợp kết quả. Mã nhánh trong experiments/scoutabc. ZIP nội bộ kèm mã thử, cấu hình và kết quả, cần repo G2 cùng dữ liệu để tái hiện.
