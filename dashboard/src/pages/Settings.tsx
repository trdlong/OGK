// Cài đặt: đổi mật khẩu, TOTP hai yếu tố (F5.1), tạm nghỉ 2 giờ (F4.6), "Xóa toàn bộ dữ liệu của con tôi"
// (F3.4 — xác nhận hai bước: gõ cụm xác nhận + nhập lại mật khẩu; theo dõi thiết bị xác nhận).
import { FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import { Badge, Button, Card, Field, Modal, useToast } from "../components/ui";
import { timeOnly, upcoming } from "../format";
import { useApp, useCurrentChild } from "../state";
import { passwordStrength } from "./Login";

function ChangePassword() {
  const toast = useToast();
  const [oldPw, setOld] = useState("");
  const [newPw, setNew] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const s = passwordStrength(newPw);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setErr(null);
    try {
      await api("/auth/change-password", { method: "POST", body: { old_password: oldPw, new_password: newPw } });
      toast("Đã đổi mật khẩu.");
      setOld("");
      setNew("");
    } catch (ex: any) {
      setErr(ex.message);
    }
  };
  return (
    <Card title="Đổi mật khẩu">
      <form className="stack" onSubmit={submit}>
        <Field label="Mật khẩu hiện tại" htmlFor="pw-old">
          <input id="pw-old" type="password" className="input" autoComplete="current-password" value={oldPw} onChange={(e) => setOld(e.target.value)} />
        </Field>
        <Field label="Mật khẩu mới (ít nhất 10 ký tự)" htmlFor="pw-new" hint={newPw ? `Độ mạnh: ${s.text}` : undefined}>
          <input id="pw-new" type="password" className="input" autoComplete="new-password" value={newPw} onChange={(e) => setNew(e.target.value)} />
        </Field>
        {err && <div className="alert alert-danger" role="alert">{err}</div>}
        <div><Button type="submit" disabled={!oldPw || newPw.length < 10}>Đổi mật khẩu</Button></div>
      </form>
    </Card>
  );
}

function TotpCard() {
  const { me, refreshMe } = useApp();
  const toast = useToast();
  const [setup, setSetup] = useState<{ secret: string; otpauth_uri: string } | null>(null);
  const [code, setCode] = useState("");
  const [pw, setPw] = useState("");
  const enabled = me?.parent?.totp_enabled;
  const start = async () => {
    try {
      setSetup(await api("/auth/totp/setup", { method: "POST", body: {} }));
    } catch (e: any) {
      toast(e.message, "error");
    }
  };
  const enable = async () => {
    try {
      await api("/auth/totp/enable", { method: "POST", body: { code } });
      toast("Đã bật xác thực hai yếu tố.");
      setSetup(null);
      setCode("");
      refreshMe();
    } catch (e: any) {
      toast(e.message, "error");
    }
  };
  const disable = async () => {
    try {
      await api("/auth/totp/disable", { method: "POST", body: { password: pw } });
      toast("Đã tắt xác thực hai yếu tố.");
      setPw("");
      refreshMe();
    } catch (e: any) {
      toast(e.message, "error");
    }
  };
  return (
    <Card title="Xác thực hai yếu tố (TOTP)" actions={<Badge tone={enabled ? "ok" : "neutral"}>{enabled ? "Đang bật" : "Đang tắt"}</Badge>}>
      {enabled ? (
        <div className="stack">
          <p className="small muted">Khi đăng nhập, bạn cần thêm mã 6 số từ ứng dụng xác thực.</p>
          <Field label="Nhập mật khẩu để tắt" htmlFor="totp-off-pw">
            <input id="totp-off-pw" type="password" className="input" value={pw} onChange={(e) => setPw(e.target.value)} />
          </Field>
          <div><Button variant="secondary" disabled={!pw} onClick={disable}>Tắt xác thực hai yếu tố</Button></div>
        </div>
      ) : setup ? (
        <div className="stack">
          <p className="small">Mở ứng dụng xác thực (ví dụ Google Authenticator, Microsoft Authenticator), chọn “Nhập khóa thủ công” và nhập khóa sau:</p>
          <code style={{ wordBreak: "break-all", background: "var(--color-surface-2)", padding: "var(--space-3)", borderRadius: "var(--radius-md)", fontSize: "var(--text-lg)", letterSpacing: "0.08em" }}>{setup.secret}</code>
          <Field label="Mã 6 số trong ứng dụng" htmlFor="totp-code">
            <input id="totp-code" className="input" inputMode="numeric" maxLength={8} value={code} onChange={(e) => setCode(e.target.value)} />
          </Field>
          <div className="row">
            <Button disabled={code.length < 6} onClick={enable}>Xác nhận và bật</Button>
            <Button variant="ghost" onClick={() => setSetup(null)}>Hủy</Button>
          </div>
        </div>
      ) : (
        <div className="stack">
          <p className="small muted">Thêm một lớp bảo vệ: kể cả khi lộ mật khẩu, người khác vẫn không đăng nhập được.</p>
          <div><Button variant="light" onClick={start}>Bật xác thực hai yếu tố</Button></div>
        </div>
      )}
    </Card>
  );
}

