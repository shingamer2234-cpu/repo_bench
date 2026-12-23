# HYBRID V1 · Full 5.010 ca

Đóng băng cùng mã, checker, seed 42, 3 CPU và budget 120 giây như hvmini310a. Đây là một lần đo mỗi ca. 42 ca thiếu được chạy bù sau lỗi hạ tầng của shard s005. Không lấy kết quả tốt nhất qua nhiều lượt.

## Hoàn tất và kiểm tra

Đủ 5010 ID duy nhất, 1.000 BTC và 4.010 ca bổ sung. Hash input, seed, budget, số CPU, phương pháp và tệp output khớp kế hoạch. Tình trạng hợp lệ bao gồm checker, margin và thời gian. Các cờ checker là kết quả chấm của runner nguyên bản, không chạy lại solver.

## Kết quả từng tập

| Tập | Ca | Hợp lệ | Tổng bộ | Phủ TB | Phủ min | Wall TB | Quá giờ |
|---|---:|---:|---:|---:|---:|---:|---:|
| ALL | 5010 | 5009 | 108533 | 72.450% | 0.000% | 109.27s | 1 |
| BTC1000 | 1000 | 999 | 19217 | 82.963% | 0.000% | 112.30s | 1 |
| BoundStress-1000 | 910 | 910 | 34744 | 77.934% | 15.931% | 99.38s | 0 |
| Syn-Adv-2000 | 2000 | 2000 | 34920 | 62.140% | 30.526% | 111.65s | 0 |
| Syn-Disk-100 | 100 | 100 | 1969 | 81.283% | 69.510% | 110.38s | 0 |
| Syn-Morph-1000 | 1000 | 1000 | 17683 | 76.686% | 55.295% | 110.35s | 0 |

Độ phủ tổng là trung bình theo ca. Không suy ra điểm thi từ phân phối tổng hợp này. Phủ thấp có thể do hình học hoặc bộ quá lớn, cần cận trên từng ca để kết luận còn tăng được bao nhiêu.

## Vai trò hai nhánh

Nhánh ô lặp thắng trong 1722 ca. Số còn lại chọn ghép khối. Đây là so sánh giữa hai nhánh cùng chia tài nguyên trong một lượt, không phải so với ghép khối chạy riêng đủ ba CPU.

## Đối chiếu G2 lịch sử

Ghép đúng hash và seed được 4010 ca bổ sung. Tổng bộ G2 85286, HYBRID 89316, chênh +4030. Thắng/hòa/thua 1554/2252/204. Phủ trung bình tăng +3.5863 điểm phần trăm.
G2 là lượt lịch sử trên runner khác thời điểm. So sánh này mang tính mô tả, chưa là phép thử so cặp cùng máy hay bằng chứng ý nghĩa thống kê. Không so BTC với G2 vì chưa xác minh bộ kết quả G2 đầy đủ tương ứng.

## Lỗi và phần chạy bù

GitHub check annotation của job 155376982485 ghi “The job has exceeded the maximum execution time of 1h50m0s”. Job bị hủy ở Process, chưa đến Seal/upload nên mất artifact của 42 ca. Job kết thúc sau 115 phút theo timestamp, thông báo GitHub xác nhận ngưỡng 110 phút. Không có log tải được để chỉ ra ca gây chậm. Không quy nguyên nhân cho crash solver.
Chạy bù đúng 42 ID thành sáu job, mỗi job bảy ca trên sáu repo geo-sweeps. Dùng gói mã hóa gốc và kiểm hash mọi thành phần, không thay solver/checker. Không chạy lại 4.968 ca có artifact.

- set_000125 — TIMEOUT, 120.8574s, raw_n=23, tính 0 bộ. Checker=True, margin=True, khe cận dưới 1.02159 mm.

## Dữ liệu kiểm tra

`rows.jsonl` chứa đủ 5.010 kết quả và đường dẫn artifact. `groups.csv` tách từng family. `historical_G2.csv` chứa 4.010 ca đối chiếu. `worst50.csv` và `lowest50.json` lưu ca phủ thấp. `invalid.json` lưu mọi lỗi. Mã tổng hợp hv5010_analyze.py.

