# MVP execution — nghiệm thu 13/12/2026

**READY.** Người dùng đã yêu cầu build E2E ngay trên Actions, sau đó cho phép tiếp tục loop kiểm/sửa đến khi xong. Không chờ các mốc ngày trong plan. [README_MVP.md](README_MVP.md) là điểm vào, [PILOT_RESULTS.md](PILOT_RESULTS.md) là kết quả đo.

## Kết quả

- 450 canonical /450 family: BTC 300, stress Vinh 150; dev/val/locked =100/50/300.
- 60 rotation variant riêng, cùng family/split; tổng 510 input.
- **510/510 có witness qua checker**, min-gap audit hoặc null có lý do khi dưới hai placements.
- Canary FittedGenes đủ 98: **91 PASS, 7 UNSUPPORTED** (6 vượt 256 đỉnh tại tolerance 0,05 mm, 1 vượt 30 type). Raw contour, allowance thêm 0 mm; không benchmark canary.
- **208/208 pilot accepted**, 0 timeout/invalid/process error; hard 120s, ba logical CPU, hai root seed.
- **48 test, 0 fail/error/skip; 95% coverage** trên gates.py, build_dataset.py, upstream_curves.py, supplement_witnesses.py và audit_bench.py. Critical static checks E9/F63/F7/F82 qua.

## Chứng cứ kiểm duyệt

Corpus hand-designed 58 ca; 22/22 checker mutant và 8/8 gate mutant được test phát hiện. Mutant chỉ ở temporary copies; không đổi checker. Build campaign: 2.000 property trials ×3 quan hệ, không thấy counterexample trong campaign đã chạy; không suy thành chứng minh toàn cục.

Hai build ban đầu ở main 49014652544 và wibulord2k7 49014759585 khớp 1.551 file theo hash. Sau khi bổ sung registry/witness, các rebuild vẫn kiểm đúng manifest benchmark ban đầu.

- Frozen manifest: **4225f5acdb20e8f8f2a6e6c7ffbac4823d0d2ef6eb57414d91f9c8685d339664**.
- Certified manifest: **748126822a3d826c84226e6ff1662697e3e15bc9e043d4d7d19bcecca464c0ed**.
- Checker: **532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b**.
- Pilot summary: **5bcfdc4bec90e2bc83bb1155ff45ad7e283b9485e2f4a4c7b56571e62d301ee7**.

## Những lỗi đã sửa trong quá trình loop

1. Test property dùng NumPy scalar trong object chưa serialize: chuyển fixture về JSON numeric types đúng contract.
2. Vinh private không tải anonymous được: dùng authorized encrypted source bundle, xác thực Git blob; bỏ URL tải tạm khỏi secrets.
3. Archive Vinh có 1.002 JSON preview/metadata: phân loại NOT_INPUT, không báo chúng là input sai.
4. Converter canary đầu sai frame curve ở cạnh không thẳng trục: tái hiện bằng test, thay bằng curve methods upstream đã pin. Các build 70 PASS ban đầu bị supersede; bản nghiệm thu là 91 PASS.
5. Regex lịch sử sót năm ID chữ hoa L: registry 194→199. Cả năm family không nằm trong selection. Rebuild dùng explicit selection và kiểm eligibility, không lấy mẫu lại sau điểm.
6. Shelf constructor chỉ có 430 witness: dùng source preview làm candidate, chấm lại từng kit để thêm 76.
7. Bốn rotation nhiều đỉnh còn lỗi rigid residual khoảng 1,04–1,23e-6 mm: dựng pose SO(2) từ long-chord hint, giới hạn drift 0,001 mm rồi serialize/chấm lại; thêm đủ bốn witness. Không sửa input, epsilon, checker hoặc engine.
8. Gọi certification lặp làm sai base-status metadata: có test tái hiện và sửa idempotence.

Manifest benchmark giữ nguyên; chứng cứ mới nằm trong manifest_certified.jsonl và WITNESS_ADDENDUM.json. Witness một bộ không phải performance label hoặc proof optimum.

## Pilot

40 canonical dev (20/nguồn) +12 paired rotation (6/nguồn), hai solver ×hai root seed =208 lượt. Canonical/rotation và solver/seed cùng family dùng cùng runner; thứ tự khóa trước kết quả.

- Main: https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49015185116
- KenGieth: https://github.com/KenGieth/geo-sweeps/actions/runs/49015190254
- wibulord2k7: https://github.com/wibulord2k7/geo-sweeps/actions/runs/49015195877
- Final audit: https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49021530188
- Default full build: https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49024160034 — 48 test trước build, 510 witness, hai manifest khớp bản audit.

Current mrr180 giảm WA 9,588% trên BTC, tăng WA 18,232% trên stress Vinh so với Vinh; chi tiết/CI ở PILOT_RESULTS.md. Vinh CLI không nhận seed; cột root tương ứng lượt lặp. Chưa chạy locked 1.296 lượt hoặc noise diagnostic seed thứ ba.

## Lineage và giới hạn

Registry 199 ID; không family vắt split hoặc seen family lọt locked theo registry/quy tắc hiện tại. Chữ ký lượng tử hóa và lineage nguồn không đầy đủ không tạo bảo đảm near-duplicate toàn cục.

Cutoff snapshot trước pilot khoảng 02:15 ngày 13/12 giờ Việt Nam. Workflow confirm full BTC xuất hiện sau đó ở cùng repo là thí nghiệm khác. Nếu dùng outcome đó để tune, phải gắn seen và tạo locked mới ở phiên bản sau.

Đây là working dataset, chưa release công khai; FG canary không thuộc benchmark, chưa mở 3.450 pattern. Chưa triển khai full ISA/IRT/ML/RL hoặc mọi tầng sinh. Rebuild cần nguồn public đã pin và encrypted Vinh bundle; chưa bảo đảm offline hoàn toàn.

## File và hạ tầng

Source: gates.py, qualification.py, frozen_corpus.py, upstream_curves.py, build_dataset.py, mvp_bench.py, audit_bench.py, supplement_witnesses.py; bốn test_*.py; seen_ids.json, seen_ids.original-v1.json, frozen_selection.json và .gitignore. Các README/report/command log và liên kết research đã cập nhật trạng thái build.

Workflows mvp-data, mvp-pilot và mvp-final-audit ở repo Actions; mvp-qa trên third là một lượt QA bổ sung. Không sửa checker/solver/harness gốc. Những thay đổi confirm.yml/PLAN_FULL1000.json từ công việc khác được giữ lại khi merge.

Input/witness/canary, 208 outputs/logs và report đã thu về artifacts/mvp-ready. Payload nguồn Vinh và artifacts trên repo public được mã hóa; key local ở metadata Git, ngoài working tree. Không gửi OAuth token lên runner. Source/workflow được commit cho Actions; repo private PackingSolver chưa commit/push bộ thay đổi này.

Ba repo đã đồng bộ source/workflow và cùng gói dataset-only 510 witness đã kiểm: main b57373f, KenGieth 5018008, third 5eb3429. Hai qualification sau đồng bộ ở KenGieth/third lần lượt 49023671832/49023686697 đều qua 48 test. Không sửa lịch pilot đã đăng ký hoặc hủy workflow confirm của công việc khác. Trạng thái máy đọc cuối ở [RUN_STATE.json](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_DATASET_20261213/RUN_STATE.json), không còn bước MVP đang chờ.
