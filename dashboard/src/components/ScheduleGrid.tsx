// Lịch tuần 7×48 (F1.2): máy tính kéo chuột để tô ô; điện thoại xem từng ngày và chọn khoảng giờ;
// thao tác được bằng bàn phím (mũi tên di chuyển, Space/Enter bật/tắt).
import { useRef, useState } from "react";
import { slotLabel } from "../format";
import { Button, Seg } from "./ui";

export const DAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"];
const SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];

function setSlot(days: string[], d: number, i: number, on: boolean): string[] {
  const next = [...days];
  next[d] = next[d].slice(0, i) + (on ? "1" : "0") + next[d].slice(i + 1);
  return next;
}

export function ScheduleGrid({ value, onChange }: { value: string[]; onChange: (v: string[]) => void }) {
  const [drag, setDrag] = useState<null | boolean>(null);
  const [focus, setFocus] = useState<[number, number]>([0, 32]);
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
    gridRef.current?.querySelector<HTMLButtonElement>(`[data-cell="${nd}-${ni}"]`)?.focus();
  };

  return (
    <div className="sched" onPointerUp={() => setDrag(null)} onPointerLeave={() => setDrag(null)}>
      <div className="sched-grid" ref={gridRef} role="grid" aria-label="Lịch tuần: hàng là ngày, cột là ô 30 phút. Xanh là được dùng máy.">
        <div />
        {Array.from({ length: 24 }).map((_, h) => (
          <div key={h} className="hour-label" aria-hidden>
            {h % 3 === 0 ? `${h}h` : ""}
          </div>
        ))}
        {value.map((day, d) => (
          <div key={d} role="row" style={{ display: "contents" }}>
            <div className="day-label" role="rowheader">
              {DAYS[d]}
            </div>
            {day.split("").map((c, i) => (
              <button
                key={i}
                type="button"
                className="cell"
                role="gridcell"
                data-cell={`${d}-${i}`}
                aria-checked={c === "1"}
                aria-label={`${DAYS[d]} ${slotLabel(i)}–${slotLabel(i + 1 === 48 ? 0 : i + 1)}: ${c === "1" ? "được dùng" : "khóa"}`}
                tabIndex={focus[0] === d && focus[1] === i ? 0 : -1}
                onKeyDown={(e) => onKey(e, d, i)}
                onFocus={() => setFocus([d, i])}
                onPointerDown={(e) => {
                  e.preventDefault();
                  const on = c !== "1";
                  setDrag(on);
                  paint(d, i, on);
                }}
                onPointerEnter={() => drag !== null && paint(d, i, drag)}
              />
            ))}
          </div>
        ))}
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
        <p className="small" style={{ fontWeight: 700, marginBottom: "var(--space-2)" }}>Chọn khoảng giờ cho {DAYS[day]}</p>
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
