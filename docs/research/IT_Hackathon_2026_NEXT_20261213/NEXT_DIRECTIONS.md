# Hướng cải tiến engine tiếp theo (13/12/2026)

Tài liệu giao việc cho Codex hoặc người trong nhóm. Viết sau khi so trực tiếp với minhkoytech v11 trên cùng máy.
Chưa có dòng code nào của các hướng dưới đây. Làm theo thứ tự mục 3, vì mỗi bước cần kết quả của bước trước.

## 1. Hiện trạng

### Số đo trên cùng máy

GitHub Actions, 3 CPU, cùng checker, 40 ca BTC: 20 ca `set_000000…950` bước 50, và 20 ca `set_000025…975`.

| Bản | Tổng bộ | Dùng vải TB | Thắng/hòa/thua so với v11 |
|---|---:|---:|---|
| Mặc định `FINAL_20261213/solve.py` (PackingSolver, góc `hybrid`, khe 1,02) | 782 | 80,57% | 0/19/21 |
| Sparrow xếp khối `sblocks:0.9:96:0.002` (`benchpub/lib/m_arch/sblocks.py`) | 788 | 81,19% | 0/24/16 |
| minhkoytech v11 | **805** | **82,73%** | |

Kết quả từng ca: `docs/khanh/so-voi-minhkoytech-40ca.jsonl` trong repo Vinh (commit d942f08).

Đọc ra:
- Họ hơn do thuật, không do máy: chạy 3 CPU họ vẫn sát số tự báo.
- Họ cũng dùng khe 1,02 mm, nên khe an toàn không phải lý do mình thua.

### Vì sao mình kém

1. **Bước nén để thêm bộ thứ n+1 gần như không chạy.**
   - Ở 27/40 ca, `grow` rỗng: xếp khối dùng hết 90% ngân sách.
   - Ở 13 ca còn lại, bước này chỉ có 2–5 s, trong khi cần rút 100–175 mm.
   - Họ dành khoảng 35 s trở lên cho bước này và nén ở nhiều vùng song song.
2. **Khối xếp tuần tự.**
   - Mình: k = 1..4 bộ, khối tới 96 mảnh, cả 3 luồng dồn cho một khối.
   - Họ: khối khoảng 30 mảnh, nhiều cỡ chạy song song, mỗi lượt Sparrow 1–2 luồng.
3. **Sparrow để mặc định, không có SIMD.**
   - Họ dùng bản SIMD, thử được nhiều hơn khoảng 1,7 lần mỗi giây.
   - Họ đặt `expl-patience` thấp: lượt chạy khoảng 60 s nên phải bỏ độ dài sớm thì mới đảo được bố cục.
   - Họ chỉnh khoảng 30 hằng số qua hồi quy, khối ngắn hơn 0,45%.

### Bản của mình tương ứng với bản nào của họ

Bản xếp khối của mình hiện bằng v6/v7 của họ (390 bộ trên 20 ca chính). Các bản sau của họ:

| Bản của họ | Thêm gì | Số bộ |
|---|---|---:|
| v8 | Nhắm thẳng n+1, trượt khối | 393 |
| v9 | Nén nhiều vùng | 397 |
| v10/v11 | SIMD và hằng số | 397, +6 bộ trên ca lạ |

### Vải đang mất ở đâu

Theo phân tích của họ, đo trên v8:

| Phần | % vải |
|---|---:|
| Khe giữa các mảnh cong trong khối | **14,1%** |
| Làm tròn xuống số bộ nguyên | 1,9% |
| Khe 1 mm bắt buộc | 1,4% |
| Mối nối giữa các khối | ~0% |

Họ ước tính trần của khung này khoảng 399 bộ (83,7%) trên 20 ca chính.

**Hệ quả:** muốn vượt rõ thì phải làm khối dày hơn, tức là giảm phần 14,1%. Các bước 3.1–3.3 chỉ giúp đuổi kịp, các hướng 3.4–3.5 mới có cửa vượt.

## 2. Ràng buộc bắt buộc

### Bản quyền và luật thi

- Repo minhkoytech **không có LICENSE**.
  - Không chép code, patch hay hằng số dạng bảng của họ. Chỉ được lấy ý tưởng.
  - Mọi thứ viết trên Sparrow gốc (JeroenGar, MIT, commit 6186a79) và jagua-rs (MPL-2.0).
- Điều 9: code viết trước 26/12 chỉ dùng được ở chung kết nếu đã public trước ngày đó và có khai báo, và phần đó không được tính điểm sáng tạo. Ghi rõ nguồn gốc từng phần trong `NOTICE`.

### Máy chạy

- Không chạy solver nặng trên laptop.
- Bench trên GitHub Actions qua `lenamkhanhh/geo-sweeps`, `KenGieth/geo-sweeps`, `wibulord2k7/geo-sweeps`.
- Không dùng các tài khoản phụ tạo ngày 13/12.

### Dữ liệu

- Chỉ tinh chỉnh trên dev/val của bộ MVP (`IT_Hackathon_2026_DATASET_20261213`).
- Không nhìn `test_locked` khi chỉnh.
- 20 ca chính của minhkoytech đã bị cả hai bên dùng để chỉnh, nên chỉ dùng để tham chiếu.

