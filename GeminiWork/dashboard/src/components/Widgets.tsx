import React, { useEffect, useMemo, useRef } from "react";
import { badgeMeta, fmtMin } from "../lib/fmt";
import { useStudio } from "../lib/store";

/* ---------- Mascot Emblem ---------- */
export function KidAvatar({ badge, size = 46 }: { badge?: string | null; size?: number }) {
  const m = badgeMeta(badge);
  return (
    <div
      style={{
        width: size,
        height: size,
        borderRadius: Math.round(size * 0.3),
        background: m.tint,
        display: "grid",
        placeItems: "center",
        fontSize: Math.round(size * 0.54),
        flexShrink: 0,
        border: "1px solid var(--line)",
      }}
      aria-hidden="true"
    >
      {m.emoji}
    </div>
  );
}

/* ---------- Radial Time Arc ---------- */
export function TimeArc({ used, quota, size = 96 }: { used: number; quota: number; size?: number }) {
  const pct = quota > 0 ? Math.min(100, Math.round((used / quota) * 100)) : 0;
  const r = 38;
  const c = 2 * Math.PI * r;
  const off = c - (c * pct) / 100;
  const stroke = pct >= 95 ? "var(--coral)" : pct >= 78 ? "var(--gold)" : "var(--indigo)";
  return (
    <div style={{ position: "relative", width: size, height: size, flexShrink: 0 }}>
      <svg width={size} height={size} viewBox="0 0 96 96" role="img" aria-label={`Đã dùng ${used}/${quota} phút`}>
        <circle cx="48" cy="48" r={r} fill="none" stroke="var(--canvas-2)" strokeWidth="9" />
        <circle
          cx="48"
          cy="48"
          r={r}
          fill="none"
          stroke={stroke}
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={off}
          transform="rotate(-90 48 48)"
        />
      </svg>
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <strong style={{ fontSize: "1.02rem" }}>{pct}%</strong>
        <span style={{ fontSize: "0.68rem", color: "var(--ink-muted)" }}>{used}p</span>
      </div>
    </div>
  );
}

/* ---------- Focus-Stable Sheet Modal (NEVER steals focus on keystroke or SSE refresh!) ---------- */
export function SheetModal({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const closeRef = useRef(onClose);
  const prevOpen = useRef(false);
  useEffect(() => {
    closeRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!open) {
      prevOpen.current = false;
      return;
    }
    const restore = document.activeElement as HTMLElement | null;
    if (!prevOpen.current) {
      prevOpen.current = true;
      const target = ref.current?.querySelector<HTMLElement>(
        "input:not([disabled]), select:not([disabled]), textarea:not([disabled]), button:not([disabled])"
      );
      (target || ref.current)?.focus();
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") closeRef.current();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      restore?.focus?.();
    };
  }, [open]);

  if (!open) return null;
  return (
    <div
      className="modal-overlay"
      role="presentation"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) closeRef.current();
      }}
    >
      <div ref={ref} className="modal-sheet" role="dialog" aria-modal="true" aria-label={title} tabIndex={-1}>
        <div className="row-between">
          <h2 style={{ fontSize: "1.14rem" }}>{title}</h2>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => closeRef.current()} aria-label="Đóng">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

/* ---------- Theme Switcher ---------- */
export function ThemeButton() {
  const { theme, flipTheme } = useStudio();
  return (
    <button
      type="button"
      className="btn btn-ghost btn-sm"
      onClick={flipTheme}
      aria-label={theme === "light" ? "Bật chế độ tối" : "Bật chế độ sáng"}
    >
      {theme === "light" ? "🌙 Tối" : "☀️ Sáng"}
    </button>
  );
}

