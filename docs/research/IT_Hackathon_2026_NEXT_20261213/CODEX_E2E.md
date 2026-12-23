# Giao việc cho Codex: làm engine E2E đến bản nộp

Ngày 13/12/2026. Đọc kèm `NEXT_DIRECTIONS.md` trong cùng thư mục. File đó giải thích lý do của từng bước. File này nói làm gì, theo thứ tự nào, khi nào dừng.

## 0. Mục tiêu và điểm xuất phát

### Mục tiêu
Trên cùng máy (Actions, 3 CPU, 120 s), vượt minhkoytech v11 trên 40 ca tham chiếu. Sau đó thay mặc định bằng bản đã qua đủ cổng ở mục 3.

| | Số bộ trên 40 ca tham chiếu |
|---|---:|
| minhkoytech v11 | **805** |
| Bản tốt nhất của mình | 788 |
| Bản mặc định hiện tại | 782 |

40 ca tham chiếu:
- 20 ca `set_000000…950`, bước 50.
- 20 ca `set_000025…975`, bước 50.

Plan nằm ở `geo-sweeps/lib/m_run/PLAN_MINH40.json`. Rows tham chiếu nằm ở `docs/khanh/so-voi-minhkoytech-40ca.jsonl` trong repo Vinh.

### Điểm xuất phát

**Mặc định đang nộp**
- `packingsolver/_research/IT_Hackathon_2026_FINAL_20261213/solve.py`
- 1.000 ca BTC được 18.606 bộ.
- Không sửa file này cho đến bước 8.

**Engine nghiên cứu**
- `geo-sweeps/lib/m_arch/sblocks.py`: Sparrow xếp khối, ghép bằng DP, trượt khối.
- Bản thích ứng k4 của Codex (bước 3.1 lần 4, commit `f1399f8` trên geo-sweeps). Trên dev hơn bản khối cũ 12 bộ, nhưng **không tăng bộ nào trên ca BTC**.

**Hai lỗ hổng đã đo được**
1. Bước nén n+1 gần như không chạy: 27/40 ca không có giờ, lần 4 chỉ 2/8 ca được ≥ 25 s.
2. Khối xếp tuần tự, Sparrow để mặc định, không có SIMD.

## 1. Luật bắt buộc

Vi phạm là dừng lại hỏi anh Khánh.

### Code
1. Không chép code, patch hay bảng hằng số của repo `minhkoytech/it-hackathon-2026-nesting`, `ChiThanh-07/IT-Hackathon-2026` hay bất kỳ repo đối thủ nào khác. Các repo này đều không có LICENSE. Chỉ dùng ý tưởng.
2. Mọi thứ viết trên Sparrow gốc (JeroenGar, MIT, commit 6186a79), jagua-rs (MPL-2.0) và code của mình. Ghi nguồn vào `NOTICE`.
3. Không sửa checker. Không nới margin. Đầu ra luôn qua `margin_audit` ≥ 1,0001 mm và `micro_jitter`, có fallback về bản mặc định.

### Máy chạy
4. Không chạy solver trên laptop.
5. Bench được dùng 6 repo hiện có: `lenamkhanhh/geo-sweeps`, `wibulord2k7/geo-sweeps`, `KenGieth/geo-sweeps`, `thegayaic-cpu/geo-sweeps`, `lenamkhanh070820072-cloud/geo-sweeps`, `user07080403-lab/geo-sweeps`.
6. Anh Khánh đã cho phép thêm 3 acc trên trong chat: “dùng lun đi ko cấm đâu”. Gỡ giới hạn 3 acc cũ; không tạo thêm repo public. Lượt đã xong giữ nguyên; BTC790 chia 6 acc, checker/seed/budget không đổi.
7. Push vào repo người khác chỉ bằng cách merge thêm file, không ghi đè lịch sử.

### Data
8. Chỉ chỉnh trên **dev**. Val dùng để duyệt, mỗi bước tối đa **1 lần**. Không đọc `test_locked` cho đến bước 8.
9. 40 ca tham chiếu chỉ dùng để so với minhkoytech ở bước 7, không dùng để chỉnh.

### Báo cáo vào repo private `lenamkhanhh/ITHackPackingSolver`
10. Mỗi bước chỉ 1 file `.md` dưới 60 dòng, kèm 1 file rows `.jsonl`.
11. Metadata, preflight và hash để trong repo private `ITHackPackingSolver`, thư mục `_research/IT_Hackathon_2026_NEXT_20261213/runs/`.

### Commit và push
12. Theo yêu cầu trực tiếp “pushs repo của mình đừng push của vinh nx”: code/báo cáo/metadata push vào repo private của Khánh; không push vào Vinh. Sáu repo Actions đã cho phép chỉ đồng bộ runtime phục vụ bench, giữ nguyên lịch sử.
13. Tạo repo public mới, đổi mặc định hoặc nộp bài: **phải hỏi anh Khánh trước**.