### Đầu ra

Đầu ra phải qua checker của mình và giữ quy trình hiện có:
- `margin_audit` ≥ 1,0001 mm
- `micro_jitter`
- fallback về bản mặc định nếu có lỗi

## 3. Các bước

Mỗi bước ghi: cơ chế, lý do, rủi ro, cách kiểm, chi phí.

### 3.1 Chia lại thời gian và nén n+1 thật sự

Rẻ, chắc ăn, làm trước.

**Cơ chế**
- Ngân sách 105 s chia làm ba phần:
  - Khoảng 50–55% cho xếp khối.
  - Khoảng 35–40% cho bước nén n+1.
  - Phần còn lại để kiểm và ghi.
- Sau khi ghép, luôn dựng dải n+1 bộ ngắn nhất bằng `compose_exact`, trượt khối sát nhau, rồi chạy Sparrow có `SPARROW_TARGET_WIDTH = L` trên dải đó.
- Thêm điều kiện dừng sớm: nếu dải n+1 dài hơn L quá ngưỡng (ví dụ > 4%), bỏ n+1 và dùng thời gian để làm khối dày hơn.

**Lý do:** bước này hiện gần như bỏ trống. Ở bản của họ, riêng v8 và v9 đã thêm 7 bộ trên 20 ca.

**Rủi ro:** bớt thời gian xếp khối làm khối thưa hơn. Phải đo cả hai chiều.

**Kiểm**
- Log mỗi ca ghi `grow` khác rỗng, số giây thực có cho bước nén, độ dư (mm) trước và sau nén.
- Đạt khi ở ≥ 90% ca bước nén chạy ≥ 25 s.

**Chi phí:** khoảng nửa ngày.

### 3.2 Sparrow SIMD và chạy nhiều cỡ khối song song

**Cơ chế**
- Build Sparrow gốc với feature `simd`, `RUSTC_BOOTSTRAP=1`, `-C target-cpu=x86-64-v3`. Giữ bản thường làm dự phòng khi CPU không có AVX2. Cách build có sẵn trong Sparrow gốc.
- Xếp các cỡ khối khoảng 24–40 mảnh song song: mỗi cỡ một tiến trình 1 luồng, thay vì lần lượt với 3 luồng.
- Bỏ giới hạn tối đa 4 giá trị k.

**Lý do:** cùng thời gian mà thử được nhiều hơn và đa dạng hơn. Khối khoảng 30 mảnh là điểm họ thấy tốt nhất. Khối 40–55 mảnh không lợi hơn.

**Rủi ro**
- Máy chấm có thể không có AVX2: phải kiểm `/proc/cpuinfo` lúc chạy.
- Chạy song song làm tăng RAM.

**Kiểm:** độ dài khối (mm mỗi bộ) giảm so với bản tuần tự trên cùng khối. Đo bằng độ dày liên tục, không bằng số bộ.

**Chi phí:** khoảng nửa ngày.

### 3.3 Tự chỉnh tham số Sparrow cho lượt chạy khoảng 60 s

**Cơ chế**
- Thêm cờ dòng lệnh cho các hằng số trong `src/config` của Sparrow gốc. Đây là patch tự viết.
- Dò ngẫu nhiên khoảng 20–30 hằng số. Mỗi lượt lấy 1 ca dev và 1 cỡ khối, chạy 5 cài đặt song song, đo độ dài khối.
- Hồi quy tuyến tính để ra tác dụng của từng hằng số.
- Ưu tiên dò:
  - kiên nhẫn khám phá (patience)
  - bước rút độ dài
  - `eps` chồng lấn
  - số hình tròn xấp xỉ mỗi mảnh (poles)
  - số mẫu đặt thử
  - lịch phạt va chạm (GLS)

**Lý do:** mặc định của Sparrow được chỉnh cho lượt chạy 20 phút. Với lượt khoảng 60 s, gần như không có lần đảo bố cục nào.

**Rủi ro:** overfit theo cỡ mảnh. Phải chia nhóm theo cỡ mảnh và kiểm trên val.

**Kiểm:** so trực tiếp bộ hằng số đã ghép với mặc định trên ≥ 300 cặp (khối, seed) của val. Giữ khi khoảng tin cậy không chứa 0.

**Chi phí:** khoảng 1 ngày, chủ yếu là thời gian chạy trên Actions.

> Làm xong 3.1–3.3 thì kỳ vọng ngang v11 (khoảng 396–397 trên 20 ca chính). Chưa vượt.

### 3.4 Ghép cặp hoặc cụm mảnh trước khi xếp

Hướng có cửa vượt. Họ chưa thử.

