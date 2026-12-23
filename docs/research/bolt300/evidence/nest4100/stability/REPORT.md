# 260 ca HYBRID V1 hụt bộ

Mở bảng tra và hình khung U (`index.html`) · 260 dòng (`losses.csv`) · 32 nhóm (`families.csv`) · 5.033 đối chiếu gồm cả lượt lặp (`comparisons.csv`)

## Cách đọc kết quả

Mốc H là đúng một lượt HYBRID V1 của full 5.010, gồm cả phần bù shard. Dùng 4.010 Thành–Vinh và 790 BTC dev/val, không lấy 210 BTC khóa. Nguồn Vinh là **VinhTg của team**, tách biệt dpvinh. G2 và H cùng seed 42, 120 giây, ba CPU, chạy khác thời điểm. Kết quả cũ phản ánh cả biến thiên máy và tìm kiếm. So theo số bộ được tính điểm. Mốc mỗi ID là số lớn nhất đã quan sát giữa H và các nguồn dưới đây. Mốc không phải tối ưu hình học. Một ID chỉ được tính một lần trong danh sách thua.

|Đối chứng|H thắng / hòa / thua theo lượt|ID H thua|Căn cứ|
|---|---:|---:|---|
|G2 full 4.010|1.554 / 2.252 / 204|204|Cùng SHA. H tăng ròng 4.030 bộ nhưng hụt 223 bộ trên phần thua|
|G2 đo lại MIN31|19 / 12 / 0|0|Giữ riêng, không thay lượt full|
|Minh MIN31|13 / 9 / 9|9|Cùng SHA, CLI không truyền seed, có log|
|Minh REF33 × 3|19 / 74 / 6|2|H một lần so ba lượt Minh, cả hai ca đều thua 3/3. Checker gốc, không có trường margin riêng|
|Vinh HV72|19 / 46 / 7|7|48 ca bổ sung và 24 BTC cùng SHA, so với H full|
|Vinh công khai BTC790|49 / 696 / 45|45|ID và diện tích khớp, thiếu SHA và tọa độ để chấm lại|

219 ID có ít nhất một đối chứng hơn H trùng SHA. 41 chỉ có bằng chứng từ bảng Vinh công khai. 215 ID thuộc Thành–Vinh, 45 thuộc BTC. Tổng hụt 303 bộ so với mốc, gồm 24 ở timeout, 279 ở 259 ca còn lại. 245 ca hụt 1, 11 hụt 2 và mỗi mức 3, 4, 5, 24 có một ca. Chỉ 25 ID trong nhóm thua có thêm H ở các mẫu HV72, mini310 hoặc low3 mini. 8/25 từng đạt hoặc vượt mốc. Mẫu có chủ đích, chưa đo xác suất thua lặp.

## Bằng chứng theo pha và hình

C1 dựng các khối gồm một hoặc nhiều bộ. C2 chọn và ghép khối. C3 thử nén để đủ thêm bộ. Các cột C2, excess_pct, phase mô tả nhánh chính. Độ dư tính cho mục tiêu thêm một bộ của chính pha đó. Hai số dư chỉ so trực tiếp khi cùng mục tiêu. Cột tile là nhánh ô chạy đồng thời. H lấy kết quả hợp lệ cao nhất trong ngân sách. Cột signal ưu tiên phát hiện G2, sau đó Minh. Xem beats_H để biết mọi bên vượt H.

