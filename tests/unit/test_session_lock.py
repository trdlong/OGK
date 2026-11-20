"""F1.3: nhận biết phiên Windows bị khóa (Win+L) để không tính giờ — đọc đúng bố cục WTSINFOEXW.

Lỗi đã gặp: đọc bộ đệm như mảng int, lấy nhầm SessionState (0 = đang hoạt động) làm SessionFlags (0 = đã khóa)
→ luôn báo "đã khóa", OGK không đếm giờ khi trẻ đang dùng máy. Test dựng bộ đệm giống hệt Windows trả về.
"""
from __future__ import annotations

import ctypes

from ogk_agent.platform.base import WTSINFOEXW, parse_session_info


def _buf(session_id: int, state: int, flags: int, level: int = 1) -> bytes:
    info = WTSINFOEXW()
    info.Level = level
    info.Data.SessionId = session_id
    info.Data.SessionState = state
    info.Data.SessionFlags = flags
    return ctypes.string_at(ctypes.addressof(info), ctypes.sizeof(info))


def test_layout_matches_windows_size_and_offsets():
    assert ctypes.sizeof(WTSINFOEXW) == 232  # đúng kích thước WTSQuerySessionInformationW trả về trên Windows 11
    assert WTSINFOEXW.Data.offset == 8  # 4 byte đệm sau Level vì Data căn lề 8 byte


def test_active_unlocked_session_is_not_locked():
    # Phiên đang dùng: SessionState = WTSActive (0), SessionFlags = UNLOCK (1) — ca bị đọc nhầm trước đây
    assert parse_session_info(_buf(1, 0, 1), 1) is False


def test_locked_session():
    assert parse_session_info(_buf(1, 0, 0), 1) is True


def test_unknown_or_mismatched_returns_none():
    assert parse_session_info(_buf(1, 0, -1), 1) is None  # WTS_SESSIONSTATE_UNKNOWN
    assert parse_session_info(_buf(2, 0, 1), 1) is None  # nhầm phiên
    assert parse_session_info(_buf(1, 0, 1, level=2), 1) is None
    assert parse_session_info(b"\x01\x00\x00\x00", 1) is None  # bộ đệm thiếu
