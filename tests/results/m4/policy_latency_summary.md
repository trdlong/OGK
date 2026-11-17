# M4 — Độ trễ áp chính sách và lệnh khẩn

Điều kiện đo: 2026-11-17 02:24 · Windows-11-10.0.26100-SP0 · AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD · 15.3 GiB RAM, 16 luồng CPU · Python 3.14.8 · chế độ dev (không phải service)

Server và agent chạy trên cùng một máy (localhost) — chưa gồm độ trễ mạng LAN/Internet thật. Thời gian gồm cả bước agent hỏi API cục bộ mỗi 20 ms (sai số đo ≤ 20 ms).

| Loại | Yêu cầu | Số mẫu | Quá hạn | TB (ms) | p50 (ms) | p95 (ms) | Max (ms) |
|---|---|---|---|---|---|---|---|
| Áp chính sách mới | ≤ 60 s | 30 | 0 | 62.35 | 71.15 | 81.02 | 121.52 |
| Lệnh Khóa ngay | < 5 s | 30 | 0 | 24.32 | 30.13 | 32.45 | 35.06 |
| Lệnh Mở khóa | < 5 s | 30 | 0 | 24.73 | 30.24 | 31.49 | 31.70 |
