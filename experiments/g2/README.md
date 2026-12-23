# Chạy BOLT G2

Từ gốc repo, dùng Python 3.12 trên Linux x86-64 và một thư mục tạm cho phép chạy chương trình. Bản đo dùng ba lõi CPU, seed 42/43/44, 120 giây mỗi lần. Ví dụ với seed 42 mặc định.

```bash
python -m pip install -r requirements.lock.txt threadpoolctl==3.6.0
python experiments/g2/run.py --verify-only
python experiments/g2/run.py --input bench/data/btc/set_000000.json --output out.json --seed 42
python checker/checker.py --input bench/data/btc/set_000000.json --output out.json
```

Dùng đường dẫn đầu ra riêng cho mỗi lượt. `out.json` chứa sơ đồ. `out.metrics.json` ghi nguồn nghiệm và thời gian. Tùy chọn `--verify-only` kiểm 45 tệp cùng cú pháp Python, dùng được trên Windows. Lệnh chạy thật dùng tối đa ba CPU theo affinity, ngưỡng thoát sớm 0,01 và bộ đếm giờ bên trong solver. Khi benchmark, runner còn giới hạn toàn tiến trình ở 120 giây và kiểm thêm khe 1,0001 mm.

## Cách cô lập

[run.py](run.py) đối chiếu [SHA-256](manifest.json), sao chép đúng các tệp cần thiết vào thư mục tạm, đặt [G2.py](G2.py) ở vị trí parity_i1.py trong bản sao, rồi gọi solve.py. Đường mặc định của repo không bị thay đổi. Nếu chỉnh code, tạo bản thử nghiệm riêng để giữ được đối chứng.

- [isolate.py](isolate.py) chọn cách xử lý theo hình dạng. Các tệp rect*, motif*, starfinal và disks hỗ trợ các trường hợp chuyên biệt.
- [world2.py](world2.py) nén xuyên đường ghép bằng Sparrow. [multi.py](../m1/native/multi.py) điều phối ba lần khởi tạo. [analytic.py](../m1/native/analytic.py) dùng L-BFGS-B và [nhân Rust](../m1/native/kernel.rs).
- `libfast.so` là thư viện Linux của đội đúng bản đã đo. Nếu cần biên dịch đối chiếu, chạy `rustc --edition=2021 -O --crate-type cdylib experiments/m1/native/kernel.rs -o /tmp/libfast.so`. Bản biên dịch khác toolchain có thể có hash khác.
- [archive](archive/) giữ A, B, C và B+ cùng test tổng hợp. Đây là mã tham khảo, không được nạp khi chạy G2. Xem [cách đọc thử nghiệm](../../docs/EXPERIMENTS.md).

[Smoke Linux](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50279388501) dùng bản đóng gói từ commit `81f994b`, kiểm thư viện Rust và chạy ca mẫu. Kết quả 31 bộ, 372 mảnh, checker hợp lệ, cận dưới khe 1,03756 mm. Số bộ có thể dao động theo máy và thời gian.
