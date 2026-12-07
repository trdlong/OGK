import React, { useEffect, useState } from "react";
import { KidAvatar, SheetModal, TimeArc } from "../components/Widgets";
import { fmtDateTimeVN, fmtMin, KID_BADGES, statusInfo } from "../lib/fmt";
import { req } from "../lib/http";
import type { KidView } from "../lib/models";
import { go, useStudio } from "../lib/store";

export function FamilyHub() {
  const { account, kids, kidsReady, meta, liveStream, pickKid, reloadKids, notify } = useStudio();
  const [cmdBusy, setCmdBusy] = useState<string | null>(null);
  const [ackNote, setAckNote] = useState<string | null>(null);

  // Add / Edit Kid Modal
  const [kidModal, setKidModal] = useState(false);
  const [editTarget, setEditTarget] = useState<KidView | null>(null);
  const [nick, setNick] = useState("");
  const [byear, setByear] = useState("2015");
  const [badge, setBadge] = useState("owl");
  const [savingKid, setSavingKid] = useState(false);

  // Pairing Modal
  const [pairKid, setPairKid] = useState<KidView | null>(null);
  const [pairPw, setPairPw] = useState("");
  const [consent, setConsent] = useState(false);
  const [pairCode, setPairCode] = useState<{ formatted: string; expires_at: string } | null>(null);
  const [pairInitCount, setPairInitCount] = useState(0);
  const [pairBusy, setPairBusy] = useState(false);
  const [pairErr, setPairErr] = useState<string | null>(null);

  // Delete Kid Modal
  const [delKid, setDelKid] = useState<KidView | null>(null);
  const [delName, setDelName] = useState("");
  const [delPw, setDelPw] = useState("");
  const [delBusy, setDelBusy] = useState(false);

  // Auto-close Pairing sheet when Agent enrolls live!
  useEffect(() => {
    if (!pairKid || !pairCode) return;
    const latest = kids.find((k) => k.id === pairKid.id);
    if (latest && latest.devices.length > pairInitCount) {
      notify(`Máy tính của ${latest.nickname} đã ghép đôi thành công!`, "ok");
      setPairKid(null);
      setPairCode(null);
    }
  }, [kids, pairKid, pairCode, pairInitCount, notify]);

  const sendDirective = async (kid: KidView, kind: "lock" | "unlock" | "add_time", minutes = 15, deviceId?: string) => {
    const key = `${kid.id}:${kind}:${deviceId || "all"}`;
    setCmdBusy(key);
    setAckNote(null);
    try {
      const res = await req<{ directive_ids: number[]; pushed_live: string[] }>(`/family/kids/${kid.id}/directives`, {
        method: "POST",
        body: { kind, minutes, device_id: deviceId || null },
      });
      const label = kind === "lock" ? "Khóa ngay" : kind === "unlock" ? "Mở khóa" : `+${minutes} phút`;
      if (res.pushed_live.length > 0 && res.directive_ids[0]) {
        notify(`Đã đẩy lệnh "${label}" tới ${kid.nickname} qua WebSocket!`, "ok");
        for (let i = 0; i < 8; i++) {
          await new Promise((r) => setTimeout(r, 350));
          const st = await req<{ status: string; latency_ms: number | null }>(`/family/directives/${res.directive_ids[0]}`);
          if (st.status === "acked") {
            setAckNote(`⚡ Máy của ${kid.nickname} xác nhận lệnh "${label}" sau ${st.latency_ms ?? 0} ms.`);
            break;
          }
        }
      } else {
        notify(`Đã xếp hàng lệnh "${label}" — máy của ${kid.nickname} sẽ áp dụng ngay khi trực tuyến.`, "info");
      }
      await reloadKids();
    } catch (e) {
      notify((e as Error).message, "err");
    } finally {
      setCmdBusy(null);
    }
  };

  const openKidPortal = async (kid: KidView) => {
    try {
      const res = await req<{ code: string }>(`/family/kids/${kid.id}/kid-preview`, { method: "POST" });
      window.open(`${window.location.origin}/#/kid?code=${encodeURIComponent(res.code)}`, "_blank", "noopener");
      notify(`Đã mở Cổng minh bạch (NT5) của ${kid.nickname} trong tab mới.`, "ok");
    } catch (e) {
      notify((e as Error).message, "err");
    }
  };

  const saveKid = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingKid(true);
    try {
      const payload = { nickname: nick.trim(), birth_year: byear ? Number(byear) : null, badge };
      if (editTarget) {
        await req(`/family/kids/${editTarget.id}`, { method: "PATCH", body: payload });
        notify("Đã cập nhật hồ sơ trẻ.", "ok");
      } else {
        const created = await req<KidView>("/family/kids", { method: "POST", body: payload });
        pickKid(created.id);
        notify(`Đã tạo hồ sơ ${created.nickname}.`, "ok");
      }
      setKidModal(false);
      await reloadKids();
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setSavingKid(false);
    }
  };

  const generatePair = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pairKid) return;
    setPairBusy(true);
    setPairErr(null);
    try {
      const res = await req<{ formatted: string; expires_at: string }>(`/family/kids/${pairKid.id}/pairing`, {
        method: "POST",
        body: { password: pairPw, consent_accepted: consent, consent_version: meta?.consent_version || "2026-v3" },
      });
      setPairCode(res);
      setPairPw("");
    } catch (ex) {
      setPairErr((ex as Error).message);
    } finally {
      setPairBusy(false);
    }
  };

  const revokeDev = async (devId: string, label: string) => {
    if (!window.confirm(`Hủy ghép đôi "${label}"? Thiết bị sẽ ngắt kết nối ngay lập tức.`)) return;
    try {
      await req(`/family/devices/${devId}`, { method: "DELETE" });
      notify(`Đã thu hồi "${label}".`, "ok");
      await reloadKids();
    } catch (ex) {
      notify((ex as Error).message, "err");
    }
  };

  const confirmDeleteKid = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!delKid) return;
    setDelBusy(true);
    try {
      await req(`/family/kids/${delKid.id}/delete`, {
        method: "POST",
        body: { confirm_name: delName, password: delPw },
      });
      notify(`Đã xóa hồ sơ ${delKid.nickname}.`, "ok");
      setDelKid(null);
      await reloadKids();
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setDelBusy(false);
    }
  };

  const totalOpenReqs = kids.reduce((s, k) => s + k.open_requests, 0);
  const totalQuests = kids.reduce((s, k) => s + k.claimed_quests, 0);
  const totalOnline = kids.reduce((s, k) => s + k.devices.filter((d) => d.online).length, 0);
  const totalDevs = kids.reduce((s, k) => s + k.devices.length, 0);

  return (
    <div className="stack">
      {/* Warm Indigo Hero Banner */}
      <section className="bento-hero">
        <div className="row-between" style={{ alignItems: "flex-start" }}>
          <div className="stack-sm">
            <div className="row">
              <span className="pill" style={{ background: "rgba(255,255,255,0.16)", color: "#fff" }}>
                {liveStream ? "● Đang đồng bộ trực tiếp (SSE)" : "○ Đồng bộ định kỳ"}
              </span>
              <span className="pill" style={{ background: "rgba(255,255,255,0.16)", color: "#fff" }}>
                {totalOnline}/{totalDevs} thiết bị trực tuyến
              </span>
            </div>
            <h1 style={{ fontSize: "1.65rem" }}>Xin chào, {account?.full_name}</h1>
            <p style={{ margin: 0, opacity: 0.86, maxWidth: 640 }}>
              Quản lý thời gian học tập &amp; nghỉ ngơi của cả gia đình trên một bảng điều khiển duy nhất — mọi thay đổi
              đều ký số Ed25519 và minh bạch với con.
            </p>
          </div>
          <div className="row">
            <button
              type="button"
              className="btn"
              style={{ background: "#E05A47", borderColor: "#E05A47", color: "#fff" }}
              onClick={() => {
                setEditTarget(null);
                setNick("");
                setByear("2016");
                setBadge("owl");
                setKidModal(true);
              }}
            >
              + Thêm hồ sơ con
            </button>
          </div>
        </div>
      </section>

      {account?.pause_until && (
        <div className="notice notice-gold">
          <div>
            ☕ <strong>Chế độ Phụ huynh tạm nghỉ đang bật</strong> đến <strong>{fmtDateTimeVN(account.pause_until)}</strong>{" "}
            — toàn bộ giới hạn tạm ngưng và con đều thấy trạng thái này.
          </div>
          <button type="button" className="btn btn-sm" onClick={() => go("/security")}>
            Quản lý tạm nghỉ
          </button>
        </div>
      )}

      {ackNote && <div className="notice notice-sage">{ackNote}</div>}

      {/* Quick Action Summary Strip */}
      {(totalOpenReqs > 0 || totalQuests > 0) && (
        <div className="notice notice-indigo">
          <div>
            💬 Gia đình có <strong>{totalOpenReqs} yêu cầu NT3</strong> chờ phản hồi và{" "}
            <strong>{totalQuests} nhiệm vụ thưởng</strong> con đã báo hoàn thành.
          </div>
          <button type="button" className="btn btn-indigo btn-sm" onClick={() => go("/dialogue")}>
            Mở hộp thư Đối thoại →
          </button>
        </div>
      )}

      {/* Living Kid Bento Cards */}
      {!kidsReady ? (
        <div className="bento-card">Đang tải hồ sơ gia đình…</div>
      ) : kids.length === 0 ? (
        <div className="bento-card" style={{ textAlign: "center", padding: 36 }}>
          <h3>Chưa có hồ sơ trẻ nào</h3>
          <p className="muted">Tạo hồ sơ đầu tiên để đặt hạn mức, khung giờ và ghép đôi máy tính Windows của con.</p>
          <button type="button" className="btn btn-indigo" onClick={() => setKidModal(true)}>
            + Thêm hồ sơ đầu tiên
          </button>
        </div>
      ) : (
        <div className="grid-2">
          {kids.map((kid) => {
            const remMin = Math.max(0, kid.quota_today_min - kid.used_today_min);
            return (
              <article key={kid.id} className="bento-card stack">
                <div className="row-between">
                  <div className="row">
                    <KidAvatar badge={kid.badge} size={50} />
                    <div>
                      <h2 style={{ fontSize: "1.2rem" }}>{kid.nickname}</h2>
                      <div className="muted">
                        {kid.birth_year ? `Sinh năm ${kid.birth_year} · ` : ""}Chính sách v{kid.policy_version}
                      </div>
                    </div>
                  </div>
                  <div className="row">
                    <button
                      type="button"
                      className="btn btn-soft btn-sm"
                      onClick={() => openKidPortal(kid)}
                      title="Mở giao diện minh bạch mà con nhìn thấy (NT5)"
                    >
                      👁️ Góc nhìn của con
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => {
                        setEditTarget(kid);
                        setNick(kid.nickname);
                        setByear(kid.birth_year ? String(kid.birth_year) : "");
                        setBadge(kid.badge);
                        setKidModal(true);
                      }}
                    >
                      Sửa
                    </button>
                  </div>
                </div>

                {/* Screen Time Summary + Instant Directives */}
                <div className="row" style={{ background: "var(--canvas)", borderRadius: 14, padding: 14, justifyContent: "space-between" }}>
                  <div className="row" style={{ gap: 14 }}>
                    <TimeArc used={kid.used_today_min} quota={kid.quota_today_min} size={86} />
                    <div className="stack-sm" style={{ gap: 2 }}>
                      <span className="muted" style={{ fontSize: "0.78rem", fontWeight: 700 }}>
                        THỜI LƯỢNG HÔM NAY
                      </span>
                      <strong style={{ fontSize: "1.25rem" }}>{fmtMin(kid.used_today_min)}</strong>
                      <span className="muted">
                        Hạn mức {fmtMin(kid.quota_today_min)} · Còn {fmtMin(remMin)}
                      </span>
                    </div>
                  </div>
                  <div className="row">
                    <button
                      type="button"
                      className="btn btn-indigo btn-sm"
                      disabled={cmdBusy !== null || kid.devices.length === 0}
                      onClick={() => sendDirective(kid, "add_time", 15)}
                    >
                      +15 phút
                    </button>
                    <button
                      type="button"
                      className="btn btn-sage-soft btn-sm"
                      disabled={cmdBusy !== null || kid.devices.length === 0}
                      onClick={() => sendDirective(kid, "unlock")}
                    >
                      Mở khóa
                    </button>
                    <button
                      type="button"
                      className="btn btn-coral-soft btn-sm"
                      disabled={cmdBusy !== null || kid.devices.length === 0}
                      onClick={() => sendDirective(kid, "lock")}
                    >
                      Khóa
                    </button>
                  </div>
                </div>

                {/* Devices List */}
                <div className="stack-sm">
                  <div className="row-between">
                    <strong style={{ fontSize: "0.86rem", color: "var(--ink-2)" }}>
                      Thiết bị ghép đôi ({kid.devices.length})
                    </strong>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => {
                        setPairKid(kid);
                        setPairPw("");
                        setConsent(false);
                        setPairCode(null);
                        setPairErr(null);
                        setPairInitCount(kid.devices.length);
                      }}
                    >
                      🔗 Ghép máy mới
                    </button>
                  </div>

                  {kid.devices.length === 0 ? (
                    <div className="muted">Chưa có thiết bị Windows nào ghép với {kid.nickname}.</div>
                  ) : (
                    kid.devices.map((d) => {
                      const st = statusInfo(d.status);
                      return (
                        <div
                          key={d.id}
                          className="row-between"
                          style={{ padding: "9px 12px", border: "1px solid var(--line)", borderRadius: 10 }}
                        >
                          <div>
                            <div className="row" style={{ gap: 6 }}>
                              <strong style={{ fontSize: "0.9rem" }}>💻 {d.label}</strong>
                              <span className={`pill ${d.online ? "pill-sage" : "pill-neutral"}`}>
                                {d.ws_live ? "WS trực tuyến" : d.online ? "Trực tuyến" : "Ngoại tuyến"}
                              </span>
                              <span className={`pill ${st.cls}`}>{st.label}</span>
                            </div>
                            <div className="muted" style={{ fontSize: "0.78rem" }}>
                              Chính sách ACK v{d.acked_policy_ver}/{kid.policy_version} · Lần cuối {fmtDateTimeVN(d.last_seen)}
                            </div>
                          </div>
                          <button type="button" className="btn btn-ghost btn-sm" style={{ color: "var(--coral)" }} onClick={() => revokeDev(d.id, d.label)}>
                            Gỡ
                          </button>
                        </div>
                      );
                    })
                  )}
                </div>

                {/* Footer Shortcuts */}
                <div className="row-between" style={{ paddingTop: 10, borderTop: "1px solid var(--line)" }}>
                  <div className="row">
                    <button
                      type="button"
                      className="btn btn-soft btn-sm"
                      onClick={() => {
                        pickKid(kid.id);
                        go("/rules");
                      }}
                    >
                      🎛️ Chỉnh quy tắc
                    </button>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => {
                        pickKid(kid.id);
                        go("/insights");
                      }}
                    >
                      📈 Thống kê
                    </button>
                  </div>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    style={{ color: "var(--coral)" }}
                    onClick={() => {
                      setDelKid(kid);
                      setDelName("");
                      setDelPw("");
                    }}
                  >
                    Xóa hồ sơ
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Add / Edit Kid Modal */}
      <SheetModal open={kidModal} title={editTarget ? "Cập nhật hồ sơ trẻ" : "Thêm hồ sơ trẻ mới"} onClose={() => setKidModal(false)}>
        <form className="stack" onSubmit={saveKid}>
          <div className="field">
            <label htmlFor="k-nick">Tên gọi của con</label>
            <input id="k-nick" className="input" maxLength={48} value={nick} onChange={(e) => setNick(e.target.value)} placeholder="VD: Bé An" required />
          </div>
          <div className="field">
            <label htmlFor="k-yr">Năm sinh (tùy chọn)</label>
            <input id="k-yr" type="number" min={2006} max={2030} className="input" value={byear} onChange={(e) => setByear(e.target.value)} />
          </div>
          <div className="field">
            <label>Chọn biểu tượng đồng hành</label>
            <div className="row">
              {KID_BADGES.map((b) => (
                <button
                  key={b.id}
                  type="button"
                  className={`btn btn-sm ${badge === b.id ? "btn-indigo" : ""}`}
                  onClick={() => setBadge(b.id)}
                >
                  {b.emoji} {b.label}
                </button>
              ))}
            </div>
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-ghost" onClick={() => setKidModal(false)}>
              Hủy
            </button>
            <button type="submit" className="btn btn-indigo" disabled={savingKid}>
              {savingKid ? "Đang lưu…" : "Lưu hồ sơ"}
            </button>
          </div>
        </form>
      </SheetModal>

      {/* Pairing Wizard Modal (NT1 Consent + 8-char Ticket) */}
      <SheetModal open={pairKid !== null} title={pairKid ? `Ghép máy tính cho ${pairKid.nickname}` : ""} onClose={() => setPairKid(null)}>
        {pairCode ? (
          <div className="stack">
            <div className="code-banner">{pairCode.formatted}</div>
            <p className="muted" style={{ textAlign: "center", margin: 0 }}>
              Mã dùng 1 lần có hiệu lực đến <strong>{fmtDateTimeVN(pairCode.expires_at)}</strong>. Nhập mã này vào biểu
              tượng OpenGuard Kids trên máy tính Windows của con.
            </p>
            <div className="row" style={{ justifyContent: "center" }}>
              <button
                type="button"
                className="btn btn-indigo"
                onClick={() => {
                  navigator.clipboard?.writeText(pairCode.formatted);
                  notify("Đã sao chép mã ghép đôi.", "ok");
                }}
              >
                📋 Sao chép mã
              </button>
              <button type="button" className="btn" onClick={() => setPairKid(null)}>
                Đóng
              </button>
            </div>
          </div>
        ) : (
          <form className="stack" onSubmit={generatePair}>
            {pairErr && <div className="notice notice-coral">{pairErr}</div>}
            <div className="notice notice-indigo" style={{ fontSize: "0.85rem" }}>
              {meta?.consent_text || "Xác nhận đồng thuận minh bạch theo NT1 và Nghị định 13/2023."}
            </div>
            <label className="row" style={{ alignItems: "flex-start", cursor: "pointer" }}>
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} style={{ width: 20, height: 20, marginTop: 2 }} />
              <span style={{ fontSize: "0.89rem" }}>
                Tôi đã trao đổi công khai với con và xác nhận cam kết minh bạch ({meta?.consent_version || "2026-v3"}).
              </span>
            </label>
            <div className="field">
              <label htmlFor="p-pw">Nhập mật khẩu phụ huynh</label>
              <input id="p-pw" type="password" className="input" value={pairPw} onChange={(e) => setPairPw(e.target.value)} required />
            </div>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button type="button" className="btn btn-ghost" onClick={() => setPairKid(null)}>
                Hủy
              </button>
              <button type="submit" className="btn btn-indigo" disabled={!consent || pairBusy}>
                {pairBusy ? "Đang tạo mã…" : "Tạo mã 8 ký tự"}
              </button>
            </div>
          </form>
        )}
      </SheetModal>

      {/* Delete Kid Modal */}
      <SheetModal open={delKid !== null} title={delKid ? `Xóa hồ sơ "${delKid.nickname}"` : ""} onClose={() => setDelKid(null)}>
        <form className="stack" onSubmit={confirmDeleteKid}>
          <div className="notice notice-coral">
            Toàn bộ lịch sử sử dụng, chính sách và kết nối thiết bị của <strong>{delKid?.nickname}</strong> sẽ bị xóa vĩnh viễn.
          </div>
          <div className="field">
            <label htmlFor="dk-name">Gõ đúng tên hồ sơ: {delKid?.nickname}</label>
            <input id="dk-name" className="input" value={delName} onChange={(e) => setDelName(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="dk-pw">Mật khẩu phụ huynh</label>
            <input id="dk-pw" type="password" className="input" value={delPw} onChange={(e) => setDelPw(e.target.value)} required />
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-ghost" onClick={() => setDelKid(null)}>
              Hủy
            </button>
            <button type="submit" className="btn btn-coral" disabled={delBusy}>
              {delBusy ? "Đang xóa…" : "Xác nhận xóa"}
            </button>
          </div>
        </form>
      </SheetModal>
    </div>
  );
}
