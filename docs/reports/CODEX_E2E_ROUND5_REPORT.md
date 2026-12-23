# Round5: kết quả nghiên cứu và các ngoại lệ Khánh duyệt

Giữ seed42, 3 CPU, budget120s, wall≤110s, checker/margin≥1,0001 không đổi. Không mở locked, đổi mặc định hoặc tạo repo public.
Kết quả dùng lại các tập đã đo; CI là bootstrap theo ca 10.000 lần, không suy rộng thành thắng tổng quát.

**5A — chẩn đoán output cũ.**
33 tham chiếu cũ: 684/700, thực tế 15 ca thua/18 hòa. 12/15 ca thua không đủ diện tích ở cuối tấm để thêm số bộ thiếu; không chạy lại solver.

**5B — chèn nguyên bộ, cố định mảnh cũ; OFF.**
DEV1 tăng1 bộ nhưng wall112,91s; sửa lỗi lặp kiểm duyệt làm quá giờ. DEV2 986/986, 0 bộ chèn trên38 ca thử, wall106,92s; không đi VAL.

**5C gốc — k1..4, dải nguyên/nửa/ba và nén lâu; OFF.**
DEV40 991→995 (+4), BTC+0, CIΔn[-4,16], thua tối đa1, wall107,59s: chưa qua A/A. 196/203 khối lạnh đạt; nén37 ca,36 khối ngắn hơn.
Ngoại lệ VAL49 đầu: 1246→1261 (+15), W/T/L8/34/7, thua tối đa5, CIΔn[-7,42], hợp lệ+margin49/49, wall107,67s: FAIL, dừng.
ΔWA=+2549657,92mm²; CIΔWA[-4527811,74;10998205,92]. Không chạy mới33 tham chiếu/BTC790 ở ngoại lệ này; không triển khai phá–sửa cục bộ.

**5C sửa baseline/fallback — ngoại lệ đo tiếp, vẫn OFF.**
Dựng baseline đầy đủ khe1,02 và giữ max với fallback thực chạy; smoke duy nhất ca mất5 đạt92 bộ, margin1,0197287mm, wall95,78s.
VAL49: 1245→1290 (+45), W/T/L10/33/6, thua tối đa2, CIΔn[3,113], BTC29−2, hợp lệ49/49, wall96,64s: PASS cổng ngoại lệ.
ΔWA=−6774150,23mm²; CIΔWA[-20894517,26;1656465,47] chứa0.
33 tham chiếu mới với minh:3: 701→680 (−21), W/T/L0/14/19, CIΔn[-28,−14], thua tối đa2, wall93,38s; chưa bằng minh.
BTC790: 14742→14669 (−73), W/T/L30/652/108, CIΔn[-97,−49], thua tối đa1; hợp lệ790/790, wall96,40s: FAIL mục tiêu10.5.
BTC ΔWA=+26689144,16mm²; CIΔWA[16020152,12;36845017,91]. Đã hoàn tất và dừng lượt này.
Đính chính: fallback gap102 là engine khác, chưa phải control90; phép max trên baseline/fallback/5C chưa bảo đảm giữ nghiệm control90 thật. Không được gọi sửa này là thắng control90.
Rows/hash/kiểm duyệt của lượt đó: `runs/ROUND5/5C_BRANCH_REPAIR/`; đã bật lại Actions trên5 fork, tổng6 repo hiện có.

**Sửa tiếp theo duyệt mới — control90 thật trước, cùng một budget.**
Gọi nguyên control90 với105s nội bộ như cũ; ghi atomic output thật và chỉ cho5C dùng thời gian còn lại, tái sử dụng khối đã dựng; không cấp120s riêng cho mỗi nhánh.
Lưu output control90 gốc vào artifact; worker và rejudge độc lập kiểm final≥control90 nội bộ, giữ nguyên byte output khi số bộ bằng nhau. Không đổi cấu hình/native/checker.
Chỉ smoke3 ca rồi VAL49 đúng1 lần chia6 acc; xong dừng, không tự chạy thêm tham chiếu/BTC. Runtime đóng băng sau smoke.

**Control90 thật — SMOKE**
131→131 bộ (Δ+0), CI95%=[0.0, 0.0]; thua tối đa 0, wall max 101.94s; gate PASS. CI chứa 0; chưa chứng minh tăng số bộ.
Max so với control90 thực chạy: 131→131 (+0); độc lập kiểm file gốc, mất nghiệm 0/3. Source/rows: runs/ROUND5/5C_REAL_CONTROL90/.

**Control90 thật — VAL**
1239→1168 bộ (Δ-71), CI95%=[-242.0, 26.0]; thua tối đa 81, wall max 109.02s; gate FAIL. CI chứa 0; chưa chứng minh tăng số bộ.
Max trên48/49 ca có file control90: 1167→1167 (+0); 1 ca thiếu file là FAIL, không tính thành lợi ích +1. Source/rows: runs/ROUND5/5C_REAL_CONTROL90/.

**Chẩn đoán lỗi của lượt VAL trước.**
lt_bien_nhieu_dinh_043: control riêng82 bộ,2952 mảnh, wall108,86s; wrapper bị cắt107s trước checkpoint control nên trả minimum1 bộ (−81).
Ở bản trước, checkpoint ghi sau base.solve và kiểm duyệt lặp nên quá muộn. Lượt VAL đó đã kết thúc FAIL; kết quả lượt sửa checkpoint được duyệt riêng ghi dưới đây.

**Checkpoint sớm — SMOKE**
82→82 bộ (Δ+0), CI95%=[0.0, 0.0]; thua tối đa 0, wall max 106.68s; gate PASS. CI chứa 0; chưa chứng minh tăng số bộ.
Max so với control90 thực chạy: 82→82 (+0) trên 1/1 ca có file control; độc lập kiểm file gốc, mất nghiệm 0/1. Nhánh trả xong 1, lấy checkpoint sớm 0; checkpoint sớm chỉ chứng nhận nghiệm đã ghi, không coi là nhánh đã chạy xong. Source/rows: runs/ROUND5/5C_EARLY_CHECKPOINT/.

**Checkpoint sớm — VAL**
1249→1243 bộ (Δ-6), CI95%=[-22.0, 4.0]; thua tối đa 7, wall max 106.00s; gate FAIL. CI chứa 0; chưa chứng minh tăng số bộ.
Max so với control90 thực chạy: 1243→1243 (+0) trên 49/49 ca có file control; độc lập kiểm file gốc, mất nghiệm 0/49. Nhánh trả xong 49, lấy checkpoint sớm 0; checkpoint sớm chỉ chứng nhận nghiệm đã ghi, không coi là nhánh đã chạy xong. Source/rows: runs/ROUND5/5C_EARLY_CHECKPOINT/.
W/T/L=[2, 45, 2]; hợp lệ+margin49/49, BTC29 Δ-1; ΔWA=+1292260.85mm², CI95% ΔWA=[-1457146.5679292455, 5060744.180336894].
Ca cũ mất81 giữ82 bộ; ca mới lt_xoay_cheo_039: control nội bộ6, final6, control riêng13; nội bộ thiếu khối k4 và không grow, control riêng có k4 rồi grow9→13. Không phải mất checkpoint; chưa đủ log để kết luận nguyên nhân thiếu k4.
Sửa giữ nghiệm đạt kiểm chức năng, chưa đạt cổng hiệu năng;5C tăng0 so với control nội bộ. Đã chạy VAL đúng1 lần trên6 acc, dừng và giữ OFF; không đo thêm, mở locked hoặc đổi mặc định.
