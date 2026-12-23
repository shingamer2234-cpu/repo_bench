# MVP dataset IT Hackathon 2026 — bản đã kiểm tra

**READY ngày 13/12/2026.** Bộ này dùng để đánh giá engine xếp rập trước khi xây model chọn chiến lược. Build, test, benchmark và rejudge chạy trên GitHub Actions; máy local dùng soạn mã, đồng bộ và thu artifact.

| Thành phần | Kết quả |
|---|---|
| Canonical | **450 ca / 450 family**: 300 BTC +150 stress Vinh |
| Split canonical | dev 100, val 50, test_locked 300 |
| Robustness | **60 bản xoay**, cùng family/split với parent; không tính là family mới |
| Chứng cứ khả thi | **510/510** có witness một bộ hoàn chỉnh qua checker đóng băng |
| FittedGenes canary | **98 ca: 91 PASS, 7 UNSUPPORTED**; không nằm trong benchmark |
| Pilot | **208/208 lượt hợp lệ**, không timeout; hard 120s, ba logical CPU |
| Kiểm tra | **48 test**, 95% statement coverage trên năm module core; static checks qua |

## Mở file nào

Bộ dữ liệu đã thu đủ về [artifacts/mvp-ready/rebuilt](artifacts/mvp-ready/rebuilt), không phụ thuộc việc session còn sống.

- [Manifest chứng nhận hiện tại](../../../bench/splits/manifest_certified.jsonl): dùng khi đọc dữ liệu và chứng cứ khả thi.
- [Manifest benchmark đã khóa](../../../bench/splits/manifest.jsonl): giữ nguyên byte từ trước pilot.
- [Chứng cứ bổ sung](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/rebuilt/WITNESS_ADDENDUM.json), [summary](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/rebuilt/summary.json), [histogram theo tầng](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/rebuilt/histograms.json).
- [98 canary và lý do từng ca](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/rebuilt/canary/report.json).
- [Kết quả pilot dễ đọc](PILOT_RESULTS.md), [208 raw rows](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/final/pilot_rows.jsonl), [báo cáo máy đọc](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/final/pilot_summary.json).
- Raw output, process log và native work nằm trong [raw](artifacts/mvp-ready/raw); hash từng file dataset ở [SHA256SUMS.json](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/artifacts/mvp-ready/rebuilt/SHA256SUMS.json).
- [Nhật ký thực thi](MVP_EXECUTION.md), [lệnh và các mốc kiểm](COMMANDS_MVP.md).

Hai manifest có cùng input/id/family/split. Manifest chứng nhận cập nhật witness, **không đổi dữ liệu đã benchmark**. Từ 430 witness dựng bằng shelf, kiểm preview Vinh bổ sung được 76; bốn bản xoay nhiều đỉnh cần dựng pose cứng từ gợi ý sau lượng tử hóa, rồi chấm lại. Bước đó giới hạn dịch đỉnh so với hint ở 0,001 mm, chỉ cho xoay/dời đúng SO(2), không lật hoặc sửa polygon đầu vào.

## Chọn mẫu và chống rò rỉ

| Tập | BTC | Stress Vinh | Canonical | Bản xoay riêng |
|---|---:|---:|---:|---:|
| dev | 60 | 40 | 100 | 24 |
| val | 30 | 20 | 50 | 12 |
| test_locked | 210 | 90 | 300 | 24 |
| Tổng | 300 | 150 | 450 | 60 |

Registry đã rà **199 ID lịch sử**. Bản trích đầu bỏ sót năm ID có chữ hoa L; cả năm family không nằm trong snapshot đã chọn. Registry được bổ sung và explicit selection được khóa, thay vì lấy mẫu lại sau khi thấy điểm. Rebuild kiểm lại eligibility theo family, quota và hash manifest.

Family dựa chữ ký hình học qua xoay/dời, đổi điểm bắt đầu, bỏ đỉnh thẳng hàng và scale/quantity variant; mirror chiral không được gộp. Chữ ký có lượng tử hóa, chưa chứng minh bắt được mọi near-duplicate hoặc mọi ancestry không được nguồn công bố. Không có family vắt split theo quy tắc và registry hiện tại.

Cutoff snapshot trước pilot là khoảng **02:15 ngày 13/12 giờ Việt Nam**. Các workflow confirm full BTC được tạo sau đó ở cùng repo là thí nghiệm khác. Nếu nhóm dùng các outcome đó để tune, phải cập nhật seen ledger và lập locked mới cho phiên bản tiếp theo.

## Canary FittedGenes

Lấy đúng danh sách 98 pattern tại commit pin, đọc raw 2D panels; cm→mm bằng hệ số 10, giữ một quantity cho mỗi source panel. Adapter dùng chính hai hàm đọc curve của upstream, không dựng lại pipeline 3D.

91 ca qua spec/conversion gate. Sáu ca vượt 256 đỉnh tại tolerance đường cong đã khóa **0,05 mm**; một ca vượt 30 type khi giữ các panel riêng. Các ca này giữ UNSUPPORTED kèm lý do, không bỏ panel hay nới tolerance để đủ PASS.

Seam allowance thêm trong bản canary là **0 mm**: raw sewing contour, tránh cộng hai lần. Đây không phải tái hiện benchmark paper có allowance mặc định 1 cm. Chưa mở pool 3.450, chưa lấy 98 ca này làm điểm solver hoặc locked test.

## Pilot và cách hiểu số liệu

