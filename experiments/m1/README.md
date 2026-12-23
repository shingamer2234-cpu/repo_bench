# Tái lập W, M1 và M2

[Phân tích](../../docs/reports/M1.md) · [Dữ liệu đã đo](../../results/m1/README.md) · [Bản thảo](../../docs/PROPOSAL_DRAFT.md)

Kiểm bảng số liệu bằng `python results/m1/verify.py`. Để nghiên cứu tiếp, dùng bản sao tách biệt dưới đây.

## Chuẩn bị

Từ gốc repo có lịch sử đến `be1ceda`, dùng Linux x86-64, Python 3.12 trong môi trường ảo riêng, Git và rustc. Để chỉ khôi phục 15 tệp Python và kiểm SHA-256 với [manifest](../../results/m1/manifest.json), chạy `python experiments/m1/prepare.py /tmp/m1-sources --sources-only` với thư mục đích chưa tồn tại.

```bash
set -e
tmp=$(mktemp -d)
dest="$tmp/run"
python -m pip install -r requirements.lock.txt psutil
cp -r experiments/m1/native "$tmp/native"
(cd "$tmp/native" && bash build.sh)
python experiments/m1/prepare.py "$dest"
```

`build.sh` cài thư viện nén, kiểm Rust và thử ví dụ nhỏ. `prepare.py` lấy solver và checker từ commit đã ghim, kiểm hash Sparrow rồi biên dịch thư viện nén.

## Ví dụ đo mới trên runner riêng, 3 CPU

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$dest/paired.py" --pkg "$dest/pkg" --stage m790 --variants W,M1,M2 \
  --items set_000000 --seeds 42,43,44 --data-dir "$PWD/bench/data/btc" \
  --out-dir "$dest/out" --slot 0 --budget 120 --cpus 3
```

Đây là 9 lượt cho một ca. Chọn ID từ `prior` và `other` trong [groups.json](../../results/m1/groups.json), cách nhau bằng dấu phẩy. Mỗi job cần thư mục riêng vì runner thay mã trong bản sao trước từng lượt. Giữ ba biến thể cùng máy. Thứ tự xoay theo slot, vị trí ca và seed. Thời gian thực phụ thuộc máy nên điểm có thể dao động.

## Phần lưu để cải tiến

- [M1.py](M1.py) là mã đã đo. [native](native/) chứa hàm Rust, gradient giải tích và điều phối nhiều điểm khởi tạo. [support](support/) chứa các module được import.
- [variants](variants/) lưu chênh lệch so với M1 và module phụ. Mỗi patch áp dụng độc lập lên bản sao M1 mang tên `parity_i1.py`. Runner trên chỉ đo W/M1/M2.
- [rust](rust/) lưu thay đổi S, H, T và hash binary. Theo [hướng dẫn Sparrow](../../solver/parity_i1/bin/BUILD.md) đến bước đã áp dụng các thay đổi của đội, áp dụng diff tại gốc mã Sparrow trước khi build. HY cần `SHT.bin`, PF cần `S.bin`, HP cần cả hai theo đường dẫn trong patch. Kiểm hash trước khi so với kết quả cũ.

Các phép đo riêng C3 dùng trạng thái C2 đã cố định. CSV lưu kết quả, không lưu hình học trung gian để phát lại từng trạng thái đó.