## 2. Cách bench tiết kiệm

Áp dụng cho mọi bước.

**Tập dev chuẩn** gồm 40 ca lấy từ dev của bộ MVP:
- ≥ 28 ca BTC, ≤ 12 ca của Vinh, chia đều theo các nhóm.
- 1 seed, cố định danh sách ngay từ đầu, ghi vào `runs/DEV40.json`.
- Không lặp nhiều seed trên ít ca. Thêm seed không thêm ca độc lập.

**Thước đo cho bước chỉ đổi khối**
- Dùng **mm mỗi bộ** của khối, tức độ dày liên tục, trên cùng khối và seed.
- Không dùng tổng số bộ, vì số bộ bị làm tròn nên quá thô.

**Thước đo cho bước đổi cả pipeline**
- Số bộ và vải thừa (WA).
- So cặp với bản trước trên cùng runner.
- Bootstrap theo ca, 10.000 lần.

**Luật dừng của mỗi bước**
- Mỗi bước được tối đa **2 lần chỉnh** trên DEV40.
- Lần thứ 2 vẫn không qua cổng thì ghi "không lợi", giữ code sau cờ tắt, rồi sang bước sau.
- Không lặp lần 3, 4 trên cùng tập.

**Bắt buộc ghi riêng kết quả trên ca BTC.** Bước nào chỉ lợi trên ca của Vinh thì coi như không lợi.

## 3. Cổng chấp nhận chung

Một bước được giữ khi đạt đủ:
1. DEV40: không kém bản trước, và tốt hơn ở ca BTC, hoặc ở mm mỗi bộ với bước chỉ đổi khối.
2. Val, chạy 1 lần: CI của WA không chứa 0 theo hướng tốt, và không có ca thua quá 1 bộ.
3. 100% hợp lệ, wall lớn nhất ≤ 110 s, margin ≥ 1,0001.

## 4. Các bước

Làm đúng thứ tự. Mỗi bước bắt đầu từ bản đã qua cổng của bước trước.

### Bước 1: nén n+1 đúng nghĩa

Làm lại 3.1 cho đúng mục tiêu.

**Việc cần làm**
- Đặt giờ riêng cho bước nén n+1, tối thiểu 35 s, tính từ cuối ngân sách ngược về.
- Xếp khối chỉ được dùng phần còn lại.
- Sau khi ghép n bộ:
  1. Dựng dải n+1 bộ ngắn nhất bằng `compose_exact`.
  2. Trượt các khối sát nhau.
  3. Chạy Sparrow có `SPARROW_TARGET_WIDTH = L`, warm start từ dải đó.
- Điều kiện bỏ: dải n+1 dài hơn L quá 4% thì bỏ n+1 và trả giờ cho khối.
- Bản thích ứng k4 giữ lại như một tùy chọn, mặc định tắt. Chỉ bật nếu chứng minh được lợi trên ca BTC.

**Log mỗi ca phải có**
- `grow_seconds`
- `excess_mm_before`, `excess_mm_after`
- `n_plus_1_success`

**Đạt khi:** ≥ 90% ca có `grow_seconds` ≥ 30, và đạt cổng ở mục 3.

### Bước 2: SIMD và xếp khối song song

**Việc cần làm**
- Build thêm Sparrow gốc bản SIMD:
  - `RUSTC_BOOTSTRAP=1`
  - `RUSTFLAGS="-C target-cpu=x86-64-v3"`
  - `--features simd`
  - đặt `CARGO_TARGET_DIR` riêng
- Lúc chạy, kiểm `avx2` trong `/proc/cpuinfo`. Không có thì dùng bản thường.
- Xếp khối song song: mỗi cỡ khối là một tiến trình Sparrow 1 luồng, 3 tiến trình cùng lúc.
- Cỡ khối nhắm khoảng 24–40 mảnh. Bỏ giới hạn tối đa 4 giá trị k.

**Đạt khi:** mm mỗi bộ của khối giảm, cùng khối và seed, và đạt cổng ở mục 3.

### Bước 3: chỉnh tham số Sparrow cho lượt chạy 40–60 s

**Việc cần làm**
- Viết patch riêng trên Sparrow gốc để đọc các hằng số trong `src/config` từ cờ dòng lệnh.
- Dò ngẫu nhiên 15–25 hằng số:
  - patience khám phá
  - bước rút độ dài
  - `eps` chồng lấn
  - số poles
  - số mẫu đặt thử
  - các tham số GLS
- Mỗi lượt lấy 1 khối của ca **dev**, chạy 5 cài đặt song song trên cùng khối và seed, đo độ dài khối.
- Hồi quy tuyến tính để ra tác dụng của từng hằng số. Chọn bộ ghép, rồi so trực tiếp với mặc định trên ≥ 300 cặp (khối, seed) mới.
- Ngân sách: ≤ 2 lượt dò rộng + 1 lượt xác nhận.

