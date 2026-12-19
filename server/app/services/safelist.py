"""Danh sách miễn chặn vĩnh viễn (NT6 — an toàn ưu tiên tuyệt đối).

- Nằm trong MÃ NGUỒN (hằng số), được đưa vào chính sách và nằm dưới chữ ký Ed25519.
- Phụ huynh KHÔNG xóa được qua giao diện; chỉ THÊM được cổng thông tin trường học
  (`web.school_portals` trong chính sách).
- Agent có bản sao y hệt (agent/ogk_agent/core/policy.py) và luôn hợp nhất bản trong mã với bản
  trong chính sách, nên kể cả chính sách thiếu mục này thì agent vẫn không chặn.
- Test tests/unit/test_filtering.py::test_safelist_identical_on_server_and_agent kiểm hai bản giống nhau.

Ghi chú kiểm chứng: tên miền chính thức của Tổng đài quốc gia bảo vệ trẻ em 111 được ghi theo
hiểu biết hiện có là `tongdai111.vn` (đã kiểm chứng là website chính thức của Tổng đài 111 ngày 19/12/2026).
"""

SAFE_DOMAINS: tuple[str, ...] = (
    "tongdai111.vn",        # Tổng đài quốc gia bảo vệ trẻ em 111 (đã kiểm chứng 19/12/2026)
    "moet.gov.vn",          # Bộ Giáo dục và Đào tạo (cổng thông tin ngành giáo dục)
    "chinhphu.vn",          # Cổng thông tin điện tử Chính phủ (thông báo khẩn, thiên tai)
)

# Số khẩn cấp hiển thị trên màn hình khóa — khóa máy không bao giờ che các số này.
EMERGENCY_NUMBERS: tuple[tuple[str, str], ...] = (
    ("111", "Tổng đài bảo vệ trẻ em"),
    ("112", "Cứu nạn, cứu hộ"),
    ("113", "Công an"),
    ("114", "Cứu hỏa"),
    ("115", "Cấp cứu"),
)
