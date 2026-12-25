# TRACEABILITY — Đối chiếu yêu cầu ↔ mã ↔ kiểm thử

Trạng thái: **✔ Đã chạy** = có test tự động xanh hoặc đã chạy thật trong phiên phát triển · **⚙ Cần Admin** = mã có, kiểm chứng trên máy ảo (xem `docs/CHUA_KIEM_CHUNG.md`) · **👤 Sinh viên** = sinh viên tự làm/điền · **⏳ Chưa** = chưa làm.

Đường dẫn test: `U:` = `tests/unit/`, `I:` = `tests/integration/`. Chạy tất cả: `run_tests.bat`.

## 1. Danh mục cấm (C1–C4) và nguyên tắc minh bạch (NT1–NT6)

| Mã | Hiện thực (tệp · hàm) | Kiểm thử / kiểm tra | Trạng thái |
|---|---|---|---|
| C1 | Không có mã đọc tin nhắn/email/tài liệu. Agent chỉ đọc: tên tiến trình + SHA-256 tệp thực thi (`apps/app_controller.py`), tên miền DNS (`dns/proxy.py`), thời điểm thao tác cuối (`tray/tray_app.py::idle_seconds`) | Rà mã bằng `grep` (mục 14 bước 4 — ghi kết quả ở cuối tệp này) | ✔ |
| C2 | Dịch vụ hiện tên/mô tả rõ (`tools/install_service.py`), biểu tượng khay luôn hiện, không chặn Task Manager (`PROTECTED` gồm `taskmgr.exe`), gỡ hợp pháp `uninstall_agent.bat` | U:`test_filtering::test_allow_rule_requires_hash_and_protected_processes`; CHUA_KIEM_CHUNG 1.5 | ✔ / ⚙ |
| C3 | CSP `default-src 'self'` (`server/app/main.py`), phông đóng gói (`@fontsource`, `assets/fonts`), tldextract tắt tải mạng (`dns/categories.py`), không analytics | U:`test_server_security::test_security_headers`, `test_forbidden::test_dashboard_has_no_external_resources`; `tools/screenshot_ui.py` Vòng 7: **0 yêu cầu ra ngoài** trên 109 ảnh (`docs/screenshots/_report.json`) | ✔ |
| C4 | Dữ liệu mẫu gắn nhãn "(dữ liệu mẫu)" (`server/seed.py`); tên miền mô phỏng trung tính | U:`test_filtering::test_categories_table_at_least_200_and_no_adult_domains`, `test_test_domain_set_composition` | ✔ |
| NT1 | Biểu tượng khay luôn hiện, thông báo mỗi lần khởi động (`tray/tray_app.py::run`), cửa sổ "Giới thiệu" + trang "Ứng dụng này ghi nhận gì về em" (`dashboard/src/child/ChildApp.tsx::Privacy`) | ảnh `child_privacy_*`; `--demo-windows`; CHUA_KIEM_CHUNG 4.1 | ✔ / ⚙ |
| NT2 | Lược đồ 7 trường (`server/app/models/core.py::Event`, `agent/.../core/events.py`), từ chối subject dạng URL (`event_service.subject_is_safe`, `EventRecorder.record`) | U:`test_event_schema_has_exactly_seven_data_columns`, `test_event_recorder_minimal_schema_and_no_urls`, `test_event_ingest_idempotent_and_rejects_urls` | ✔ |
| NT3 | Nút "Xin thêm giờ"/"Em nghĩ bị chặn nhầm" (`tray/windows/request.py`, `ipc/local_api.py`), duyệt ngay trên Tổng quan (`Overview.tsx`, `DecideRequestModal.tsx`) và trang Yêu cầu, phản hồi bắt buộc có lời nhắn (`schemas.RequestDecisionIn.message min_length=1`), phản hồi hiện lại cho trẻ (`runtime.handle_command` `request_update` → `ResponseWindow`) | `tools/e2e_demo_check.py` (trẻ thấy lời nhắn); I:`test_05_idor`; U:`test_minh_realtime_ipc::test_child_request_decision_requires_message_and_updates_status` | ✔ |
| NT4 | Lý do + ai đặt luật: `dns/matcher.py::Decision.reason`, `apps/app_controller.py::AppVerdict.reason`, trang chặn cục bộ `dns/blockpage.py`, thông báo Tray `runtime.on_domain_blocked`, báo lại mỗi lần mở trang `runtime.on_block_page_visit`, `dns/tls_notice.py` | U:`test_reopening_blocked_page_notifies_again`, `test_https_visit_is_seen_and_refused_without_decrypting`, `test_parent_block_includes_subdomains_with_reason`, `test_renamed_notepad_detected_by_sha256`; I:`test_08` (mọi lần chặn có lời giải thích) | ✔ |
| NT5 | Trẻ xem cùng báo cáo (`routers/child.py::report` dùng chung `report_service.build_report`), nhật ký diễn đạt lại (`services/audit.py::friendly_text`) | I:`test_06_wipe_reports::test_reports_shared_csv_pdf`; U:`test_policy_change_audited_with_old_new_and_friendly_text` | ✔ |
| NT6 | `services/safelist.py` + bản sao `core/policy.py::SAFE_DOMAINS`, tra **trước** mọi luật chặn (`DomainMatcher.decide` bước 3), nằm trong chính sách đã ký, không xóa được qua giao diện (`WebPage.tsx`), màn hình khóa có 111–115 (`tray/windows/lock.py`) | U:`test_nt6_always_wins_over_block_rules`, `test_safelist_identical_on_server_and_agent`, `test_school_portal_added_by_parent_is_safe`; I:`test_1` | ✔ (`tongdai111.vn` đã kiểm chứng 19/12/2026) |

