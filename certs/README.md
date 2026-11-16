# Thư mục chứng chỉ phòng lab

Được sinh bởi `tools/gen_certs.py` (chạy tự động trong `setup.bat`). **Không commit** khóa riêng và chứng chỉ (mỗi máy tự sinh).

- `ca.crt` / `ca.key` — CA tự ký của phòng lab (cài `ca.crt` vào "Trusted Root" nếu muốn trình duyệt hết cảnh báo; xem README gốc).
- `server.crt` / `server.key` — chứng chỉ máy chủ, SAN gồm `localhost`, `127.0.0.1` và IP LAN.
- `server_pin.txt` — SHA-256 của khóa công khai máy chủ (SPKI). Agent ghim giá trị này (F5.3).
