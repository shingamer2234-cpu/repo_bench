# Bước 6 — entry E2E đã kiểm, chưa đổi mặc định

Entry: `solve_next.py --input in.json --output out.json --budget 120 --seed 42`.
Giữ control90: cold serial90%,max96,shrink0,002; chưa có bước mới qua toàn bộ cổng.
Mọi hướng tuned/SIMD/parallel/ghép cặp/LNS giữ cờ tắt.
Fallback: engine→FINAL tương đương gap102/hybrid bằng giờ còn lại→1bộ shelf được kiểm→rỗng hợp lệ nếu cần.
Đầu ra qua checker cũ,margin≥1,0001 và micro_jitter;giới hạn nội bộ≤105s trong outer120s.
Nhánh thiếuAVX2 dùng binary plain đã pin;không tự bật SIMD đã bị loại.

14test hợp đồng đạt trên Actions,coverage runtime98%.
Năm fixture tích hợp đều hợp lệ,n≥1,đạt margin vàwall≤80s với budget thử70s:
- circles:n=5,wall=55.50s.
- native_termination:n=21,wall=52.10s.
- plain_without_avx2_route:n=21,wall=55.30s.
- one_piece:n=21,wall=55.45s.
- many_small_pieces:n=13,wall=58.47s.

ThiếuAVX2 là ép nhánh chọn binary,không phải máy thật không cóAVX2;native chết là tiêm lỗi có kiểm soát.
Lượt đầu fixture nhiều mảnh sai schema60>40;đã sửa về39mảnh và kiểm schema trước tìm kiếm.
Chỉ chạy lại ca fixture lỗi;hash toàn bộ engine không đổi giữa hai lượt,giữ đủ receipt gốc.
Không nới checker,không dùng fixture này để chỉnh thuật toán hay gộp vào benchmark.
Mặc định FINAL chưa đổi;chưa đọc locked,chuẩn bị duyệt lớn đúng thứ tự.

[Receipt](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_NEXT_20261213/runs/STEP6_QUALIFICATION.json) · [Cấu hình giữ lại](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_NEXT_20261213/e2e_engine/e2e26/RETAINED.json).