**Cơ chế**
1. Với mỗi cặp loại mảnh (gồm cả cặp cùng loại, xoay 0/180 và góc MRR), tính NFP hoặc quét vị trí để tìm cách đặt hai mảnh sát nhau có diện tích bao lồi hoặc bao chữ nhật nhỏ nhất.
2. Chấm điểm bằng `diện tích hai mảnh / diện tích bao`.
3. Giữ các cặp có điểm vượt ngưỡng, ví dụ ≥ 0,85, và cao hơn hẳn khi để rời.
4. Ghép cặp tham lam hoặc bằng matching sao cho mỗi bộ vẫn đủ mảnh. Phần lẻ giữ nguyên là mảnh rời.
5. Đưa siêu mảnh (đa giác hợp của hai mảnh, khe nội bộ ≥ 1,02) vào Sparrow như một mảnh.
6. Sau khi xếp xong, tách siêu mảnh ra và cho Sparrow nén thêm một lượt ngắn với mảnh rời để sửa chỗ ghép chưa tối ưu.

**Lý do**
- Khe giữa mảnh cong (14,1%) phần lớn nằm giữa các cặp mảnh đứng cạnh nhau.
- Cặp khớp sẵn giảm số mảnh khoảng 40–50%, nên Sparrow tìm nhanh hơn trên khối lớn.
- Đây là kỹ thuật ghép cặp (pairwise clustering) đã có trong tài liệu nesting.

**Rủi ro**
- Siêu mảnh cứng làm mất tự do xếp, có thể thưa hơn với bộ có nhiều mảnh nhỏ. Cần ngưỡng điểm và cho phép chọn bản có ghép hoặc không ghép theo từng ca.
- Phải kiểm khe 1 mm bên trong siêu mảnh.

**Kiểm**
- So độ dài khối có ghép và không ghép trên cùng khối và seed của dev.
- Xem phân bố lợi theo nhóm: số loại mảnh, độ lồi, mảnh tròn.

**Chi phí:** khoảng 1,5–2 ngày.

### 3.5 Phá rồi xếp lại theo vùng thưa nhất (LNS)

Mở rộng ý nén nhiều vùng của họ.

**Cơ chế**
1. Trên dải n+1, chia thành các ô theo trục x và đo mật độ từng ô bằng diện tích mảnh trên diện tích ô.
2. Mỗi lượt chọn vùng thưa nhất (cửa sổ rộng khoảng 600–1200 mm, có thể chồng lên vùng trước), gỡ mảnh trong vùng, rồi cho Sparrow xếp lại trong vùng đó với biên cố định là các mảnh xung quanh.
3. Chạy song song vài vùng không chồng nhau, mỗi vùng 1 luồng.
4. Sau mỗi lượt, kéo các vùng sát lại để dải ngắn đi.
5. Lặp đến hết giờ hoặc đến khi dải ≤ L.

**Lý do**
- Vùng của họ cố định. Chọn vùng theo mật độ thì dồn công vào đúng chỗ thưa.
- Vùng ngắn giúp Sparrow hội tụ nhanh hơn nhiều so với nén cả dải.

**Rủi ro**
- Cần cơ chế giữ biên. Sparrow gốc không có sẵn, phải patch hoặc giả lập bằng mảnh cố định (fixed items).
- Họ báo nén bằng nhiều lượt song song không lợi hơn một lượt nhiều luồng, nên phải so trực tiếp với 3.1.

**Kiểm:** số mm rút được mỗi giây trên các dải n+1 đã lưu từ dev, so với 3.1.

**Chi phí:** khoảng 1,5 ngày.

### 3.6 Không làm ngay

**Khối lặp tuần hoàn (mép trái nối mép phải)**
- Hợp với đề vì các bộ giống hệt nhau.
- Họ đã thử "khối tuần hoàn" và không lợi. Chỉ làm nếu 3.4 và 3.5 xong mà còn thời gian.

**Học máy chọn tham số theo ca** (cỡ khối, chia thời gian, có ghép cặp hay không)
- Họ dùng XGBoost và chỉ thêm 1 bộ.
- Đưa vào proposal như phần học, làm sau cùng, dữ liệu lấy từ log của 3.1–3.5.

## 4. Cổng chấp nhận cho mọi bước

1. Dev: so cặp với bản trước trên cùng runner. Đo bằng số bộ và vải thừa. Với khối, đo thêm mm mỗi bộ.
2. Val: khoảng tin cậy bootstrap theo ca không chứa 0, và không có ca thua quá 1 bộ.
3. Thời gian lớn nhất ≤ 110 s. 100% đầu ra hợp lệ qua checker. `margin_audit` ≥ 1,0001.
4. Chỉ thay mặc định sau khi qua holdout 100 ca và đủ 1.000 ca BTC.
5. Mỗi đợt bench ghi báo cáo ngắn vào `docs/khanh/` ở repo Vinh.

## 5. Tóm tắt cho proposal

- Khung: xếp theo khối, ghép khối bằng quy hoạch động, nén dải để thêm bộ.
- Đóng góp riêng của nhóm:
  - ghép cặp mảnh bằng NFP để giảm khe trong khối (3.4)
  - phá rồi xếp lại theo vùng thưa nhất (3.5)
  - chia thời gian thích ứng (3.1)
  - tự chỉnh tham số Sparrow cho ngân sách 120 s (3.3)
- Bằng chứng: bench cặp trên cùng máy, có holdout và tập test khóa, cổng ở mục 4.
