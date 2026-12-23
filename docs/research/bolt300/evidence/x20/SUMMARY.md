# Confirm150 · Full C1 B so với C

**KHÔNG ĐẠT** · Δ +3 bộ, CI 95% [-1, 8], thắng/hòa/thua 4/145/1. B chênh +4.97 giây/ca, CI 95% [3.23, 6.57].

C và B cùng bật thoát sớm 1%. B giữ đủ C1 chính, thêm tối đa 6,5s tìm khối đa dạng và giữ lại 32s cho các bước sau. Đối chứng C khác cấu hình mặc định. 150 ca độc lập với screen40 và REF33, seed 42, 3 CPU, 120s/bản, 1 cặp trên cùng runner. Bootstrap ghép cặp theo ID, 10.000 mẫu, seed 0.

| Bản | Bộ | Hợp lệ | Crash/timeout | Wall TB | p50 | p99 | Max | Phủ TB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C | 2741 | 150/150 | 0/0 | 69.59 | 60.38 | 103.13 | 103.415 | 81.014% |
| B | 2744 | 150/150 | 0/0 | 74.56 | 67.86 | 102.86 | 104.335 | 81.062% |

- Hợp lệ và an toàn · đạt
- Wall TB B ≤75s · đạt
- Wall max B ≤110s · đạt
- Tăng tổng bộ · đạt
- Cận dưới CI ≥0 · trượt

Checker hợp lệ 300/300, qua margin 1,0001 mm 300/300. Số lượt ghi nhận 3 worker 300.
## Chẩn đoán

- B chạy trước · 75 ca, Δ +3, thắng/hòa/thua 3/72/0, thời gian chênh +5.43s.
- B chạy sau · 75 ca, Δ +0, thắng/hòa/thua 1/73/1, thời gian chênh +4.50s.
- B nhận dải n+1 mới · 24 ca, Δ +3, thắng/hòa/thua 3/21/0, thời gian chênh +3.86s.
- Hòa số bộ · 145 ca, Δ +0, thắng/hòa/thua 0/145/0, thời gian chênh +5.30s.
- Trong các ca hòa, B nhanh hơn 21 lần, C nhanh hơn 124 lần.
- Sau C2 vòng 1, Δ +2 (3/146/1). Phần tăng thêm sau đó của B so với C là +1 bộ.
- C · 34 ca chạy C3, 116 ca thoát sớm.
- B · 30 ca chạy C3, 120 ca thoát sớm.

Các nhóm trên phục vụ chẩn đoán. Một seed chưa tách được tác động của từng thành phần khỏi nhiễu thời gian.

| Ca khác số bộ | C → B | C2 vòng 1 | Nguồn C → B | B nhận dải n+1 |
|---|---|---|---|---|
| set_000494 | 17 → 18 | 17 → 17 | c2_blocks → c3_i1d | True |
| set_000572 | 24 → 25 | 24 → 25 | c2_blocks → c2_blocks | True |
| set_000624 | 28 → 29 | 28 → 29 | c2_blocks → c2_blocks | True |
| set_000678 | 36 → 37 | 36 → 36 | c2_blocks → c3_i1d | False |
| set_000692 | 14 → 13 | 13 → 13 | c3_i1d → c2_blocks | False |

## Nguồn

Manifest c3432ad, gói 1969a37c159f25561dfa3f42391b9d51beaa437a và bước lắp ghép từ run 49754681466. Checker giữ nguyên. Mỗi repo tối đa 20 job. Chỉ lấy rows.jsonl từ artifact.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49766627919)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49766628320)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49766629404)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49766629559)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49766630209)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49766627918)

SHA-256 rows.jsonl · e008fcee5539f2258e33e42a961775b96b1e90d5084ab7cf65f4bb8ffd9b3489

## Vì sao tăng 3 bộ nhưng chưa qua cổng

* Hai ca 000572 và 000624 đã hơn một bộ ngay tại C2 vòng 1. Dải n+1 mà B ghi nhận sau đó nhắm bộ thứ 26 và 30, nên không thể quy hai bộ tăng cho riêng thao tác rút ngắn dải n+1.
* Tại 000494 cả hai cùng đạt 17 sau C2. B rút 3,331 mm trên dải 18, đưa độ dư từ 0,902% xuống 0,846% rồi đạt 18 ở giây 102,098. Đây là dấu hiệu đáng kiểm tra nhất về lợi ích của dải thay thế.
* Tại 000678 B đạt 37 sau C3, với độ dư trước C3 là 0,044% so với 0,465% của C. B không nhận dải n+1 thay thế.
* Tại 000692 cả hai cùng 13 sau C2 và độ dư gần nhau (C 0,562%, B 0,558%). C đạt 14 ở giây 101,037. B kết thúc ở giây 101,882 với 13. B đạt 13 muộn hơn khoảng 7,09s, nhưng log chưa tách được ảnh hưởng của thời gian còn lại và khác biệt bố cục.
* Có 113 ca cả hai đều bỏ C3. Nhóm này chênh +1 bộ và tiêu tốn thêm 859.29s trong tổng chênh 744.79s. Đây là phân nhóm sau khi chạy, chưa phải quy tắc chọn ca trước C1.

Giữ C làm đối chứng. Không chuyển B sang REF33 hoặc đổi mặc định. Nếu thử tiếp, nên tách chi phí tìm khối bổ sung và lợi ích thật của việc chọn dải, đồng thời đo thời gian C3 còn lại. Kết quả 150 ca tách riêng khỏi lượt sàng lọc.
