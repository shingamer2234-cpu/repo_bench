# Báo cáo E2E — giữ mặc định, chưa chứng minh vượt đối chứng

Thực hiện theo CODEX_E2E; giữ checker, khe 1 mm và margin ≥1,0001; seed 42, 3 CPU, hard 120s.
Mặc định vẫn là PackingSolver `FINAL_20261213/solve.py`: hybrid 0/180+MRR, khe dựng 1,02 mm, micro_jitter.
Mốc lịch sử của mặc định: 18.606 bộ/1.000 BTC; không phải số mới của ứng viên.

## Các hướng đã thử

| Hướng | Bằng chứng chính | Quyết định |
|---|---|---|
| Dành 35s nén n+1 |DEV +2 bộ, BTC +0; chỉ 23/40 ca nén ≥30s|Tắt|
| SIMD + 3 cold song song + khối 24–40 |DEV −9 bộ, BTC −10; khối BTC dày hơn 0,33%|Tắt bundle; chưa kết luận SIMD riêng|
| Dò 23 tham số Sparrow |370/400 cặp đo được/37 ca: −0,50% mm/bộ; VAL +18 bộ nhưng có ca −2|Tắt|
| Ghép cặp hình học |DEV +10 bộ, BTC +1; VAL +5 nhưng CI chạm 0, có ca −2|Tắt|
| LNS cửa sổ/bản lai |BTC +0,353 mm/s, CI [0,184;0,543]; pipeline BTC −3 bộ|Tắt|

Không chép code/patch/hằng số đối thủ; dùng Sparrow MIT6186a79, jagua-rs2.0 MPL2.0 và code tự viết.
Ghép cặp dùng proxy bao lồi bảo thủ; LNS chỉ sửa được cửa sổ có biên cắt trống.
Entry nghiên cứu qua 14 test hợp đồng và 5 fixture tích hợp (39 mảnh, tròn, nhánh thiếu AVX2 và lỗi native).

## Duyệt lớn của bản được giữ lại

| Tập | Mốc | Research | Δbộ | Kết quả |
|---|---:|---:|---:|---|
| Holdout100 |1850|1860|+10|CI WA còn chứa0|
| Tham chiếu33,minh:3cùng máy |702|683|-19|Chưa vượt đối chứng|
| BTC790,cache đúng790ca |14627|14737|+110|Qua cổng riêng tập790|

Ứng viên hợp lệ/margin: 100/100, 33/33, 790/790; max wall 790 = 101.04s.
BTC790 thắng/hòa/thua=165/579/46, nhưng có ca giảm 8 bộ; không thể gọi là thắng ổn định.
Holdout có 5 DEV + 4 VAL trùng; đã báo cáo riêng 100/95/91 ca. CI WA100 = [-61.565,29; 5.374,40] mm²/ca.
Cache mặc định khác runner; minh33 là so cùng máy. Các tập 100/33/790 chồng nhau, không cộng cỡ mẫu.
790 ca chạy trên 6 acc đã được anh cho phép; không chạy solver trên laptop, không đổi seed/budget/checker.

**Chốt:** giữ mặc định cũ. Không mở 300 locked, không ghép số 1.000/40 mới, không dùng audit để chỉnh tiếp.
Vòng DEV mới nên xử lý việc cold-block thất bại kéo fallback quá muộn; chưa áp dụng vào code đang báo cáo.
Đây là báo cáo nghiên cứu để team review; chưa đưa vào proposal/chưa nộp bài.

[Báo cáo từng bước](../research/IT_Hackathon_2026_NEXT_20261213/STEP7.md) · [Tái lập](../research/IT_Hackathon_2026_NEXT_20261213/REPRODUCE.md) · [Đề/Drive](https://drive.google.com/drive/u/0/folders/1qbiFZDVQR2JTLp1Ldg--HhynToMFABuj).
