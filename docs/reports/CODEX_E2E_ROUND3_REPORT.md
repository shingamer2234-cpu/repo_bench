# Vòng 3 — kết thúc sau DEV theo chỉ đạo mới

Chỉ chạy V3a+V3b trên DEV40, seed42,3CPU,hard120s,checker vàmargin≥1.0001 giữ nguyên. Vòng4 thay VAL/duyệt lớn V3.

| Bản | Bộ DEV40 |
|---|---:|
|default|950|
|control|992|
|v3|984|

- V3 so control: -8 bộ; BTC -1. So mặc định: +34; ca thua nhiều nhất 1 bộ.
- Fallback chạy ở 40 ca; budget thực nhỏ nhất 38.92362010100001s. Wall lớn nhất 93.71s.
- Cổng DEV: {'valid_margin': True, 'maxwall110': True, 'fallback35': True, 'worstloss_vs_default_le1': True, 'total_ge_control': False, 'BTC_gt_control': False}. Watchdog có thể dùng trong ablation V4: True.
- VAL: không chạy. Duyệt lớn: không chạy. Locked: chưa mở. Mặc định: giữ nguyên.
- Các ca thua mặc định (lý do chi tiết và số bộ từng nhánh trong runs/ROUND3/LOSSES.jsonl):
  - Chọn block vì số bộ hợp lệ lớn nhất: lt_rang_long_014(-1), set_000836(-1), set_000753(-1).