**Đạt khi:** CI của độ dài khối không chứa 0, và đạt cổng ở mục 3.

### Bước 4: ghép cặp mảnh trước khi xếp

Hướng có cửa vượt minhkoytech.

**Việc cần làm**
1. Với mỗi cặp loại mảnh, xét các góc 0, 180 và góc MRR. Tìm vị trí đặt sát nhau (khe ≥ 1,02) sao cho tỉ lệ `diện tích hai mảnh / diện tích bao lồi` lớn nhất.
   - Có thể dùng NFP từ jagua-rs.
   - Hoặc quét vị trí trên lưới rồi tinh chỉnh.
2. Giữ các cặp có điểm ≥ ngưỡng, khởi đầu 0,85, chỉnh trên dev.
3. Ghép cặp sao cho mỗi bộ vẫn đủ mảnh. Phần lẻ để làm mảnh rời.
4. Đưa siêu mảnh vào Sparrow. Xếp xong thì tách ra, rồi cho Sparrow nén thêm một lượt ngắn với mảnh rời.
5. Chọn theo từng ca có ghép hay không:
   - chạy cả hai ở pha khối, giữ bản cho mm mỗi bộ tốt hơn;
   - hoặc dùng luật theo đặc trưng của ca.

**Kiểm**
- Khe 1 mm bên trong siêu mảnh.
- Phân bố lợi theo nhóm: số loại mảnh, độ lồi, mảnh tròn.

**Đạt khi:** đạt cổng ở mục 3. Ghi rõ lợi ở những nhóm nào.

### Bước 5: phá rồi xếp lại vùng thưa nhất (LNS)

**Việc cần làm**
1. Trên dải n+1, đo mật độ theo từng cửa sổ x.
2. Chọn cửa sổ thưa nhất, rộng 600–1200 mm.
3. Gỡ các mảnh trong cửa sổ, cố định các mảnh xung quanh, rồi cho Sparrow xếp lại trong cửa sổ. Cần patch để có mảnh cố định hoặc biên cố định.
4. Chạy song song nhiều cửa sổ không chồng nhau.
5. Kéo dải sát lại sau mỗi lượt, lặp đến hết giờ.

**So với:** bước nén của Bước 1, tính bằng số mm rút được mỗi giây trên các dải n+1 đã lưu từ dev.

**Đạt khi:** rút nhanh hơn rõ, và đạt cổng ở mục 3.

### Bước 6: gộp thành một solver

- Gộp thành `packingsolver/_research/IT_Hackathon_2026_NEXT_20261213/solve_next.py`, chung giao diện với `solve.py` cũ: `--input`, `--output`, `--budget`, `--seed`.
- Thứ tự fallback:
  1. engine mới;
  2. nếu lỗi hoặc không hợp lệ thì dùng `FINAL_20261213/solve.py`;
  3. nếu vẫn lỗi thì dùng nghiệm an toàn tối thiểu.
- Viết test cho:
  - ca 1 mảnh;
  - ca mảnh tròn;
  - ca rất nhiều mảnh nhỏ;
  - ca không có AVX2;
  - ca Sparrow chết giữa chừng.
- Mọi test phải đạt.

### Bước 7: duyệt lớn

**Bỏ ra mọi ca thuộc `test_locked`.** Các ca này chỉ chạy ở Bước 8. Nghĩa là bỏ 7 ca trong 40 ca tham chiếu và 210 ca trong 1.000 ca BTC.

Chạy theo thứ tự, mỗi tập 1 lần:
1. **Holdout 100 ca** (`HOLDOUT_20261212/PLAN.json`): so cặp với mặc định cũ.
2. **33 ca tham chiếu** (40 ca trừ 7 ca locked): chạy cùng `minh:3` để so với minhkoytech trên cùng máy. Dùng workflow `minh.yml` đã có trên geo-sweeps, trong đó code của họ chỉ clone lúc chạy.
3. **790 ca BTC** (1.000 ca trừ 210 ca locked): chia đều 3 tài khoản.

Mốc so sánh lấy từ các hàng đã có của mặc định cũ và của `minh:3`, tính trên **đúng tập con này**. Không chạy lại mặc định cũ.

**Đạt khi:**
- Holdout: CI không chứa 0, không có ca thua quá 1 bộ.
- 790 ca: 100% hợp lệ, tổng bộ lớn hơn tổng của mặc định cũ trên cùng 790 ca.
- 33 ca: tổng bộ ≥ tổng của `minh:3` trên cùng 33 ca.

Qua Bước 7 thì **đóng băng code**: ghi commit hash. Sau mốc này không sửa gì nữa.

### Bước 8: chốt

