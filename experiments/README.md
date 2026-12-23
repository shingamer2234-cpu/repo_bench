# Code nghiên cứu tham khảo

- [G2](g2/README.md) là bản nghiên cứu BOLT đã đóng gói. [Các hướng từng thử](../docs/EXPERIMENTS.md).
- [M1](../docs/reports/M1.md) là bước nén tinh đa khởi tạo, dùng lại trong G2.

Bản mặc định chỉ ở [../solver/solve.py](../solver/solve.py).

- [sblocks](e2e_engine/lib/m_arch/sblocks.py): kiến trúc khối/control90.
- [round5_dense](e2e_engine/lib/m_arch/round5_dense.py): thử khối đặc5C.
- [e2e_engine](e2e_engine/): source của các vòng Codex, giữ để đọc cơ chế và đối chiếu.
- [tuning](tuning/final_tuned.py): controller lịch sử được các workflow tune/robust dùng.

Không backend nào ở đây được tự động chọn thay mặc định. e2e_engine là source
tham khảo, không phải cam kết chạy lại bằng cache/binary/manifest cũ đã bỏ.
Phục hồi build và bằng chứng lịch sử từ commit trong [cleanup log](../docs/CLEANUP_LOG.md).
