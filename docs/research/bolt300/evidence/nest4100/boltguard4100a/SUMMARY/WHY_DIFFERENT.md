# Nguyên nhân chênh lệch giữa hai lượt

Chỉ đọc rows và log hiện có; không sửa solver, không chạy benchmark, không cập nhật Docs.

1. Baseline gồm 4.010 ca V1 lịch dừng 113–116–116,5 và 90 ca time-guard 108–110–110,5. Lượt mới dùng time-guard trên toàn bộ 4.100 ca. Trên 4.010 ca, Δ = −64 bộ (198 tăng / 3.554 hòa / 258 giảm). Riêng 90 ca đã dùng time-guard trước đây, Δ = +4 bộ (9 / 75 / 6). Do đó có cả khác biệt lịch dừng và biến thiên giữa các lần chạy cùng seed, không thể gán toàn bộ −60 bộ cho một nguyên nhân.

2. time_guard.py đổi hạn nhánh 2B từ 113 xuống 108 giây, hạn xử lý 2A từ 116 xuống 110 và hạn chờ 2B từ 116,5 xuống 110,5. Điều kiện chạy tail.py vẫn là rem > 3 giây, còn extend.py là rem > 2,5 giây. Thu hẹp cửa sổ thời gian có thể bỏ qua cả bước xử lý cuối.

3. Ca lt_nhieu_loai_064: log mới 25_H_base.log ở shard s099 ghi lõi 2A đạt 144 bộ, kết thúc sau 107,553 giây; cửa sổ đến giây 110 còn dưới 3 giây, vì vậy không gọi tail. Rows mới không có tail, u_n=144, tile_n=116, chọn 144. Rows cũ có tail.adopted=true, before=144, kết quả strips_C=150. Đây là lý do trực tiếp mất 6 bộ ở ca này.

4. Ca lt_nhieu_loai_090: log mới 0_H_base.log ở shard s104 ghi 67 bộ, elapsed 107,040 giây; cũng không đủ điều kiện rem > 3 và không có tail. Rows cũ lõi chính 68 bộ, tail nâng lên 71. Phần giảm 4 bộ gồm mức khởi đầu thấp hơn 1 bộ và không nhận phần tăng 3 bộ từ tail như lượt cũ.

5. Ba ca giảm có tail được nhận ở lượt cũ nhưng không gọi ở lượt mới: lt_nhieu_loai_064 (−6), lt_nhieu_loai_090 (−4), lt_nhieu_loai_038 (−2). Hai ca giảm khác có extension được nhận ở lượt cũ nhưng không gọi ở lượt mới, tổng Δ −2. Trong các ca giảm, 151 ca có nhánh ô lặp cũ thắng và tile_n mới thấp hơn; đây là phân loại quan sát, không phải phép tách nhân quả hay các nhóm cộng dồn độc lập.

6. Phân bổ u_cpu giữ nguyên ở cả 4.100 ca; hash input, driver mới và checker đã xác minh. Bộ giải bị chặn bằng thời gian thực, chạy đồng thời nhiều luồng nên cùng seed vẫn có thể thực hiện số bước khác nhau giữa hai runner/lượt chạy. 90 ca cùng time-guard là bằng chứng trực tiếp về biến thiên lặp, nhưng không đủ để ước toàn bộ phân phối nhiễu cho 4.100 ca.

Kết quả cuối: ít hơn 60 bộ, giảm 0,05205261 điểm phần trăm trên 4.100 ca; wall TB 108,2098 → 103,5442 giây; 4.100/4.100 hợp lệ, 0 timeout, 0 crash. Không có căn cứ gọi tất cả chênh lệch là sai số ngẫu nhiên; các ca mất nhánh tail đã có cơ chế cụ thể trong log.
