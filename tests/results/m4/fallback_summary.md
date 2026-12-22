# M4/M5 — Mất WebSocket và phục hồi sau mất mạng

Điều kiện đo: 2026-12-22 10:00 · Windows-11-10.0.26100-SP0 · AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD · 15.3 GiB RAM, 16 luồng CPU · Python 3.14.8 · chế độ dev (không phải service)

30 agent thật song song với một server, cùng một máy. Mất mạng 5–60 giây được tạo bằng cách ngắt bộ chuyển tiếp TCP riêng của từng agent; chưa thử rút cáp mạng thật.

| Đại lượng | Số mẫu | Quá hạn | TB (s) | p50 (s) | p95 (s) | Max (s) |
|---|---|---|---|---|---|---|
| Lệnh Khóa ngay khi mất WebSocket (đi qua heartbeat) | 30 | 0 | 27.70 | 27.10 | 52.83 | 60.12 |
| WebSocket nối lại sau khi có mạng | 30 | 0 | 9.04 | 5.20 | 25.11 | 27.32 |
| Heartbeat đầu tiên sau khi có mạng | 30 | 0 | 20.40 | 18.88 | 40.19 | 46.20 |
