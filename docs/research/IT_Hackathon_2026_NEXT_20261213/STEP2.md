# Bước 2 — SIMD và ba tiến trình xếp khối: không giữ

DEV40 cố định, 28BTC/12bổ sung, seed42; so cặp trên cùng runner/3CPU, ngoài120s/trong105s.
Build Sparrow MIT `6186a79`, jagua-rs MPL-2.0, Rust1.100.1; SIMD `x86-64-v3`, kiểm AVX2 và dự phòng plain.
Không chạy native trên laptop. Đã qua31test Python; controller/helper mới đạt94%line coverage.

| Bản | Bộ | WA tổng mm² | Hợp lệ / margin | Wall lớn nhất |
|---|---:|---:|---:|---:|
| Khối cũ 90% | 988 | 90.896.587 | 40/40 ; 38/40 | 96,95s |
| SIMD, ba tiến trình một luồng | 979 | 94.483.992 | 40/40 ; 40/40 | 95,73s |

Chênh-9bộ: BTC-10, bổ sung+1; thắng/hòa/thua3/24/13, ca thua nhiều nhất-3bộ.
CI95% chênh WA trung bình/ca [18.199,69;160.575,66]mm², theo hướng **xấu hơn**.

Đo khối từ tọa độ native, khớp đúng case/k/seed và kiểm lại từ raw:
- 37cặp trên35ca; BTC29cặp trên đủ28ca.
- Trung bình theo ca: dày thêm1,0675mm/bộ, +0,2605%; CI95%[-0,6653;2,8865]mm/bộ.
- Riêng BTC: dày thêm1,3936mm/bộ, +0,3327%; CI95%[-0,6713;3,6655].
- 80khối ứng viên và84khối đối chứng được chứng nhận nhưng không khớp khóa; không đưa chúng vào so cặp.
- Mỗi bên9khối lỗi/không được giữ; vẫn ghi đủ trong rows.

Không thể quy thất bại riêng cho SIMD: lượt này đồng thời đổi worker, cỡ khối và lịch dự phòng.
Giữ cả bundle sau cờ tắt; không lặp lại chỉ để tìm seed có lợi. Dừng sau1/2lượt cho phép; **chưa dùng val**.
Bước3 bắt đầu từ engine khối cũ, chưa bật SIMD hoặc parallel cho bản được giữ.

[Rows80lượt](../../../results/E2E/STEP2_DEV1_ROWS.jsonl) · [Số liệu/CI](../../../results/E2E/STEP2_DEV1_SUMMARY.json) · [Receipt](../../../results/E2E/STEP2_DEV1_RECEIPTS.json) · [Build](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_NEXT_20261213/runs/SIMD_BUILD.json).
