# Cleanup verification

PR: https://github.com/lenamkhanhh/ITHackPackingSolver/pull/1; branch `cleanup/team-readme`; base main `7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04`.

**Gate số bộ: CHƯA ĐẠT. Giữ draft, không merge.** Không chọn lại ca hoặc chạy lặp để tìm một lượt đẹp.

| BTC DEV | Main cũ | Bản chuyển chỗ | Checker/margin cả hai |
|---|---:|---:|---|
| set_000018 | 16 | 15 | PASS |
| set_000021 | 19 | 20 | PASS |
| set_000046 | 17 | 17 | PASS |
| set_000056 | 7 | 7 | PASS |
| set_000057 | 9 | 9 | PASS |

Cùng runner cho từng cặp; affinity thực [0,1], solver vẫn threads3, seed42, budget120s/method. Cả10 process kết thúc OK;10/10 output hợp lệ và margin thấp nhất1,0199847009mm≥1,0001. Chỉ3/5 cặp bằng số bộ.

Đã xác minh code runtime đúng phép thay đường dẫn được kê khai, solve.py giữ hash ac920007767b, checker và binary giữ byte cũ. Chưa có bằng chứng nguyên nhân hai sai khác n; engine chạy theo thời gian có thể dao động, nhưng chưa đo A/A nên không tự kết luận do nhiễu hoặc coi gate đã qua. Không sửa solver để xử lý khác biệt này.

Checker cũ/mới cho cùng toàn bộ verdict trên12 output corpus cũ và10 output mới của5 cặp. Checker local:86/86 test qua. Có hai lượt kiểm dependency thiếu audit_corpus/build_corpus; đã giữ đúng source oracle, rồi86/86 qua.

Bốn workflow đã dry-run thành công; robust kiểm cả practice và BTC, tổng5 shard nhỏ; mỗi shard chỉ parse một input không locked và chạy CLI --help, không tối ưu. Snapshot workflow/harness của các dry-run vẫn trùng source hiện tại; thay đổi tiếp theo chỉ helper affinity riêng và tài liệu/receipt.

Lượt đầu 49453498730 dừng ở assertion yêu cầu3CPU trước mọi solve (0 lượt native); runner private có2 CPU. Chỉ sửa harness dùng cùng affinity hiện có, không thay threads3/seed/budget. Lượt thật: https://github.com/lenamkhanhh/ITHackPackingSolver/actions/runs/49453743408.

Rows/receipts/run URLs/source hashes: [results/cleanup](../results/cleanup/). Đã chạy đúng5 cặp thật (10 solve); không bench chất lượng hay mở locked.

README lấy đúng bản Khánh soạn; chỉ sửa số engine105→100 và nhómCPU473–513→462–484. Câu bảo đảm ghi output sớm được giữ theo giới hạn chỉ sửa link/số, nhưng chưa được phép đo xác nhận; team cần duyệt lại trước merge. Xem [EDGE report](reports/EDGE_VS_MINH.md).

Source checkout chính giữ nguyên4 file sửa dở và README_NEW.md chưa commit. Không push main, force-push hoặc rewrite history. Số liệu dung lượng là tổng byte blob trong HEAD, không phải dung lượng lịch sử .git.

Lệnh/kiểm tra: Git inventory/object IDs, chuyển file theo closure, sửa path/import, diff README theo template; py_compile/AST/YAML và CLI --help; pytest86; workflow_dispatch4 dry +5 pair; tải receipt; whitespace scan chỉ file thêm/sửa; Git commit/push branch và PR draft. Mọi source/hyperparameter ngoài path đều giữ nguyên.
