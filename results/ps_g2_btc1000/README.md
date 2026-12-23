# PackingSolver gốc + lớp thử số bộ và G2 — BTC1000

Đủ **1.000 ca BTC, 2.000 lượt**, seed 42, ba lõi, giới hạn toàn tiến trình 120 giây mỗi bản. Hai phương án chạy lần lượt trên cùng runner cho từng ca, đảo thứ tự ở một nửa số ca. Giữ nguyên checker và ngưỡng khe nội bộ 1,0001 mm.

| Phương pháp | Hợp lệ đúng hạn | Số bộ | Phủ TB | Giây TB | Giây lớn nhất |
|---|---:|---:|---:|---:|---:|
| PackingSolver gốc + lớp thử số bộ | 1.000/1.000 | 17.842 | 77,17017% | 39,300 | 72,955 |
| G2 đóng băng | 1.000/1.000 | 18.952 | 81,78697% | 75,250 | 104,224 |

G2 tăng **1.110 bộ**, thắng/hòa/thua **744/254/2** so với PackingSolver trong phép đo này. Cả hai không crash hoặc timeout. Độ phủ trung bình cho mỗi ca trọng số bằng nhau.

## “Gốc” nghĩa là gì?

Engine PackingSolver giữ nguyên mã upstream commit `b8653b9db56aaf2193118f9ca7dedf0b52f0399c`, binary SHA-256 `f92b744b7a6ca4dd0574fc410ff025d911ba0e7c68003b36205709f34b33e0f4`. Đây không phải bản tích hợp PackingSolver cũ có chọn góc hybrid và jitter.

Đề yêu cầu tối đa số bộ hoàn chỉnh, nên có lớp chuyển đổi ngoài engine: thử số bộ bằng tìm kiếm nhị phân có giới hạn, tối đa tám lần gọi feasibility của upstream, dùng cùng seed 42, xoay tự do và cấm lật. Tổng cửa sổ tìm kiếm là 112 giây trong hạn ngoài 120 giây; mỗi lần gọi nhận một phần thời gian còn lại. Khe dựng 1,0002 mm. Chỉ lưu nghiệm đủ bộ qua checker/margin, ghi atomic. Không thêm xếp hàng dự phòng, dựng khối, warm-start, chọn nhiều góc chuẩn hóa hoặc tinh chỉnh hình học của BOLT. Một mục tiêu chưa tìm được trong thời gian cấp không được xem là chứng minh vô nghiệm. Lịch thử có thể kết thúc trước 120 giây khi hết khoảng số bộ cần xét; không ép mọi lượt dùng hết giờ.

G2 dùng đúng bao đóng 45 tệp của [manifest G2](../../experiments/g2/manifest.json), giữ ngưỡng 1%, seed 42 và ba lõi. Các hash, input và thứ tự chạy nằm trong [freeze.json](freeze.json), [plan.json](plan.json).

## Phạm vi bảng B3

PackingSolver là mốc của giai đoạn đầu, trước khi NestBench được hoàn thiện. Đợt bổ sung này đo đủ BTC1000; **chưa đo engine gốc trên 4.100 ca NestBench**. Các ô “—” ở các tập đó nghĩa là chưa đo, không phải số bộ bằng 0. Không chạy thêm NestBench trong đợt này.

Chỉ PS–G2 ở đây là phép đo so cặp cùng máy. BOLT ở B3 giữ [kết quả đã công bố](../hybrid/full5100/README.md); không gọi ba hàng là một phép đo ba phương án cùng runner. Không thay số liệu BOLT hoặc mặc định solver.

## Tái kiểm tra

```
python results/ps_g2_btc1000/verify.py
python experiments/ps_g2_btc1000/run.py --verify-only
```

[Rows](rows.jsonl) · [Từng cặp](comparison.csv) · [Tổng hợp](summary.json) · [120 cấu hình máy](machines.json) · [Sáu Actions run](actions.json) · [Nguồn và hash](provenance.json).

Các máy thực tế thuộc bảy model CPU x86-64 khác nhau (AMD EPYC hoặc Intel Xeon), RAM khả dụng khoảng 15,33–15,61 GiB; mỗi cặp giữ cùng máy và affinity ba lõi. Đây là một seed, không phải phép đo độ ổn định nhiều seed. Nguồn đầu vào, source và artifact được vận chuyển mã hóa trên sáu repo geo-sweeps; không công bố code hoặc dữ liệu riêng ở repo public.
