"""Sơ đồ thiết kế cho docs/BaoCao.docx: ca sử dụng, lớp, luồng lọc web, trạng thái khóa máy, ERD (F1–F5).

Mỗi hàm trả (chuỗi SVG, rộng, cao); tools/build_baocao.py vẽ thành PNG bằng Edge. Nội dung bám theo mã thật:
- lớp và phương thức: agent/ogk_agent/ · ERD: server/app/models/core.py
- thứ tự lọc web: dns/matcher.py::DomainMatcher.decide · trạng thái: core/enforcer.py::Enforcer
Sửa mã ở các tệp đó thì phải sửa sơ đồ tương ứng.
"""
from __future__ import annotations

import html

FONT = "Segoe UI, Arial, sans-serif"
NAVY, DARK, TEXT, GREY = "#1f4e79", "#163a5c", "#1f2a2e", "#55646a"
BLUE, YELLOW, YELLOW_LINE, RED, GREEN = "#e7f0ff", "#fff4d6", "#c99a1e", "#fde8e8", "#e6f4ea"

DEFS = (
    '<defs>'
    f'<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
    f'<path d="M0,0 L10,5 L0,10 z" fill="{NAVY}"/></marker>'
    f'<marker id="tri" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" orient="auto">'
    f'<path d="M1,1 L11,6 L1,11 z" fill="#fff" stroke="{NAVY}"/></marker>'
    f'<marker id="dia" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="14" markerHeight="9" orient="auto">'
    f'<path d="M1,5 L8,1 L15,5 L8,9 z" fill="{NAVY}"/></marker>'
    f'<marker id="many" viewBox="0 0 12 12" refX="12" refY="6" markerWidth="12" markerHeight="12" orient="auto">'
    f'<path d="M0,6 L12,0 M0,6 L12,6 M0,6 L12,12" fill="none" stroke="{NAVY}" stroke-width="1.4"/></marker>'
    '</defs>')


def text(x, y, s, size=13, bold=False, fill=TEXT, anchor="start", italic=False):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{"bold" if bold else "normal"}" '
            f'fill="{fill}" text-anchor="{anchor}"{" font-style=" + chr(34) + "italic" + chr(34) if italic else ""}>'
            f'{html.escape(s)}</text>')


def rect(x, y, w, h, fill="#fff", stroke=NAVY, rx=6, sw=1.5):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def path(points, end="a", start="", dash=False, color=NAVY):
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.7"'
            + (' stroke-dasharray="6 4"' if dash else "")
            + (f' marker-end="url(#{end})"' if end else "") + (f' marker-start="url(#{start})"' if start else "") + "/>")


def svg(w, h, parts):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}'
            f'<rect width="{w}" height="{h}" fill="#fff"/>' + "\n".join(parts) + "</svg>", w, h)


# ---------------------------------------------------------------- ca sử dụng
def use_case():
    W, H = 1200, 690
    s = [rect(215, 14, 770, 662, "#f7f9fc", rx=12, sw=2), text(600, 40, "Hệ thống OGK", 17, True, NAVY, "middle")]

    def actor(x, y, name, sub):
        s.extend([f'<circle cx="{x}" cy="{y}" r="15" fill="#fff" stroke="{NAVY}" stroke-width="2.2"/>',
                  path([(x, y + 15), (x, y + 58)], ""), path([(x - 24, y + 30), (x + 24, y + 30)], ""),
                  path([(x - 20, y + 86), (x, y + 58), (x + 20, y + 86)], ""),
                  text(x, y + 108, name, 15, True, DARK, "middle"), text(x, y + 126, sub, 12, fill=GREY, anchor="middle")])

    def case(x, y, label, fill="#fff", rx=142):
        s.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="23" fill="{fill}" stroke="{NAVY}" stroke-width="1.5"/>')
        s.append(text(x, y + 5, label, 13.5, anchor="middle"))

    parent = ["Đăng ký, đăng nhập (TOTP tùy chọn)", "Ghép đôi máy của con", "Đặt giờ dùng và lịch tuần",
              "Đặt luật ứng dụng, website", "Khóa ngay, mở khóa, +15 phút", "Trả lời yêu cầu của con", "Giao và duyệt nhiệm vụ",
              "Tạm nghỉ kiểm soát (tối đa 2 giờ)", "Xóa dữ liệu, xóa hồ sơ, gỡ OGK"]
    for i, label in enumerate(parent):
        y = 82 + i * 57
        s.append(path([(112, 262), (238, y)], ""))
        case(380, y, label)
    child = ["Xem thời gian còn lại", "Xin thêm giờ", "Báo “bị chặn nhầm”", "Báo đã xong nhiệm vụ", "Xem “OGK ghi nhận gì về em”"]
    for i, label in enumerate(child):
        y = 196 + i * 57
        s.append(path([(1086, 312), (962, y)], ""))
        case(820, y, label, YELLOW)
    # Dùng chung: NT5 — hai bên xem cùng một báo cáo và nhật ký
    for y, label in ((600, "Xem báo cáo ngày, tuần"), (648, "Xem luật và nhật ký thay đổi luật")):
        s.append(path([(116, 262), (180, y), (458, y)], ""))
        s.append(path([(1080, 312), (1020, y), (742, y)], ""))
        case(600, y, label, GREEN)
    case(820, 100, "Đọc và ghi nhận sự đồng ý", "#fff")
    s.append(path([(520, 132), (680, 106)], dash=True))
    s.append(text(600, 104, "«include»", 12, fill=NAVY, anchor="middle", italic=True))
    for y in (253, 310):  # xin thêm giờ, báo chặn nhầm → phụ huynh trả lời
        s.append(path([(678, y), (522, 364)], dash=True))
    s.append(text(603, 268, "tạo yêu cầu", 12, fill=NAVY, anchor="middle", italic=True))
    actor(66, 212, "Phụ huynh", "Dashboard")
    actor(1136, 262, "Trẻ", "Tray, trang của em")
    return svg(W, H, s)


