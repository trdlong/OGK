# M4 — Độ trễ phân giải DNS

Điều kiện đo: 2026-11-17 02:18 · Windows-11-10.0.26100-SP0 · AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD · 15.3 GiB RAM, 16 luồng CPU · Python 3.14.8 · chế độ dev (không phải service)

Đo từ chính máy chạy agent; mạng gia đình/ký túc xá nên kết quả dao động theo thời điểm.

| Trường hợp | Số mẫu | Mất gói | TB (ms) | p50 (ms) | p95 (ms) | Max (ms) |
|---|---|---|---|---|---|---|
| Không agent (trực tiếp 1.1.1.1) | 40 | 0 | 44.66 | 33.24 | 37.50 | 462.53 |
| Có agent — lần đầu (cache trống) | 40 | 0 | 41.19 | 34.14 | 58.02 | 218.28 |
| Có agent — đã có trong cache | 40 | 0 | 0.43 | 0.38 | 0.71 | 1.08 |
| Có agent — tên miền bị chặn | 40 | 0 | 0.40 | 0.36 | 0.59 | 0.67 |
