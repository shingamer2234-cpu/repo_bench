# Bộ dữ liệu Vòng Chung kết – IT Hackathon 2026

Thư mục gồm 11 bộ dữ liệu, được chuyển từ rập may thực tế sang JSON. Mỗi file là một mã hàng, gồm khổ vải, số lượng đặt theo cỡ và hình dạng các chi tiết cần cắt.

## Cấu trúc file

| Trường | Ý nghĩa |
|---|---|
| `W` | Khổ vải (mm) |
| `order` | Số sản phẩm cần cắt của mỗi cỡ |
| `pieces` | Danh sách chi tiết, mỗi chi tiết ở mỗi cỡ là một mục |
| `id` | Tên chi tiết |
| `size` | Cỡ của chi tiết |
| `quantity` | Số miếng của chi tiết đó trong một sản phẩm |
| `vertices` | Các đỉnh `[x, y]` của đa giác (mm), đỉnh cuối nối về đỉnh đầu |

Chi tiết có đuôi `-DX` là bản đối xứng (trái/phải) của chi tiết cùng tên, ví dụ `BK20` và `BK20-DX`. Hai bản là hai mục riêng.

## Danh sách

| File | Khổ vải (mm) | Số chi tiết mỗi cỡ | Số lượng đặt S / M / L / XL |
|---|---|---|---|
| `228.json` | 1500 | 16 | 245 / 245 / 190 / 130 |
| `232161.json` | 1500 | 12 | 485 / 385 / 265 / 195 |
| `282626.json` | 1500 | 17 | 190 / 190 / 150 / 105 |
| `44720.json` | 1500 | 18 | 160 / 160 / 125 / 85 |
| `54304.json` | 1500 | 18 | 340 / 300 / 215 / 150 |
| `9968.json` | 1390 | 19 | 190 / 240 / 240 / 190 |
| `IN51.json` | 1500 | 23 | 170 / 170 / 135 / 95 |
| `PPJ-QJM-002-100CT.json` | 1500 | 13 | 240 / 290 / 240 / 195 |
| `V3207-BLUE.json` | 1500 | 18 | 200 / 280 / 320 / 280 |
| `Z80252.json` | 1500 | 21 | 370 / 370 / 290 / 200 |
| `dev3-105-pcs.json` | 1500 | 4 | chỉ có cỡ M: 105 |

