# Thư mục chứng chỉ phòng lab

Các chứng chỉ trong thư mục này do `tools/gen_certs.py` sinh tự động khi chạy `setup.bat`. Không commit khóa riêng và chứng chỉ lên kho mã vì mỗi máy cần tự sinh bộ riêng.

- `ca.crt`, `ca.key`: chứng chỉ CA tự ký dùng cho phòng lab (có thể cài `ca.crt` vào Trusted Root theo hướng dẫn ở `README.md` để trình duyệt không cảnh báo).
- `server.crt`, `server.key`: chứng chỉ máy chủ với SAN gồm `localhost`, `127.0.0.1` và địa chỉ IP LAN.
- `server_pin.txt`: mã băm SHA-256 khóa công khai máy chủ (SPKI) mà agent dùng để ghim chứng chỉ (F5.3).