## 2. Giao thức (P1–P5)

| Mã | Hiện thực | Kiểm thử | Trạng thái |
|---|---|---|---|
| P1 | `routers/parent.py::create_pairing`, `services/device_service.py::create_pairing/enroll`, bản ghi `Consent`; agent `runtime.pair` | U:`test_pairing_code_expiry_and_single_use`, `test_pairing_requires_consent`; I:`test_1_pair_policy_heartbeat` | ✔ |
| P2 | `routers/device.py::heartbeat`, `sync/heartbeat.py::SyncLoop`, `runtime.on_heartbeat` | I:`test_1`, `test_3b_command_still_arrives_via_heartbeat_without_ws` | ✔ |
| P3 | `routers/device.py::device_ws`, `services/ws_hub.py`, `sync/ws_client.py` (backoff + nối lại nhanh sau refresh `4401`) | I:`test_3_emergency_commands_under_5s` (đo khóa ≈ 0,02 s, cộng giờ ≈ 0,02 s); U:`test_minh_realtime_ipc::test_ws_client_reconnects_quickly_after_4401_refresh` | ✔ |
| P4 | `storage/local_db.py` (event_queue), `sync/offline_queue.py::flush_queue`, `event_service.ingest_events` (idem_key) | I:`test_4_offline_buffer_then_sync_without_duplicates` | ✔ |
| P5 | `runtime.expired/expired_limited/expired_fail_open/_check_expiry` (sự cố `policy_expired`), `Enforcer.step(expired_fail_open)`, `DomainMatcher` (giáo dục luôn mở), cấu hình `offline` trên trang Thời gian | I:`test_p5_fail_closed_limited_keeps_rules_but_opens_education`, `test_p5_fail_open_disables_all_enforcement` | ✔ (đã chốt mặc định fail-closed có giới hạn) |

## 3. F1 — Thời gian