- Chạy bằng đúng commit đã đóng băng, **1 lần duy nhất**, gồm:
  - toàn bộ `test_locked` (210 ca BTC và 90 ca bổ sung);
  - 7 ca tham chiếu thuộc locked, chạy cùng `minh:3`.
- Ghép với kết quả Bước 7 để ra số đủ 1.000 ca (so với 18.606) và đủ 40 ca (so với 805). Số này chỉ dùng để báo cáo, không dùng để quyết định chỉnh tiếp.
- Không chỉnh gì sau khi thấy kết quả này.
- Viết báo cáo tổng, 1 trang, vào `docs/khanh/` của repo private `lenamkhanhh/ITHackPackingSolver`. Báo cáo từng bước nằm trong thư mục NEXT, metadata/rows trong `runs/`.
- **Dừng và hỏi anh Khánh** trước khi:
  - đổi mặc định;
  - tạo repo public để khai báo theo Điều 9 trước 26/12;
  - đưa bất cứ thứ gì vào proposal.

## 5. Ghi chú cho proposal (họp 17–18/12)

Mỗi bước qua cổng thì thêm 2–3 dòng vào `runs/PROPOSAL_NOTES.md`:
- Ý tưởng là gì.
- Số đo trên holdout.
- Nguồn gốc: tự viết, hay dựa trên Sparrow, jagua-rs.

Bước 4 và 5 là phần sáng tạo của nhóm. Ghi rõ khác minhkoytech ở chỗ nào.

## 6. Vòng 2 (thêm ngày 14/12)

Vòng 1 không qua Bước 7. Kết quả của bản control90 có fallback:
- 790 ca BTC: 14.737 so với 14.627 (+110), nhưng `set_000169` mất 8 bộ.
- 33 ca tham chiếu: 683 so với 702 của `minh:3`.

Vòng 2 làm 3 việc dưới đây, đúng thứ tự, bắt đầu từ bản control90 có fallback. Mọi luật ở mục 1–3 vẫn giữ.

### Việc R1: chuyển sang fallback sớm

**Lỗi cần sửa:** ở `set_000169`, khối cold chạy tới giây 93,3 mới thất bại. Fallback chỉ còn 10,4 s, không đủ cho một lượt search PS nào.

**Cách sửa:**
- Đặt mốc cắt: nếu tới mốc mà khối chưa có lời giải hợp lệ thì bỏ nhánh khối, chuyển sang fallback ngay.
- Fallback phải còn ít nhất 35 s.
- Chọn mốc cắt trên DEV40, thử nhiều nhất 2 giá trị, ví dụ 55 s và 65 s.
- Ghi vào log: `block_abort_s`, `fallback_seconds`, `fallback_used`.

**Đạt khi:**
- DEV40 không ca nào thua bản mặc định quá 1 bộ.
- Tổng DEV40 không kém control90.

Sau khi đạt, chạy lại đúng 46 ca BTC790 đã thua ở vòng 1, **1 lần**, để xác nhận đã hết ca mất nhiều bộ. Ghi rõ 46 ca này là tập đã dùng; không chỉnh tiếp theo kết quả của nó.

### Việc R2: khe dựng nhỏ hơn

**Ý tưởng:** repo ChiThanh-07 dựng với khe 1,006 mm, và 1,010 mm khi có mảnh tròn. Mình và minhkoytech đều dùng 1,02 mm. Theo minhkoytech, khe chiếm khoảng 1,4% hao hụt.

**Cách thử:**
- Chỉ đổi khe dùng khi **dựng** lời giải.
- Không đổi checker, không nới ngưỡng `margin_audit` ≥ 1,0001 mm. Luật 3 giữ nguyên.
- Quét trên DEV40, 1 lượt: khe 1,02 / 1,01 / 1,006. Ca có mảnh tròn hoặc mảnh xấp xỉ cung tròn thì dùng nhiều nhất 1,01.
- Ghi vào log:
  - khe nhỏ nhất thật đo bằng checker;
  - số ca `micro_jitter` phải sửa;
  - số ca rớt về fallback vì margin.

**Đạt khi:**
- 100% hợp lệ.
- Khe nhỏ nhất thật ≥ 1,0001 mm trên mọi ca.
- Số ca phải fallback vì margin không tăng.
- DEV40 tốt hơn ở ca BTC.

Nếu 1,006 mm chỉ qua cổng nhờ `micro_jitter` sửa nhiều ca thì chọn 1,01 mm.

### Việc R3: lát lặp theo chu kỳ

**Ý tưởng:** xếp dày một dải ngắn rồi lặp lại cho kín chiều dài. Repo ChiThanh-07 có ý này. Tự viết lại, không đọc code của họ.

