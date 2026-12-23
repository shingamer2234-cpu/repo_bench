# Bước 7 — duyệt lớn xong, chưa qua cổng thay mặc định

Checker giữ nguyên;seed42;3CPU/lượt;hard120s;nội bộ≤105s. Không chạy lại mặc định cũ.
Ứng viên:control90+cổng an toàn/fallback;mọi hướng1–5đã bị loại đều tắt.
Giữ nguyên80file engine trong cả đợt;chỉ đổi chia job và data package sau khi anh cho phép6acc.

| Tập | Mốc | Ứng viên | Δbộ | Hợp lệ/margin | Maxwall |
|---|---:|---:|---:|---:|---:|
| Holdout100/cacheFINAL |1850|1860|+10|100/100|98.84s|
| Tham chiếu33/minh:3cùng máy |702|683|-19|33/33|98.36s|
| BTC790/cacheFINAL cùng790ca |14627|14737|+110|790/790|101.04s|

Holdout:WTL17/76/7,thua nhất-1bộ.
CI95% ΔWA trung bình/ca[-61.565,29; 5.374,40]mm²,còn chứa0→không đạt.
95ca bỏDEV:Δ+10bộ;CI[-64.468,01; 3.595,94].
91ca bỏDEV+VAL:Δ+10bộ;CI[-63.948,74; 2.670,54].
Không gọi toàn bộ100ca là chưa từng dùng;đã công bố5DEV+4VAL trùng trước đọc kết quả.

Minh33:cache700,fresh702;cả33đầu ra đối chứng hợp lệ.
Ứng viên thắng/hòa/thua 0/15/18; không thắng tổng bộ → không đạt.
BTC790: ΔWA tổng -42.322.724 mm²; nghiệm rỗng=0.
Thắng/hòa/thua BTC=165/579/46; ca thua nhất -8 bộ (`set_000169`:27 so35).
Ca này không giữ được khối sau93,3s;fallback chỉ còn10,4s(5,4s engine),không có lượt searchPS nào.
Đây là chẩn đoán từ artifact,không sửa/rerun theo kết quả audit.
BTC chia132/132/132/132/131/131ca trên6repo hiện có;không tạo tài khoản/repo mới.
So với cache có khác runner;chỉ lượtminh33 là ghép cặp vật lý cùng máy. Không suy thành kết quả testẩn.

Mỗi tập chạy1lần;100và33nằm trong790nên không cộng thành923ca độc lập.
Đầu vào790khớp byte với nguồn benchmark cũ;90BTC trongMVP khớp JSON sau bỏ định dạng.
Đã giữ đủ raw layout trên Actions,inventory/hash và hàng chấm độc lập trong repo private.

**Kết luận:**không quaBước7;giữ nguyênFINAL_20261213/solve.py;không promote research entry.
**Bước8không chạy:**300locked(210BTC+90bổ sung,trong đó7ca tham chiếu)chưa mở.
Không ghép ra số1.000/40mới;không chỉnh theo audit;không đưa kết quả vào proposal.

[Holdout](../../../results/E2E/STEP7_HOLDOUT_SUMMARY.json) · [33ca](../../../results/E2E/STEP7_REFERENCE_SUMMARY.json) · [790ca](../../../results/E2E/STEP7_BTC_SUMMARY.json) · [Rows](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_NEXT_20261213/STEP7_ROWS.jsonl).
