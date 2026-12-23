# Những hướng đã thử

Các hướng sau G2, HYBRID V1 và phần đã dừng xem [lịch sử cập nhật](DEVELOPMENT.md) và [kết quả](../results/hybrid/README.md). Phần dưới giữ mốc thử nghiệm trước G2.

Bắt đầu từ [G2](reports/G2.md) khi nghiên cứu tiếp. Muốn tái hiện bản thi cũ, dùng [solver/solve.py](../solver/solve.py). Tên rút gọn có thể trùng giữa các vòng nên hãy ghi kèm tên lượt đo.

| Hướng | Quan sát | Quyết định |
|---|---|---|
| [Khối và ghép biên](../experiments/README.md) | Bản parity_i1 tăng 197 bộ trên BTC1000 | Giữ làm mặc định để tái hiện |
| [W rồi M1](reports/M1.md) | Dựng khối lớn từ khối nhỏ, nén tinh bằng gradient giải tích và nhiều khởi tạo. M1 hơn W 222 bộ trên BTC790 × 3 | Dùng trong G2 |
| [Nén toàn tấm](reports/G2.md) | Nén từ bố cục đã ghép tốt hơn việc bỏ bố cục và dựng lại. G2 hơn F4 47 bộ ở vòng 2 và 72 bộ ở vòng 3, so trong từng lượt | Giữ G2 |
| Khối khác kích thước và kết hợp | Cùng lượt cg3, G3 tăng 64 bộ, B3 tăng 72 bộ so với F4. Riêng rập, G2 tăng 32, G3 tăng 22, B3 tăng 19 | Chưa thấy lợi thế đủ để thay G2 |
| [A](../experiments/g2/archive/poses.py) chọn vị trí không xung đột, [B](../experiments/g2/archive/cellpack.py) ô lặp hỗn hợp, [C](../experiments/g2/archive/hybrid.py) kết hợp và nén | Trong abc2, cả ba khoảng tin cậy của mức tăng tổng bộ đều chứa 0. C tốn thêm 7,90 giây/lượt | Giữ để đối chiếu, chưa đưa vào G2 |
| [B+](../experiments/g2/archive/cellplus.py) thêm cặp đối hướng | 94/95 lần giữ nguyên sức chứa của B. Lần còn lại vẫn thiếu mảnh để tăng bộ | Không chạy lại toàn tập với thay đổi này |

## Tách riêng tác dụng của nhánh mới

Trên 48 ca × 3 seed, G2 đạt cận ngay sau ghép ở 3 lượt. Còn 141 trạng thái được giữ nguyên cho A/B/C/P, với P là B+. Cả [564 kết quả](../results/g2/shared_replay.csv) hợp lệ. Chỉ C tăng trực tiếp 3 bộ trên hai ca lõm, không tăng trực tiếp trên rập. Đây là mẫu thiên về ca khó, không chạy lại C3 sau từng nhánh. Không cộng vào số liệu toàn quy trình.

Muốn kiểm tra giả thuyết khác, nên ghi chiều dài dải trước và sau ghép, lý do không nhận nghiệm và thời gian còn lại. Một thay đổi giúp dải ngắn đi nhưng vẫn vượt tấm chưa làm tăng sản lượng.

## Tìm lại nhánh cũ

Các nhánh chưa nhập vào main được giữ nguyên đầu commit dưới thẻ `archive/2026-12-18/<tên-nhánh>`. Dùng `git fetch origin --tags` rồi `git log -1 archive/2026-12-18/exp/parity` để tra cứu. Có thể tạo nhánh mới từ thẻ bằng `git branch codex/revisit-parity archive/2026-12-18/exp/parity`.

| Nội dung | Tên nhánh sau tiền tố thẻ |
|---|---|
| Đo binary, tốc độ và so sánh | `bench/sparrow-p-candidate`, `bench/thanh100`, `codex/minh-v16`, `codex/parallel-1`, `codex/sparrow-build-ab` |
| Thử nghiệm | `exp/microbench-density`, `exp/parity`, `fe/ks` |
| Nghiên cứu và hồ sơ | `docs/proposal-20261216`, `research/gemini-gap-1216`, `validation/packing-1216` |

Các nhánh đã có trong lịch sử main trước khi dọn gồm `g/metrics` (f3081c9), `g/portable` (2cdf5fa), `g/smallkit` (a474d72), `robust1` (7749e94) và `switch-default-parity-i1` (323e2ab). Nhánh `fe/pace` gắn với [PR #7](https://github.com/lenamkhanhh/ITHackPackingSolver/pull/7) được giữ riêng.
