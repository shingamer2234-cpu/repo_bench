# Khởi tạo tiếp xúc hình học · mini 36 ca × 3 seed

Bản thử thua đối chứng trên mini.

## Thiết kế phép thử

36 ca, mỗi nhóm 12 ca; mỗi ca chạy seed 42, 43, 44. Có 108 cặp, tổng 216 lượt solver. Mỗi cặp chạy H và P trên cùng runner, cùng ba CPU, budget riêng 120 giây. Đảo thứ tự HP/PH theo job. H là HYBRID V1 đã đóng băng. P chỉ thay điểm khởi tạo của nhánh tìm ô; nhánh ghép khối giữ nguyên.
Mẫu là tập phát triển có chủ đích, gồm ba ca phủ thấp nhất và chín phân vị độ phủ mỗi nhóm. Không phải mẫu ngẫu nhiên độc lập và chưa đại diện toàn bộ 591 ca. Không có input locked. Không chạy full hoặc đổi mặc định.
Seed 42/43/44 được chuyển cho nhánh ghép khối như runner gốc. Lịch seed nội bộ của nhánh tìm ô vẫn bắt đầu từ 501 như HYBRID. Vì vậy ba seed không tương đương ba lịch khởi tạo độc lập của riêng nhánh ô.
Hai smoke trước mini có mã khác nhau và chỉ kiểm tra chức năng. Không gộp số liệu smoke vào mini. Bản cuối vector hóa và bỏ vị trí tiếp xúc trùng; hash mã trùng giữa smoke2 và mini.
Checker SHA-256 `532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b`. Gói baseline SHA-256 `595237350368f1aa4dbbce3a8572bfadcaf76ee9863148613bd495b0fc20f506`. Gói thử SHA-256 `4a20f72d4970f8a551e3ed8211514279b524aef25c4fd2047f53fbb9ee9ee4d5`.

## Thay đổi đã thử

Dựng các mảnh lớn, lõm trước; các mảnh nhỏ sau. Vị trí ứng viên lấy từ tiếp xúc giữa các đỉnh và góc lõm của đường biên thật. Thử hướng vuông góc, hướng theo cạnh dài và nửa pha giữa các cánh của hình dạng nhiều cánh. Mỗi lượt dựng tiêu tối đa bảy giây trong thời gian tìm ô vốn có. Chỉ nghiệm đủ toàn bộ số mảnh mới được dùng làm warm start cho Sparrow; nếu không đủ hoặc bị từ chối thì quay về cách dựng cũ với phần thời gian còn lại.
Khi có khởi tạo đủ mảnh, P cho phép xoay liên tục và dành tối đa ba giây exploration, phần còn lại compression, với poly_simpl_tolerance=None và bỏ tùy chọn narrow_concavity_cutoff ở lượt nén này. Giữ min_items_separation và các hằng số tuning native khác. Đây là thay đổi cả khởi tạo lẫn lịch exploration/compression; chưa làm ablation để quy chênh lệch cho riêng một thành phần. Mô tả ban đầu rằng chỉ đổi khởi tạo chưa phản ánh đủ các thay đổi này.
Cách này có chi phí cơ hội. Một khối khởi tạo hợp lệ nhưng quá dài có thể dẫn vào một nghiệm cục bộ kém hơn cách dựng ngẫu nhiên. Thời gian dựng tiếp xúc chưa có lợi nếu thường xuyên hết hạn trước khi đủ mảnh.

## Kết quả theo nhóm

| Nhóm | Ca × seed | H bộ | P bộ | Δ bộ | H phủ TB | P phủ TB | Δ điểm | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| ALL | 36 × 3 | 2028 | 2013 | -15 | 40.589% | 40.340% | -0.250 | 10/78/20 |
| DPV_POLYLABEL_THIN_CAVITY_TRAP | 12 × 3 | 560 | 554 | -6 | 40.924% | 40.447% | -0.477 | 4/22/10 |
| LNK_82PCT_DENSITY_CLIFF | 12 × 3 | 772 | 774 | +2 | 43.656% | 43.788% | +0.132 | 5/28/3 |
| lt_chenh_kich_thuoc | 12 × 3 | 696 | 685 | -11 | 37.189% | 36.784% | -0.404 | 1/28/7 |

Tổng bộ trong bảng cộng trên các lượt, bao gồm ba seed; không phải số bộ của 36 ca duy nhất. Phủ TB cho mỗi ca/seed trọng số bằng nhau.

## Hợp lệ, thời gian và độ bất định

H có 0 lượt không đạt; P có 0 lượt không đạt. Wall trung bình H 109.904s, P 108.998s. Chênh lệch bộ tệ nhất của P so H là -5.
Bootstrap 10.000 lần trên từng ID, giữ ba seed cùng nhau, cho khoảng 95% của chênh phủ từ -0.4873 đến -0.0244 điểm. Đây là độ nhạy khi lấy lại mẫu từ những ca phát triển đã chọn, không phải bảo đảm cho quần thể cuộc thi. Nếu khoảng chứa 0 thì chưa kết luận thắng.