| Mã | Mức | Hiện thực | Kiểm thử | Trạng thái |
|---|---|---|---|---|
| F1.1 | BB | `core/policy.py::quota_minutes`, `Timekeeper.remaining_sec` | U:`test_quota_weekday_vs_weekend`; `tools/e2e_demo_check.py` (quota 3 phút → khóa) | ✔ |
| F1.2 | BB | `Policy.schedule_allowed/seconds_until_schedule_block`, `Enforcer` (khóa ngay), lịch 7×48 `dashboard/src/components/ScheduleGrid.tsx` | U:`test_schedule_half_hour_boundaries`, `test_schedule_across_midnight`, `test_outside_schedule_locks_immediately`; ảnh `time_*` | ✔ (khóa thật ⚙ 5.4) |
| F1.3 | BB | `core/timekeeper.py` (monotonic, MAX_TICK, persist 10 s), `Timekeeper.is_active` | U:`test_no_counting_when_idle_or_locked`, `test_tick_caps_long_gaps`, `test_accuracy_one_hour_within_30s`, `test_persist_every_10s_loses_at_most_10s`, `test_time_is_not_counted_at_the_sign_in_screen`, `test_session_lock.py` (đọc cờ khóa WTSINFOEXW, QĐ19) | ✔ (thật ⚙ 5.5–5.6, 5.9) |
| F1.4 | BB | `core/enforcer.py` (10/5/1, ân hạn 60 s), `tray/windows/warning.py` | U:`test_warnings_then_grace_then_lock`, `test_grace_is_60_seconds`, `test_bonus_cancels_grace_and_rearms_warnings`; I:`test_saving_minute_is_not_charged_to_the_child`; e2e | ✔ |
| F1.5 | BB | `core/clock_guard.py` | U:`test_clock_rollback_3h_does_not_increase_quota`, `test_clock_rollback_same_day_quota_unchanged`, `test_clock_rollback_across_restart_detected`, `test_server_time_corrects_wall_drift`; máy ảo (`tests/results/m5_m6_may_ao.md`) | ✔ |
| F1.6 | NÊN | `Timekeeper.group_used`, `runtime.group_exhausted`, `AppController` (chặn khi hết ngân sách), `DomainMatcher` (games=budget), trang Ứng dụng | U:`test_group_budget_independent_counters`, `test_category_rules_and_games_budget`; I:`test_08` (kịch bản hết ngân sách) | ✔ |
| F1.7 | CTT | `models.Task`, `routers/parent.py::create_task/decide_task` (duyệt → lệnh `add_time`), `routers/child.py::report_task`, trang Nhiệm vụ (phụ huynh + trẻ) | I:`test_f17_task_reward_full_flow` | ✔ |

## 4. F2 — Lọc ứng dụng và website

| Mã | Mức | Hiện thực | Kiểm thử | Trạng thái |
|---|---|---|---|---|
| F2.1 | BB | `apps/app_controller.py::AppRules/AppController`, `apps/hashing.py::HashCache` | U:`test_renamed_notepad_detected_by_sha256`, `test_allow_rule_requires_hash_and_protected_processes` | ✔ (thật ⚙ 6.x) |
| F2.2 | BB | `AppController._block` (kill + `on_blocked`), `tray/windows/block.py` | như trên | ✔ |
| F2.3 | BB | `dns/proxy.py` (UDP+TCP, cache TTL, timeout, đổi máy và chuyển TCP khi thượng nguồn im lặng — QĐ26), `dns/matcher.py` (hậu tố nhãn, IDN), `platform/base.py::flush_dns_cache` (xóa địa chỉ đã nhớ khi luật đổi), `dns/connection_guard.py` (ngắt trang đang mở vừa bị chặn; ngắt kết nối thật ⚙) | U:`test_dns_upstream`, `test_connection_guard`, `test_new_policy_flushes_windows_dns_cache`, `test_allowed_answer_is_remembered_at_most_one_minute`, `test_label_suffix_matching`, `test_normalize_case_trailing_dot_and_idn`; I:`test_8_fifty_domains` (**30/30 = 100 %, 0 dương tính giả** — `tests/results/domain_filter_results.csv`), `test_port_in_use_gives_vietnamese_error` | ✔ (cổng 53 ⚙ 2.x) |
| F2.4 | BB | `server/data/categories.csv` (≥ 200 mục), `services/categories.py`, mặc định `policy_service.DEFAULT_SETTINGS` | U:`test_categories_table_at_least_200_and_no_adult_domains` | ✔ |
| F2.5 | BB | `dns/safesearch.py`, `DnsResolver.handle` (A của tên đích) | U:`test_safesearch_mapping`; I:`test_tcp_and_safesearch_and_aaaa` | ✔ (`nslookup` thật ⚙ 2.5) |
| F2.6 | NÊN | `dns/doh.py` (16 điểm cuối + canary), `tools/browser_policy.bat` / `browser_policy_remove.bat` | U:`test_doh_canary_and_endpoints_nxdomain` | ✔ (Edge đã thử trong máy ảo; Chrome, Firefox ⚙ 3.3) |
| F2.7 | NÊN | `tools/dns_config.ps1 -Set` (tường lửa chặn 853 + 53 tới DNS công cộng, **trừ DNS thượng nguồn của OGK** — QĐ22), tài khoản chuẩn | U:`test_public_upstream_is_never_blocked`, `test_no_backup_defaults_to_cloudflare_and_exempts_it`; máy ảo (`tests/results/m3_vuot_rao.md`) | ✔ |
| F2.8 | CTT | `agent/ogk_agent/dns/http_proxy.py::HttpFilterProxy` (tùy chọn, mặc định tắt, `--http-proxy`): HTTP lọc theo đường dẫn `web.path_block`; HTTPS chỉ theo tên máy trong CONNECT, chuyển nguyên byte, không MITM; thẻ "Chặn theo đường dẫn" trên trang Website | I:`test_http_proxy.py` (5 test) | ✔ |

