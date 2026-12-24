// Thành phần giao diện dùng chung (mục 8.1): Button, Card, Badge, Tabs, Modal, Toast, Switch, bảng có
// phân trang, trạng thái rỗng/đang tải/lỗi. Tất cả dùng biến CSS trong tokens.css.
import { createContext, ReactNode, useCallback, useContext, useEffect, useId, useRef, useState } from "react";
import { Mascot } from "./Illustrations";

type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "light" | "ghost" | "danger" | "sun";
  size?: "md" | "sm";
  block?: boolean;
  loading?: boolean;
};

export function Button({ variant = "primary", size = "md", block, loading, className = "", children, disabled, ...rest }: BtnProps) {
  return (
    <button
      className={`btn btn-${variant} ${size === "sm" ? "btn-sm" : ""} ${block ? "btn-block" : ""} ${className}`}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading ? <span className="spinner" style={{ width: 18, height: 18, borderWidth: 2 }} aria-hidden /> : null}
      {children}
    </button>
  );
}

export function Card({ title, actions, children, className = "", as = "section" }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string; as?: "section" | "div" | "article" }) {
  const Tag = as as any;
  return (
    <Tag className={`card ${className}`}>
      {(title || actions) && (
        <div className="card-head">
          {title ? <h2>{title}</h2> : <span />}
          {actions}
        </div>
      )}
      {children}
    </Tag>
  );
}

export function Badge({ tone = "neutral", children }: { tone?: "neutral" | "ok" | "warn" | "danger" | "info"; children: ReactNode }) {
  return <span className={`badge ${tone !== "neutral" ? `badge-${tone}` : ""}`}>{children}</span>;
}

export function Tabs<T extends string>({ items, value, onChange, label }: { items: { value: T; label: string }[]; value: T; onChange: (v: T) => void; label: string }) {
  return (
    <div className="tabs" role="tablist" aria-label={label}>
      {items.map((it) => (
        <button key={it.value} role="tab" aria-selected={value === it.value} onClick={() => onChange(it.value)} type="button">
          {it.label}
        </button>
      ))}
    </div>
  );
}

export function Seg<T extends string>({ items, value, onChange, label, disabled }: { items: { value: T; label: string }[]; value: T; onChange: (v: T) => void; label: string; disabled?: boolean }) {
  return (
    <div className="seg" role="group" aria-label={label}>
      {items.map((it) => (
        <button key={it.value} type="button" aria-pressed={value === it.value} disabled={disabled} onClick={() => onChange(it.value)}>
          {it.label}
        </button>
      ))}
    </div>
  );
}

export function Modal({ open, title, onClose, children, actions, labelledBy }: { open: boolean; title: string; onClose: () => void; children: ReactNode; actions?: ReactNode; labelledBy?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const id = useId();
  // Giữ onClose mới nhất trong ref: trang cha tự làm mới 5 giây một lần và tạo hàm onClose mới; nếu để nó trong
  // danh sách phụ thuộc thì hộp thoại đặt lại con trỏ về ô đầu tiên trong lúc người dùng đang gõ mật khẩu.
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    const el = ref.current;
    const focusables = () => Array.from(el?.querySelectorAll<HTMLElement>("button, [href], input, select, textarea, [tabindex]:not([tabindex='-1'])") ?? []).filter((x) => !x.hasAttribute("disabled"));
    setTimeout(() => focusables()[0]?.focus(), 30);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close.current();
      if (e.key === "Tab") {
        const f = focusables();
        if (!f.length) return;
        if (e.shiftKey && document.activeElement === f[0]) {
          e.preventDefault();
          f[f.length - 1].focus();
        } else if (!e.shiftKey && document.activeElement === f[f.length - 1]) {
          e.preventDefault();
          f[0].focus();
        }
      }
    };
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
      prev?.focus();
    };
  }, [open]);
  if (!open) return null;
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby={labelledBy ?? id} ref={ref}>
        <h2 id={labelledBy ?? id}>{title}</h2>
        {children}
        {actions && <div className="modal-actions">{actions}</div>}
      </div>
    </div>
  );
}

