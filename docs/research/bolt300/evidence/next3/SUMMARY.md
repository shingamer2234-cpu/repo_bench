# Ba thử nghiệm về khối và thời gian C3

150 ca đã dùng trong confirm150, 6 bản chạy ghép trên cùng runner, mỗi bản đứng ở mỗi vị trí 25 lần. Seed 42, 3 CPU, 120s/bản. Mọi bản bật thoát sớm 1%. C là đối chứng, B là bản tăng thêm tối đa 6,5s. Đây là phép đo thăm dò trên dữ liệu đã xem, không phải xác nhận độc lập. CI 95% bootstrap theo ca, 10.000 mẫu seed 0, chưa hiệu chỉnh nhiều so sánh.

| Bản | Bộ | Δ với C | CI 95% | Thắng/hòa/thua | Hợp lệ | TB (s) | Max (s) | Chênh giây | Qua cổng |
|---|---:|---:|---|---|---:|---:|---:|---:|---|
| C | 2744 | +0 | [0, 0] | 0/150/0 | 150 | 67.73 | 103.04 | +0.00 | — |
| B | 2746 | +2 | [-4, 8] | 6/140/4 | 150 | 74.30 | 102.71 | +6.57 | Không |
| G | 2743 | -1 | [-6, 4] | 3/143/4 | 150 | 69.83 | 103.27 | +2.10 | Không |
| R | 2746 | +2 | [-2, 6] | 3/146/1 | 150 | 68.71 | 103.02 | +0.97 | Không |
| F | 2741 | -3 | [-7, 0] | 0/147/3 | 150 | 73.27 | 102.68 | +5.54 | Không |
| N | 2742 | -2 | [-7, 3] | 2/144/4 | 150 | 74.10 | 102.61 | +6.37 | Không |

Checker đạt 900/900, margin ≥ 1,0001 mm đạt 900/900, crash 0, timeout 0, ghi nhận 3 worker 900/900.
Cổng so với C yêu cầu 100% hợp lệ, không crash/timeout, thời gian TB ≤75s, max ≤110s, tăng tổng bộ và cận dưới CI ≥0.

## Kết luận

Giữ C làm đối chứng. Không bản nào qua cổng. R đáng kiểm tra tiếp nhất nếu cần giảm thời gian so với B. R và B cùng đạt 2.746 bộ, R nhanh hơn trung bình 5,60 giây/ca. R tăng 2 bộ so với C nhưng CI [−2, 6] còn chứa giá trị âm. C dao động 3 bộ so với lần trước trên cùng tập.

* R hơn C tại 000558 và 000690 nhờ C3, hơn tại 000572 từ C2, kém tại 000582 vì chỉ C nén được bộ 14. 000692 từng thua nay cả 6 bản cùng đạt 14, chưa chứng minh đã xử lý được nguyên nhân cũ.
* G bỏ tìm thêm trên 97 ca và hòa C cả 97. Trên 53 ca bật, G giảm một bộ so với C. F rút ngắn được khối trên 36 ca nhưng hòa cả 36.
* B hơn N 4 bộ. Trong đó 000464 và 000624 đã hơn từ C2, trước khi quyết định dải cho C3. Chỉ 000558 vừa có cùng số bộ sau C2, vừa ghi nhận B chọn dải mới rồi thắng (độ dư 0,413% so với 0,562%). Không quy cả 4 bộ cho chọn dải.
* Nếu cần phân biệt tác động riêng của dải, lưu cùng một trạng thái sau C2, dùng chung tập khối, seed và số giây còn lại rồi so hai cách chọn dải. Đó là đề xuất, chưa thực hiện.

## Tách ảnh hưởng từng thay đổi

- G−C · Chỉ thử B khi dự báo sát đích · Δ -1 bộ [-6, 4], 3/143/4, Δ +2.10s [0.83, 3.46].
- R−C · Dùng khối có sẵn, bỏ lượt tìm thêm · Δ +2 bộ [-2, 6], 3/146/1, Δ +0.97s [-0.20, 2.17].
- F−C · Chỉ tìm thêm khối · Δ -3 bộ [-7, 0], 0/147/3, Δ +5.54s [4.33, 6.71].
- N−F · Bổ sung ghép đa dạng tại C2 · Δ +1 bộ [-3, 6], 3/145/2, Δ +0.83s [-0.15, 1.82].
- B−N · Bổ sung chọn dải n+1 cho C3 · Δ +4 bộ [0, 9], 5/144/1, Δ +0.20s [-1.19, 1.62].
- G−B · Điều kiện kích hoạt so với B · Δ -3 bộ [-7, 0], 0/147/3, Δ -4.47s [-5.66, -3.20].
- R−B · Giữ thời gian C3 so với B · Δ +0 bộ [-5, 5], 3/144/3, Δ -5.60s [-6.95, -4.25].

