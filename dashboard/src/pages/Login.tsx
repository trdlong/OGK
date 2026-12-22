// Đăng nhập / đăng ký phụ huynh (F5.1): mật khẩu ≥ 10 ký tự có gợi ý độ mạnh, bước TOTP, thông báo khóa tạm.
import { FormEvent, useState } from "react";
import { api, ApiError, setCsrf } from "../api";
import { Logo } from "../components/Illustrations";
import { Button, Field, Tabs } from "../components/ui";
import { useApp } from "../state";

export function passwordStrength(pw: string): { level: number; text: string } {
  if (!pw) return { level: 0, text: "" };
  let score = 0;
  if (pw.length >= 10) score++;
  if (pw.length >= 14) score++;
  if (/[A-ZÀ-Ỹ]/.test(pw) && /[a-zà-ỹ]/.test(pw)) score++;
  if (/\d/.test(pw) && /[^A-Za-z0-9]/.test(pw)) score++;
  if (pw.length < 10) return { level: 1, text: `Cần ít nhất 10 ký tự (còn thiếu ${10 - pw.length})` };
  const texts = ["Yếu", "Yếu", "Tạm được", "Mạnh", "Rất mạnh"];
  return { level: Math.max(1, Math.min(4, score)), text: texts[score] };
}

export default function Login() {
  const { setMe } = useApp();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("Mẹ");
  const [totp, setTotp] = useState("");
  const [needTotp, setNeedTotp] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const strength = passwordStrength(password);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (mode === "register" && password.length < 10) {
      setError("Mật khẩu cần ít nhất 10 ký tự.");
      return;
    }
    setBusy(true);
    try {
      const body = mode === "login" ? { email, password, totp: needTotp ? totp : undefined } : { email, password, display_name: name };
      const r = await api<any>(mode === "login" ? "/auth/login" : "/auth/register", { method: "POST", body });
      setCsrf(r.csrf_token);
      setMe(r);
    } catch (err) {
      const ae = err as ApiError;
      if (ae.data?.detail?.totp_required) {
        setNeedTotp(true);
        setError(null);
      } else {
        setError(ae.message);
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="auth-page">
      <div className="auth-card">
        <div className="auth-hero">
          <Logo size={112} />
          <h1 className="wordmark">OGK</h1>
          <p className="wordmark-sub">OpenGuardKids</p>
          <p className="muted">Công cụ đồng hành, không phải phần mềm theo dõi lén.</p>
        </div>
        <div className="card stack">
          <Tabs
            label="Chọn đăng nhập hoặc đăng ký"
            items={[
              { value: "login", label: "Đăng nhập" },
              { value: "register", label: "Tạo tài khoản" },
            ]}
            value={mode}
            onChange={(v) => {
              setMode(v);
              setError(null);
              setNeedTotp(false);
            }}
          />
          <form className="stack" onSubmit={submit} noValidate>
            {mode === "register" && (
              <Field label="Con gọi bạn là" htmlFor="name" hint="Ví dụ: Mẹ, Bố, Bà. Tên này hiện cho trẻ biết ai đặt luật.">
                <input id="name" className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={60} required />
              </Field>
            )}
            <Field label="Email" htmlFor="email">
              <input id="email" className="input" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </Field>
            <Field label="Mật khẩu" htmlFor="password" hint={mode === "register" ? "Ít nhất 10 ký tự. Nên dùng một câu dễ nhớ." : undefined}>
              <input
                id="password"
                className="input"
                type="password"
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                aria-describedby={mode === "register" ? "pw-strength" : undefined}
              />
            </Field>
            {mode === "register" && password && (
              <div id="pw-strength" aria-live="polite">
                <div className="strength" data-level={strength.level} aria-hidden>
                  <span />
                  <span />
                  <span />
                  <span />
                </div>
                <span className="small muted">Độ mạnh: {strength.text}</span>
              </div>
            )}
            {needTotp && (
              <Field label="Mã xác thực 6 số" htmlFor="totp" hint="Mở ứng dụng xác thực trên điện thoại để lấy mã.">
                <input id="totp" className="input" inputMode="numeric" autoComplete="one-time-code" maxLength={8} value={totp} onChange={(e) => setTotp(e.target.value)} autoFocus />
              </Field>
            )}
            {error && (
              <div className="alert alert-danger" role="alert">
                {error}
              </div>
            )}
            <Button type="submit" block loading={busy}>
              {mode === "login" ? (needTotp ? "Xác nhận" : "Đăng nhập") : "Tạo tài khoản"}
            </Button>
          </form>
        </div>
        <p className="small muted" style={{ textAlign: "center", marginTop: "var(--space-4)" }}>
          OGK chỉ ghi tên ứng dụng, tên trang, thời lượng và thời điểm. Không đọc tin nhắn, không chụp màn hình.
        </p>
      </div>
    </main>
  );
}
