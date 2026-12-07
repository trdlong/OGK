# Khai báo Minh bạch việc Sử dụng Công cụ AI (AI Usage Disclosure)

Tài liệu này ghi nhận trung thực việc sử dụng trợ lý AI trong quá trình thiết kế, lập trình và kiểm thử dự án **OpenGuard Kids Studio v3** theo quy định liêm chính học thuật.

## 1. Phạm vi hỗ trợ của công cụ AI
- **Kiến trúc & Thiết kế giao diện**: Phác thảo cấu trúc hướng miền (`guardcore` / `guardagent`), bảng màu **Warm Ivory & Midnight Indigo**, hệ thống lưới Bento đáp ứng 3 kích thước màn hình (1280px, 768px, 360px) và thành phần biểu đồ SVG nội bộ không dùng CDN.
- **Triển khai mã nguồn & Bảo mật**: Hỗ trợ viết và rà soát các mô-đun mật mã (Ed25519, AES-256-GCM, Argon2id, SHA-256 Ledger, TOTP chống replay), Pure-ASGI middleware chống chunked DoS/CSRF, Windows Agent (DNS proxy, SafeSearch, đồng hồ đơn điệu, DPAPI Vault) và kịch bản triển khai Windows.
- **Kiểm thử tự động**: Xây dựng bộ kiểm thử đơn vị, kiểm thử tích hợp bảo mật (IDOR, lockout, replay, tamper detection, tuân thủ NT2/NT6/Danh mục Cấm) và kiểm thử E2E bằng Playwright trên HTTPS thực.

## 2. Kiểm chứng & Trách nhiệm
- Toàn bộ mã nguồn được biên dịch, chạy kiểm thử tự động (`pytest` + `tools/e2e_verify.py` trên HTTPS thực) và kiểm tra tuân thủ tự động (quét từ khóa bị cấm, kiểm tra 0 yêu cầu mạng ra bên ngoài, kiểm tra lược đồ 7 trường NT2).
- Mọi dữ liệu kiểm thử và dữ liệu demo đều được tạo mới hoàn toàn an toàn theo Phụ lục trang 12 của đặc tả (0 tên miền người lớn, chỉ dùng tên miền `.example` chuẩn RFC 2606 cho nhóm bị chặn mô phỏng).
