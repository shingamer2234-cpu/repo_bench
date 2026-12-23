# Bước 4 — ghép cặp có lợi trung bình, chưa đủ ổn định

Tự viết ghép cặp GEOS grid/refine; góc0/180/MRR; khe nội bộ1,025mm.
Giữ mật độ hai mảnh/bao lồi≥0,85 và giảm hộp MRR≥2%; giữ đúng loại/số lượng.
Bao lồi là proxy bảo thủ; sau xếp tách về mảnh gốc, nén ngắn và kiểm lại.
Mỗi khối so hai nhánh MRR/cặp với tổng thời gian không đổi; tiền xử lý tính vào giờ.
Sparrow MIT6186a79 + deadlinefix tự viết; jagua-rs2.0 MPL2.0; tham số tuned/SIMD/grow35 tắt.
Không dùng code/patch/hằng số của đối thủ; không đổi checker/khe/margin.

| Tập / seed42 | Khối cũ | Ghép cặp | ΔBTC | Thắng/hòa/thua | Thua nhất |
|---|---:|---:|---:|---|---:|
| DEV40 |982|992|+1|4/36/0|0|
| VAL49 duy nhất |1247|1252|+2|6/39/4|**−2**|

MRR không ghép trên DEV:990 bộ (+8), nhưng BTC+0 nên không được chọn VAL.
VAL ghép cặp giảm tổng WA9.751.474mm²;CI95% ΔWA trung bình/ca[−557.895,50;+257,05].
Ứng viên49/49hợp lệ và margin≥1,0001;wall lớn nhất104,70s (outer120s,3CPU).
Đối chứng49/49qua checker,46/49qua kiểm khe nghiêm ngặt bổ sung.
**Không giữ:** CI chưa hoàn toàn âm và có ca mất2bộ. Không chỉnh theo VAL.
Bước5 dùng lại control90; ghép cặp nằm sau cờ tắt, mặc định FINAL chưa đổi.

Phân nhóm DEV (các trục chồng nhau; số bộ so với control90, không phải tác động nhân quả riêng của ghép):

| Nhóm | Số ca | Δbộ |
|---|---:|---:|
|types >8|23|+1|
|có tròn|6|+0|
|độ lồi <0,9|34|+6|
|không tròn|34|+10|
|types 5–8|7|+0|
|types 1–4|10|+9|
|độ lồi ≥0,9|6|+4|

[DEV](../../../results/E2E/STEP4_DEV1_SUMMARY.json) · [VAL](../../../results/E2E/STEP4_VAL_SUMMARY.json) · [Rows](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_NEXT_20261213/STEP4_ROWS.jsonl).
