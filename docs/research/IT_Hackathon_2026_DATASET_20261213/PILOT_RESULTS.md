# Pilot MVP — kết quả đã rejudge

**PASS: đủ 208/208 task, 208/208 output hợp lệ, 0 timeout, 0 lỗi thực thi.** 40 canonical dev và 12 rotation variant; mỗi input ×hai solver ×hai root seed. Mỗi run hard 120s, quota ba logical CPU; dùng harness/scoring và checker gốc.

## Canonical, báo riêng từng nguồn

Mỗi dòng là **20 canonical ×hai lượt =40 run/solver**. “WA” là tổng diện tích thừa trên 40 lượt, đơn vị mm².

| Nguồn | Solver | Tổng bộ | WA | Utilization trung bình |
|---|---|---:|---:|---:|
| BTC | current mrr180 | 645 | 72.871.338,16 | 79,758% |
| BTC | Vinh | 624 | 80.599.224,61 | 77,611% |
| Stress Vinh | current mrr180 | 1.366 | 118.792.195,96 | 67,002% |
| Stress Vinh | Vinh | 1.467 | 100.474.198,81 | 72,091% |

Trong pilot này, WA của current mrr180 **thấp hơn 9,588% trên BTC**, **cao hơn 18,232% trên stress Vinh**, so với Vinh. Không gộp hai tầng thành dự báo thứ hạng test ẩn.

Δn = current mrr180 −Vinh, mean theo family và root seed:
- BTC: **+0,525 bộ/ca**, paired hierarchical bootstrap CI95% **[+0,275; +0,800]**.
- Stress Vinh: **−2,525 bộ/ca**, CI95% **[−4,350; −0,800]**.

## Robustness xoay

12 canonical–rotation pairs, cùng family/runner và root seed. Δn = rotated −canonical:

| Solver | Mean Δn | CI95% theo family/seed | Lượt rotated được 0 bộ |
|---|---:|---|---:|
| current mrr180 | −1,875 | [−4,958; +0,667] | 0 |
| Vinh | −1,250 | [−1,750; −0,792] | 0 |

Đây là chênh lệch biểu diễn đo được, không phải điều kiện mà solver bắt buộc bất biến. CI của current mrr180 còn chứa 0; không suy từng ca thắng/thua vượt nhiễu từ hai seed.

## Protocol và phạm vi bằng chứng

- Bootstrap 10.000 lượt, seed 20261213; resample family rồi shared root-seed indices, giữ cặp solver và canonical–rotation.
- Root seeds 42/314159 được truyền cho current. Vinh CLI không nhận seed, nên đó là hai lượt lặp có cùng nhãn root, không phải RNG được điều khiển.
- Dữ liệu ở dev; chưa chạy locked hoặc diagnostic ba seed. Không gọi kết quả là ổn định trên toàn phân phối cuộc thi.
- WA/utilization là biến đổi của n trên input cố định, không là tín hiệu độc lập hoặc metric “số bộ lẻ”.
- Mọi run lỗi giữ scoring gốc. Ở pilot này không có run lỗi, timeout hoặc invalid.
- Nhiều host Actions; các solver/seed và paired rotation trong một family dùng cùng worker.

## Raw evidence

- [Main pilot](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49015185116): 14 block.
- [KenGieth pilot](https://github.com/KenGieth/geo-sweeps/actions/runs/49015190254): 13 block.
- [wibulord2k7 pilot](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49015195877): 13 block.
- [Audit cuối](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49021530188): completeness, source/input/output/plan hash, rejudge 208 output, rebuild và coverage gate.
- [Raw rows](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/final/pilot_rows.jsonl), [machine summary](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/final/pilot_summary.json), [raw outputs/logs](artifacts/mvp-ready/raw).

SHA-256 của pilot_summary.json là **5bcfdc4bec90e2bc83bb1155ff45ad7e283b9485e2f4a4c7b56571e62d301ee7** ở cả audit trước/sau bổ sung chứng cứ dataset. Việc tăng witness không đổi input, schedule, source engine hoặc kết quả benchmark.
