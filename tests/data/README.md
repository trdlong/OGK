# Bộ dữ liệu kiểm thử lọc tên miền

## `test_domains.csv` (50 tên miền)

| Nhóm | Số lượng | Kỳ vọng với chính sách mặc định 6–11 tuổi |
| --- | --- | --- |
| Giáo dục | 20 | Cho phép (0 dương tính giả) |
| Giải trí phù hợp lứa tuổi | 10 | Cho phép trong hạn mức chung |
| Mạng xã hội | 8 | Chặn |
| Trò chơi trực tuyến | 7 | Cho phép khi còn ngân sách nhóm, chặn khi hết ngân sách |
| Điểm cuối DoH | 5 | Chặn (trả NXDOMAIN) |

Cột `expected_default` ghi kết quả kỳ vọng khi nhóm trò chơi còn ngân sách, còn `expected_games_exhausted` ghi kết quả kỳ vọng khi ngân sách trò chơi trong ngày đã hết.

## `simulated_blocked_domains.csv` (10 tên miền mô phỏng cần chặn)

Tệp tách riêng này chỉ dùng các tên miền trung tính dành cho thử nghiệm (`*.example` theo RFC 2606; `*.test` và `*.invalid` theo RFC 6761) và không chứa bất kỳ tên miền người lớn nào (ràng buộc C4).

## Cách tính chỉ tiêu F2.3

- Tỉ lệ chặn bằng số tên miền bị chặn chia cho tổng số tên miền cần chặn (gồm 8 mạng xã hội, 5 điểm cuối DoH, 7 trò chơi khi hết ngân sách và 10 miền mô phỏng, tổng cộng 30 miền); yêu cầu tối thiểu 95%.
- Dương tính giả giáo dục là số miền giáo dục bị chặn nhầm trên tổng 20 miền; yêu cầu bằng 0.
- Bài thử `tests/integration/test_08_domains.py` cũng tính thêm trường hợp thay 10 miền giải trí bằng 10 miền mô phỏng để có đúng 50 miền gộp chung.

Kết quả chạy thực tế được lưu vào `tests/results/domain_filter_results.csv` sau mỗi lần chạy `run_tests.bat`. Quá trình kiểm thử dùng DNS thượng nguồn giả lập cục bộ, không cần kết nối Internet.