type Toast = { id: number; text: string; tone: "ok" | "error" | "info" };
const ToastCtx = createContext<(text: string, tone?: Toast["tone"]) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((text: string, tone: Toast["tone"] = "ok") => {
    const id = Date.now() + Math.random();
    setItems((xs) => [...xs.slice(-2), { id, text, tone }]);
    setTimeout(() => setItems((xs) => xs.filter((t) => t.id !== id)), 5000);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className={`toast toast-${t.tone}`}>
            {t.text}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

export const useToast = () => useContext(ToastCtx);

export function Switch({ checked, onChange, label, disabled, description }: { checked: boolean; onChange: (v: boolean) => void; label: string; disabled?: boolean; description?: string }) {
  return (
    <label className="switch">
      <input type="checkbox" role="switch" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} aria-checked={checked} />
      <span className="track" aria-hidden />
      <span>
        <span style={{ fontWeight: 600 }}>{label}</span>
        {description && <span className="muted small" style={{ display: "block" }}>{description}</span>}
      </span>
    </label>
  );
}

export function Field({ label, hint, error, children, htmlFor }: { label: string; hint?: string; error?: string; children: ReactNode; htmlFor: string }) {
  return (
    <div className="field">
      <label htmlFor={htmlFor}>{label}</label>
      {children}
      {hint && !error && <span className="hint" id={`${htmlFor}-hint`}>{hint}</span>}
      {error && <span className="error-text" role="alert">{error}</span>}
    </div>
  );
}

export function Pager({ page, pageSize, total, onPage }: { page: number; pageSize: number; total: number; onPage: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <nav className="pager" aria-label="Phân trang">
      <span className="muted small">
        Trang {page}/{pages} · {total} mục
      </span>
      <div className="row">
        <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          ← Trước
        </Button>
        <Button variant="secondary" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>
          Sau →
        </Button>
      </div>
    </nav>
  );
}

export function EmptyState({ title, text, action, mood = "happy" }: { title: string; text?: string; action?: ReactNode; mood?: "happy" | "sleep" | "oops" }) {
  return (
    <div className="state">
      <Mascot mood={mood} size={88} />
      <h3>{title}</h3>
      {text && <p>{text}</p>}
      {action}
    </div>
  );
}

export function LoadingState({ text = "Đang tải…", rows = 3 }: { text?: string; rows?: number }) {
  return (
    <div aria-busy="true" aria-live="polite" className="stack" style={{ padding: "var(--space-2) 0" }}>
      <span className="sr-only">{text}</span>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="skeleton" style={{ height: i === 0 ? 28 : 18, width: `${90 - i * 15}%` }} />
      ))}
    </div>
  );
}

export function ErrorState({ text, onRetry }: { text: string; onRetry?: () => void }) {
  return (
    <div className="state" role="alert">
      <Mascot mood="oops" size={80} />
      <h3>Chưa tải được dữ liệu</h3>
      <p>{text}</p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          Thử lại
        </Button>
      )}
    </div>
  );
}

export function ProgressRing({ value, max, size = 88, label }: { value: number; max: number; size?: number; label: string }) {
  const pct = max > 0 ? Math.min(1, value / max) : value > 0 ? 1 : 0;
  const r = (size - 12) / 2;
  const c = 2 * Math.PI * r;
  const over = value >= max && value > 0;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={label}>
      <circle cx={size / 2} cy={size / 2} r={r} stroke="var(--color-surface-2)" strokeWidth="10" fill="none" />
      {pct > 0 && ( // đầu nét bo tròn nên vòng 0% vẫn hiện thành một chấm nếu vẽ
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={over ? "var(--color-coral)" : pct > 0.8 ? "var(--chart-2)" : "var(--color-primary)"}
          strokeWidth="10"
          fill="none"
          strokeDasharray={`${c * pct} ${c}`}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      )}
      <text x="50%" y="50%" dominantBaseline="central" textAnchor="middle" fontSize={size / 4.4} fontWeight="800" fill="var(--color-text)">
        {Math.round(pct * 100)}%
      </text>
    </svg>
  );
}

/** Hook tải dữ liệu đơn giản: trả về {data, error, loading, reload}. */
export function useLoad<T>(fn: () => Promise<T>, deps: any[]) {
  const [state, setState] = useState<{ data: T | null; error: string | null; loading: boolean }>({ data: null, error: null, loading: true });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    fn()
      .then((data) => alive && setState({ data, error: null, loading: false }))
      .catch((e) => alive && setState({ data: null, error: e?.message ?? "Lỗi không xác định", loading: false }));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { ...state, reload: () => setTick((t) => t + 1), setData: (d: T) => setState((s) => ({ ...s, data: d })) };
}