# ---------------------------------------------------------------- lớp của agent
def classes():
    W, H = 1200, 700
    s = []

    def cls(x, y, w, name, ops, fill="#fff", abstract=False):
        h = 30 + 17 * len(ops) + (6 if ops else 0)
        s.append(rect(x, y, w, h, fill, rx=3))
        s.append(text(x + w / 2, y + 20, name, 14, True, DARK, "middle", abstract))
        if ops:
            s.append(path([(x, y + 29), (x + w, y + 29)], ""))
        for i, op in enumerate(ops):
            s.append(text(x + 9, y + 46 + i * 17, op, 12))
        return h

    # AgentRuntime ở giữa, hai thanh dọc gom quan hệ hợp thành
    cls(470, 250, 260, "AgentRuntime", ["+ run(), tick(), stop()", "+ pair(mã), fetch_policy()", "+ apply_envelope(gói)",
                                        "+ handle_command(lệnh)", "+ request_more_time()", "+ status_dict()"], BLUE)
    left = [("ClockGuard", ["+ trusted_now()", "+ on_server_time(ts)"]), ("Timekeeper", ["+ tick(), remaining_sec()", "+ add_bonus(giây)"]),
            ("Enforcer", ["+ step() → Decision", "+ lock_now(), on_bonus()"]), ("Policy", ["+ quota_minutes()", "+ schedule_allowed()"]),
            ("EventRecorder", ["+ record(loại, chủ đề)", "+ domain_seen()"]), ("AppController", ["+ scan_once()", "+ flush_all()"])]
    right = [("ApiClient", ["+ enroll(), heartbeat()", "+ get_policy()"]), ("SyncLoop «Thread»", ["+ sync_once(), kick()"]),
             ("WsClient «Thread»", ["+ run(), poke()"]), ("LocalStore", ["+ get(), set()", "+ enqueue_event()"]),
             ("SecretStore", ["+ load(), save()"]), ("LocalApiServer", ["+ start(), stop()"])]
    s.append(path([(470, 315), (300, 315)], "", "dia"))
    s.append(path([(300, 60), (300, 630)], ""))
    s.append(path([(730, 315), (900, 315)], "", "dia"))
    s.append(path([(900, 60), (900, 559)], ""))
    for i, (name, ops) in enumerate(left):
        y = 20 + i * 114
        cls(20, y, 240, name, ops)
        s.append(path([(300, y + 40), (262, y + 40)]))
    y = 20
    for name, ops in right:
        h = cls(940, y, 240, name, ops)
        s.append(path([(900, y + 40), (938, y + 40)]))
        y += h + 40
    # Lọc DNS (trên) — hợp thành từ runtime
    cls(330, 20, 160, "DnsProxy", ["+ start(), stop()"])
    cls(520, 20, 160, "DnsResolver", ["+ handle(gói)", "+ forward(gói)"])
    cls(710, 20, 160, "DomainMatcher", ["+ decide(tên miền)", "+ update_policy()"])
    cls(520, 140, 160, "DnsCache", ["+ get(), put()"])
    s.append(path([(490, 46), (518, 46)]))
    s.append(path([(680, 46), (708, 46)]))
    s.append(path([(600, 90), (600, 138)], "a", "dia"))
    s.append(path([(500, 250), (500, 212), (410, 212), (410, 75)], "a", "dia"))
    s.append(path([(700, 250), (700, 212), (790, 212), (790, 92)], "a", "dia"))
    # Lớp nền (dưới)
    cls(470, 460, 260, "Platform «abstract»", ["+ session_locked()", "+ launch_tray()", "+ disconnect_session()"], abstract=True)
    s.append(path([(600, 388), (600, 458)], "a", "dia"))
    cls(345, 620, 230, "DevPlatform", ["không cần Admin"], YELLOW)
    cls(620, 620, 250, "WindowsServicePlatform", ["LocalSystem, WTS, SCM"], YELLOW)
    s.append(path([(460, 620), (460, 590), (580, 590), (580, 549)], "tri"))
    s.append(path([(745, 620), (745, 590), (620, 590), (620, 549)], "tri"))
    return svg(W, H, s)


