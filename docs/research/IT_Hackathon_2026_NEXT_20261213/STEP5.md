# Bước 5 — LNS rút khối BTC tốt hơn, chưa thắng cả pipeline

Tự viết cửa sổ guillotine600–1200mm: giữ mảnh ngoài vùng khi sửa,3vùng×1worker;
sau sửa dịch cứng phần đuôi và chứng nhận lại toàn bộ mảnh gốc/khe≥1,0001.
Chỉ các biên cắt trống được hỗ trợ; không phải LNS tổng quát có vật cản tùy ý.
Nguồn Sparrow MIT6186a79+jagua-rs2.0 MPL2.0; không dùng code đối thủ.

Tái dựng37dải n+1 từ khối DEV bước1:28BTC+9bổ sung;3ca không có tổ hợp hợp lệ được ghi loại,không thay.
Mỗi cặp cùng dải/seed42,3CPU,35s nội bộ,50s ngoài;bootstrap10.000lần theo ca.

| Phép thử thành phần | Δmm/s ALL,CI95% | Δmm/s BTC,CI95% |
|---|---|---|
| Cửa sổ thuần |−1,2813 [−4,6726;+0,5197]|+0,2554 [+0,1168;+0,4004]|
| Bản lai cuối |−1,2003 [−4,3984;+0,4809]|+0,3532 [+0,1840;+0,5434]|

Bản lai: thử nén toàn dải4s trước; đạt L thì dừng; không có cửa sổ thì nén toàn dải.
Có cửa sổ ở33/37ca. Tổng mm rút:548,86→1034,98,nhưng tốc độ thực theo ca vẫn không qua CI ALL.
Một ca nén toàn dải đạt đích rất sớm chi phối tốc độ; không bỏ ca này khỏi thước đo đã đăng ký.
Cả74nghiệm/lượt thành phần hợp lệ và margin;maxwall bản lai36,64s.

Lần chỉnh DEV2 đã đăng ký trước cả hai endpoint,không chỉnh giữa thành phần và pipeline.
Pipeline cold50%,max96,slide≤2s,thời gian còn lại sửa;outer120s,inner105s:
- DEV40:988→989bộ;BTC **−3**,bổ sung+4;thắng/hòa/thua2/35/3;thua nhất−1.
- ΔWA trung bình/ca−391.438,57mm²,CI95%[−1.036.670,72;+43.906,92].
- 40/40hợp lệ và margin;maxwall91,65s.
**Không giữ:** giảm BTC và CI thành phần ALL không chứng minh nhanh hơn. Hết2lần chỉnh;VAL chưa dùng.
Sửa khe riêng có lợi không bù được thời gian cold-block bị giảm. Giữ lại code sau cờ tắt.

Lỗi đối chiếu ban đầu là chênh số thực~1e−14mm khi chấm lại trên CPU khác.
Chỉ sửa bộ đối chiếu provenance(1e−8abs/1e−12rel);checker,margin_ok,số bộ giữ chính xác.
Chấm lại từ artifact cũ,không chạy lại native;giữ đủ run gốc và receipt số khác.

[Thành phần1](../../../results/E2E/STEP5_COMPONENT_SUMMARY.json) · [Thành phần2](../../../results/E2E/STEP5_COMPONENT2_SUMMARY.json) · [Pipeline](../../../results/E2E/STEP5_DEV2_SUMMARY.json) · [Rows](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_NEXT_20261213/STEP5_ROWS.jsonl).