- C · C2 vòng 1 đạt 2740 bộ, sau đó thêm 4 bộ, 28 ca chạy C3.
- B · C2 vòng 1 đạt 2743 bộ, sau đó thêm 3 bộ, 30 ca chạy C3.
- G · C2 vòng 1 đạt 2741 bộ, sau đó thêm 2 bộ, 30 ca chạy C3.
- R · C2 vòng 1 đạt 2741 bộ, sau đó thêm 5 bộ, 29 ca chạy C3.
- F · C2 vòng 1 đạt 2739 bộ, sau đó thêm 2 bộ, 29 ca chạy C3.
- N · C2 vòng 1 đạt 2740 bộ, sau đó thêm 2 bộ, 30 ca chạy C3.

## Các ca đổi số bộ

| Ca | C | B | G | R | F | N |
|---|---:|---:|---:|---:|---:|---:|
| set_000412 | 21 | 20 | 20 | 21 | 21 | 20 |
| set_000464 | 20 | 21 | 20 | 20 | 20 | 20 |
| set_000482 | 29 | 28 | 28 | 29 | 28 | 28 |
| set_000558 | 21 | 22 | 22 | 22 | 21 | 21 |
| set_000572 | 24 | 25 | 25 | 25 | 24 | 25 |
| set_000582 | 14 | 13 | 13 | 13 | 14 | 13 |
| set_000614 | 22 | 22 | 22 | 22 | 21 | 22 |
| set_000624 | 28 | 29 | 28 | 28 | 28 | 28 |
| set_000678 | 36 | 36 | 36 | 36 | 36 | 37 |
| set_000686 | 17 | 18 | 17 | 17 | 17 | 17 |
| set_000690 | 13 | 14 | 14 | 14 | 13 | 13 |
| set_000740 | 27 | 26 | 26 | 27 | 26 | 26 |

## Nguồn

Dùng c3432ad, gói 1969a37c159f25561dfa3f42391b9d51beaa437a và bản thử mã hóa. Các tệp hashes.json, plan.json, runs.json ghi mã nguồn tương ứng, thứ tự và mã lượt chạy. Dữ liệu ghép ở rows.jsonl.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49772426285)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49772426184)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49772426402)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49772425981)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49772426953)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49772426201)

SHA-256 rows.jsonl · bb1e93c09e887a3bbbaf05e8d574d67749fee12996861787c7263d9321cd5532

## Kiểm tra cơ chế

- G · bật tìm thêm · 53 ca, Δ -1 bộ, 3/46/4, Δ +4.97s so với C.
- G · bỏ qua · 97 ca, Δ +0 bộ, 0/97/0, Δ +0.53s so với C.
- R · tạo được nhóm khối · 150 ca, Δ +2 bộ, 3/146/1, Δ +0.97s so với C.
- F · rút ngắn ít nhất một khối · 36 ca, Δ +0 bộ, 0/36/0, Δ +6.91s so với C.
- N · nhận cách ghép đa dạng ở C2 · 32 ca, Δ +0 bộ, 1/30/1, Δ +4.47s so với C.
- B · nhận dải n+1 thay thế · 27 ca, Δ +2 bộ, 2/25/0, Δ +9.17s so với C.

R còn trung vị 43.24s khi thử C3 lần đầu trên 29 ca, nhỏ nhất 41.41s. Mốc bảo vệ áp dụng khi làm mới nhóm khối, sau đó C2 vẫn tiêu tốn thời gian.

Các nhóm dựa vào log sau khi chạy, không cho biết chính xác nguyên nhân. Mỗi bản tự tìm kiếm lại với hạn thời gian thực, không phát lại cùng tập khối.

## Độ lặp lại của C và B

- C so với chính nó ở lượt cũ trên cùng ID · Δ +3, 5/143/2. So sánh khác lượt và máy, chỉ dùng để kiểm tra độ dao động.
- B so với chính nó ở lượt cũ trên cùng ID · Δ +2, 6/140/4. So sánh khác lượt và máy, chỉ dùng để kiểm tra độ dao động.

| Ca từng khác nhau | C cũ → mới | B cũ → mới | G | R | F | N |
|---|---:|---:|---:|---:|---:|---:|
| set_000494 | 17 → 18 | 18 → 18 | 18 | 18 | 18 | 18 |
| set_000572 | 24 → 24 | 25 → 25 | 25 | 25 | 24 | 25 |
| set_000624 | 28 → 28 | 29 → 29 | 28 | 28 | 28 | 28 |
| set_000678 | 36 → 36 | 37 → 36 | 36 | 36 | 36 | 37 |
| set_000692 | 14 → 14 | 13 → 14 | 14 | 14 | 14 | 14 |

## Ghi chú thực thi

Lượt khởi tạo đầu tiên truyền thiếu dấu phẩy giữa các tên bản thử nên dừng trước khi đo. Lượt v2 dùng lại đúng gói mã hóa, chỉ sửa cách truyền danh sách và tên nhánh. G có kiểm tra hạn sau lần tính dải cuối. Checker, cấu hình mặc định và đầu vào khóa không thay đổi.

- Gemini G (`G/report.md`) · 7b3397e8-e49b-4ba1-8ecf-f97c7d02ab1a
- Gemini R (`R/report.md`) · 62b7b583-d16d-4ad8-8353-9622de006012
- Gemini F (`F/report.md`) · 58218930-acee-4e2f-bc7e-a11ef5d0d82d
