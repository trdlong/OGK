"""Hình đại diện của trẻ (F4.1, F3.5, F5.5): bộ hình có sẵn hoặc ảnh phụ huynh tự tải lên.

Ảnh tải lên là dữ liệu cá nhân của trẻ nên xử lý chặt hơn hình có sẵn:
- Trình duyệt cắt vuông, thu nhỏ còn 256px rồi mới gửi; máy chủ KHÔNG tin điều đó mà kiểm lại định dạng và dung lượng.
- Chỉ nhận PNG/JPEG/WebP theo chữ ký đầu tệp. Không nhận SVG vì SVG chứa được mã script.
- Từ chối ảnh còn siêu dữ liệu EXIF, vì EXIF của ảnh điện thoại thường có tọa độ GPS (NT2: tối thiểu dữ liệu).
- Lưu mã hóa AES-GCM trong DB, chỉ phụ huynh và chính trẻ xem được, không gửi xuống agent, không gửi bên thứ ba (C3).
"""
from __future__ import annotations

import base64
import binascii

from fastapi import HTTPException

from ..models import Child
from ..security.crypto import sha256_hex

AVATAR_KINDS = ("cat", "dog", "rabbit", "bear", "panda", "fox", "lion", "penguin", "sun", "moon", "star", "cloud")
PHOTO = "photo"
MAX_IMAGE_BYTES = 200_000  # ảnh 256px thực tế khoảng 10–60 KB


def _sniff(raw: bytes) -> str | None:
    """Kiểu ảnh theo chữ ký đầu tệp (không tin kiểu do phía gửi khai)."""
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return None


def _has_exif(raw: bytes, mime: str) -> bool:
    if mime == "image/jpeg":
        return b"Exif\x00\x00" in raw
    return (b"eXIf" if mime == "image/png" else b"EXIF") in raw


def clean_image(data_url: str) -> str:
    """Kiểm ảnh dạng data URL; trả về data URL chuẩn hóa để lưu. Ném 400 kèm lời giải thích nếu không hợp lệ."""
    head, sep, body = data_url.partition(",")
    if not sep or not head.startswith("data:image/") or not head.endswith(";base64"):
        raise HTTPException(400, "Ảnh không hợp lệ. Hãy chọn tệp PNG, JPG hoặc WebP.")
    try:
        raw = base64.b64decode(body, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "Ảnh không đọc được. Hãy chọn ảnh khác.") from None
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(400, "Ảnh quá lớn. Hãy chọn ảnh khác.")
    mime = _sniff(raw)
    if mime is None:
        raise HTTPException(400, "Chỉ nhận ảnh PNG, JPG hoặc WebP.")
    if _has_exif(raw, mime):
        raise HTTPException(400, "Ảnh còn thông tin chụp (có thể gồm vị trí). Hãy tải ảnh lên qua trang quản lý OGK.")
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def apply(child: Child, avatar: str, image: str | None) -> None:
    """Đặt hình đại diện. Chọn hình có sẵn thì xóa luôn ảnh cũ; giữ kiểu "photo" mà không gửi ảnh mới thì dùng ảnh đang có."""
    if avatar != PHOTO:
        child.avatar, child.avatar_image = avatar, None
        return
    if image:
        child.avatar_image = clean_image(image)
    elif not child.avatar_image:
        raise HTTPException(400, "Hãy chọn ảnh để tải lên.")
    child.avatar = PHOTO


def remove_photo(child: Child) -> None:
    """Xóa ảnh tải lên (khi phụ huynh xóa toàn bộ dữ liệu của trẻ), quay về hình có sẵn."""
    if child.avatar == PHOTO or child.avatar_image:
        child.avatar, child.avatar_image = AVATAR_KINDS[0], None


def url(child: Child, path: str) -> str | None:
    """Đường dẫn ảnh kèm mã phiên bản, để trình duyệt tải lại ngay khi đổi ảnh. None nếu dùng hình có sẵn."""
    if child.avatar != PHOTO or not child.avatar_image:
        return None
    return f"{path}?v={sha256_hex(child.avatar_image)[:12]}"


def content(child: Child | None) -> tuple[bytes, str]:
    """(nội dung, kiểu) của ảnh tải lên; 404 nếu trẻ dùng hình có sẵn."""
    if child is None or not child.avatar_image:
        raise HTTPException(404, "Không có ảnh.")
    head, _, body = child.avatar_image.partition(",")
    return base64.b64decode(body), head[len("data:"):-len(";base64")]
