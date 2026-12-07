# Hướng dẫn cài đặt GuardAgent dưới dạng Windows Service (Windows 10/11 x64)

## 1. Kiến trúc phân tách đặc quyền (F5.7)
- **Tài khoản của trẻ**: Tài khoản Windows **Standard User** (không thuộc nhóm `Administrators`).
- **OpenGuardKidsService**: Chạy dưới `LocalSystem` tại `%ProgramFiles%\OpenGuardKids`, thư mục dữ liệu `%ProgramData%\OpenGuardKids` áp ACL chỉ cho `SYSTEM` và `Administrators` ghi.
- **Tray Companion UI**: Chạy trong phiên người dùng đang đăng nhập, luôn hiển thị biểu tượng ở khay hệ thống (NT1 & F5.9).

## 2. Cài đặt tự động (1 bước)
Mở Command Prompt bằng **Run as Administrator** tại thư mục gốc `GeminiWork` và chạy:
```bat
install_service.bat
```
Script sẽ:
1. Tạo môi trường ảo Python sạch tại `%ProgramFiles%\OpenGuardKids\.venv`.
2. Gán ACL bảo vệ cho `%ProgramFiles%\OpenGuardKids` và `%ProgramData%\OpenGuardKids`.
3. Ghép đôi bằng mã 8 ký tự một lần (nếu nhập ngay) kèm ghim chứng chỉ SPKI SHA-256.
4. Đăng ký dịch vụ `OpenGuardKidsService` với cấu hình Recovery (`restart/10000/30000/60000`).
5. Cấu hình DNS cục bộ `127.0.0.1` + chặn DoT (853) + tắt DoH trình duyệt.

## 3. Gỡ cài đặt hợp pháp (F4.5)
Chạy `uninstall_service.bat` bằng quyền Administrator — hệ thống yêu cầu xác thực mật khẩu phụ huynh (kiểm tra trực tuyến trên server hoặc ngoại tuyến với Argon2id verifier), sau đó khôi phục hoàn toàn DNS (giữ nguyên DHCP nếu trước đó là DHCP), gỡ chính sách trình duyệt và xóa sạch dịch vụ.
