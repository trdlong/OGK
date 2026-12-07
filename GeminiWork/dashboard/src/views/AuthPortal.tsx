import React, { useState } from "react";
import { ThemeButton } from "../components/Widgets";
import { HttpError, req } from "../lib/http";
import { go, useStudio } from "../lib/store";

function pwRules(pw: string) {
  return [
    { ok: pw.length >= 10, t: "≥ 10 ký tự" },
    { ok: /\p{Lu}/u.test(pw), t: "Chữ hoa" },
    { ok: /\p{Ll}/u.test(pw), t: "Chữ thường" },
    { ok: /\d/.test(pw), t: "Chữ số" },
    { ok: /[^A-Za-z0-9\s]/.test(pw), t: "Ký tự đặc biệt" },
  ];
}

export function AuthPortal() {
  const { reloadSession, notify } = useStudio();
  const [tab, setTab] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("Mẹ Thảo");
  const [totp, setTotp] = useState("");
  const [askTotp, setAskTotp] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      if (tab === "login") {
        await req("/auth/login", { method: "POST", body: { email, password, totp: askTotp ? totp : null } });
      } else {
        await req("/auth/register", { method: "POST", body: { email, password, full_name: fullName } });
      }
      const s = await reloadSession();
      notify("Chào mừng bạn quay lại OpenGuard Kids!", "ok");
      go(s?.role === "admin" ? "/ops" : "/");
    } catch (ex) {
      if (ex instanceof HttpError && ex.detail && typeof ex.detail === "object" && "totp_required" in ex.detail) {
        setAskTotp(true);
        setErr("Tài khoản đã bật 2FA. Nhập mã 6 số từ ứng dụng xác thực.");
      } else {
        setErr((ex as Error).message || "Đăng nhập không thành công.");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-split">
      {/* Left Editorial Brand Canvas */}
      <section className="auth-brand-pane" aria-label="Giới thiệu OpenGuard Kids">
        <div className="row-between">
          <div className="row">
            <div style={{ width: 42, height: 42, borderRadius: 13, background: "#E05A47", display: "grid", placeItems: "center", fontWeight: 800, color: "#fff" }}>
              OGK
            </div>
            <div>
              <div style={{ fontWeight: 800, fontSize: "1.12rem" }}>OpenGuard Kids</div>
              <div style={{ fontSize: "0.8rem", opacity: 0.78 }}>GuardCore v3 · Khoa CNTT, HCMUS</div>
            </div>
          </div>
          <span className="pill" style={{ background: "rgba(255,255,255,0.14)", color: "#fff" }}>
            100% Ngoại tuyến · Zero CDN
          </span>
        </div>

        <div className="stack" style={{ maxWidth: 480 }}>
          <h1 style={{ fontSize: "2.1rem", lineHeight: 1.18 }}>
            Công cụ đồng hành cùng con, <span style={{ color: "#FF9F8F" }}>không phải phần mềm theo dõi lén.</span>
          </h1>
          <p style={{ opacity: 0.88, margin: 0, fontSize: "0.98rem" }}>
            Quản lý thời gian sử dụng máy tính, lọc website tại tầng DNS cục bộ và đối thoại hai chiều tôn trọng quyền
            riêng tư của trẻ theo 6 nguyên tắc minh bạch NT1–NT6.
          </p>
          <div className="grid-2" style={{ marginTop: 8 }}>
            <div style={{ background: "rgba(255,255,255,0.08)", borderRadius: 14, padding: 14 }}>
              <strong>🛡️ Minh bạch NT1 &amp; NT5</strong>
              <div style={{ fontSize: "0.82rem", opacity: 0.82, marginTop: 4 }}>
                Con xem đúng 100% báo cáo và lịch sử thay đổi luật của bố mẹ.
              </div>
            </div>
            <div style={{ background: "rgba(255,255,255,0.08)", borderRadius: 14, padding: 14 }}>
              <strong>🔒 Bảo mật M1–M6</strong>
              <div style={{ fontSize: "0.82rem", opacity: 0.82, marginTop: 4 }}>
                TLS SPKI Pinning, Ed25519 ký chính sách, Argon2id và Audit SHA-256.
              </div>
            </div>
          </div>
        </div>

        <div style={{ fontSize: "0.82rem", opacity: 0.78 }}>
          Cam kết DANH MỤC CẤM: Không đọc tin nhắn/email · Không chụp màn hình · Không keylogger · Không chế độ ẩn.
        </div>
      </section>

      {/* Right Auth Form */}
      <section className="auth-form-pane">
        <div className="auth-box">
          <div className="row-between">
            <h2 style={{ fontSize: "1.25rem" }}>{tab === "login" ? "Đăng nhập" : "Tạo tài khoản gia đình"}</h2>
            <ThemeButton />
          </div>

          <div className="sub-pills" role="tablist">
            <button
              type="button"
              role="tab"
              className="sub-pill"
              aria-selected={tab === "login"}
              onClick={() => {
                setTab("login");
                setErr(null);
                setAskTotp(false);
              }}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              role="tab"
              className="sub-pill"
              aria-selected={tab === "register"}
              onClick={() => {
                setTab("register");
                setErr(null);
                setAskTotp(false);
              }}
            >
              Đăng ký mới
            </button>
          </div>

          {err && <div className="notice notice-coral">{err}</div>}

          <form className="stack" onSubmit={submit}>
            {tab === "register" && (
              <div className="field">
                <label htmlFor="f-name">Tên hiển thị (con sẽ nhìn thấy tên này)</label>
                <input id="f-name" className="input" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
              </div>
            )}
            <div className="field">
              <label htmlFor="f-email">Email</label>
              <input
                id="f-email"
                type="email"
                className="input"
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="parent@guard.lab"
                required
              />
            </div>
            <div className="field">
              <label htmlFor="f-pw">Mật khẩu</label>
              <input
                id="f-pw"
                type="password"
                className="input"
                autoComplete={tab === "login" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              {tab === "register" && (
                <div className="chip-wrap" style={{ marginTop: 4 }}>
                  {pwRules(password).map((r) => (
                    <span key={r.t} className={`pill ${r.ok ? "pill-sage" : "pill-neutral"}`}>
                      {r.ok ? "✓" : "•"} {r.t}
                    </span>
                  ))}
                </div>
              )}
            </div>
            {askTotp && (
              <div className="field">
                <label htmlFor="f-totp">Mã 6 số từ ứng dụng xác thực (2FA)</label>
                <input
                  id="f-totp"
                  className="input mono"
                  maxLength={6}
                  inputMode="numeric"
                  value={totp}
                  onChange={(e) => setTotp(e.target.value.replace(/\D/g, ""))}
                  placeholder="123456"
                  required
                />
              </div>
            )}
            <button type="submit" className="btn btn-indigo" disabled={busy}>
              {busy ? "Đang xác thực…" : tab === "login" ? "Vào không gian gia đình" : "Tạo tài khoản"}
            </button>
          </form>

          {tab === "login" && (
            <div style={{ background: "var(--canvas)", border: "1px solid var(--line)", borderRadius: 12, padding: 12 }} className="stack-sm">
              <div className="muted" style={{ fontWeight: 600, fontSize: "0.8rem" }}>
                Điền nhanh tài khoản Demo phòng Lab:
              </div>
              <div className="row">
                <button
                  type="button"
                  className="btn btn-soft btn-sm"
                  onClick={() => {
                    setEmail("parent@guard.lab");
                    setPassword("GuardParent#2026");
                    setAskTotp(false);
                    setErr(null);
                  }}
                >
                  Phụ huynh Demo
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => {
                    setEmail("ops@guard.lab");
                    setPassword("GuardAdmin#2026");
                    setAskTotp(false);
                    setErr(null);
                  }}
                >
                  Quản trị Lab (Admin)
                </button>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
