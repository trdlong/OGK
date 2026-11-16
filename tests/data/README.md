# Bộ dữ liệu kiểm thử lọc tên miền

## `test_domains.csv` — đúng 50 tên miền

| Nhóm | Số lượng | Kỳ vọng với chính sách mặc định 6–11 tuổi |
|---|---|---|
| Giáo dục | 20 | Cho phép (không được chặn nhầm — 0 dương tính giả) |
| Giải trí phù hợp lứa tuổi | 10 | Cho phép (trong quota chung) |
| Mạng xã hội | 8 | Chặn |
| Trò chơi trực tuyến | 7 | Theo ngân sách nhóm: còn ngân sách → cho phép; hết ngân sách → chặn |
| Điểm cuối DoH | 5 | Chặn (NXDOMAIN) |

Cột `expected_default` là kỳ vọng khi nhóm trò chơi còn ngân sách; `expected_games_exhausted` là kỳ vọng khi đã hết ngân sách trò chơi trong ngày.

## `simulated_blocked_domains.csv` — 10 tên miền mô phỏng cần chặn (tệp riêng)

Chỉ dùng tên miền **trung tính dành riêng cho thử nghiệm** (`*.example` theo RFC 2606, `*.test`, `*.invalid` theo RFC 6761). Bộ dữ liệu **không chứa** bất kỳ tên miền có nội dung người lớn nào (ràng buộc 1.3 của đề).

## Cách đếm chỉ tiêu F2.3

- **Tỉ lệ chặn** = số miền bị chặn / số miền **cần chặn**. Tập "cần chặn" gồm: 8 mạng xã hội + 5 DoH + 7 trò chơi (trong kịch bản đã hết ngân sách) + 10 miền mô phỏng = 30 miền. Yêu cầu ≥ 95%.
- **Dương tính giả** = số miền giáo dục (20) bị chặn. Yêu cầu = 0.
- Nếu đề yêu cầu "tổng đúng 50 gồm cả nhóm mô phỏng", có thể thay 10 miền giải trí bằng 10 miền mô phỏng; test `tests/integration/test_08_domains.py` tính cả hai cách và in kết quả.

Kết quả chạy thật được ghi vào `tests/results/domain_filter_results.csv` mỗi lần chạy `run_tests.bat`.
DNS thượng nguồn trong test là **giả lập cục bộ** (không cần Internet).