## Ca ưu tiên adv_strip_0123

| Seed | H | P | Δ | Nhánh chọn trong P | Ô lặp H/P | Điểm khởi tạo hoàn chỉnh |
|---|---:|---:|---:|---|---|---:|
| 42 | 17 | 17 | +0 | ultimate | 16/16 | 0 |
| 43 | 17 | 16 | -1 | ultimate | 16/16 | 0 |
| 44 | 16 | 17 | +1 | ultimate | 16/16 | 0 |
P đạt ít nhất 17 bộ ở 2/3 seed; H đạt ở 2/3 seed.
Nếu nhánh được chọn là ultimate thì bộ tăng đến từ nhánh ghép khối. Khi nhánh tìm ô không có điểm khởi tạo hoàn chỉnh, không được quy mức tăng của lượt đó cho việc khởi tạo tiếp xúc. Dù seed giống nhau, thời gian chạy và lịch xử lý vẫn có thể làm nhánh chính trả kết quả khác.

Lượt full trước đạt 16 bộ ở ca này không phải giới hạn cứng. Đối chứng HYBRID hiện có cũng đã tìm được 17 bộ trong mini. Bản thử không làm tăng số lần đạt 17 trên ba seed.

## Vì sao thắng hoặc thua

| Nhóm | Điểm khởi tạo hoàn chỉnh / lần thử | Bị native engine từ chối |
|---|---:|---:|
| DPV_POLYLABEL_THIN_CAVITY_TRAP | 12/131 | 0 |
| LNK_82PCT_DENSITY_CLIFF | 0/157 | 0 |
| lt_chenh_kich_thuoc | 135/157 | 0 |

Tần suất dựng xong và kết quả cuối phải xem cùng nhau. Chưa đủ mảnh thì phần dựng chỉ làm mất thời gian của ô cũ. Dựng xong nhiều nhưng giảm số bộ lại cho thấy cần cải thiện chất lượng cấu trúc khởi tạo, không chỉ tốc độ.

## Ca tụt nhiều nhất

| ID | Seed | H | P | Δ | Nhánh P |
|---|---:|---:|---:|---:|---|
| lt_chenh_kich_thuoc_080 | 43 | 21 | 16 | -5 | ultimate |
| lt_chenh_kich_thuoc_041 | 44 | 20 | 18 | -2 | ultimate |
| adv_nfp_0709 | 44 | 14 | 13 | -1 | tile |
| adv_nfp_0747 | 42 | 13 | 12 | -1 | tile |
| adv_nfp_0555 | 43 | 15 | 14 | -1 | ultimate |
| adv_nfp_0555 | 44 | 15 | 14 | -1 | tile |
| adv_nfp_0508 | 43 | 17 | 16 | -1 | tile |
| adv_nfp_0604 | 44 | 19 | 18 | -1 | tile |
| lt_chenh_kich_thuoc_022 | 42 | 18 | 17 | -1 | ultimate |
| adv_nfp_0697 | 42 | 17 | 16 | -1 | tile |

## Quyết định

Bản thử thua đối chứng trên mini. Giữ HYBRID V1 làm đối chứng và mặc định. Báo cáo này không tự duyệt chạy full. Các hướng ghép khung, lồng hốc và chọn pha sao chưa được thử tách thành ba thuật toán độc lập; đây là một cách dựng điểm khởi tạo chung có các quy tắc theo hình học.
Lưu paired.csv cho từng cặp, groups.csv cho từng nhóm, rows.jsonl cho kết quả runner, seed_diagnostics.json cho từng lần dựng và output theo từng job để truy vết. Các freeze, commit/run ID và mã đã thử được giữ bên cạnh kết quả.

## Thao tác và kiểm chứng

Chỉ các tệp low3pilot/contact_seed.py, tile_candidate.py, launch.py, watch.py, status.py, analyze.py, report.py và PLAN.md được thêm cho thử nghiệm; dữ liệu đánh giá ở low3contact_smoke1, low3contact_smoke2, low3contact_mini36x3a. Không sửa solver/, checker/, mặc định hay proposal.
Chạy kiểm tra cú pháp bằng python -B -m py_compile. Kiểm hình học toy hai khung U bằng Shapely xác nhận biến đổi và khe; thử đầu với hạn 0,25 giây không dựng xong khi thư viện khởi động, thử lại hạn 2 giây đạt, thời gian dựng đo được 0,051 giây. Không chạy solver trên máy cá nhân.
Chạy launch.py smoke --send hai phiên bản; analyze.py với --smoke-gate; launch.py mini để đóng băng kế hoạch, rồi --send đúng một lần; watch.py tải và giải mã artifact, status.py xác nhận 18 job mỗi tài khoản. Một lệnh kiểm trạng thái viết trực tiếp trong PowerShell lỗi dấu nháy và được thay bằng status.py. analyze.py kiểm hash, seed, budget, CPU, đủ cặp, kết quả hợp lệ và output tồn tại. report.py tổng hợp bảng. Các tác vụ solver đều chạy trên GitHub Actions.
