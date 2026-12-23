# Phát lại từ cùng trạng thái C2

150 ca confirm150 đã xem, tổng sau C2 là 2742 bộ. Mỗi ca chỉ chạy C1 và C2 một lần. Mỗi nhánh thử thêm đúng một bộ. Bốn phương án và một lượt lặp A/A dùng chung trạng thái, 3 CPU, seed gốc 42 và seed nén 542. Mỗi nhánh đứng ở từng vị trí 30 lần.

P chọn dải gốc, D xét thêm các cách ghép từ tập khối đã lưu. V là I1d, E dành một phần thời gian cho nén chính xác khi đủ điều kiện. PV2 lặp lại PV. Mỗi nhánh giữ luật thoát sớm khi dư hơn 1%.

| Bản | Tổng bộ | Tăng từ C2 | Ca gọi nén | Hợp lệ | C3 TB khi gọi (s) | Tổng TB (s) | Max (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| PV | 2747 | +5 | 27 | 150/150 | 40.51 | 67.90 | 101.79 |
| DV | 2747 | +5 | 28 | 150/150 | 40.54 | 68.17 | 101.73 |
| PE | 2746 | +4 | 27 | 150/150 | 34.13 | 66.75 | 100.70 |
| DE | 2746 | +4 | 28 | 150/150 | 34.91 | 67.12 | 100.72 |
| PV2 | 2745 | +3 | 27 | 150/150 | 40.48 | 67.89 | 101.81 |

Checker 750/750, margin ≥1,0001 mm 750/750, lỗi tiến trình 0, vượt 120s 0. Mã băm và ngân sách khớp ở 150/150 ca.

## Kết luận

Giữ cách chọn dải gốc và nén I1d làm đối chứng. Chưa có bằng chứng tăng số bộ từ việc thay dải hay nén hai giai đoạn trên tập này.

* Dải đa dạng ngắn hơn trung bình 3,898 mm trên 28 ca thay đổi, trung vị 1,804 mm. Mọi ca trong nhóm này đều hòa số bộ khi so cùng cách nén. Chỉ 7 ca có dải khác nhau và cả hai đều thực sự nén. Ca 000718 giảm độ dư từ 1,0203% xuống 0,988%, đủ mở C3 nhưng chưa thêm bộ.
* Hai chênh lệch giữa PE và DE nằm ở 000732 và 000740. Mã băm dải P và D giống nhau ở mỗi ca. Không thể tính hai chênh lệch này là tác động của chọn dải.
* Giai đoạn nén chính xác thêm được bộ ở 2 trong 38 lần kích hoạt, gồm PE ở 000740 và DE ở 000732. Nén hai giai đoạn giảm tổng một bộ so với lượt I1d đầu trên từng loại dải. Chênh lệch này nhỏ hơn mức lệch hai bộ của hai lần I1d trên cùng trạng thái.
* Hai lượt đối chứng khác nhau ở 000558 và 000740. Việc cố định seed, dải và hạn thời gian chưa bảo đảm tái lập tuyệt đối. Chưa đủ dữ liệu để kết luận nguyên nhân dao động.
* Không dùng số tổng này để so trực tiếp với benchmark E2E trước đó. Thí nghiệm chỉ xét n+1, dùng lại trạng thái và tính cả chi phí chuẩn bị hai dải vào phần chung. Không chạy lại phần khóa.

## Chênh lệch theo cặp

| Phép so | Δ bộ | CI 95% | Thắng/hòa/thua |
|---|---:|---|---|
| DV − PV | +0 | [0, 0] | 0/150/0 |
| DE − PE | +0 | [-3, 3] | 1/148/1 |
| PE − PV | -1 | [-3, 0] | 0/149/1 |
| DE − DV | -1 | [-5, 2] | 1/147/2 |
| DE − PV | -1 | [-5, 2] | 1/147/2 |
| PV2 − PV | -2 | [-5, 0] | 0/148/2 |

Bootstrap ghép cặp 10.000 lần theo ID, seed 0. Chỉ coi là có bằng chứng tăng bộ khi cận dưới dương. Đây là thử nghiệm trên dữ liệu đã xem, chưa hiệu chỉnh nhiều phép so.

## Dải và thời gian

- D thay đổi dải ở 28 ca, ghi nhận chọn dải mới ở 28 ca. Thời gian chọn trung bình P 0.234s, D 0.699s.
- PV · 7 ca nén trong nhóm thay dải, thêm 2 bộ trong nhóm này. Số ca gọi Sparrow hai lần trên toàn tập là 0.
- DV · 8 ca nén trong nhóm thay dải, thêm 2 bộ trong nhóm này. Số ca gọi Sparrow hai lần trên toàn tập là 0.
- PE · 7 ca nén trong nhóm thay dải, thêm 1 bộ trong nhóm này. Số ca gọi Sparrow hai lần trên toàn tập là 18.
- DE · 8 ca nén trong nhóm thay dải, thêm 1 bộ trong nhóm này. Số ca gọi Sparrow hai lần trên toàn tập là 20.
- Thời gian cấp C3 từ 40.398 đến 44.560s, trung vị 42.953s. Trừ cả chi phí chuẩn bị hai dải khỏi mốc 103s để giữ cùng ngân sách. Thời gian tổng gồm phần chung và một nhánh phát lại, không cộng 5 lượt vào cùng một nghiệm.
- Thí nghiệm giữ nguyên seed 542 cả ở giai đoạn hai của E. Bản gốc E cộng thêm 1.000. Không thay đổi solver mặc định.

## Các ca tăng bộ sau C2

| Ca | C2 | PV | DV | PE | DE | PV2 | Đổi dải |
|---|---:|---:|---:|---:|---:|---:|---|
| set_000412 | 20 | 21 | 21 | 21 | 21 | 21 | Có |
| set_000558 | 21 | 22 | 22 | 21 | 21 | 21 | Có |
| set_000642 | 16 | 17 | 17 | 17 | 17 | 17 | Không |
| set_000732 | 19 | 19 | 19 | 19 | 20 | 19 | Không |
| set_000740 | 26 | 27 | 27 | 27 | 26 | 26 | Không |
| set_000746 | 29 | 30 | 30 | 30 | 30 | 30 | Không |

## Nguồn

Mốc c3432ad và gói 1969a37c159f25561dfa3f42391b9d51beaa437a. Mỗi job chỉ giải nén đúng một input. Chỉ trả rows.jsonl, không đăng trạng thái hay bố cục.

- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49783862631)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49783860917)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49783861202)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49783863127)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49783862055)
- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49783513272)
- Gemini A (`A/report.md`) · 64a6c98d-e1eb-4a92-b203-c8f86cf78570
- Gemini S (`S/report.md`) · 2d35a038-3950-49c2-ab71-62951ceae4c9
- Gemini Z (`Z/report.md`) · ca49e39b-9cdb-478c-90aa-d97194d98f0c