# ---------------------------------------------------------------- luồng lọc web
def web_flow():
    W, H = 1220, 620
    s = [f'<circle cx="42" cy="38" r="11" fill="{NAVY}"/>', rect(80, 14, 330, 48, BLUE, rx=22),
         text(245, 43, "Trình duyệt hỏi địa chỉ một tên miền", 14, anchor="middle"), path([(53, 38), (78, 38)]),
         rect(448, 14, 340, 48, BLUE, rx=22), text(618, 43, "DNS Proxy chuẩn hóa tên, lần lượt xét:", 14, anchor="middle"),
         path([(410, 38), (446, 38)])]

    def dec(x, y, a, b=""):
        s.append(f'<path d="M{x},{y - 40} L{x + 122},{y} L{x},{y + 40} L{x - 122},{y} z" fill="#fff" stroke="{NAVY}" stroke-width="1.6"/>')
        s.append(text(x, y + (5 if not b else -3), a, 12.5, True, DARK, "middle"))
        if b:
            s.append(text(x, y + 14, b, 12.5, anchor="middle"))

    top = [(150, "1. Miền canary DoH?", ""), (450, "2. Máy chủ OGK hoặc", "trang an toàn NT6?"), (750, "3. Phụ huynh", "đang tạm nghỉ?"),
           (1050, "4. Trong danh sách", "cho phép?")]
    low = [(1050, "5. Trong danh sách", "chặn?"), (750, "6. Máy chủ", "DNS mã hóa (DoH)?"), (450, "7. Nhóm bị chặn, hoặc", "trò chơi hết ngân sách?")]
    # Đường vào bước 1: thoát từ cạnh đáy phẳng của hộp 2, đi trên đường gom bước 2–4 (y=94) nên không giao cắt
    s.append(path([(480, 62), (480, 76), (150, 76), (150, 118)]))
    for x, a, b in top:
        dec(x, 160, a, b)
    for x, a, b in low:
        dec(x, 368, a, b)
    no = lambda x, y: s.append(text(x, y, "Không", 12, fill=GREY, anchor="middle"))
    yes = lambda x, y: s.append(text(x, y, "Có", 12, True, fill=NAVY))
    for x in (300, 600, 900):
        s.append(path([(x - 28, 160), (x + 26, 160)]))
        no(x, 151)
    for x in (900, 600):
        s.append(path([(x + 28, 368), (x - 26, 368)]))
        no(x, 359)
    # 4 (Không) → 5 đi thẳng xuống, không cắt đường nào
    s.append(path([(1050, 200), (1050, 326)]))
    no(1078, 266)

    def end(x, y, w, a, b, fill):
        s.append(rect(x, y, w, 62, fill, rx=10))
        s.append(text(x + w / 2, y + 26, a, 14, True, DARK, "middle"))
        s.append(text(x + w / 2, y + 46, b, 12, anchor="middle"))

    end(20, 488, 236, "Trả NXDOMAIN", "trình duyệt dùng lại DNS thường", "#eef1f4")
    end(336, 488, 424, "CHẶN: trả 127.0.0.1", "Tray hiện lý do, người đặt luật, nút “bị chặn nhầm” (NT4)", RED)
    end(826, 488, 350, "CHO PHÉP: hỏi DNS thượng nguồn", "Google, YouTube, Bing, DuckDuckGo → SafeSearch", GREEN)
    # 1 (Có) → NXDOMAIN (đi thẳng xuống bên trái)
    s.append(path([(150, 200), (150, 486)]))
    yes(158, 232)
    # 2, 3, 4 (Có) → gom lên trên (y=94), vòng mép phải (x=1198) vào CHO PHÉP — không cắt bất kỳ đường nào
    for x in (450, 750, 1050):
        s.append(path([(x, 120), (x, 94)], ""))
        yes(x + 8, 112)
    s.append(path([(450, 94), (1198, 94), (1198, 519), (1178, 519)]))
    # 5 (Có) → CHẶN (dưới hàng 2, bên phải)
    s.append(path([(1050, 408), (1050, 446), (700, 446), (700, 486)]))
    yes(1058, 432)
    # 6 (Có) → NXDOMAIN (đi hành lang trống giữa hai hàng y=268, rơi xuống x=212)
    s.append(path([(750, 328), (750, 268), (212, 268), (212, 486)]))
    yes(758, 312)
    # 7 (Có) → CHẶN (đi thẳng xuống)
    s.append(path([(450, 408), (450, 486)]))
    yes(458, 448)
    # 7 (Không) → CHO PHÉP (vòng khe giữa NXDOMAIN và CHẶN tại x=296, đi dưới CHẶN vào đáy CHO PHÉP)
    s.append(path([(328, 368), (296, 368), (296, 586), (1001, 586), (1001, 552)]))
    no(304, 358)
    return svg(W, H, s)