## 5. F3 — Ghi nhận và báo cáo

| Mã | Mức | Hiện thực | Kiểm thử | Trạng thái |
|---|---|---|---|---|
| F3.1 | BB | `models.Event`, `EVENT_TYPES`, `core/events.py`, `routers/device.py::post_events` | U:`test_event_schema_has_exactly_seven_data_columns`, `test_event_recorder_minimal_schema_and_no_urls` | ✔ |
| F3.2 | BB | `services/report_service.py::build_report`, `services/background_noise.py` (bỏ mục Windows tự chạy ngầm), `dashboard/src/pages/Reports.tsx`, `Requests.tsx` | I:`test_reports_shared_csv_pdf`; ảnh `reports_*`, `requests_*` | ✔ |
| F3.3 | BB | `report_service.today_report`, `ChildApp.tsx::Today` | ảnh `child_today_*` | ✔ |
| F3.4 | BB | `jobs/retention.py::purge_expired` (90 ngày), `services/wipe_service.py` (giữ nhật ký kiểm toán), `runtime.handle_command("wipe")`, `Settings.tsx::WipeCard` (2 bước + mật khẩu), xóa hẳn hồ sơ `parent.py::delete_child` | U:`test_retention_purges_older_than_90_days`; I:`test_6_wipe_server_and_agent`, `test_wipe_keeps_audit_and_clears_unsent_child_text`, `test_delete_child_profile_requires_name_and_password` | ✔ |
| F3.5 | BB | `docs/PRIVACY.md` (bảng tổng hợp ở mục 1.1, mục 4 giải thích từng cột của 15 bảng — đã đối chiếu `Base.metadata`); bỏ cột không dùng `sessions.reauth_at` | U:`test_event_schema_has_exactly_seven_data_columns` | ✔ |
| F3.6 | NÊN | `services/report_export.py::report_csv/report_pdf` (BOM, Be Vietnam Pro) | I:`test_reports_shared_csv_pdf` | ✔ |
| F3.7 | CTT | `runtime._eye_break`, `policy.eye_break`, công tắc trên trang Thời gian, thông báo Tray | I:`test_f37_eye_break_reminder_and_toggle` | ✔ |

## 6. F4 — Agent, bảng điều khiển, cấu hình từ xa

| Mã | Mức | Hiện thực | Kiểm thử | Trạng thái |
|---|---|---|---|---|
| F4.1 | BB | `models.Parent/Child/Device` (1:n:m) | I:`test_05_idor::test_child_view_reads_only_own_data` (2 trẻ/1 phụ huynh); hình đại diện có sẵn và ảnh tải lên: I:`test_avatar` | ✔ |
| F4.2 | BB | `policy_service.publish_policy` → WS `policy_update`; lệnh khẩn `device_service.send_command` | I:`test_2` (≈ 0,06 s), `test_3` (< 5 s), `test_parent_gives_60_seconds_before_locking`; U:`test_lock_after_60_seconds` | ✔ |
| F4.3 | BB | `security/signing.py` (Ed25519, JSON chuẩn hóa), `core/policy.py::verify_envelope`, `runtime.apply_envelope` | U:`test_policy_signature_detects_tamper`, `test_agent_rejects_tampered_and_older_policy`; I:`test_policy_with_tampered_signature_rejected` | ✔ |
| F4.4 | BB | `services/audit.py::record` (chỉ thêm), `routers/parent.py::list_audit` (chỉ GET), `routers/child.py::child_audit` | U:`test_audit_has_no_update_or_delete_api`, `test_policy_change_audited_with_old_new_and_friendly_text` | ✔ |
| F4.5 | NÊN | `routers/device.py::uninstall`, `__main__.py::cmd_uninstall` (Argon2id cục bộ khi ngoại tuyến), `uninstall_agent.bat` | I:`test_uninstall_requires_parent_password_online`, `test_uninstall_offline_uses_local_argon2_verifier` | ✔ (script ⚙ 7.x) |
| F4.6 | CTT | `routers/parent.py::set_pause`, `policy.pause_until`, `Enforcer` (paused), Tray "Bố/mẹ đang tạm tắt kiểm soát đến HH:MM" | I:`test_parent_pause_reaches_agent` | ✔ |

