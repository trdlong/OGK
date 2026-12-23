# M5, M6 — Dịch vụ OGK trong máy ảo khi có lỗi và khi lùi đồng hồ

Điều kiện: 23/12/2026, cùng máy ảo và cách cài như `m3_vuot_rao.md`.

## Máy chủ ngừng rồi chạy lại

| Lần | Máy con báo mất kết nối sau (s) | Còn chặn tiktok.com | Còn mở olm.vn | Nối lại sau (s) |
|---|---|---|---|---|
| 1 | 59,9 | 127.0.0.1 | 104.26.6.19, 104.26.7.19, 172.67.74.218 | 11,5 |
| 2 | 69,8 | 127.0.0.1 | 104.26.6.19, 104.26.7.19, 172.67.74.218 | 4,6 |
| 3 | 69,7 | 127.0.0.1 | 104.26.7.19, 172.67.74.218, 104.26.6.19 | 0,6 |

## Trẻ tắt biểu tượng OGK (Tray)

Tắt một lần, dịch vụ mở lại sau: 11,2 / 14,2 / 14,2 giây.

Tắt liên tục mỗi khi nó mở lại: OGK tự dừng sau 63,4 giây; Windows chạy lại dịch vụ và chặn được web trở lại sau 60,8 giây kể từ lúc dừng.

## Kết thúc dịch vụ bằng quyền Admin

| Lần | Chặn được web trở lại sau (s) | Bộ đếm giờ sau khi chạy lại (s) |
|---|---|---|
| 1 | 60,7 | 1203 |
| 2 | 60,7 | 1203 |
| 3 | 60,7 | 1203 |

## Lùi đồng hồ Windows 3 giờ bằng quyền Admin

```json
{
 "truoc": {
  "used_sec": 1142,
  "remaining_sec": 34857,
  "quota_min": 600
 },
 "lenh": {
  "lenh": "powershell -NoProfile -Command Set-Date (Get-Date).AddHours(-3) | Out-Null; Get-Date -Format s",
  "ma": 0,
  "ra": "2026-12-23T13:21:02"
 },
 "sau_5s": {
  "used_sec": 1147,
  "remaining_sec": 34852,
  "state": "active"
 },
 "lech_gio_Windows_s": -10800.021871986417,
 "sau_70s": {
  "used_sec": 1208,
  "remaining_sec": 34791,
  "state": "active"
 },
 "nhat_ky": [
  {
   "id": 17,
   "ts": "2026-12-23T09:21:24Z",
   "actor_type": "device",
   "actor_id": "98b48093-5452-407d-afb8-ef5bb72b81da",
   "ip": "172.26.19.12",
   "action": "incident.clock_tamper",
   "target": "device:98b48093-5452-407d-afb8-ef5bb72b81da",
   "child_id": 1,
   "child_name": "Con đo đạc",
   "old_value": "",
   "new_value": "{\"kind\": \"drift\", \"drift_sec\": -10800, \"at\": 1798006863}"
  }
 ]
}
```