function PauseCard() {
  const { me, refreshMe } = useApp();
  const toast = useToast();
  const [pw, setPw] = useState("");
  const pause = upcoming(me?.parent?.pause_until);
  const set = async (minutes: number) => {
    try {
      await api("/settings/pause", { method: "POST", body: { password: pw, minutes } });
      toast(minutes ? "Đã tạm tắt kiểm soát 2 giờ. Máy của các con sẽ hiện thông báo." : "Đã bật lại kiểm soát.");
      setPw("");
      refreshMe();
    } catch (e: any) {
      toast(e.message, "error");
    }
  };
  return (
    <Card title="Tạm nghỉ của phụ huynh">
      <div className="stack">
        {pause ? <div className="alert alert-info">Đang tạm tắt kiểm soát đến {timeOnly(pause)}.</div> : <p className="small muted">Tạm dừng toàn bộ kiểm soát trong 2 giờ (ví dụ cả nhà xem phim). Việc này được ghi vào nhật ký và các con đều thấy.</p>}
        <Field label="Nhập mật khẩu để xác nhận" htmlFor="pause-pw">
          <input id="pause-pw" type="password" className="input" value={pw} onChange={(e) => setPw(e.target.value)} />
        </Field>
        <div className="row">
          {pause ? <Button disabled={!pw} onClick={() => set(0)}>Bật lại kiểm soát ngay</Button> : <Button variant="secondary" disabled={!pw} onClick={() => set(120)}>Tạm nghỉ 2 giờ</Button>}
        </div>
      </div>
    </Card>
  );
}

function WipeCard() {
  const child = useCurrentChild();
  const { meta, refreshChildren } = useApp();
  const toast = useToast();
  const [step, setStep] = useState<0 | 1 | 2>(0);
  const [confirm, setConfirm] = useState("");
  const [pw, setPw] = useState("");
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<{ id: string; name: string }[] | null>(null);
  const phrase = meta?.wipe_confirm_text ?? "XOA DU LIEU";

  useEffect(() => {
    if (!child || !pending?.length) return;
    const t = setInterval(async () => {
      try {
        const r = await api<{ pending_devices: { id: string; name: string }[] }>(`/children/${child.id}/wipe-status`);
        setPending(r.pending_devices);
        if (!r.pending_devices.length) toast("Máy của con đã xóa dữ liệu trong bộ nhớ đệm.");
      } catch {
        /* thử lại */
      }
    }, 3000);
    return () => clearInterval(t);
  }, [child, pending, toast]);

  if (!child) return null;
  const doWipe = async () => {
    setBusy(true);
    try {
      const r = await api<{ devices_pending: string[] }>(`/children/${child.id}/wipe`, { method: "POST", body: { password: pw, confirm_text: confirm } });
      toast(`Đã xóa toàn bộ dữ liệu của ${child.display_name} trên máy chủ.`);
      setPending(child.devices.filter((d) => r.devices_pending.includes(d.id)).map((d) => ({ id: d.id, name: d.name })));
      setStep(0);
      setPw("");
      setConfirm("");
      refreshChildren();
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setBusy(false);
    }
  };
  return (
    <Card title={`Xóa toàn bộ dữ liệu của ${child.display_name}`}>
      <div className="stack">
        <p className="small muted">Xóa mọi sự kiện, thống kê, yêu cầu và nhiệm vụ của con trên máy chủ VÀ trong bộ nhớ đệm trên máy của con. Không thể hoàn tác. Luật hiện tại vẫn được giữ để máy của con tiếp tục được bảo vệ.</p>
        {pending && pending.length > 0 && (
          <div className="alert alert-warn" role="status">
            Đang chờ thiết bị xác nhận: {pending.map((p) => p.name).join(", ")} (máy của con có thể đang tắt — sẽ xóa khi bật lại).
          </div>
        )}
        <div><Button variant="danger" onClick={() => setStep(1)}>Xóa toàn bộ dữ liệu của con tôi</Button></div>
      </div>
      <Modal
        open={step === 1}
        title="Bước 1/2 — Bạn chắc chắn chứ?"
        onClose={() => setStep(0)}
        actions={
          <>
            <Button variant="ghost" onClick={() => setStep(0)}>Hủy</Button>
            <Button variant="danger" disabled={confirm.trim().toUpperCase() !== phrase} onClick={() => setStep(2)}>Tiếp tục</Button>
          </>
        }
      >
        <div className="stack">
          <p>Toàn bộ dữ liệu sử dụng của <strong>{child.display_name}</strong> sẽ bị xóa vĩnh viễn trên máy chủ và trên máy của con.</p>
          <Field label={`Gõ “${phrase}” để xác nhận`} htmlFor="wipe-confirm">
            <input id="wipe-confirm" className="input" value={confirm} onChange={(e) => setConfirm(e.target.value)} autoComplete="off" />
          </Field>
        </div>
      </Modal>
      <Modal
        open={step === 2}
        title="Bước 2/2 — Nhập lại mật khẩu"
        onClose={() => setStep(0)}
        actions={
          <>
            <Button variant="ghost" onClick={() => setStep(0)}>Hủy</Button>
            <Button variant="danger" disabled={!pw} loading={busy} onClick={doWipe}>Xóa vĩnh viễn</Button>
          </>
        }
      >
        <Field label="Mật khẩu của bạn" htmlFor="wipe-pw">
          <input id="wipe-pw" type="password" className="input" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} />
        </Field>
      </Modal>
    </Card>
  );
}

export default function SettingsPage() {
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Cài đặt</h1>
          <p>Tài khoản, bảo mật và quyền riêng tư.</p>
        </div>
      </div>
      <div className="grid grid-2">
        <ChangePassword />
        <TotpCard />
        <PauseCard />
        <WipeCard />
      </div>
    </>
  );
}
