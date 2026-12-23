# M4 — Độ trễ DNS qua dịch vụ OGKAgent cổng 53 (máy ảo)

Điều kiện đo: 2026-12-23 13:51 · máy ảo Hyper-V Windows 11 (10.0.26100), 4 CPU ảo, 4.0 GiB RAM · Python 3.14.0 · chế độ service (LocalSystem) · tài khoản trẻ be-thu · OGK-Server trên laptop, nối qua mạng ảo Default Switch

Mỗi tên miền được hỏi trước một lần để bộ nhớ đệm của DNS thượng nguồn đã có sẵn; chênh lệch còn lại là phần do agent thêm vào.

| Trường hợp | Số mẫu | Mất gói | TB (ms) | p50 (ms) | p95 (ms) | Max (ms) |
|---|---|---|---|---|---|---|
| Không qua agent (hỏi thẳng thượng nguồn 172.26.16.1) | 40 | 0 | 0.55 | 0.53 | 0.73 | 0.82 |
| Qua agent — lần đầu (cache của agent trống) | 40 | 0 | 2.61 | 2.66 | 3.58 | 3.82 |
| Qua agent — đã có trong cache | 40 | 0 | 2.37 | 1.72 | 6.18 | 9.42 |
| Qua agent — tên miền bị chặn | 40 | 0 | 0.89 | 0.56 | 2.28 | 3.52 |
