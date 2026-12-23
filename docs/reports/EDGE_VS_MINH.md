# Edge smoke: mặc định của mình và Minh

Minh commit `c367503e20714d6fee51553b6cf210b7a70d798e`; clone trên Actions, build `bash scripts/build_sparrow.sh` theo [README](https://github.com/minhkoytech/it-hackathon-2026-nesting/blob/c367503e20714d6fee51553b6cf210b7a70d798e/README.md) (rc=0); không sửa/commit mã Minh.
Mình: production solve.py `ac920007767b`; giữ nguyên dependency/checker.11 input (8 ca4G đúng SHA +3 ca nhẹ), mỗi ca20/120s, cùng runner và affinity1–3 CPU cho từng cặp.
Bảng: mỗi ô là `n, hợp lệ Đ/S, lỗi`; n vẫn ghi theo checker nếu process crash/timeout; đó không phải nghiệm được chấp nhận hoàn tất.

| Ca / giây | Mình (n, hợp lệ, lỗi) | Minh (n, hợp lệ, lỗi) |
|---|---|---|
| dimensions_W_gt_L / 20 | 40, Đ, — | 38, Đ, — |
| dimensions_W_gt_L / 120 | 40, Đ, — | 38, Đ, — |
| circles / 20 | 28, Đ, — | 28, Đ, — |
| circles / 120 | 30, Đ, — | 29, Đ, — |
| unplaceable / 20 | 0, Đ, — | 0, Đ, — |
| unplaceable / 120 | 0, Đ, — | 0, Đ, — |
| 40pieces_256vertices_UB44 / 20 | 12, Đ, — | 14, Đ, — |
| 40pieces_256vertices_UB44 / 120 | 12, Đ, — | 0, Đ, —; rỗng dù input xếp được |
| one_core / 20 | 540, Đ, — | 462, Đ, — |
| one_core / 120 | 540, Đ, — | 473, Đ, — |
| two_cores_noAVX2_branch / 20 | 540, Đ, — | 473, Đ, —; native SIGILL |
| two_cores_noAVX2_branch / 120 | 540, Đ, — | 484, Đ, —; native SIGILL |
| serialization_precision / 20 | 2343, Đ, — | 2600, Đ, — |
| serialization_precision / 120 | 2343, Đ, — | 3140, Đ, — |
| early_atomic_kill115 / 20 | 540, Đ, — | 510, Đ, — |
| early_atomic_kill115 / 120 | 540, Đ, — | 513, Đ, — |
| many_circles / 20 | 20, Đ, — | 22, Đ, — |
| many_circles / 120 | 22, Đ, — | 22, Đ, — |
| very_narrow / 20 | 110, Đ, — | 110, Đ, — |
| very_narrow / 120 | 110, Đ, — | 110, Đ, — |
| one_piece_type / 20 | 84, Đ, — | 87, Đ, — |
| one_piece_type / 120 | 84, Đ, — | 89, Đ, — |

- own: hợp lệ22/22; kết thúcOK22/22; đạt cả process/checker/số bộ mong đợi22/22.
- minh: hợp lệ22/22; kết thúcOK22/22; đạt cả process/checker/số bộ mong đợi21/22.

Đọc lại file: sai số rigid lớn nhất (mm)={'own': 4.1179124028246485e-12, 'minh': 3.701375270816176e-12}; bắt JSON dở dang ở3 lượt: minh:40pieces_256vertices_UB44:20s, minh:serialization_precision:120s, minh:early_atomic_kill115:20s; các file cuối đều đúng. Không chứng nhận an toàn nếu kill lúc đang ghi.
ISA: QEMU Nehalem chỉ cho ELF native, CPUID AVX/AVX2=0; Python và /proc/cpuinfo vẫn của host, không ép chọn binary. Minh có rc132 (SIGILL) ở cả20/120s rồi native rc0; top-level vẫn rc0, file đúng. Mình native rc0. Đây chưa phải giả lập toàn bộ host.
Nhóm7: quan sát trực tiếp, không dựng checkpoint hộ;120s cắt tại115s nếu còn chạy. Lần đầu thấy JSON: own=105.35s, minh=113.93s; cả2 đã thoát trước115s nên CHƯA kiểm ngắt giữa chừng, không chứng minh atomic. Null quan sát ở ca khác có thể do polling50ms bỏ lỡ lúc solver thoát.
Kết luận: chưa thấy top-level crash/timeout hoặc file sai checker; Minh heavy120s trả0 dù20s trả14 (mình12 ở cả2 mốc): hợp lệ rỗng, FAIL kỳ vọng có nghiệm. Chỉ báo hiện tượng, không sửa hoặc suy đoán nguyên nhân từ số bộ.
Rows/receipt/input/hash/source harness: `runs/EDGE_VS_MINH/`. Chỉ smoke độ bền, không kết luận thắng chất lượng; không chạy tập khác/locked, không đổi mặc định. Xong và dừng.