**Cách làm:**
1. Với m = 2, 3: xếp k bộ vào dải dài 6000/m × 1500 mm bằng Sparrow strip packing. Bài nhỏ đi nhiều nên chạy nhanh hơn.
2. Tịnh tiến nguyên dải đó m lần dọc chiều dài, giữ khe giữa các dải.
3. Phần đuôi còn lại thì lấp bằng nén n+1 hoặc bằng nhánh khối hiện có.
4. Bỏ qua m nào cho m·k vượt ngưỡng mật độ ước lượng (dùng chặn trên diện tích).
5. Chạy song song với nhánh khối. Lấy lời giải tốt hơn sau `margin_audit`.

**Thước đo:**
- mm mỗi bộ của dải lặp so với khối hiện tại, trên cùng ca và seed.
- Số bộ cuối cùng.

**Đạt khi:** qua cổng chung ở mục 3, với tối đa 2 lần chỉnh trên DEV40.

Ghi vào `runs/PROPOSAL_NOTES.md` cho cả việc đạt lẫn không đạt. Đây là ý khác hẳn cách xếp khối của minhkoytech, nên đáng đưa vào proposal làm hướng nghiên cứu.

### Duyệt lớn của vòng 2

Gộp các việc R1–R3 đã qua cổng. Việc nào không qua thì để sau cờ tắt.

Chạy lại như Bước 7, mỗi tập 1 lần:
- holdout 100 ca;
- 33 ca tham chiếu cùng `minh:3`;
- 790 ca BTC.

Ghi rõ đây là lần dùng thứ 2 của các tập này. Cổng giữ như Bước 7.

Nếu qua cổng, ghi commit hash rồi làm Bước 8 như cũ: chạy 300 ca locked đúng 1 lần, sau đó dừng lại hỏi anh Khánh.

Nếu không qua cổng, giữ mặc định cũ, viết báo cáo ngắn rồi dừng.

## 7. Vòng 3 (thêm ngày 14/12): vòng cuối, xong là dừng

**Mục tiêu:** đưa bản control90 có fallback thành mặc định mới, an toàn. Vòng này không nhằm vượt minhkoytech.

**Lý do:** ở cả hai vòng, bản này hơn mặc định cũ 110 bộ trên 790 ca BTC. Nó chưa qua cổng vì còn ca thua nặng do fallback chạy trễ. R1 ở vòng 2 chưa sửa được, vì mốc cắt chỉ được kiểm trước khối đầu tiên.

**Bản xuất phát:** đúng bản đã chạy duyệt lớn ở vòng 2, tức control90 có fallback, R1–R3 tắt.

**Chỉ làm 2 việc dưới đây.** Không thêm hướng mới, không chỉnh tham số khác.

### Việc V3a: mốc cắt có hiệu lực ở mọi thời điểm

Bộ hẹn giờ phải chạy độc lập với vòng lặp khối. Ví dụ một luồng watchdog, hoặc `deadline` truyền xuống mọi lần gọi Sparrow. Mốc cắt có hiệu lực:
- ở mọi khối, không riêng khối đầu tiên;
- trong lúc đang chạy nén hoặc grow, cả khi Sparrow đang chạy dở.

**Quy tắc chuyển sang fallback:**
- Mốc cắt mặc định là 65 s. Ở vòng 2, mốc 55 s và 65 s cho kết quả như nhau.
- Tới mốc mà nhánh khối chưa có lời giải hợp lệ qua `margin_audit` thì dừng tiến trình con Sparrow ngay và chạy fallback.
- Fallback phải luôn có **≥ 35 s**. Đây là ràng buộc cứng, tính từ thời gian thực còn lại chứ không từ ước lượng.
- Nếu nhánh khối đã có lời giải hợp lệ thì vẫn giữ 35 s cuối. Dùng phần thời gian đó chạy fallback nếu lời giải khối ít hơn ước lượng của mặc định. Nếu không ít hơn thì dùng nó để nén tiếp.

**Test bắt buộc, chạy trước khi bench:**
1. Mock khối thứ 2 hoặc 3 bị treo tới giây 95. Fallback vẫn phải nhận ≥ 35 s.
2. Mock Sparrow không trả kết quả. Tiến trình con bị dừng và không để lại tiến trình mồ côi.
3. Mock nhánh khối hợp lệ nhưng ít bộ hơn. Đầu ra phải là lời giải tốt hơn trong hai lời giải.

**Ghi vào log:** `block_abort_s`, `abort_stage` (cho biết đang ở khối nào hoặc pha nào), `fallback_seconds`, `fallback_used`, `chosen` (block hoặc fallback).

### Việc V3b: gộp khe dựng 1,01 mm

- Dùng khe 1,01 mm cho mọi ca, vì đã qua DEV ở vòng 2.
- Không dùng 1,006 mm.
- Checker, ngưỡng `margin_audit` ≥ 1,0001 mm và `micro_jitter` giữ nguyên.

### Cách bench vòng 3

