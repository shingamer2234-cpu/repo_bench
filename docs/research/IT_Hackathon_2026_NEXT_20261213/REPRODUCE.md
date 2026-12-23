# Tái lập nghiên cứu E2E

Mặc định được bảo vệ nằm ở `../IT_Hackathon_2026_FINAL_20261213/solve.py`.
`solve_next.py` là entry nghiên cứu, chưa được duyệt thay mặc định.
Engine và dependency được lưu đầy đủ trong `e2e_engine/`; Linux x86-64, Python3.13.

## Chạy một input trên Actions/Ubuntu

Không build hay benchmark solver trên laptop trong đợt này.
Các lệnh dưới đây dùng trên máy cloud; chạy từ gốc repo private:

```bash
python -m pip install numpy==2.3.5 shapely==2.1.2 psutil==7.2.2 spyrrow==0.10.0
chmod +x _research/IT_Hackathon_2026_NEXT_20261213/e2e_engine/lib/m_warm/bin/rebuilt_irregular
chmod +x _research/IT_Hackathon_2026_NEXT_20261213/e2e_engine/lib/m_rot/bin/sparrow_target
chmod +x _research/IT_Hackathon_2026_NEXT_20261213/e2e_engine/budget31v2/native/sparrow_deadline
python _research/IT_Hackathon_2026_NEXT_20261213/solve_next.py --input in.json --output out.json --budget 120 --seed 42
```

Chạy CLI trực tiếp chỉ kiểm chức năng; so sánh công bằng phải qua harness ghim3CPU và hard120s.
Workflow `e2e26-large.yml` lưu trong `e2e_engine/.github/workflows/` thực hiện việc đó.
Không sửa code, seed hay cấu hình của lượt audit đã có kết quả.

## Điều phối 6 tài khoản

790ca được chia132/132/132/132/131/131,trên6repo đã có;không tạo tài khoản/repo mới.
Đo thực tế:3acc cũ đạt20job đồng thời và xong~14phút;3acc mới cao nhất8job,xong37–38,65phút.
Chia đều số ca vì vậy tạo đuôi chậm;lượt mới nên chia theo throughput thực tế,không dựa vào số acc.
Số đo/khuyến nghị nằm ở `runs/SIX_ACCOUNT_THROUGHPUT.json`;không rerun audit này để thử điều phối.

## Bản code và dữ liệu thực tế

- `runs/STEP7_FIXED_SOLVER.json`:hash80file engine cố định qua cả3cohort.
- `runs/E2E_SOURCE.json`, `runs/E2E_SYNC.json`:commit source chính và snapshot của từng repo.
- `e2e_engine/e2e26/SOURCES.json`:hash toàn bộ runtime, dữ liệu mã hóa và cấu hình.
- `runs/STEP7_*_PLAN.json`:đúng danh sách100/33/790input;seed42,120s,3CPU.
- `runs/PAYLOAD_*_RECEIPT.json`:input BTC khớp byte với nguồn cũ;90caMVP so JSON tương đương.
- `runs/STEP7_CACHED_SOURCES.json`:hash cache mặc định và commit/blob nguồn đối chứng.

Dữ liệu train gốc: https://github.com/miqua2308/ITHackathon/tree/74dc598ba24ae50e4b483cc6d452a932927db66c/train
Không augment trong lượt audit. Các dải n+1 chỉ là subproblem DEV để thử LNS,không thêm vào mẫu độc lập.
Gói input/raw artifact được mã hóa;khóa nằm ngoài Git và trong Actions Secret `MVP_ARTIFACT_KEY`.
Không chép khóa vào source,command line hay README.

## Xem log và kết quả

Lấy `databaseId`, `repository` từ `runs/STEP7_<COHORT>_RUNS.json`:

```bash
gh run view RUN_ID -R OWNER/geo-sweeps --log
gh run view RUN_ID -R OWNER/geo-sweeps --json status,conclusion,jobs
gh run download RUN_ID -R OWNER/geo-sweeps -n large-verified-btc-SHARD -D DEST
```

`*_ROWS.jsonl` là số liệu đã được chấm lại độc lập trên Actions;`*_RECEIPTS.json` chứng minh inventory/hash/run.
Log GitHub/raw artifact có thời hạn lưu;rows,hash,receipt,source và báo cáo đã được lưu trong repo private.
Lượtminh33clone đúngcommit `eceb083bc320055a578426441c0198373790b264` lúc chạy;
binary đối chứng tái dùng từ build đã xác minh trong `runs/STEP7_BLACKBOX_REUSE.json`.
Không vendor code/patch/hằng số hay binary đối chứng vào engine của mình.

## Driver và kiểm thử

Các driver gốc được lưu trong `runs/tools/`. Chúng giả định layout workspace:
`_publish/packingsolver` là repo private và `_publish/benchpub` là checkout runner.
Muốn chạy driver,copy chúng ra `_publish/`;entry `solve_next.py` không cần layout này.
Không gọi `dispatch` để chạy lại audit đã tiêu thụ;dùng các receipt/run ID để tiếp tục thu kết quả.

Xem `runs/IMPLEMENTATION_COMMANDS.md` để biết lệnh đã chạy và file đã đụng.
Locked300 chưa được đọc;7ca tham chiếu locked là tập con của300,không phải7ca cộng thêm.