- **G2** đã vượt H cuối ngay sau C2 ở 108/204 ca. Tất cả 13 ca G2 hơn từ hai bộ trở lên đều nằm ở đây. Trong 96 ca còn lại G2 vượt sau C2, gồm 94 nguồn multi, 1 world2 và 1 deep_M. Nhánh chính H có 1 CPU ở 170/204 và 2 ở 34/204, G2 ghi nhận 3 workers. Khác biệt này là biến cần kiểm soát khi thử, chưa chứng minh CPU là nguyên nhân.
- **Khung U**. Ở lt_chenh_kich_thuoc_040, hai nhánh H cùng 19, G2 ghép được 24. Khung 868 × 732 mm đi với 9 tam giác cao 1,001 mm. G2 dùng sáu khung mỗi hướng vuông góc, H phân bố 5/7/5/2 theo góc cạnh đầu 0/90/180/270. Có 36 so với 12 cặp bao lồi giao trên 20% diện tích một bao. Đây là đo lồng hình, không phải va chạm vật liệu. Ca _090 cũng 24 so với 20 dù hai bên đều cân bằng bốn hướng. Tổng diện tích giao bao trên mỗi khung của G2 còn thấp hơn H. Cần chọn cụm theo mm/bộ và khả năng lặp, không tối đa riêng độ lồng. Số đo (`frames.csv`) dùng góc làm tròn 5°.
- **Biên nhiều đỉnh** hụt 26/91 ca, mất 33 bộ, cả 26 đều có chạy C3 mà nhánh chính không tăng. 12 ca G2 đã vượt ở C2, 14 vượt về sau. Ví dụ _043 có 36 mảnh mỗi bộ gồm đĩa và đường biên tới 224 đỉnh. H 80 → 80, G2 82 → 83. Ưu tiên chất lượng khối và kiểm chi phí hình học riêng.
- **Dải dài mỏng** hụt 25/250, 19 ca G2 đã vượt ở C2. **Mật độ tới hạn** hụt 39/250, 19 ca G2 vượt ở C2, 19 sau C2. **Nhiều loại** hụt 29/250, tương ứng 13 và 16. **Hốc lõm** hụt 7/250. Phủ tuyệt đối thấp không tự động đồng nghĩa hụt nhiều so với đối chứng.
- **Pha chính H** có 39 dừng theo độ dư, 177 nén không tăng (33 có dư dương ≤1%), 40 nén tăng nhưng vẫn hụt, 3 chưa phân loại và một timeout. Không suy ra bỏ điều kiện dừng sẽ lấy lại 39 ca.
- **BTC set_000125** cả hai nhánh có 23 bộ, checker và margin đạt nhưng 120,8574 s nên chấm 0. Minh đạt 24 cả ba lần, Vinh công khai 23. Phải sửa bảo toàn thời gian trước khi quy phần hụt hình học. **set_000825** H 12, Minh 13 cả ba lượt và Vinh công khai 13. Không có log pha Minh ở REF33 để quy cơ chế.

## Đối chiếu trực tiếp mã đã chạy