SHA-256 rows.jsonl · 5be66231c609af1d9530760426bafd04d37e754b2579ff05a572108b482ee519

## Phân nhóm theo dải và điều kiện nén

| Nhóm | Ca | PV +1 | DV +1 | PE +1 | DE +1 | PV2 +1 |
|---|---:|---:|---:|---:|---:|---:|
| Cả hai gọi nén | 27 | 5 | 5 | 4 | 4 | 3 |
| Chỉ D gọi nén | 1 | 0 | 0 | 0 | 0 | 0 |
| Chỉ P gọi nén | 0 | 0 | 0 | 0 | 0 | 0 |
| Cả hai bỏ qua | 122 | 0 | 0 | 0 | 0 | 0 |
| Dải khác nhau | 28 | 2 | 2 | 1 | 1 | 1 |
| Dải khác và cả hai nén | 7 | 2 | 2 | 1 | 1 | 1 |
| Dải giống nhau, có nén | 20 | 3 | 3 | 3 | 3 | 2 |

Bốn dòng đầu chia hết 150 ca. Ba dòng sau dùng để kiểm tra lại, có giao với các dòng trước.
- PE · 27 ca nén, thêm bộ ở giai đoạn đầu 3 ca, giai đoạn chính xác 1 ca. Số ca dừng sau giai đoạn đầu do độ dư còn cao là 6.
- DE · 28 ca nén, thêm bộ ở giai đoạn đầu 3 ca, giai đoạn chính xác 1 ca. Số ca dừng sau giai đoạn đầu do độ dư còn cao là 5.

Các ca nhánh D gọi nén còn P bỏ qua · set_000718.
Các ca khác kết quả giữa hai lượt PV · set_000558, set_000740.

Thư mục frozen giữ đúng các mô-đun đã đóng gói. Sau thời điểm đóng gói, Gemini có chỉnh cách trình bày và rút gọn điều kiện tương đương trong hai tệp nháp. Các repo dùng cùng gói đã đóng băng.
