# M4 — Tài nguyên của dịch vụ OGKAgent (máy ảo)

Điều kiện đo: 2026-12-23 13:51 · máy ảo Hyper-V Windows 11 (10.0.26100), 4 CPU ảo, 4.0 GiB RAM · Python 3.14.0 · chế độ service (LocalSystem) · tài khoản trẻ be-thu · OGK-Server trên laptop, nối qua mạng ảo Default Switch

CPU quy về phần trăm của toàn bộ CPU máy ảo. RAM là RSS của tiến trình dịch vụ (chưa gồm Tray UI).

| Pha | Số mẫu | CPU TB (% máy) | CPU p95 (% máy) | CPU max (% máy) | RAM TB (MiB) | RAM max (MiB) |
|---|---|---|---|---|---|---|
| Rảnh | 30 | 0.16 | 0.78 | 1.18 | 62.97 | 63.03 |
| Cao điểm (~12 truy vấn DNS/giây) | 30 | 0.52 | 1.55 | 1.55 | 63.31 | 63.38 |