1. **DEV40, đúng 1 lượt**, gồm 3 bản: mặc định cũ, control90 của vòng 2, và V3 (V3a + V3b).

   **Đạt khi:**
   - 100% hợp lệ, wall lớn nhất ≤ 110 s.
   - `fallback_seconds` ≥ 35 ở mọi ca có dùng fallback.
   - Không ca nào thua mặc định cũ quá 1 bộ.
   - Tổng bộ không kém control90.

   Không đạt thì được sửa **1 lần**. Chỉ sửa lỗi cài đặt (ví dụ watchdog không dừng được tiến trình), không chỉnh tham số. Lần 2 vẫn không đạt thì dừng vòng 3.

2. **VAL, 1 lần.** Đạt khi không ca nào thua mặc định cũ quá 1 bộ và tổng bộ ≥ mặc định cũ.

3. **Duyệt lớn, 1 lần** trên holdout 100, 790 ca BTC và 33 ca tham chiếu. Ghi rõ đây là **lần dùng thứ 3** của các tập này.

   **Cổng để thay mặc định:**
   - 100% hợp lệ, margin ≥ 1,0001 mm, wall lớn nhất ≤ 110 s.
   - 790 ca BTC: tổng bộ lớn hơn mặc định cũ, và CI 95% bootstrap theo ca của chênh số bộ nằm hẳn trên 0.
   - 790 ca BTC và holdout 100: **không ca nào thua mặc định cũ quá 1 bộ**.
   - Holdout 100: tổng bộ ≥ mặc định cũ.
   - 33 ca so với `minh:3`: chỉ ghi số để báo cáo, không phải cổng.

4. **Qua cổng:** ghi commit hash, rồi chạy 300 ca locked đúng 1 lần như Bước 8. Sau đó ghép số đủ 1.000 ca BTC (so với 18.606) và đủ 40 ca (so với 805). **Dừng và hỏi anh Khánh** trước khi đổi mặc định.

5. **Không qua cổng:** giữ mặc định cũ, viết báo cáo rồi dừng hẳn.

### Báo cáo vòng 3

- Viết 1 file `docs/khanh/CODEX_E2E_ROUND3_REPORT.md`, dưới 40 dòng.
- Báo cáo gồm:
  - bảng DEV, VAL và duyệt lớn;
  - danh sách ca thua mặc định cũ;
  - lý do chọn block hay fallback ở những ca đó.
- Thêm 3–5 dòng vào `runs/PROPOSAL_NOTES.md`:
  - kết quả vòng 3;
  - tóm tắt các hướng đã tắt ở cả 3 vòng (mỗi hướng một dòng: ý tưởng, số đo, lý do tắt), để đưa vào proposal làm phần "đã thử và loại".

**Hạn:** xong trước 16/12 23:59 để kịp buổi họp viết proposal ngày 17/12. Quá hạn thì dừng ở bước đang làm và báo cáo những gì đã có.

## 8. Vòng 4: chạy qua đêm 14/12, anh Khánh đã duyệt

Vòng 4 **thay phần duyệt lớn của Vòng 3**. Vòng 3 chỉ làm tới hết DEV40 (V3a, V3b), sau đó chuyển sang mục này. Không chạy duyệt lớn hai lần.

### Ba phát hiện dẫn tới vòng này

**F1. Cổng cũ quá chặt với solver ngẫu nhiên.**
- Cổng "không ca nào thua quá 1 bộ" có thể trượt ngay cả khi so một bản với chính nó (A/A). Ví dụ: repo dpvinh chạy lại đúng một bản đã lệch 4 bộ trên 40 ca.
- Vì cổng này, nhiều thành phần cho lợi tổng đã bị tắt, gồm:
  - tham số Sparrow ở Bước 3 (VAL +18 bộ, khối ngắn hơn 0,5%);
  - ghép cặp ở Bước 4 (DEV +10, VAL +5);
  - khe 1,006 mm (VAL +6), khe 1,01 mm (DEV +3).
- Vòng 4 sẽ **chồng các thành phần này lại** và dùng cổng mới tính theo nhiễu A/A.

**F2. Có thể đang bỏ phí khe sát mép vải.**
- Checker chỉ đòi mảnh nằm trong `[0,L]×[0,W]`. Mảnh **được chạm mép vải**, khe 1 mm chỉ áp dụng giữa hai mảnh với nhau.
- `m_rot/sparrow_warm.py` dựng `strip_height = W`. Theo ghi chú trong `e2e_proxy_block.py`, jagua 2.0.0 phình mỗi mảnh ra SEP/2 và thu dải vào SEP/2.
- Nếu đúng như vậy, đường chính (khối, grow, nén) đang để mảnh cách mép khoảng 1–2 mm ở cả 4 cạnh, tức mất khoảng 0,1–0,17% diện tích dùng được.
- `padded_warm` trong `e2e_proxy_block.py` đã có cách sửa nhưng chưa đưa vào đường chính.

