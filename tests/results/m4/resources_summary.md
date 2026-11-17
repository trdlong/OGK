# M4 — Tài nguyên của OGK-Agent

Điều kiện đo: 2026-11-17 02:26 · Windows-11-10.0.26100-SP0 · AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD · 15.3 GiB RAM, 16 luồng CPU · Python 3.14.8 · chế độ dev (không phải service)

CPU quy về phần trăm của toàn bộ CPU máy (100% = mọi luồng logic bận). RAM là RSS của tiến trình python chạy agent (chưa gồm Tray UI).

| Pha | Số mẫu | CPU TB (% máy) | CPU p95 (% máy) | CPU max (% máy) | RAM TB (MiB) | RAM max (MiB) |
|---|---|---|---|---|---|---|
| Rảnh | 40 | 0.04 | 0.19 | 0.19 | 54.98 | 55.16 |
| Cao điểm (~36 truy vấn DNS/giây) | 40 | 0.33 | 0.78 | 0.97 | 66.31 | 66.97 |
