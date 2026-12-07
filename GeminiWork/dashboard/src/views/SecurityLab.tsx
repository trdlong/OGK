import React, { useEffect, useState } from "react";
import { OfflineQr } from "../components/Widgets";
import { fmtDateTimeVN } from "../lib/fmt";
import { req } from "../lib/http";
import { useStudio } from "../lib/store";

export function SecurityLab() {
  const { account, activeKid, meta, reloadSession, reloadKids, notify } = useStudio();

  // Password
  const [curPw, setCurPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [pwBusy, setPwBusy] = useState(false);

  // Offline QR TOTP 2FA
  const [tPw, setTPw] = useState("");
  const [tData, setTData] = useState<{ secret: string; otpauth_uri: string } | null>(null);
  const [tCode, setTCode] = useState("");
  const [tBusy, setTBusy] = useState(false);

  // Pause F4.6
  const [pausePw, setPausePw] = useState("");
  const [pauseMins, setPauseMins] = useState(60);
  const [pauseBusy, setPauseBusy] = useState(false);

  // Wipe F3.4
  const [wipePhrase, setWipePhrase] = useState("");
  const [wipePw, setWipePw] = useState("");
  const [wipeBusy, setWipeBusy] = useState(false);

  // Health & Ed25519 inspection
  const [health, setHealth] = useState<{ ok: boolean; version: string; policy_public_key: string } | null>(null);

  useEffect(() => {
    setWipePhrase("");
    setWipePw("");
  }, [activeKid?.id]);

  useEffect(() => {
    req<{ ok: boolean; version: string; policy_public_key: string }>("/health")
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  const rotatePw = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwBusy(true);
    try {
      const r = await req<{ revoked_sessions: number }>("/auth/password", {
        method: "POST",
        body: { current_password: curPw, new_password: newPw },
      });
      setCurPw("");
      setNewPw("");
      notify(`Đã đổi mật khẩu (đăng xuất ${r.revoked_sessions} phiên khác & đồng bộ khóa gỡ cài đặt).`, "ok");
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setPwBusy(false);
    }
  };

  const startTotp = async (e: React.FormEvent) => {
    e.preventDefault();
    setTBusy(true);
    try {
      const r = await req<{ secret: string; otpauth_uri: string }>("/auth/totp/begin", { method: "POST", body: { password: tPw } });
      setTData(r);
      notify("Đã tạo khóa 2FA ngoại tuyến — quét mã QR bằng ứng dụng xác thực.", "ok");
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setTBusy(false);
    }
  };

  const confirmTotp = async (e: React.FormEvent) => {
    e.preventDefault();
    setTBusy(true);
    try {
      await req("/auth/totp/confirm", { method: "POST", body: { password: tPw, code: tCode } });
      setTData(null);
      setTPw("");
      setTCode("");
      await reloadSession();
      notify("Đã kích hoạt bảo mật 2 bước (TOTP 2FA)!", "ok");
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setTBusy(false);
    }
  };

  const disableTotp = async (e: React.FormEvent) => {
    e.preventDefault();
    setTBusy(true);
    try {
      await req("/auth/totp/disable", { method: "POST", body: { password: tPw } });
      setTPw("");
      await reloadSession();
      notify("Đã tắt xác thực 2 bước.", "ok");
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setTBusy(false);
    }
  };

  const setPause = async (minutes: number) => {
    setPauseBusy(true);
    try {
      await req("/family/pause", { method: "POST", body: { password: pausePw, minutes } });
      setPausePw("");
      await reloadSession();
      notify(minutes > 0 ? `Đã bật Tạm nghỉ trong ${minutes} phút.` : "Đã tắt chế độ Tạm nghỉ.", "ok");
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setPauseBusy(false);
    }
  };

  const doWipe = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeKid) return;
    setWipeBusy(true);
    try {
      await req(`/family/kids/${activeKid.id}/wipe`, {
        method: "POST",
        body: { confirm_phrase: wipePhrase, password: wipePw },
      });
      setWipePhrase("");
      setWipePw("");
      notify(`Đã xóa sạch toàn bộ dữ liệu sử dụng của ${activeKid.nickname} trên cả máy chủ & máy con!`, "ok");
      await reloadKids();
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setWipeBusy(false);
    }
  };

  const phrase = meta?.wipe_phrase || "XOA DU LIEU";

  return (
    <div className="stack">
      <div>
        <h1 style={{ fontSize: "1.5rem" }}>Bảo mật tài khoản, Quyền riêng tư &amp; Thông số Lab</h1>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          Mật khẩu Argon2id, mã QR 2FA sinh cục bộ 100% ngoại tuyến, Chế độ Tạm nghỉ 2 giờ và Xóa sạch dữ liệu F3.4.
        </p>
      </div>

      {/* Live Cryptographic Posture Strip */}
      <div className="grid-3">
        <div className="bento-card stack-sm">
          <span className="muted">Dịch vụ GuardCore HTTPS</span>
          <strong>{health?.ok ? `✓ Trực tuyến (v${health.version})` : "Đang kiểm tra…"}</strong>
          <span className="muted">TLS 1.2+ · CSP strictly &apos;self&apos;</span>
        </div>
        <div className="bento-card stack-sm">
          <span className="muted">Khóa công khai Ed25519 (F4.3)</span>
          <span className="mono">{health?.policy_public_key ? health.policy_public_key.slice(0, 28) + "…" : "—"}</span>
          <span className="muted">Ký mọi gói chính sách gửi xuống Windows Agent</span>
        </div>
        <div className="bento-card stack-sm">
          <span className="muted">Chính sách lưu trữ (F3.4)</span>
          <strong>Tự xóa sau 90 ngày</strong>
          <span className="muted">Hoặc xóa tức thì theo yêu cầu bên dưới</span>
        </div>
      </div>

      <div className="grid-2">
        {/* Password Rotation */}
        <form className="bento-card stack" onSubmit={rotatePw}>
          <h3>Đổi mật khẩu (Argon2id)</h3>
          <p className="muted" style={{ margin: 0 }}>
            Tự động đăng xuất mọi trình duyệt khác và cập nhật mã xác thực gỡ cài đặt trên thiết bị.
          </p>
          <div className="field">
            <label htmlFor="s-curpw">Mật khẩu hiện tại</label>
            <input id="s-curpw" type="password" className="input" value={curPw} onChange={(e) => setCurPw(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="s-newpw">Mật khẩu mới (≥ 10 ký tự, hoa/thường/số/đặc biệt)</label>
            <input id="s-newpw" type="password" className="input" value={newPw} onChange={(e) => setNewPw(e.target.value)} required />
          </div>
          <button type="submit" className="btn btn-indigo" disabled={pwBusy}>
            {pwBusy ? "Đang cập nhật…" : "Cập nhật mật khẩu"}
          </button>
        </form>

        {/* TOTP 2FA with Offline SVG QR */}
        <div className="bento-card stack">
          <div className="row-between">
            <h3>Xác thực 2 bước (TOTP 2FA)</h3>
            <span className={`pill ${account?.totp_active ? "pill-sage" : "pill-neutral"}`}>
              {account?.totp_active ? "Đang bật" : "Đang tắt"}
            </span>
          </div>
          <p className="muted" style={{ margin: 0 }}>
            Mã QR được tạo trực tiếp trong trình duyệt (ISO 18004) — không gửi bí mật tới bất kỳ dịch vụ bên thứ ba nào.
          </p>

          {account?.totp_active ? (
            <form className="stack" onSubmit={disableTotp}>
              <div className="field">
                <label htmlFor="t-dis">Mật khẩu hiện tại để tắt 2FA</label>
                <input id="t-dis" type="password" className="input" value={tPw} onChange={(e) => setTPw(e.target.value)} required />
              </div>
              <button type="submit" className="btn btn-coral-soft" disabled={tBusy}>
                Tắt 2FA
              </button>
            </form>
          ) : tData ? (
            <form className="stack" onSubmit={confirmTotp}>
              <div style={{ display: "flex", justifyContent: "center" }}>
                <OfflineQr value={tData.otpauth_uri} size={168} />
              </div>
              <div className="mono" style={{ background: "var(--canvas)", padding: 10, borderRadius: 10, textAlign: "center" }}>
                {tData.secret}
              </div>
              <div className="field">
                <label htmlFor="t-code">Nhập mã 6 số để kích hoạt</label>
                <input
                  id="t-code"
                  className="input mono"
                  maxLength={6}
                  inputMode="numeric"
                  value={tCode}
                  onChange={(e) => setTCode(e.target.value.replace(/\D/g, ""))}
                  placeholder="123456"
                  required
                />
              </div>
              <div className="row">
                <button type="submit" className="btn btn-indigo" disabled={tBusy}>
                  Xác nhận bật 2FA
                </button>
                <button type="button" className="btn btn-ghost" onClick={() => setTData(null)}>
                  Hủy
                </button>
              </div>
            </form>
          ) : (
            <form className="stack" onSubmit={startTotp}>
              <div className="field">
                <label htmlFor="t-pw">Nhập mật khẩu để khởi tạo khóa 2FA</label>
                <input id="t-pw" type="password" className="input" value={tPw} onChange={(e) => setTPw(e.target.value)} required />
              </div>
              <button type="submit" className="btn btn-soft" disabled={tBusy}>
                Khởi tạo mã QR 2FA
              </button>
            </form>
          )}
        </div>
      </div>

      {/* Parent Pause Mode (F4.6) */}
      <div className="bento-card stack">
        <div className="row-between">
          <div>
            <h3>☕ Chế độ Phụ huynh tạm nghỉ (F4.6 — tối đa 2 giờ)</h3>
            <span className="muted">Tạm ngưng mọi giới hạn khi bố mẹ mượn máy tính của con; tự bật lại khi hết giờ và hiển thị công khai.</span>
          </div>
          {account?.pause_until && <span className="pill pill-gold">Đang tạm nghỉ đến {fmtDateTimeVN(account.pause_until)}</span>}
        </div>
        <div className="row">
          <input type="password" className="input" style={{ maxWidth: 260 }} placeholder="Mật khẩu phụ huynh" value={pausePw} onChange={(e) => setPausePw(e.target.value)} />
          {!account?.pause_until ? (
            <>
              <select className="input" style={{ width: "auto" }} value={pauseMins} onChange={(e) => setPauseMins(Number(e.target.value))}>
                <option value={30}>30 phút</option>
                <option value={60}>1 giờ</option>
                <option value={120}>2 giờ (tối đa)</option>
              </select>
              <button type="button" className="btn btn-indigo" disabled={pauseBusy || !pausePw} onClick={() => setPause(pauseMins)}>
                Bật Tạm nghỉ
              </button>
            </>
          ) : (
            <button type="button" className="btn btn-coral-soft" disabled={pauseBusy || !pausePw} onClick={() => setPause(0)}>
              Tắt Tạm nghỉ ngay
            </button>
          )}
        </div>
      </div>

      {/* F3.4 Data Wipe */}
      {activeKid && (
        <form className="bento-card stack" style={{ borderColor: "var(--coral-border)" }} onSubmit={doWipe}>
          <h3 style={{ color: "var(--coral)" }}>🗑️ Xóa toàn bộ dữ liệu của {activeKid.nickname} (F3.4)</h3>
          <p className="muted" style={{ margin: 0 }}>
            Xóa sạch toàn bộ sự kiện, thời lượng hàng ngày và yêu cầu đồng thời trên máy chủ và bộ đệm SQLite của máy con.
          </p>
          <div className="grid-2">
            <div className="field">
              <label htmlFor="w-ph">Gõ chính xác: {phrase}</label>
              <input id="w-ph" className="input mono" value={wipePhrase} onChange={(e) => setWipePhrase(e.target.value)} placeholder={phrase} required />
            </div>
            <div className="field">
              <label htmlFor="w-pw">Mật khẩu phụ huynh</label>
              <input id="w-pw" type="password" className="input" value={wipePw} onChange={(e) => setWipePw(e.target.value)} required />
            </div>
          </div>
          <div className="row">
            <button type="submit" className="btn btn-coral" disabled={wipeBusy}>
              {wipeBusy ? "Đang xóa…" : `Xóa toàn bộ dữ liệu của ${activeKid.nickname}`}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
