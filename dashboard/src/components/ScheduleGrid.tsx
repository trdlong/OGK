// Lịch tuần 7×48 (F1.2): máy tính kéo chuột để tô ô, chia rõ 4 khung buổi (Đêm/Sáng/Chiều/Tối) kèm tổng giờ
// mỗi ngày; điện thoại xem từng ngày và chọn khoảng giờ; thao tác được bằng bàn phím (mũi tên, Space/Enter).
import { useRef, useState } from "react";
import { slotLabel } from "../format";
import { Button, Seg } from "./ui";

export const DAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"];
const SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
const PERIODS = [
  { label: "Đêm (0h–6h)", span: 12 },
  { label: "Sáng (6h–12h)", span: 12 },
  { label: "Chiều (12h–18h)", span: 12 },
  { label: "Tối (18h–24h)", span: 12 },
];

function setSlot(days: string[], d: number, i: number, on: boolean): string[] {
  const next = [...days];
  next[d] = next[d].slice(0, i) + (on ? "1" : "0") + next[d].slice(i + 1);
  return next;
}

function dayHours(day: string): string {
  let slots = 0;
  for (let i = 0; i < day.length; i++) if (day[i] === "1") slots++;
  const h = Math.floor(slots / 2);
  const half = slots % 2 === 1;
  if (h === 0 && !half) return "0h";
  return half ? `${h}h30` : `${h}h`;
}