**F3. Mục tiêu thực ra chỉ là số bộ n.**
- Checker tính `WA = L·W − n·kit_area`, nên với cùng n thì cách xếp nào cũng ra cùng WA.
- Mọi thời gian còn lại chỉ nên dồn vào việc thêm được bộ thứ n+1.
- Thuật toán không cần tối ưu WA nữa. Trong báo cáo chỉ cần so số bộ và WA tổng.

### 4A. Đo nhiễu A/A, không chạy thêm

Dùng các rows đã có trong `runs/`: những cặp cùng cấu hình, cùng ca nhưng khác lượt hoặc khác runner, ví dụ control90 đã chạy lại nhiều lần qua các vòng. Tính:
- phân phối |Δn| theo ca;
- phân vị 95% của mức thua ở từng ca (gọi là `q95`);
- độ lệch chuẩn của tổng DEV40 (gọi là `SD_AA`).

Ghi vào `runs/ROUND4/AA_NOISE.json`.

**Cổng mới cho cả vòng:**
- Tổng Δn > 2·SD_AA.
- CI bootstrap theo ca của Δn không chứa giá trị âm lớn hơn nhiễu.
- Ca thua nặng nhất ≤ max(2, q95).
- 100% hợp lệ, margin giữa các mảnh ≥ 1,0001 mm, wall lớn nhất ≤ 110 s.

### 4B. Sửa khe sát mép

1. **Kiểm trước, không chạy solver.** Lấy output của control90 đã có, đo khoảng cách nhỏ nhất từ mảnh tới 4 mép vải. Nếu gần như luôn ≥ 1 mm thì F2 đúng.
2. **Sửa ở mọi lần gọi Sparrow** (khối, grow, nén, window): dải trong nới thêm đúng phần jagua đã thu vào, rồi dịch tọa độ về. Chỉ áp dụng cho mép vải. Khe giữa hai mảnh giữ nguyên.
3. **Test bắt buộc:**
   - Mảnh chạm mép (khoảng cách 0) phải qua checker.
   - Không mảnh nào vượt ra ngoài mép (sai số ≤ 1e-6).
   - `margin_audit` giữa các mảnh vẫn ≥ 1,0001 mm.
   - Đọc lại file JSON đã ghi rồi chấm lại.
4. **Nếu đo ở bước 1 thấy mảnh đã sát mép** thì ghi "F2 không đúng" rồi bỏ qua 4B.

### 4C. Chồng các thành phần, mỗi thành phần có một cờ

Bản stack = control90, cộng thêm:
1. V3a: bộ giám sát mốc cắt 65 s, fallback còn ≥ 35 s. Lấy theo kết quả Vòng 3.
2. 4B: sát mép.
3. Khe dựng 1,01 mm.
4. Bộ tham số Sparrow đã chọn ở Bước 3. Dùng đúng bộ đã đóng băng, không dò lại.
5. Ghép cặp ở Bước 4. Dùng đúng cấu hình cũ.

### 4D. Một lượt DEV40 duy nhất

Chạy 7 cấu hình × 40 ca trên 6 acc:
- control90;
- stack đủ 5 thành phần;
- 5 bản stack bỏ bớt 1 thành phần (leave-one-out).

**Cách chọn:** thành phần nào mà bỏ đi không làm giảm tổng (Δ ≤ 0) thì loại ra. Kết quả là bản stack cuối.

Không có lượt chỉnh thứ 2. Nếu cả 6 bản stack đều không hơn control90 thì dừng ở đây và báo cáo.

### 4E. VAL, 1 lần

Chạy bản stack cuối so với control90. Áp dụng cổng mới ở 4A.

### 4F. Duyệt lớn, 1 lần

Chạy holdout 100, 33 ca tham chiếu cùng `minh:3`, và 790 ca BTC.
- Ghi rõ đây là lần dùng thứ 3 của các tập này.
- Cổng như 4A, tính trên 790 ca và trên holdout.
- 33 ca so với minh chỉ ghi số, không phải cổng.

**Không chạy 300 ca locked.** Không đổi mặc định. Sáng anh Khánh quyết.

### 4G. Kiểm tra edge case cho vòng chung kết

Chỉ chạy smoke test trên Actions, ngân sách 10–20 s mỗi input tự tạo. Mỗi mục ghi **pass/fail**. Chỉ sửa khi solver crash hoặc ghi output sai.

1. L, W khác 6000×1500, kể cả W > L. Định dạng đề cho phép L, W thay đổi.
2. Có mảnh tròn (`radius`). BTC chưa có, nhưng checker hỗ trợ.
3. Mảnh không đặt vừa ở góc xoay nào (bề rộng nhỏ nhất > W). Phải ra `{"placements": []}` hợp lệ, không crash.
4. 40 mảnh/bộ với chặn trên 44 bộ (khoảng 1.760 mảnh trên tấm). Mảnh 256 đỉnh, rất lõm.
5. Máy 1–2 lõi; máy không có AVX2.
6. Độ chính xác khi ghi tọa độ. Checker đòi sai số khớp phép xoay ≤ 1e-6 mm, nên phải ghi đủ chữ số và chấm lại sau khi đọc file ra.
7. Ghi sớm một output hợp lệ (ghi atomic), để có bị kill ở 115–120 s vẫn còn kết quả.

