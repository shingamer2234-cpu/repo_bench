# Chẩn đoán serialization_precision — chỉ đọc bằng chứng cũ

Nguồn: `runs/EDGE_VS_MINH/{PLAN,rows}.json*`, artifact `edge-case-6-{20,120}` của run49328948375; đối chiếu manifest/input/output SHA và toàn bộ dependency với bản mặc định `ac920007767b`. Chỉ tải/giải mã artifact cũ, tính thống kê hình học và đọc code; không chạy solver/checker/bench mới, không đọc input locked.
**2343 là baseline hàng 71×33**, không phải khối hay margin-fallback (`baseline_n=2343`, `margin_fallback_used` không bật); hai output cuối giống hệt SHA `d7047d14…`. Mỗi bộ chỉ có1 mảnh; không phải lỗi làm tròn/ghi JSON.
20s: native1 lượt3,103s, controller4,393s, wrapper5,567s, process5,787s.120s: native4 lượt tổng102,448s, controller104,725s, wrapper106,877s, process107,128s; đều exit0, không native-timeout.
Không có timestamp riêng cho baseline; phần controller ngoài native là1,290/2,278s, gồm baseline và overhead khác, không được gọi toàn bộ là thời gian baseline.
**Vì sao thêm thời gian không tăng:** controller nhảy từ2343 lên `floor(0,82×4111,61)=3371` (+1028);20s thử3371,120s thử3371/3370/3369/3368 trong24/24/48/6s. Cả5 lượt lưu `certificate.json=null`, nên không nghiệm nào thay baseline; thất bại chỉ giảm target1, không thử2344 và không warm-start từ baseline.
Giới hạn thật: tối đa8 lượt, lát24s ở2 lượt đầu rồi48s, giữ8s ở controller và5s ở wrapper; ca120s dừng sau4 lượt vì thời gian còn lại trừ reserve<4s, không phải hết8 lượt hay đạt trần4111.
Không thấy cap số bộ/mảnh2343 hoặc96, số khối hay DP/knapsack trong đường này: native nhận nguyên3371 copies. Không có dấu OOM/crash; log native rỗng do verbosity0, không có RSS nên không thể loại trừ mọi giới hạn nội bộ binary hoặc chứng minh3371 bất khả thi.
Một hạn chế độc lập: instance native chỉ cho góc160,718972°/340,718972° (`hybrid`), không chứa góc0° của incumbent; baseline không được gửi vào command native. Chưa có ablation để tách tác động của góc hẹp khỏi target quá xa và bài toán cold lớn.

| Output cũ | Bộ | Phủ diện tích tấm | Chiều dài phủ x (mm) | Trống cuối (mm) | Góc xoay |
|---|---:|---:|---:|---:|---|
| Mình20s và120s |2343|56,985%|2019,167|17,833|0°, thêm jitter≤1e-6rad|
| Minh20s |2600|63,236%|2034,336|2,664|0/90/180/270°; chủ yếu90° (1739 mảnh)|
| Minh120s |3140|76,369%|1986,290|49,690|Đa góc;436 nhóm sau làm tròn0,01°|

Chiều dài phủ=`maxX−minX`, cuối=`2037−maxX`; Minh120s có minX=1,021mm. Mảnh diện tích431,516mm² trên tấm2037×871. Góc được suy từ cạnh tương ứng của output, không suy từ tham số engine.
Minh stdout20s ghi kết quả từ baseline2600;120s ghi từ khối, ghép15×114+13×110=3140. Mình dùng hộp bao27,433×25,331mm, một góc cho mọi bản sao của cùng loại, nên không xen hướng hay lồng hình trong hàng.
Gain chủ yếu nằm **trong bố cục**, không ở cuối tấm: dải cuối của mình chỉ15532,83mm², bằng2,04% tổng vải thừa763184,29mm²; ngay cả phủ kín dải này, trần diện tích chỉ thêm35 bộ. Minh120s để cuối tấm dài hơn nhưng vẫn hơn797 bộ.