export function ScheduleGrid({ value, onChange }: { value: string[]; onChange: (v: string[]) => void }) {
  const [drag, setDrag] = useState<null | boolean>(null);
  const [focus, setFocus] = useState<[number, number]>([0, 32]);
  const [hover, setHover] = useState<[number, number] | null>(null);
  const gridRef = useRef<HTMLDivElement>(null);
  const latest = useRef(value);
  latest.current = value;

  const paint = (d: number, i: number, on: boolean) => {
    if ((latest.current[d][i] === "1") !== on) onChange(setSlot(latest.current, d, i, on));
  };

  const onKey = (e: React.KeyboardEvent, d: number, i: number) => {
    let [nd, ni] = [d, i];
    if (e.key === "ArrowRight") ni = Math.min(47, i + 1);
    else if (e.key === "ArrowLeft") ni = Math.max(0, i - 1);
    else if (e.key === "ArrowDown") nd = Math.min(6, d + 1);
    else if (e.key === "ArrowUp") nd = Math.max(0, d - 1);
    else if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      paint(d, i, value[d][i] !== "1");
      return;
    } else return;
    e.preventDefault();
    setFocus([nd, ni]);
    setHover([nd, ni]);
    gridRef.current?.querySelector<HTMLButtonElement>(`[data-cell="${nd}-${ni}"]`)?.focus();
  };

  const activeInfo = hover
    ? `${DAYS[hover[0]]} · ${slotLabel(hover[1])}–${hover[1] + 1 === 48 ? "24:00" : slotLabel(hover[1] + 1)} · ${
        value[hover[0]][hover[1]] === "1" ? "Được dùng máy" : "Giờ nghỉ (khóa máy)"
      }`
    : "Kéo chuột để tô nhiều ô. Bàn phím: mũi tên để di chuyển, Space để đổi.";

  return (
    <div>
      <p className="small muted sched-status" aria-live="polite">
        {activeInfo}
      </p>
      <div
        className="sched"
        onPointerUp={() => setDrag(null)}
        onPointerLeave={() => {
          setDrag(null);
          setHover(null);
        }}
      >
        <div className="sched-grid" ref={gridRef} role="grid" aria-label="Lịch tuần: hàng là ngày, cột là ô 30 phút. Xanh là được dùng máy.">
          <div />
          {PERIODS.map((p, idx) => (
            <div key={p.label} className={`sched-period${idx > 0 ? " cell-q" : ""}`} aria-hidden>
              {p.label}
            </div>
          ))}
          <div className="sched-total-head" aria-hidden>
            Tổng
          </div>
          <div />
          {Array.from({ length: 24 }).map((_, h) => (
            <div key={h} className={`hour-label${h > 0 && h % 6 === 0 ? " cell-q" : ""}`} aria-hidden>
              {h % 3 === 0 ? `${h}h` : ""}
            </div>
          ))}
          <div />
          {value.map((day, d) => (
            <div key={d} role="row" style={{ display: "contents" }}>
              <div className="day-label" role="rowheader">
                {DAYS[d]}
              </div>
              {day.split("").map((c, i) => (
                <button
                  key={i}
                  type="button"
                  className={`cell${i > 0 && i % 12 === 0 ? " cell-q" : i > 0 && i % 2 === 0 ? " cell-h" : ""}`}
                  role="gridcell"
                  data-cell={`${d}-${i}`}
                  aria-checked={c === "1"}
                  aria-label={`${DAYS[d]} ${slotLabel(i)}–${i + 1 === 48 ? "24:00" : slotLabel(i + 1)}: ${c === "1" ? "được dùng" : "khóa"}`}
                  title={`${DAYS[d]} ${slotLabel(i)}–${i + 1 === 48 ? "24:00" : slotLabel(i + 1)}: ${c === "1" ? "được dùng" : "khóa"}`}
                  tabIndex={focus[0] === d && focus[1] === i ? 0 : -1}
                  onKeyDown={(e) => onKey(e, d, i)}
                  onFocus={() => {
                    setFocus([d, i]);
                    setHover([d, i]);
                  }}
                  onPointerDown={(e) => {
                    e.preventDefault();
                    const on = c !== "1";
                    setDrag(on);
                    setHover([d, i]);
                    paint(d, i, on);
                  }}
                  onPointerEnter={() => {
                    setHover([d, i]);
                    if (drag !== null) paint(d, i, drag);
                  }}
                />
              ))}
              <div className="sched-total num" aria-label={`Tổng ${DAYS[d]}: ${dayHours(day)}`}>
                {dayHours(day)}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function ScheduleDayView({ value, onChange }: { value: string[]; onChange: (v: string[]) => void }) {
  const [day, setDay] = useState(0);
  const [from, setFrom] = useState(32);
  const [to, setTo] = useState(42);
  const applyRange = (on: boolean) => {
    let next = value;
    const [a, b] = from <= to ? [from, to] : [to, from];
    for (let i = a; i < b; i++) next = setSlot(next, day, i, on);
    onChange(next);
  };
  const options = Array.from({ length: 49 }).map((_, i) => (
    <option key={i} value={i}>
      {i === 48 ? "24:00" : slotLabel(i)}
    </option>
  ));
  return (
    <div className="day-view stack">
      <Seg label="Chọn ngày" items={SHORT.map((s, i) => ({ value: String(i), label: s }))} value={String(day)} onChange={(v) => setDay(Number(v))} />
      <div className="card" style={{ padding: "var(--space-3)" }}>
        <p className="small" style={{ fontWeight: 700, marginBottom: "var(--space-2)" }}>
          Chọn khoảng giờ cho {DAYS[day]} <span className="muted num">({dayHours(value[day])} được dùng)</span>
        </p>
        <div className="row">
          <label className="sr-only" htmlFor="sched-from">Từ</label>
          <select id="sched-from" className="select" style={{ width: "auto" }} value={from} onChange={(e) => setFrom(Number(e.target.value))}>
            {options}
          </select>
          <span aria-hidden>→</span>
          <label className="sr-only" htmlFor="sched-to">Đến</label>
          <select id="sched-to" className="select" style={{ width: "auto" }} value={to} onChange={(e) => setTo(Number(e.target.value))}>
            {options}
          </select>
        </div>
        <div className="row" style={{ marginTop: "var(--space-2)" }}>
          <Button size="sm" onClick={() => applyRange(true)}>Cho phép khoảng này</Button>
          <Button size="sm" variant="secondary" onClick={() => applyRange(false)}>Khóa khoảng này</Button>
        </div>
      </div>
      <div className="slots" role="group" aria-label={`Các ô 30 phút của ${DAYS[day]}`}>
        {value[day].split("").map((c, i) => (
          <button
            key={i}
            type="button"
            className="slot"
            role="switch"
            aria-checked={c === "1"}
            aria-label={`${slotLabel(i)}: ${c === "1" ? "được dùng" : "khóa"}`}
            onClick={() => onChange(setSlot(value, day, i, c !== "1"))}
          >
            {slotLabel(i)}
          </button>
        ))}
      </div>
    </div>
  );
}
