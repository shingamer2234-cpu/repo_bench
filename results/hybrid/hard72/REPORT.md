# Ghép engine Vinh với ULTIMATE Final

**Giữ bản kết hợp làm ứng viên.** Lợi ích rõ nhất ở các ca NestBench từng hụt bộ. Trên 24 ca BTC khó, tổng bằng Vinh. Chưa có kết luận cho phân phối toàn cuộc thi.

## 72 ca, mỗi bản một lượt

Mỗi hàng dùng điểm checker gốc trước khi loại theo margin nội bộ. Độ phủ là trung bình từng ca. Thời gian tính từ lúc khởi động nhánh đầu đến khi có output, gồm kiểm tra chọn ứng viên trong bản kết hợp. Cài đặt môi trường và chấm ngoài không tính vào solver.

| Tập | ULTIMATE Final | Vinh --timed | Kết hợp | Kết hợp so U | Kết hợp so Vinh |
|---|---:|---:|---:|---:|---:|
| MIN31 | 615 | 603 | 623 | 9/19/3 | 8/22/1 |
| 17 ca từng thua G2 | 668 | 689 | 694 | 10/7/0 | 5/11/1 |
| BTC24 | 604 | 623 | 623 | 17/7/0 | 2/20/2 |
| Tổng | 1.887 | 1.915 | 1.940 | 36/33/3 | 15/53/4 |
| Phủ | 71,899% | 73,091% | 74,011% | +2,112 điểm % | +0,920 điểm % |
| Giây TB | 95,33 | 111,17 | 108,82 | | |
| Giây tối đa | 117,08 | 114,17 | 116,78 | | |

Cả 216 output qua checker gốc. Khi yêu cầu margin ≥1,0001 mm, Vinh còn 66/72, 1.828 bộ, phủ 66,811% nếu tính ca bị loại bằng 0. Sáu ID bị loại gồm disk_0033, disk_0088, disk_0041, disk_0078, disk_0055, lt_tron_trong_rap_L_086. Cả U và H đạt 72/72. Trên 66 ca cả ba cùng qua margin, U/V/H đạt 1.803/1.828/1.852 bộ. H so với V đạt 14 thắng, 48 hòa, 4 thua trên 66 ca.

Lấy bản đơn tốt hơn từng ca theo checker gốc, H thắng 8, hòa 57, thua 7. Khi áp margin, các số là 9/56/7. Ví dụ lt_tron_trong_rap_L_009 từ U 113, V 120 lên H 122. adv_strip_0435 từ U 6, V 8 còn H 6. Bộ đếm thời gian nội bộ cắt nhánh ghép ô tại ca này và adv_nfp_0004, vẫn có output hợp lệ. Không đủ dữ liệu quy kết nguyên nhân chỉ cho việc cắt nhánh.

Bootstrap lấy mẫu lại theo ca 5.000 lần, seed 42, khoảng 95% mô tả cho Δ phủ H−U [+1,44; +2,81] và H−V [+0,08; +1,79] điểm % trước margin. Không đo nhiễu giữa seed hoặc hiệu ứng chọn mẫu. BTC24 chọn từ các ca Vinh từng vượt cả ba seed M2, 48 ca còn lại cũng là ca khó có chủ đích.

## Cách chạy

Mỗi ca một runner, ba bản chạy tuần tự cùng input SHA, cùng 3 CPU, 120 giây mỗi bản. Sáu thứ tự mỗi thứ 12 ca. Vinh dùng [0f81bc0](https://github.com/VinhTg/xep-rap-song-song/tree/0f81bc0096111d0531f29837fe08d41b0bab1d4f), thư viện spyrrow do script đội build, seed nội bộ. ULTIMATE Final seed 42. H chạy U và search_tiles của Vinh đồng thời. Bộ ≤8 mảnh hoặc tổng đỉnh tính theo số lượng >1.800 dùng 2 CPU cho U, 1 cho ghép ô. Còn lại 1 cho U, 2 cho ô. Cả hai cùng hạn 120 giây. Chọn nghiệm nhiều bộ hơn qua checker và margin, hòa chọn U. H chọn ô 40 lần, U 32 lần kể cả hòa. Đây là ghép ở cấp nghiệm, chưa chia sẻ khối trung gian. Mỗi nhánh có ít CPU hơn bản đơn, nên H có thể thua cả hai.

[CSV từng ca](compare.csv) · [Tổng hợp sau margin](summary.csv) · [Hình xếp 10 ca](layouts.html) · [Rows](all_rows.jsonl) · [Lịch](plan.json) · [Hash](hashes.json) · [Gói thử nghiệm riêng](HYBRID_PRIVATE.tar.gz). Trong CSV, U/V/H tính sau margin, raw_n là số bộ trước margin. Trường seed 42 là seed kế hoạch của U. Vinh giữ lịch seed gốc.

## Nhật ký tái lập

Trong nest4100, kiểm tra nguồn và trạng thái bằng Get-Content, Get-ChildItem, Select-String, rg, git clone --filter=blob:none --no-checkout, git checkout giới hạn đường dẫn, gh api, git show, Get-Date và python -B ../pre.py. Checkout thiếu blob ở hybrid_src, đã tải đúng từng blob theo SHA bằng python -B hv_get.py vào hv_source. Dùng python -B hv_build.py (hvwh181), python -B -u hv_cloud.py --send (hv72a, 6 repo × 12 job, không gửi lại), python -B hv_analyze.py, python -B hv_view.py, python -B hv_audit.py, python -B hv_export.py và python -B - để kiểm tra. Mã chạy mới hv_tile.py, hv_run.py, các script trên, dữ liệu dẫn xuất và REPORT.md. Không thay main, solver mặc định hay checker. Không mở locked. Không chạy full. Gói riêng đã kiểm tra cú pháp và byte khi giải nén, chưa chạy lại wrapper độc lập. Không đăng gói hay hình ra ngoài.