Không sửa mặc định hoặc cập nhật proposal trong lượt thu kết quả này. Không commit input/output nghiên cứu lên repo public.

## Phân bố và độ ổn định

Độ phủ P10 49.950%, trung vị 76.350%, P90 86.495%. Wall P95 116.699s, P99 116.905s. Khe cận dưới nhỏ nhất trên các ca hợp lệ 1.000200 mm.
Số ca phủ dưới 50% là 504, dưới 60% là 868. Các mức này tính cả ca quá giờ có điểm 0. Đây là mô tả độ khó trên phân phối đã chọn, không chứng minh đạt tối ưu hình học.

## Theo từng family

| Nhóm | Ca | Phủ TB | Phủ min | Hợp lệ | Ô lặp thắng |
|---|---:|---:|---:|---:|---:|
| ANTI_SOLVER_TRAPS | 125 | 76.972% | 62.943% | 125 | 72 |
| BIMODAL_LARGE_TINY | 20 | 78.681% | 70.196% | 20 | 3 |
| BTC | 1000 | 82.963% | 0.000% | 999 | 330 |
| CONCAVE_HOST_GUEST | 125 | 71.734% | 55.295% | 125 | 85 |
| DPV_MANY_TYPES_NFP_EXPLOSION | 250 | 62.366% | 55.584% | 250 | 56 |
| DPV_NON_90_ANGLE_TRAP | 250 | 71.275% | 51.932% | 250 | 106 |
| DPV_OUTWARD_SIMPLIFY_SERRATION | 250 | 61.741% | 52.403% | 250 | 144 |
| DPV_POLYLABEL_THIN_CAVITY_TRAP | 250 | 44.070% | 30.526% | 250 | 195 |
| HIGH_VERTEX_CURVED | 125 | 77.102% | 66.095% | 125 | 5 |
| LNK_82PCT_DENSITY_CLIFF | 250 | 45.557% | 37.130% | 250 | 33 |
| LNK_DIRECT_TRIG_HIGH_VERTEX | 250 | 64.999% | 45.336% | 250 | 42 |
| LNK_LONG_THIN_SWARM_360 | 250 | 78.071% | 60.545% | 250 | 157 |
| LNK_MULTI_SCALE_CIRCLES_CONCAVE | 250 | 69.037% | 57.543% | 250 | 43 |
| LONG_THIN_SLIVERS_INTERLOCK | 125 | 76.335% | 67.128% | 125 | 84 |
| MICRO_FRAGMENTS | 125 | 85.790% | 77.172% | 125 | 53 |
| MICRO_SWARM_HIGH_QTY | 20 | 83.359% | 80.199% | 20 | 4 |
| MULTI_SCALE_APOLLONIAN | 20 | 84.025% | 78.743% | 20 | 1 |
| MULTI_SCALE_CIRCLES | 125 | 79.454% | 68.207% | 125 | 13 |
| NEAR_W_GAP_TRAPS | 20 | 83.998% | 75.185% | 20 | 1 |
| OBLIQUE_TILTED_NON_ORTHO | 125 | 77.551% | 66.453% | 125 | 98 |
| UNIFORM_HEX_PACKING | 20 | 76.350% | 69.510% | 20 | 2 |
| WEIRD_STAR_ORGANIC_HYBRID | 125 | 68.551% | 56.311% | 125 | 13 |
| lt_bien_nhieu_dinh | 91 | 77.916% | 72.870% | 91 | 4 |
| lt_chenh_kich_thuoc | 91 | 42.890% | 15.931% | 91 | 13 |
| lt_dinh_thang_hang | 91 | 96.438% | 93.993% | 91 | 1 |
| lt_luoi_tron | 91 | 78.547% | 67.106% | 91 | 3 |
| lt_nhieu_loai | 91 | 83.355% | 79.606% | 91 | 38 |
| lt_rang_long | 91 | 88.354% | 77.518% | 91 | 45 |
| lt_rap_trai_phai | 91 | 87.738% | 80.686% | 91 | 31 |
| lt_tron_khe_1mm | 91 | 61.982% | 46.589% | 91 | 0 |
| lt_tron_trong_rap_L | 91 | 70.885% | 52.069% | 91 | 47 |
| lt_xoay_cheo | 91 | 91.234% | 82.740% | 91 | 0 |