/* ---------- Dual-Layer SVG Usage Bar + Smooth Trend Chart (Zero external charting libs) ---------- */
export function UsageBarChart({
  points,
  accent = "var(--indigo)",
  height = 205,
}: {
  points: { label: string; value: number; hint?: string }[];
  accent?: string;
  height?: number;
}) {
  if (!points.length || points.every((p) => p.value === 0)) {
    return <p className="muted" style={{ textAlign: "center", padding: "22px 0" }}>Chưa có dữ liệu sử dụng trong giai đoạn này.</p>;
  }
  const hi = Math.max(15, ...points.map((p) => p.value));
  const ceilVal = Math.ceil(hi / 15) * 15;
  const vw = Math.max(380, points.length * 46);
  const pL = 40, pR = 14, pT = 20, pB = 34;
  const w = vw - pL - pR;
  const h = height - pT - pB;
  const step = w / points.length;
  const bw = Math.max(10, Math.min(30, step * 0.56));
  const stride = points.length > 14 ? Math.ceil(points.length / 9) : 1;

  const linePath = points
    .map((pt, i) => {
      const cx = pL + i * step + step / 2;
      const cy = pT + h - (pt.value / ceilVal) * h;
      return `${i === 0 ? "M" : "L"}${cx.toFixed(1)},${cy.toFixed(1)}`;
    })
    .join(" ");

  return (
    <div style={{ width: "100%", overflowX: "auto" }}>
      <svg viewBox={`0 0 ${vw} ${height}`} style={{ width: "100%", height: "auto", minHeight: height, display: "block" }} role="img" aria-label="Biểu đồ thời lượng sử dụng">
        {[0, Math.round(ceilVal / 2), ceilVal].map((t) => {
          const y = pT + h - (t / ceilVal) * h;
          return (
            <g key={t}>
              <line x1={pL} y1={y} x2={vw - pR} y2={y} stroke="var(--line)" strokeDasharray="3 4" />
              <text x={pL - 8} y={y + 4} textAnchor="end" fontSize="11" fill="var(--ink-muted)">
                {t}
              </text>
            </g>
          );
        })}
        {points.map((pt, i) => {
          const bh = Math.max(pt.value > 0 ? 4 : 0, (pt.value / ceilVal) * h);
          const x = pL + i * step + (step - bw) / 2;
          const y = pT + h - bh;
          return (
            <g key={`${pt.label}-${i}`}>
              <title>{pt.hint || `${pt.label}: ${fmtMin(pt.value)}`}</title>
              <rect x={x} y={y} width={bw} height={bh} rx={6} fill={accent} opacity={0.26} />
              <rect x={x} y={y} width={bw} height={Math.min(bh, 4)} rx={2} fill={accent} />
              {(i % stride === 0 || i === points.length - 1) && (
                <text x={x + bw / 2} y={height - 10} textAnchor="middle" fontSize="10.5" fill="var(--ink-muted)">
                  {pt.label}
                </text>
              )}
            </g>
          );
        })}
        <path d={linePath} fill="none" stroke={accent} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
        {points.map((pt, i) => {
          const cx = pL + i * step + step / 2;
          const cy = pT + h - (pt.value / ceilVal) * h;
          return <circle key={i} cx={cx} cy={cy} r={3.5} fill="var(--card)" stroke={accent} strokeWidth="2.2" />;
        })}
      </svg>
    </div>
  );
}

/* ---------- 100% Offline ISO/IEC 18004 QR Code SVG Generator for TOTP 2FA ---------- */
const QR_VER: [number, number, number, number, number[]][] = [
  [1, 26, 7, 1, []],
  [2, 44, 10, 1, [6, 18]],
  [3, 70, 15, 1, [6, 22]],
  [4, 100, 20, 1, [6, 26]],
  [5, 134, 26, 1, [6, 30]],
  [6, 172, 18, 2, [6, 34]],
  [7, 196, 20, 2, [6, 22, 38]],
  [8, 242, 24, 2, [6, 24, 42]],
  [9, 292, 30, 2, [6, 26, 46]],
  [10, 346, 18, 4, [6, 28, 50]],
];
const EXP = new Uint8Array(512);
const LOG = new Uint8Array(256);
(() => {
  let v = 1;
  for (let i = 0; i < 255; i++) {
    EXP[i] = v;
    LOG[v] = i;
    v = (v << 1) ^ (v & 0x80 ? 0x11d : 0);
  }
  for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
})();