# ---------------------------------------------------------------- trạng thái khóa máy
def lock_state():
    W, H = 1200, 345
    s = [f'<circle cx="40" cy="158" r="12" fill="{NAVY}"/>', path([(52, 158), (98, 158)])]

    def st(x, y, w, a, b, fill):
        s.append(rect(x, y, w, 64, fill, rx=18, sw=2))
        s.append(text(x + w / 2, y + 27, a, 15, True, DARK, "middle"))
        s.append(text(x + w / 2, y + 48, b, 12, anchor="middle"))

    st(100, 126, 230, "active", "được dùng, nhắc 10/5/1 phút", GREEN)
    st(500, 126, 220, "grace", "đếm ngược 60 giây để lưu bài", YELLOW)
    st(910, 126, 250, "locked", "màn hình khóa, số 111–115", RED)
    st(480, 262, 260, "paused", "phụ huynh tạm nghỉ, không áp luật", "#eef1f4")
    s += [path([(330, 148), (498, 148)]), text(414, 139, "hết hạn mức", 12.5, anchor="middle"), text(414, 165, "hoặc hẹn khóa", 12.5, anchor="middle"),
          path([(500, 176), (332, 176)]), text(414, 194, "được cộng giờ", 12.5, anchor="middle"),
          path([(720, 158), (908, 158)]), text(814, 149, "hết 60 giây", 12.5, anchor="middle"),
          # Trên cùng (y=36): locked → active
          path([(1085, 126), (1085, 36), (170, 36), (170, 124)]),
          text(628, 27, "phụ huynh mở khóa hoặc cộng giờ · tới khung giờ · sang ngày mới", 12.5, anchor="middle"),
          # Thanh giữa (y=80): active và grace đều chuyển ngay sang locked khi ngoài khung giờ / Khóa ngay
          path([(255, 126), (255, 80), (995, 80), (995, 124)]),
          path([(610, 126), (610, 80)], ""),
          text(628, 71, "ngoài khung giờ, hoặc phụ huynh bấm “Khóa ngay”", 12.5, anchor="middle"),
          # Tạm nghỉ ↔ active, grace, locked
          path([(215, 190), (215, 294), (478, 294)], "a", "a"), text(346, 285, "bắt đầu / hết tạm nghỉ", 12.5, anchor="middle"),
          path([(610, 192), (610, 260)], "a", "a"), text(620, 232, "tạm nghỉ", 12, fill=GREY),
          path([(1035, 190), (1035, 294), (742, 294)], "a", "a"), text(888, 285, "bắt đầu / hết tạm nghỉ", 12.5, anchor="middle")]
    return svg(W, H, s)


