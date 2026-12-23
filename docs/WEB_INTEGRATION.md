# BOLT hiện tại cho web

Repo private `lenamkhanhh/ITHackPackingSolver`, nhánh `main`. Bản được xác nhận trên đủ 1.000 BTC là `HYBRID V1 time-guard`.

## Cài và gọi

Cài theo README bằng Linux x86-64 có AVX2, Python 3.12, glibc ≥ 2.34 và ba CPU. Sau khi cập nhật repo, chạy lại script cài BOLT của web để chép mã mới vào `/opt/bolt/repo`.

```bash
python experiments/hybrid_v1/run.py --verify-only --variant time-guard
python experiments/hybrid_v1/run.py --prepare-runtime
python experiments/hybrid_v1/run.py --input input.json --output output.json --variant time-guard
```

Trong `VinhTg/xep-rap-song-song`, thêm hai đối số `"--variant", "time-guard"` vào lệnh gọi `ENTRY` trong `web/bolt_linux.py`. Giữ đường dẫn checkpoint và cách đọc metrics hiện tại. `run.py` mặc định vẫn chọn `v1` để giữ khả năng chạy lại bản gốc, nên cần truyền rõ variant.

Mỗi lượt tạo một đường dẫn đầu ra mới. Wrapper từ chối ghi đè. `output.metrics.json` chứa `replay_variant`, `driver_sha256`, `n`, `valid`, `wall_s`, `min_gap_lb_mm`, cùng `details.u_n`, `details.tile_n`, `details.winner` khi có hai nhánh. Chỉ hiển thị kết quả cuối khi wrapper thoát thành công và `valid=true`.

## Số liệu trang giới thiệu

Nguồn duy nhất để lấy số tổng là [summary.json](../results/hybrid/full5100/web_summary.json), gồm BTC 1.000 ca và tổng hợp đủ 5.100 ca. Không cộng ca chạy bù vào tổng đó lần nữa.

| Chỉ số | Giá trị hiển thị |
|---|---:|
| BTC hợp lệ, đúng hạn | 1.000/1.000 |
| Tổng bộ BTC | 19.236 |
| Phủ trung bình BTC | 83,02% |
| Thời gian trung bình | 107,91 s |
| Thời gian tối đa | 112,23 s |
| set_000125 | 24 bộ, 87,52%, 103,84 s |
| Tổng hợp 5.100 ca | 111.786 bộ, phủ 72,57% |

Tổng hợp 5.100 gồm BTC mới, 4.010 ca bổ sung V1 gốc và 90 ca BoundStress đo bổ sung; nguồn được ghi trong JSON. Những cảnh diễn lại một lượt chạy cụ thể vẫn dùng số bộ và thời điểm thực tế của lượt đó.

## Phiên bản và thời gian

Driver thực chạy có SHA-256 `e5c5a442ae6acce1a4c05f4ce24be6bfd2c0ec6ccaf0cc688f0ff2ba936546b8`. Checker giữ SHA-256 `532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b`.

Mốc dừng là 2B ở 108 s, 2A ở 110 s, hạn chờ 2B ở 110,5 s. Đồng hồ của số liệu benchmark bắt đầu khi chạy nhánh đầu và gồm chọn, kiểm tra ứng viên. Chuẩn bị môi trường và sao chép tệp của wrapper nằm ngoài đồng hồ đó. Web đo thời gian toàn tiến trình nên có thể hiển thị thêm thời gian chuẩn bị.

```bash
python results/hybrid/guard1000/verify.py
```

Lệnh này kiểm lại số liệu, hash driver và checker, không chạy solver.