40 canonical dev, 20 BTC +20 Vinh; kèm 12 bản xoay của các parent đã chọn, 6 mỗi nguồn. Mỗi input chạy hai solver ×hai root seed **42/314159**, tổng 208 lượt. Canonical–rotation và các solver/seed của một family nằm cùng worker, thứ tự được khóa trước kết quả.

Vinh CLI không nhận seed. Hai root seed ở cột Vinh đánh dấu lượt lặp, không có nghĩa đã điều khiển RNG của Vinh. Chưa chạy diagnostic seed thứ ba hoặc ma trận locked 1.296 lượt. Số liệu chi tiết và CI nằm trong PILOT_RESULTS.md; đây là pilot dev.

Nhãn hiệu năng nằm trong pilot rows. **witness_n=1 chỉ chứng minh khả thi**, không phải performance label hoặc optimum. Các instance chưa benchmark có outcome thiếu; khi join dữ liệu phải dùng null/NaN + availability mask, không điền 0. Rotation không được dùng lại nhãn n/WA/runtime của canonical.

## Các file thực thi

| File | Trách nhiệm |
|---|---|
| gates.py | Spec gate, family/lineage, rotation, witness và independent-flow min-gap |
| qualification.py + frozen_corpus.py | Corpus đúng/sai, mutation trên bản sao, property campaign |
| upstream_curves.py | Adapter cho curve methods của FittedGenes đã pin |
| build_dataset.py | Inventory, chọn/split hoặc rebuild selection đã khóa, canary và báo cáo |
| supplement_witnesses.py | Chứng nhận source preview/pose hint, giữ manifest benchmark bất biến |
| mvp_bench.py | Lịch pilot và wrapper dùng harness 120s sẵn có |
| audit_bench.py | Kiểm đủ task, protocol/hash, rejudge raw output và paired bootstrap |
| test_*.py | Bốn file test; 48 ca ở lượt nghiệm thu cuối |
| seen_ids.json + frozen_selection.json | Registry lịch sử và 450 canonical đã khóa |

Các vai validator/generator/gate được tách thành hàm và driver; một số hàm hình học nhỏ dùng chung gates.py. Checker nằm ở module riêng, không import solver/generator, không bị sửa.

## Chạy lại trên Actions

Ba repo thực thi: [main](https://github.com/lenamkhanhh/geo-sweeps), [KenGieth](https://github.com/KenGieth/geo-sweeps), [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps). Cần collaborator access và secret MVP_ARTIFACT_KEY đã cấu hình. Các lệnh sau chỉ gửi công việc lên Actions:

```powershell
gh workflow run mvp-data.yml -R lenamkhanhh/geo-sweeps -f phase=qualify
gh workflow run mvp-data.yml -R lenamkhanhh/geo-sweeps -f phase=build
gh workflow run mvp-final-audit.yml -R lenamkhanhh/geo-sweeps -f transport=api
gh run list -R lenamkhanhh/geo-sweeps --limit 10
gh run view RUN_ID -R lenamkhanhh/geo-sweeps --log-failed
gh run download RUN_ID -R lenamkhanhh/geo-sweeps -D DESTINATION
```

mvp-data chạy gate trước khi nhận data. mvp-final-audit lấy artifact của ba run pilot đã pin, rebuild từ nguồn/selection, rejudge đủ 208 và kiểm coverage ≥80%. Nó không chạy lại solver. Muốn replay solver, dùng mvp-pilot với các block đã đăng ký; giữ snapshot/source hash và ghi phiên bản run mới.

Payload nguồn Vinh và artifact làm việc trên repo public được mã hóa. Key local nằm trong metadata Git của repo private, ngoài working tree; không đưa GitHub OAuth token vào workflow.

## Nguồn và giới hạn

- [Drive đề/tài liệu do anh cung cấp](https://drive.google.com/drive/u/0/folders/1qbiFZDVQR2JTLp1Ldg--HhynToMFABuj).
- BTC: [miqua2308/ITHackathon](https://github.com/miqua2308/ITHackathon), 74dc598ba24ae50e4b483cc6d452a932927db66c.
- Vinh: VinhTg/xep-rap-song-song, private snapshot 56d4b38b3b6b01691a7e9ba48fe17ef51bc9c331; dùng riêng tầng stress.
- [FittedGenes](https://github.com/fittedgenes/GarmentCode-Nesting), 985b4e10198064539f79c832c7b5f0db266e6ae4. Code MIT không tự chứng minh quyền phân phối mọi dữ liệu kế thừa; bản này là working dataset, chưa phải release công khai.
- Checker là bộ kiểm độc lập hiện có của dự án, chưa xác nhận là checker BTC chấm chính thức. GAP=1, EPSILON=1e-6; min-gap audit dùng luồng riêng nhưng vẫn chung GEOS.
- Rebuild hiện cần các nguồn public đã pin và encrypted Vinh bundle; chưa bảo đảm chạy hoàn toàn offline.
- Histogram/coverage hiện phục vụ MVP. Chưa có chứng minh phủ phân phối test ẩn, full ISA, IRT, ML/RL hoặc mọi tầng sinh data.

## Đoạn ngắn dùng cho proposal

Bộ đánh giá gồm 450 instance canonical chia theo family từ dữ liệu BTC và stress Vinh, cùng 60 biến thể xoay để đo độ bền biểu diễn. Mỗi instance có nguồn, hash, split và witness được kiểm bằng checker độc lập đóng băng; canary 98 mẫu FittedGenes đánh giá khả năng mở rộng sang rập tham số. Pilot 208 lượt trên cùng budget 120 giây cho thấy hiệu năng hai engine khác nhau theo nguồn dữ liệu, tạo cơ sở đo được để nghiên cứu heuristic hình học và chọn chiến lược.