# ---------------------------------------------------------------- ERD
def erd():
    W, H = 1220, 800
    s = []

    def ent(x, y, w, name, cols, fill="#fff"):
        s.append(rect(x, y, w, 28 + 16 * len(cols) + 6, "#fff", rx=3))
        s.append(rect(x, y, w, 26, fill, rx=3))
        s.append(text(x + w / 2, y + 18, name, 14, True, DARK, "middle"))
        for i, c in enumerate(cols):
            s.append(text(x + 8, y + 42 + i * 16, c, 11.5, c.startswith("PK")))

    def many(points):
        s.append(path(points, "many"))

    B, Y, G = BLUE, YELLOW, GREEN
    # hàng giữa: xương sống 1 phụ huynh : n trẻ : m thiết bị
    ent(20, 330, 220, "parents", ["PK id", "email, display_name", "password_hash (Argon2id)", "totp_secret (AES-GCM)", "role, pause_until"], B)
    ent(490, 330, 220, "children", ["PK id", "FK parent_id", "display_name (AES-GCM)", "birth_year, avatar", "avatar_image (AES-GCM)"], B)
    ent(960, 330, 220, "devices", ["PK id", "FK child_id, parent_id", "name, fingerprint (AES-GCM)", "refresh_token_hash", "state, policy_version_ack"], B)
    many([(240, 380), (490, 380)])
    s.append(text(365, 372, "1 : n", 12, True, NAVY, "middle"))
    many([(710, 380), (960, 380)])
    s.append(text(835, 372, "1 : n", 12, True, NAVY, "middle"))
    # hàng trên
    ent(20, 20, 220, "sessions", ["PK id", "FK parent_id, child_id", "token_hash (SHA-256)", "csrf_token, expires_at"])
    ent(255, 150, 215, "consents", ["PK id", "FK parent_id, child_id", "consent_version", "text_sha256, ip"], Y)
    ent(255, 20, 215, "pairing_codes", ["PK id", "FK consent_id, parent_id,", "      child_id", "code_hash, expires_at"], Y)
    ent(490, 20, 220, "policies", ["PK id", "FK child_id, created_by", "version (duy nhất theo trẻ)", "body_json, signature"], G)
    ent(725, 20, 215, "child_login_codes", ["PK id", "FK child_id", "code_hash, expires_at"])
    ent(960, 20, 220, "access_tokens", ["PK token_hash", "FK device_id", "expires_at (15 phút)"])
    ent(960, 170, 220, "commands", ["PK id", "FK device_id", "type, payload_json", "status, acked_at"], G)
    many([(80, 330), (80, 118)])
    many([(180, 330), (180, 215), (255, 215)])
    many([(362, 150), (362, 118)])
    many([(530, 330), (530, 215), (470, 215)])
    many([(600, 330), (600, 118)])
    many([(670, 330), (670, 200), (830, 200), (830, 102)])
    many([(1070, 330), (1070, 268)])
    many([(1150, 330), (1150, 290), (1206, 290), (1206, 60), (1180, 60)])
    # hàng dưới
    ent(20, 590, 220, "audit_log", ["PK id", "FK parent_id, child_id", "ts, actor_type, ip", "action, target", "old_value → new_value"])
    ent(255, 590, 215, "tasks", ["PK id", "FK child_id", "title, reward_minutes", "status, decided_at"], Y)
    ent(490, 590, 220, "child_requests", ["PK id", "FK child_id, device_id", "kind, minutes, subject", "reason, status", "response_message"], Y)
    ent(725, 590, 215, "events (7 trường)", ["PK id · UQ idem_key", "FK child_id, device_id", "ts, type, subject", "duration_sec, policy_id"], G)
    ent(960, 590, 220, "daily_usage", ["PK id", "FK child_id, device_id", "day, used_sec"], G)
    many([(80, 444), (80, 590)])
    many([(505, 444), (505, 500), (200, 500), (200, 590)])
    many([(545, 444), (545, 520), (362, 520), (362, 590)])
    many([(590, 444), (590, 590)])
    many([(640, 444), (640, 520), (790, 520), (790, 590)])
    many([(690, 444), (690, 490), (1010, 490), (1010, 590)])
    many([(1040, 444), (1040, 545), (670, 545), (670, 590)])
    many([(1080, 444), (1080, 562), (890, 562), (890, 590)])
    many([(1130, 444), (1130, 590)])
    s.append(text(20, 735, "Đầu chân chim là phía “nhiều”. PK: khóa chính, FK: khóa ngoại, UQ: duy nhất. Mỗi bảng chỉ ghi cột chính; đủ 125 cột nằm trong docs/PRIVACY.md.", 13, fill=GREY))
    s.append(text(20, 757, "devices, pairing_codes, sessions và policies còn giữ thêm khóa ngoại tới parents hoặc children (đã ghi ở dòng FK) để lọc quyền sở hữu", 13, fill=GREY))
    s.append(text(20, 779, "hoặc truy vết ngay trong một truy vấn; các đường phụ này được lược bớt để sơ đồ dễ đọc.", 13, fill=GREY))
    return svg(W, H, s)


DIAGRAMS = {"ca_su_dung": use_case, "lop_agent": classes, "luong_web": web_flow, "trang_thai_khoa": lock_state, "erd": erd}
