"""Băm mật khẩu phụ huynh bằng Argon2id qua passlib (F5.1).

Argon2id là thuật toán thắng cuộc thi Password Hashing Competition: tốn bộ nhớ (memory-hard)
nên dò mật khẩu bằng GPU rất đắt. Muối ngẫu nhiên nằm sẵn trong chuỗi băm.
"""
from __future__ import annotations

from passlib.hash import argon2

MIN_PASSWORD_LENGTH = 10

# Tham số: 64 MiB bộ nhớ, 3 vòng, 4 luồng — theo khuyến nghị OWASP cho Argon2id.
_hasher = argon2.using(type="ID", memory_cost=65536, time_cost=3, parallelism=4)


def validate_password_policy(password: str) -> str | None:
    """Trả về thông báo lỗi tiếng Việt nếu mật khẩu không đạt, None nếu đạt."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Mật khẩu cần ít nhất {MIN_PASSWORD_LENGTH} ký tự."
    if len(password) > 256:
        return "Mật khẩu quá dài."
    return None


def hash_password(password: str) -> str:
    """Băm mật khẩu → chuỗi dạng $argon2id$v=19$m=65536,t=3,p=4$<muối>$<băm>."""
    return _hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Kiểm tra mật khẩu; luôn trả False thay vì ném lỗi với chuỗi băm hỏng."""
    try:
        return _hasher.verify(password, hashed)
    except (ValueError, TypeError):
        return False


# Bản băm giả để so sánh khi email không tồn tại → thời gian phản hồi giống nhau,
# kẻ tấn công không dò được email nào đã đăng ký.
DUMMY_HASH = hash_password("khong-ton-tai-0000")
