# M4 — Độ trễ áp chính sách và lệnh khẩn giữa hai máy

Điều kiện đo: 2026-12-23 13:51 · máy ảo Hyper-V Windows 11 (10.0.26100), 4 CPU ảo, 4.0 GiB RAM · Python 3.14.0 · chế độ service (LocalSystem) · tài khoản trẻ be-thu · OGK-Server trên laptop, nối qua mạng ảo Default Switch

Yêu cầu của phụ huynh được gửi từ chính máy ảo tới laptop để dùng chung một đồng hồ, nên số đo gồm cả chiều gửi yêu cầu lẫn chiều đẩy lệnh về.

| Loại | Yêu cầu | Số mẫu | Quá hạn | TB (ms) | p50 (ms) | p95 (ms) | Max (ms) |
|---|---|---|---|---|---|---|---|
| Áp chính sách mới | ≤ 60 s | 30 | 0 | 75.55 | 77.83 | 88.48 | 96.19 |
| Lệnh Khóa ngay | < 5 s | 30 | 0 | 80.18 | 79.66 | 87.64 | 177.15 |
| Lệnh Mở khóa | < 5 s | 30 | 0 | 75.95 | 77.66 | 89.18 | 89.68 |