## Mười ca có phủ thấp nhất

| ID | Nhóm | Bộ | Phủ | Trạng thái |
|---|---|---:|---:|---|
| set_000125 | BTC | 0 | 0.000% | TIMEOUT |
| lt_chenh_kich_thuoc_080 | lt_chenh_kich_thuoc | 21 | 15.931% | OK |
| lt_chenh_kich_thuoc_060 | lt_chenh_kich_thuoc | 17 | 16.686% | OK |
| lt_chenh_kich_thuoc_068 | lt_chenh_kich_thuoc | 24 | 17.189% | OK |
| lt_chenh_kich_thuoc_098 | lt_chenh_kich_thuoc | 22 | 20.577% | OK |
| lt_chenh_kich_thuoc_072 | lt_chenh_kich_thuoc | 20 | 20.725% | OK |
| lt_chenh_kich_thuoc_012 | lt_chenh_kich_thuoc | 15 | 20.854% | OK |
| lt_chenh_kich_thuoc_018 | lt_chenh_kich_thuoc | 24 | 22.051% | OK |
| lt_chenh_kich_thuoc_086 | lt_chenh_kich_thuoc | 20 | 22.451% | OK |
| lt_chenh_kich_thuoc_038 | lt_chenh_kich_thuoc | 28 | 25.785% | OK |

## Diễn giải đối chiếu G2

Ba nhóm tăng phủ trung bình nhiều nhất so với lượt G2 lịch sử là lt_xoay_cheo (+79.937 điểm), lt_tron_khe_1mm (+6.237 điểm), lt_tron_trong_rap_L (+5.856 điểm).
Ba nhóm có chênh lệch thấp nhất là DPV_MANY_TYPES_NFP_EXPLOSION (-0.091 điểm), MULTI_SCALE_APOLLONIAN (-0.167 điểm), lt_bien_nhieu_dinh (-0.234 điểm).
Các ca thua G2 nằm trong historical_G2_losses50.csv. Chọn max hai nhánh trong lượt HYBRID bảo vệ kết quả hai nhánh khi chạy chung. Nó chưa bảo đảm bằng kết quả G2 chạy riêng, vì ngân sách CPU và đường tìm khác nhau.
Số lần nhánh ô lặp được chọn cho thấy hai nhánh bổ sung nhau. Muốn khẳng định mức lợi riêng của từng thành phần cần phép thử loại từng thành phần trên cùng runner; lượt full này chỉ đo cấu hình đã đóng băng.

## Nhật ký thao tác

Tạo hv5010_finish.py để tải artifact, giải mã bằng khóa có sẵn và kiểm đường dẫn khi trích xuất. Python chỉ tổng hợp dữ liệu trên máy cá nhân. Tạo hv5010_wait.py để theo dõi sáu job bù và tự tải khi hoàn tất. Chạy python -B -u hv5010_finish.py, python -B -u -c gọi dispatch_repair, python -B -u hv5010_wait.py, python -B hv5010_analyze.py và python -B hv5010_report.py. Dùng GitHub API đọc run/job/annotation và push workflow mã hóa sang sáu repo geo-sweeps. Không chạy solver trên máy cá nhân. Các output theo ca được giữ trong thư mục gốc hoặc thư mục repair; các bảng tổng hợp nằm trong SUMMARY.

Nếu bỏ nhóm lt_xoay_cheo, còn 3919 ca với mức tăng phủ trung bình +1.8134 điểm phần trăm. Vì vậy không thể quy toàn bộ +3,5863 điểm cho việc ghép hai nhánh; sửa hướng đặt ở nhóm xoay đóng góp lớn vào chênh lệch so với G2.
Trung bình riêng 4.010 ca bổ sung là 69.8289%. Các family khó nhất theo phủ trung bình cần ưu tiên phân tích hình học tiếp theo, nhưng lượt này không sửa hoặc chạy lại cấu hình. Một seed chưa đủ chứng minh mức tăng ổn định qua nhiều lần chạy.