Vị trí nên sửa, **chưa thực hiện**: [PS_DEEP/solver.py:28](../../solver/PS_DEEP/solver.py#L28), [:42](../../solver/PS_DEEP/solver.py#L42): chọn target gần incumbent/backoff theo khoảng cách thay vì nhảy82% rồi giảm1; giữ nguyên nghiệm tốt nhất.
[FIT_FIX/pipeline.py:199](../../solver/FIT_FIX/pipeline.py#L199), [:207](../../solver/FIT_FIX/pipeline.py#L207), [:235](../../solver/FIT_FIX/pipeline.py#L235): baseline cần cho phép trộn hướng giữa các bản sao, thay vì chọn một góc cho cả loại rồi binary-search shelf.
[PS_WARM/warm.py:72](../../solver/PS_WARM/warm.py#L72) và [PS_DEEP/native.py:63](../../solver/PS_DEEP/native.py#L63): `current` đang gọi cold whole-sheet; muốn warm-start phải truyền incumbent qua adapter thực sự hỗ trợ, tên thư mục warm không có nghĩa đang warm-start.
[SPARROW/ps_rot.py:39](../../solver/SPARROW/ps_rot.py#L39), [:50](../../solver/SPARROW/ps_rot.py#L50): xem lại tập góc cho ca nhiều bản sao, tránh loại hướng incumbent; chỉ là ứng viên, chưa chứng minh đổi góc sẽ tăng.
Ước lợi chỉ từ nghiệm tham chiếu đã có:2600 là+257 bộ (+10,97%);3140 là+797 (+34,02%), +19,384 điểm% phủ tấm. Đây là khoảng chênh có thật, **không phải dự báo gain của bản sửa**; chưa có số đo bản sửa hay chứng nhận cùng margin với mặc định.

BTC: chỉ đọc metadata `FINAL/full1000_rows.jsonl`:1000 ca, n=5–39, tổng18606, hợp lệ1000/1000, margin-fallback0. Không ca nào kiểm quy mô hàng nghìn bộ; số mảnh tổng có thể lớn dù n nhỏ, rows không có số mảnh/bộ.
Top20 theo n rồi case_id (tiền tố `set_000`):39→409;38→652;37→130,313,376.
36→347,352,382,404,442,644,678,749,895,908,966;35→042,114,169,196. Đủ20 ca, n35–39, phủ81,241–89,987%, wall89,905–92,394s, đều hợp lệ và không margin-fallback.
Top20 không cung cấp bằng chứng cap số bộ; không có crash/margin-fallback. Rows không chứa baseline_n/attempts nên **không xác định được ca nào mắc cùng bẫy giữ baseline**, không suy thành BTC miễn nhiễm; các giá trị n trùng nhau không tự chứng minh plateau.
Ảnh hưởng: hiện chỉ thêm báo cáo nên1000 kết quả cũ không đổi. Sửa controller/góc/baseline toàn cục sẽ tác động đường chạy của mọi ca BTC; chưa thể ước tổng gain hoặc bảo đảm không regression từ metadata này. Khoanh riêng nhánh nhiều bộ có thể hạn chế phạm vi, nhưng chưa được đo/triển khai.

Lệnh đã dùng: `rg`, `Get-ChildItem`, `Get-Content`, `python -X utf8 -` (đọc JSON, hash, thống kê, hình học; không import/chạy solver), `gh run download` cho2 artifact trên, `openssl enc -d`, đọc/giải nén tar; `git status/diff/add/commit/push/ls-remote` chỉ commit báo cáo này. Không có test solver hay benchmark mới.
Kết luận: kẹt baseline hình học + search cold nhắm xa và backoff quá chậm; không có bằng chứng hard-cap2343. Tăng thời gian riêng không giải quyết cơ chế này. Commit chỉ thêm báo cáo này; kiểm hash, manifest, bảng top20 và diff tài liệu; không sửa solver/mặc định/checker, không mở locked. Push private rồi dừng.