[Minh ghép khối](https://github.com/minhkoytech/it-hackathon-2026-nesting/blob/6a6ccc1051ae70f59e43575bcc24ae332a454ff3/nest/blocks.py#L212-L315) tính khoảng trượt giữa các khối và chọn thứ tự, hướng qua quy hoạch động. [Điều phối](https://github.com/minhkoytech/it-hackathon-2026-nesting/blob/6a6ccc1051ae70f59e43575bcc24ae332a454ff3/nest/solve_sparrow.py#L416-L487) thử cả dải n+1, dự trù thời gian cuối cho biên chính xác. [Patch Rust](https://github.com/minhkoytech/it-hackathon-2026-nesting/blob/6a6ccc1051ae70f59e43575bcc24ae332a454ff3/patches/sparrow-target-width.patch#L534-L741) chọn cửa sổ, nén từng vùng rồi hợp nhất. Đã đối chiếu cây Git của 11bf166 với 6a6ccc1, cùng nest, patches và scripts/build_sparrow.sh.

- 7/9 ca thua Minh MIN31 có nghiệm cuối từ nén cả dải theo log. morph_0434 Minh ghép 22 rồi nén thành 23, H 21. morph_0081 6→7, morph_0210 8→9, morph_0786 9→10, morph_0344 15→16, morph_0945 17→18 và adv_strip_0123 16→17. Ở ca cuối Minh ghép 1 khối ba bộ với 7 khối hai bộ, xoay 4 khối, trượt tiết kiệm 77,6 mm, nén từ dư 185,3 đến ngắn hơn tấm 41,6 mm. H full dư 6,227% và dừng, H mini từng đạt 17.
- Hai ca còn lại Minh thắng từ ghép khối. adv_strip_0435 dùng 8 khối đơn, trượt 45,1 mm. adv_strip_0562 dùng 5 khối đôi và 1 khối đơn, trượt 15,8 mm. Vinh cũng vượt H ở cả hai. Log chứng minh đường đi của nghiệm, chưa cô lập tác dụng của từng sửa đổi Rust.

[Vinh điều phối](https://github.com/VinhTg/xep-rap-song-song/blob/0f81bc0096111d0531f29837fe08d41b0bab1d4f/algorithms/timed_layout.py#L21-L135) có tiến trình chính lấp khe, raster và Sparrow, tiến trình thứ hai tìm ô. Bộ ≤8 mảnh có thêm raster sớm. [Ghép ô](https://github.com/VinhTg/xep-rap-song-song/blob/0f81bc0096111d0531f29837fe08d41b0bab1d4f/algorithms/tile_layout.py#L283-L425) dành 60% cho ô chính, nén dải trong ngưỡng 2% theo vòng 12 s. H dùng cùng mã tile nhưng gọi trực tiếp search_tiles bằng CPU còn lại, không chạy toàn bộ solve_timed và không truyền số bộ tốt nhất của nhánh chính vào known_count. Xem hv_tile.py và hv72a/compare.py dòng 80–86. Với 1–2 CPU cho ô, chỉ một cỡ được thử ở đợt đầu. Không suy số luồng thực tế Vinh độc lập chỉ từ affinity.

- Trong HV72 cùng máy, H của lượt đó thua Vinh 4 ca gồm adv_strip_0435, lt_tron_trong_rap_L_095, set_000335 và set_000111. So với H full có thêm adv_strip_0562, adv_strip_0049, adv_strip_0837. Chính H từng đạt hoặc vượt Vinh ở ba ca thêm. Ca L chỉ 3 mảnh phù hợp điều kiện raster nhưng V.log không ghi nhánh thắng. Không gán kết quả cho raster khi thiếu log. Với BTC công khai cũng chỉ kết luận chênh số bộ.

## Bộ thử nội bộ đã đóng băng danh sách

Quick24 (`quick24.jsonl`) lấy cả 15 ca hụt ≥2 tính cả timeout và 9 ca chẩn đoán có đối chứng. Loss260 (`loss260.jsonl`) chứa toàn bộ 260 ID, đã bao gồm Quick24. Guard64 (`guard64.jsonl`) rời Loss260, chọn có và không có lợi thế theo nhóm rồi bổ sung bằng thứ tự hash cố định, phủ 32 nhóm. Điểm Guard (`guard_baseline.csv`). Tất cả là dữ liệu phát triển đã xem, không phải kiểm định độc lập.

Đường dẫn input tính từ nest4100. Mỗi dòng chứa ID, SHA, nhóm, seeds 42/43/44, 3 CPU, 120 s. Không đưa nhãn hoặc nghiệm đối chứng vào đầu vào thuật toán. Đây là manifest trung lập, chưa gửi Actions. Khi đo nên chạy cùng máy theo cặp với H, đảo thứ tự, ghi n từng pha, giữ checker SHA 532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b và margin ≥1,0001. Đánh giá số timeout, ca tụt ≥2, hụt tương đối ở 10% ID tệ nhất, số seed phục hồi và hồi quy trên Guard. Tính cả seed tệ nhất từng ID. Chấm riêng 41 ca công khai, không lấy tốt nhất ba seed để tuyên bố thắng. Không ngoại suy tỷ lệ từ bộ đã chọn theo thất bại.

Nhãn hình học có thể chồng nhau. deep_concavity khi tổng diện tích/tổng diện tích bao lồi từng mảnh <0,55 theo số lượng. thin khi tỷ lệ cạnh hộp chữ nhật xoay nhỏ nhất ≥12. multiscale khi tỷ lệ diện tích lớn/nhỏ ≥100. detailed khi có đường biên ≥80 đỉnh. many_types ≥15 loại, many_parts ≥30 mảnh, circles có đĩa. Đây là ngưỡng mô tả. Nhóm gốc và số đo liên tục có trong CSV. Hụt tương đối là (mốc − H)/mốc. Cột lost_pp là chênh độ phủ theo điểm phần trăm.

## Tái lập và phạm vi

Từ nest4100 chạy python -B stability/build.py rồi python -B stability/view.py để tổng hợp và kiểm tra. Nguồn gồm hvfull5010a/SUMMARY/rows.jsonl, publish/rows.jsonl, nestg242, min31v1, hv72a, ../REF/rows.jsonl, ../ULTIMATE/BTC790.csv, hvmini310a và low3contact_mini36x3a. Đọc mã và metadata bằng Get-ChildItem, Get-Content, rg, Select-String, gh api, kiểm kê CSV/JSON và đo hình bằng Python. Đã tạo thư mục stability cùng hai script, các bảng CSV, ba manifest, trang HTML, báo cáo và SHA256SUMS.txt. Không sửa dữ liệu cũ, không chạy solver, không chép code đối thủ, không mở input khóa, không push.