### Báo cáo sáng

**Hạn: 08:00 ngày 14/12.** Tới hạn mà chưa xong thì dừng ở bước đang chạy và báo cáo phần đã có.

- File `docs/khanh/CODEX_E2E_ROUND4_REPORT.md`, dưới 50 dòng, gồm:
  - kết quả A/A;
  - kết quả đo F2;
  - bảng leave-one-out;
  - kết quả VAL và duyệt lớn;
  - bảng edge case;
  - đề xuất bước tiếp.
- Rows và metadata để ở `runs/ROUND4/`.
- Commit và push lên repo private.

## 9. Khi nào dừng

Mục này thay cho mục 9 cũ. Vòng 5 chạy liên tục cho tới khi đạt mục tiêu ở 10.5 hoặc hết hạn 23:59 ngày 16/12. Vẫn dừng ngay nếu gặp việc nào ở luật 13.

## 10. Vòng 5: vượt minh (anh Khánh giao sáng 14/12)

Bốn vòng tinh chỉnh tham số đều nằm trong nhiễu. Vòng 5 không thử cờ, khe hay tham số Sparrow nữa. Chỉ làm ba việc dưới đây, theo thứ tự.

### 10.1 Chẩn đoán (5A), tối đa 2 giờ

- Lấy 18 ca tham chiếu mình thua minh. Clone code minh lúc chạy chỉ để đo; không chép code vào repo.
- Với mỗi ca, ghi:
  - số bộ của hai bên;
  - số khối và số bộ trong mỗi khối;
  - mật độ trong khối (diện tích mảnh / diện tích bao của khối);
  - phần vải thừa ở cuối tấm.
- Kết luận chỗ thua chủ yếu nằm ở mật độ khối hay ở phần thừa cuối tấm.
- Ghi kết quả vào `runs/ROUND5/DIAG.json`, kèm 5 dòng tóm tắt.

### 10.2 Chèn thêm bộ vào lỗ (5B)

- Chạy sau khi đã có layout n bộ hợp lệ, dùng phần thời gian còn lại; output n bộ đã được ghi atomic trước đó.
- Thử đặt từng mảnh của bộ thứ n+1, từ mảnh lớn đến mảnh nhỏ, vào khoảng trống ở bất kỳ khối nào. Các mảnh cũ giữ cố định; dùng va chạm của jagua-rs và khe ≥ margin hiện hành.
- Được phép tách cục bộ trong một cửa sổ quanh mảnh mới, miễn các mảnh cũ vẫn hợp lệ.
- Chỉ nhận khi đặt đủ cả bộ. Nhận được thì thử tiếp n+2.
- Test bắt buộc:
  - output qua checker;
  - không mảnh nào ra ngoài tấm;
  - kiểm lại sau khi đọc lại JSON;
  - hết giờ thì vẫn còn layout n bộ.

### 10.3 Khối đặc hơn (5C)

- Thử khối gồm k bộ xếp chung (k = 1..4) và dồn nén lâu hơn trong khối. Với mỗi ca, chọn k theo diện tích và theo thời gian còn lại.
- Thử thêm vài chiều rộng dải cho khối, rồi chọn theo số bộ cuối cùng.
- Đây là ý tưởng tự viết lại; không chép code hay bảng hằng số của minh.

### 10.4 Quy trình đo cho mỗi thành phần 5B, 5C

- DEV40 1 lượt. Nếu qua cổng A/A của Vòng 4 (tổng Δ > 8,33, thua tối đa ≤ 2) thì chạy VAL49 1 lần.
- Qua VAL thì gộp thành phần đó vào stack.
- Với mỗi stack mới qua VAL: chạy 33 ca tham chiếu so với minh:3 và BTC790, mỗi stack một lần.
- Thành phần trượt DEV40 được sửa lỗi cài đặt tối đa 1 lần, rồi mới bỏ.
- Mỗi khi xong một thành phần, thêm 3–5 dòng vào `docs/khanh/CODEX_E2E_ROUND5_REPORT.md` và push.

### 10.5 Mục tiêu dừng

Dừng khi có một stack đạt đủ ba điều:

- 33 ca tham chiếu: tổng số bộ ≥ minh:3;
- BTC790: không giảm so với control90, thua tối đa mỗi ca ≤ 2;
- 100% output hợp lệ, margin ≥ 1,0001, wall ≤ 110 s.

Đạt mục tiêu thì báo cáo và dừng. Không đổi mặc định, không mở locked, không tạo repo public; ba việc này để anh Khánh quyết.
