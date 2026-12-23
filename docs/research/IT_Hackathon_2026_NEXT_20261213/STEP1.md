# Bước 1 — nén n+1: chưa qua cổng

DEV40 đã khóa trước khi lấy điểm: 28 BTC, 12 bổ sung, seed42, khác family.
So cặp cùng runner/3CPU, ngoài120s/trong105s, checker và margin giữ nguyên.

| Bản | Bộ | WA tổng mm² | Hợp lệ / margin | Wall lớn nhất |
|---|---:|---:|---:|---:|
| Khối cũ 90% | 986 | 91.426.443 | 40/40 ; 38/40 | 97,85s |
| Grow35 | 988 | 91.538.926 | 40/40 ; 40/40 | 96,14s |

Tăng2 bộ, nhưng **BTC +0**; WA tăng112.484 mm², CI95% chênh WA trung bình theo ca [-14.143,61;22.579,88], chứa0.
Thắng/hòa/thua1/38/1, ca thua nhiều nhất -1bộ. Không suy từ tổng bộ sang giảm WA vì diện tích mỗi bộ khác nhau.

23/40ca có grow thực tế≥30s, 21/40≥35s; 1ca tăng bộ nhờ grow (tăng3bộ).
12ca phải bỏ grow vì dư>4%; 4ca không vào grow; 1ca đạt đích sớm.
Không lỗi grow, hardkill hoặc warm không hợp lệ. Đã kiểm lại độc lập đủ80đầu ra trên3repo.
Hai ca xoay chéo trả0bộ ở cả hai bản: log native báo không dựng được bố trí đầu; giữ nguyên để phản ánh giới hạn engine.

**Kết luận: không giữ làm mặc định.** Dành ngược35s chưa giải quyết chất lượng khối.
Không đổi ngưỡng4% để vượt cổng90%; với12ca bị bỏ hiện tại, tăng riêng thời gian không thể qua cổng đó.
Dừng sau1/2lượt dev cho phép; chưa dùng val. Sang bước2 từ engine khối cũ, cờ grow35 tắt.

[Rows80lượt](../../../results/E2E/STEP1_DEV1_ROWS.jsonl) · [Số liệu](../../../results/E2E/STEP1_DEV1_SUMMARY.json) · [Receipt3repo](../../../results/E2E/STEP1_DEV1_RECEIPTS.json) · [Mã tái lập](./e2e_engine/).