function rsEcc(data: Uint8Array, deg: number): Uint8Array {
  let gen = new Uint8Array([1]);
  for (let i = 0; i < deg; i++) {
    const nxt = new Uint8Array(gen.length + 1);
    for (let j = 0; j < gen.length; j++) {
      nxt[j] ^= gen[j];
      nxt[j + 1] ^= gen[j] ? EXP[LOG[gen[j]] + i] : 0;
    }
    gen = nxt;
  }
  const rem = new Uint8Array(deg);
  for (const b of data) {
    const f = b ^ rem[0];
    rem.copyWithin(0, 1);
    rem[deg - 1] = 0;
    if (f) for (let j = 0; j < deg; j++) if (gen[j + 1]) rem[j] ^= EXP[LOG[gen[j + 1]] + LOG[f]];
  }
  return rem;
}

function buildQr(text: string): boolean[][] | null {
  const bytes = new TextEncoder().encode(text);
  const spec = QR_VER.find(([v, tot, ecc, blk]) => bytes.length + (v < 10 ? 2 : 3) <= tot - ecc * blk);
  if (!spec) return null;
  const [ver, totCw, eccPer, nBlk, align] = spec;
  const dataCw = totCw - eccPer * nBlk;
  const bits: number[] = [];
  const push = (val: number, len: number) => {
    for (let i = len - 1; i >= 0; i--) bits.push((val >> i) & 1);
  };
  push(4, 4);
  push(bytes.length, ver < 10 ? 8 : 16);
  for (const b of bytes) push(b, 8);
  for (let i = 0; i < 4 && bits.length < dataCw * 8; i++) bits.push(0);
  while (bits.length % 8) bits.push(0);
  for (let p = 0; bits.length < dataCw * 8; p++) push(p % 2 ? 0x11 : 0xec, 8);
  const data = new Uint8Array(dataCw);
  for (let i = 0; i < dataCw; i++) {
    let x = 0;
    for (let b = 0; b < 8; b++) x = (x << 1) | bits[i * 8 + b];
    data[i] = x;
  }
  const shortLen = Math.floor(dataCw / nBlk);
  const numShort = nBlk - (dataCw % nBlk);
  const dBlks: Uint8Array[] = [];
  const eBlks: Uint8Array[] = [];
  let off = 0;
  for (let b = 0; b < nBlk; b++) {
    const l = b < numShort ? shortLen : shortLen + 1;
    const slice = data.subarray(off, off + l);
    off += l;
    dBlks.push(slice);
    eBlks.push(rsEcc(slice, eccPer));
  }
  const cws: number[] = [];
  for (let i = 0; i < shortLen + 1; i++) for (const blk of dBlks) if (i < blk.length) cws.push(blk[i]);
  for (let i = 0; i < eccPer; i++) for (const blk of eBlks) cws.push(blk[i]);

  const n = ver * 4 + 17;
  const mod: boolean[][] = Array.from({ length: n }, () => Array(n).fill(false));
  const fn: boolean[][] = Array.from({ length: n }, () => Array(n).fill(false));
  const setF = (r: number, c: number, d: boolean) => {
    if (r >= 0 && r < n && c >= 0 && c < n) {
      mod[r][c] = d;
      fn[r][c] = true;
    }
  };
  for (const [tr, tc] of [[0, 0], [0, n - 7], [n - 7, 0]]) {
    for (let dr = -1; dr <= 7; dr++)
      for (let dc = -1; dc <= 7; dc++)
        setF(tr + dr, tc + dc, Math.max(Math.abs(dr - 3), Math.abs(dc - 3)) !== 2 && Math.max(Math.abs(dr - 3), Math.abs(dc - 3)) !== 4);
  }
  for (let i = 8; i < n - 8; i++) {
    setF(6, i, i % 2 === 0);
    setF(i, 6, i % 2 === 0);
  }
  for (const ar of align)
    for (const ac of align) {
      if ((ar === 6 && ac === 6) || (ar === 6 && ac === n - 7) || (ar === n - 7 && ac === 6)) continue;
      for (let dr = -2; dr <= 2; dr++) for (let dc = -2; dc <= 2; dc++) setF(ar + dr, ac + dc, Math.max(Math.abs(dr), Math.abs(dc)) !== 1);
    }
  for (let i = 0; i <= 8; i++) {
    if (!fn[8][i]) setF(8, i, false);
    if (!fn[i][8]) setF(i, 8, false);
  }
  for (let i = n - 8; i < n; i++) {
    setF(8, i, false);
    setF(i, 8, false);
  }
  setF(n - 8, 8, true);
  if (ver >= 7) {
    let r = ver;
    for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >> 11) * 0x1f25);
    const vb = (ver << 12) | r;
    for (let i = 0; i < 18; i++) {
      const bit = ((vb >> i) & 1) === 1;
      setF(n - 11 + (i % 3), Math.floor(i / 3), bit);
      setF(Math.floor(i / 3), n - 11 + (i % 3), bit);
    }
  }
  const cwBits: boolean[] = [];
  for (const cw of cws) for (let b = 7; b >= 0; b--) cwBits.push(((cw >> b) & 1) === 1);
  let bi = 0;
  for (let right = n - 1; right >= 1; right -= 2) {
    if (right === 6) right = 5;
    const up = ((right + 1) & 2) === 0;
    for (let v = 0; v < n; v++) {
      const r = up ? n - 1 - v : v;
      for (let j = 0; j < 2; j++) {
        const c = right - j;
        if (!fn[r][c]) mod[r][c] = (bi < cwBits.length ? cwBits[bi++] : false) !== ((r + c) % 2 === 0);
      }
    }
  }
  let fr = 0b01000;
  for (let i = 0; i < 10; i++) fr = (fr << 1) ^ ((fr >> 9) * 0x537);
  const fb = ((0b01000 << 10) | fr) ^ 0x5412;
  for (let i = 0; i <= 5; i++) mod[8][i] = ((fb >> i) & 1) === 1;
  mod[8][7] = ((fb >> 6) & 1) === 1;
  mod[8][8] = ((fb >> 7) & 1) === 1;
  mod[7][8] = ((fb >> 8) & 1) === 1;
  for (let i = 9; i < 15; i++) mod[14 - i][8] = ((fb >> i) & 1) === 1;
  for (let i = 0; i < 8; i++) mod[n - 1 - i][8] = ((fb >> i) & 1) === 1;
  for (let i = 8; i < 15; i++) mod[8][n - 15 + i] = ((fb >> i) & 1) === 1;
  return mod;
}

export function OfflineQr({ value, size = 168 }: { value: string; size?: number }) {
  const mat = useMemo(() => buildQr(value), [value]);
  if (!mat) return null;
  const q = 3;
  const tot = mat.length + q * 2;
  return (
    <div style={{ display: "inline-flex", padding: 10, background: "#ffffff", borderRadius: 14, border: "1px solid var(--line)" }}>
      <svg width={size} height={size} viewBox={`0 0 ${tot} ${tot}`} shapeRendering="crispEdges" role="img" aria-label="Mã QR 2FA ngoại tuyến">
        <rect width={tot} height={tot} fill="#ffffff" />
        {mat.map((row, r) => row.map((on, c) => (on ? <rect key={`${r}-${c}`} x={c + q} y={r + q} width={1} height={1} fill="#181C2E" /> : null)))}
      </svg>
    </div>
  );
}