## 7. F5 — Bảo mật và quyền riêng tư

| Mã | Hiện thực | Kiểm thử | Trạng thái |
|---|---|---|---|
| F5.1 | `security/passwords.py` (Argon2id, ≥ 10 ký tự), `routers/auth.py::login` (khóa 15 phút sau 5 lần sai, TOTP), `security/ratelimit.py` | U:`test_argon2id_hash_and_verify`, `test_lockout_after_5_failures`, `test_totp_login_flow`, `test_rate_limiter_sliding_window` | ✔ |
| F5.2 | `security/sessions.py` (HttpOnly, Secure, SameSite=Lax, 12 h, hủy phía máy chủ), CSRF middleware `main.py::security_middleware` | U:`test_session_cookie_flags`, `test_logout_revokes_server_session`, `test_csrf_required_for_writes` | ✔ |
| F5.3 | `tools/gen_certs.py`, `sync/pinning.py` (HTTP + WS kiểm pin trước khi gửi token), TLS ≥ 1.2 | I:`test_7_agent_rejects_mismatched_pin` | ✔ |
| F5.4 | `device_service.issue_tokens/refresh/revoke_device` (15 phút, xoay vòng refresh, refresh hết hạn 90 ngày, thu hồi; WS kiểm lại token mỗi 30 s; agent bị gỡ → `runtime.on_revoked` về "chưa ghép đôi") | U:`test_device_token_expiry_refresh_and_revocation`; I:`test_refresh_token_expires_after_90_days`, `test_ws_requires_auth_message_type`, `test_repair_same_machine_revokes_old_device`, `test_removed_device_returns_to_unpaired_and_can_repair` | ✔ |
| F5.5 | `security/crypto.py` (AES-256-GCM, `EncryptedText`), khóa từ `OGK_DATA_KEY` (`tools/gen_env.py`), băm SHA-256 token/mã; agent `storage/secrets.py` (DPAPI) | U:`test_aes_gcm_roundtrip_and_tamper`, `test_encrypted_columns_not_plaintext_in_db`; I:`test_1` (DPAPI thật trên máy dev) | ✔ |
| F5.6 | `security/deps.py::owned_child/owned_device`, các truy vấn join `Child.parent_id`, vai trò `parent/child-view/admin` (`/admin/overview`) | I:`test_parent_b_cannot_access_parent_a`, `test_child_view_reads_only_own_data`, `test_admin_role_overview_without_personal_data` | ✔ |
| F5.7 | ACL `install_agent_service.bat` bước 2 (Users không có quyền trên dữ liệu; chỉ `ipc\` đọc được), giới hạn tần suất cục bộ `ipc/local_api.py` (10 lần/60 s cho `/requests/*`, `/pair`), cảnh báo tài khoản Admin `runtime.start_services`, README mục 5; chính sách cache bị sửa → `fallback_paired_policy` | I:`test_tray_token_in_separate_ipc_folder`, `test_tampered_cache_falls_back_to_conservative_policy`; U:`test_minh_realtime_ipc::test_local_api_rejects_bad_token_and_rate_limits_requests`; máy ảo (`tests/results/m3_vuot_rao.md`) | ✔ |
| F5.8 | `docs/THREATMODEL.md` (21 mối đe dọa STRIDE T01–T21, gồm "chính trẻ là người tấn công" và "bị lạm dụng làm stalkerware"; checklist ASVS) | — | ✔ |
| F5.9 | `runtime._watch_tray` (15 s mở lại, 60 s tự dừng), `runtime._note_session` (chuyển người dùng, QĐ25), `runtime.collecting`, `service.py` (os._exit(3) → Recovery) | U:`test_tray_watchdog_relaunch_then_self_stop`, `test_no_collection_without_tray_icon`, `test_tray_launch.py`, `test_tray_sessions.py`; máy ảo (`tests/results/m5_m6_may_ao.md`) | ✔ |

## 8. Báo cáo kỹ thuật mạng (M1–M6) — Chặng B

| Mã | Sản phẩm | Trạng thái |
|---|---|---|
| M1 | `docs/BaoCaoKyThuatMang.pdf` mục M1: sơ đồ SVG + giải thích 6 bước + ảnh gói tin trong Wireshark | ✔ |
| M2 | Bảng 4×5 + lý do chọn DNS proxy | ✔ |
| M3 | 9 kỹ thuật, 8 kỹ thuật có kết quả thử thật trong máy ảo (`tests/results/m3_vuot_rao.md`); khởi động từ USB chưa thử | ✔ |
| M4 | `tools/measure_resources.py`, `measure_dns.py`, `measure_policy_latency.py` — số đo thật ≥ 30 mẫu ở chế độ dev và ở dịch vụ trong máy ảo (`tests/results/m4/`, tệp `service_*`) | ✔ |
| M5 | Bảng 3 kịch bản (I:`test_4`, `test_3b`, U:`test_tray_watchdog…`, `test_persist…`); chạy thật trong máy ảo (`tests/results/m5_m6_may_ao.md`) | ✔ |
| M6 | Sơ đồ + cơ chế + bảng ngưỡng; lùi 3 giờ thật trong máy ảo (`tests/results/m5_m6_may_ao.md`) | ✔ |

## 9. Tệp phải nộp (mục 11)

| Tệp | Trạng thái |
|---|---|
| `README.md` | ✔ bản đầu |
| `agent/HUONG_DAN_CAI_DICH_VU.md` | ✔ |
| `docs/QUYET_DINH_THIET_KE.md`, `docs/CHUA_KIEM_CHUNG.md`, `docs/TRACEABILITY.md` | ✔ (cập nhật tiếp) |
| `docs/GIAO_THUC.md`, `PRIVACY.md`, `PRIVACY_CHO_EM.md`, `THREATMODEL.md`, `BaoCaoKyThuatMang.pdf` | ✔ Chặng B |
| `docs/BaoCao.docx` (30 trang tính cả bìa/mục lục/phụ lục; sinh bằng `tools/build_baocao.py`), `docs/AI_USAGE.md` | ✔ Chặng D (bản nháp — nhóm rà và điền phần để trống) |

## 10. Kết quả rà danh mục cấm (mục 14 bước 4) — 2026-11-17

Tự động hóa thành U:`test_forbidden.py` (chạy mỗi lần `run_tests.bat`) + rà tay bằng `grep`:

| Dấu hiệu tìm | Kết quả |
|---|---|
| `GetWindowText`, `GetForegroundWindow` (tiêu đề cửa sổ) | Không có |
| `SetWindowsHookEx`, `WH_KEYBOARD`, `pynput`, keylogger | Không có. Chỉ có trình xử lý phím của React cho thao tác bàn phím trên giao diện (`ScheduleGrid.tsx`, `ui.tsx::Modal`) — đây là trợ năng, không phải hook hệ điều hành |
| `ImageGrab`, `BitBlt`, `PrintWindow` (chụp màn hình) | Không có trong `agent/` và `server/`. Playwright chỉ có trong `tools/screenshot_ui.py` (công cụ phát triển, chụp dashboard của chính OGK) |
| Clipboard | Không có |
| Vô hiệu Task Manager / Ctrl+Alt+Del, ẩn tiến trình/dịch vụ | Không có; `taskmgr.exe` nằm trong danh sách không bao giờ kết thúc |
| URL đầy đủ trong CSDL | Không có cột URL; server từ chối `subject` có `/ ? :// # @` |
| Tài nguyên ngoài trong dashboard (CDN, Google Fonts) | Không có; 106 ảnh chụp ghi nhận 0 yêu cầu ra ngoài máy chủ OGK |
| Bí mật hardcode / `.env`, `*.key`, `*.db`, `server_pin.txt` bị commit | Không có (`git ls-files`) |
| Tên miền người lớn trong dữ liệu | Không có; nhóm "không phù hợp" chỉ gồm `*.example`, `*.test`, `*.invalid` |
