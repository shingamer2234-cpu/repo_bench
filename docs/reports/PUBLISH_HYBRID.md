# Xuất bản HYBRID V1 và lịch sử BOLT

Xuất phát từ main 32164ef, bổ sung trong worktree codex/publish-hybrid-history. Repo đích lenamkhanhh/ITHackPackingSolver, private. Không sửa mã solver mặc định, checker, dữ liệu benchmark hoặc lịch sử Git.

## Phần đã đưa lên repo

- README tóm tắt phương pháp hiện tại, kết quả, quá trình phát triển và các hướng chưa chọn.
- docs/DEVELOPMENT.md giải thích từng bước từ PackingSolver đến HYBRID V1 và các thử nghiệm sau đó.
- experiments/hybrid_v1/frozen giữ 81 tệp khớp gói full5010, kèm batch runner và wrapper replay.
- archive giữ delta V2/V2 guard và mã nghiên cứu Rust R1/bộ chọn thích ứng. Hai manifest V2 mỗi bản đủ 86 ánh xạ tệp, kiểm hash đều khớp.
- results/hybrid giữ rows, bảng ghép cặp, báo cáo, hình HTML của hard72/mini310, full5010 và các đợt sau. Không kèm input mới hoặc log từng job.
- docs/proposal/B5_2.pdf trích trang 6–30 từ Docs đã biên tập. BOLT.pdf/tex/docx cũ giữ nguyên và được gắn nhãn mốc G2.
- THIRD_PARTY bổ sung nguồn nhánh Vinh, wheel và patch Rust. Mã Vinh thuộc thành viên team, nguồn pin 0f81bc0. Không sao chép mã Minh hoặc dpvinh.

## Kiểm chứng đã chạy

- python experiments/hybrid_v1/run.py --verify-only — 81/81 hash, cú pháp Python đạt.
- python results/hybrid/verify.py — 5.010 ID duy nhất, 5.009 hợp lệ, 108.533 bộ, 72,45043%; 1.000 BTC đạt 19.217 bộ; 4.010 bổ sung đạt 89.316 bộ.
- Đối chiếu G2 CSV — 85.286 → 89.316, tăng 4.030 bộ, thắng/hòa/thua 1.554/2.252/204.
- Đọc summary đợt dừng — 83 ID, 249 cặp hoàn tất, tổng chênh −3. Không tính ca thiếu thành 0.
- Kiểm compile của các tệp Python mới, hash V2/V2 guard, liên kết nội bộ của bốn tài liệu dẫn chính và mẫu credential trong mã/kết quả.
- git diff --check, so thay đổi solver/checker/bench với main ban đầu. Các snapshot giữ nguyên khoảng trắng để bảo toàn hash.
- git fetch, worktree add, add/commit/push. Chỉ stage các đường dẫn trong phần bổ sung và tài liệu được nêu trên.

## Giới hạn kiểm chứng

[Actions 50459058332](https://github.com/lenamkhanhh/ITHackPackingSolver/actions/runs/50459058332) không được cấp runner. GitHub ghi nguyên nhân “recent account payments have failed or your spending limit needs to be increased”. Vì vậy bước import wheel, thư viện Rust và binary --help trên Linux chưa chạy trong đợt xuất bản. Không coi lỗi hạ tầng này là lỗi solver.

Gói native khớp đúng gói đã đo trước đây, nhưng wrapper replay mới chỉ kiểm tĩnh, chưa được chạy E2E lại. Chuẩn bị thư mục và môi trường nằm ngoài đồng hồ nội bộ. Chưa tuyên bố đây là CLI nộp thi đạt 120 giây tính từ lúc mở tiến trình. Mặc định lịch sử vẫn parity_i1, README hướng người đọc sang HYBRID V1 riêng.

Không chạy lại benchmark, không mở input locked, không thay số liệu và không tạo repo public.
