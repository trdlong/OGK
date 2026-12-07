import React, { useEffect, useRef, useState } from "react";
import { WEEKDAYS_FULL, WEEKDAYS_SHORT } from "../lib/fmt";

function slotText(s: number) {
  return `${String(Math.floor(s / 2)).padStart(2, "0")}:${s % 2 ? "30" : "00"}`;
}

export function HeatmapBrush({
  matrix,
  onChange,
  readOnly = false,
}: {
  matrix: string[];
  onChange?: (next: string[]) => void;
  readOnly?: boolean;
}) {
  const [narrow, setNarrow] = useState(() =>
    typeof window !== "undefined" ? window.matchMedia("(max-width: 720px)").matches : false
  );
  const [dayTab, setDayTab] = useState(0);
  const refMatrix = useRef(matrix);
  refMatrix.current = matrix;
  const brushRef = useRef<"0" | "1" | null>(null);

  useEffect(() => {
    const mq = window.matchMedia("(max-width: 720px)");
    const onMq = () => setNarrow(mq.matches);
    mq.addEventListener("change", onMq);
    const stop = () => {
      brushRef.current = null;
    };
    window.addEventListener("pointerup", stop);
    window.addEventListener("touchend", stop);
    return () => {
      mq.removeEventListener("change", onMq);
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("touchend", stop);
    };
  }, []);

  const paint = (day: number, slot: number, force?: "0" | "1") => {
    if (readOnly || !onChange) return;
    const cur = refMatrix.current;
    const row = cur[day] || "0".repeat(48);
    const nxt = force ?? (row[slot] === "1" ? "0" : "1");
    if (row[slot] === nxt) return;
    const updated = cur.map((r, idx) => (idx === day ? r.slice(0, slot) + nxt + r.slice(slot + 1) : r));
    refMatrix.current = updated;
    onChange(updated);
  };

  if (narrow) {
    const row = matrix[dayTab] || "0".repeat(48);
    return (
      <div className="stack-sm">
        <div className="row">
          {WEEKDAYS_SHORT.map((lbl, idx) => (
            <button
              key={lbl}
              type="button"
              className={`btn btn-sm ${dayTab === idx ? "btn-indigo" : ""}`}
              onClick={() => setDayTab(idx)}
            >
              {lbl}
            </button>
          ))}
        </div>
        <div className="muted">
          {WEEKDAYS_FULL[dayTab]} · {readOnly ? "Ô màu chàm là khung giờ được phép." : "Chạm từng khung 30 phút để bật/tắt."}
        </div>
        <div className="mobile-day-slots">
          {Array.from({ length: 48 }, (_, s) => (
            <button
              key={s}
              type="button"
              role="checkbox"
              aria-checked={row[s] === "1"}
              disabled={readOnly}
              className="mobile-slot-btn"
              onClick={() => paint(dayTab, s)}
            >
              {slotText(s)}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div
      className="heat-grid"
      role="grid"
      aria-label="Lịch khung giờ tuần 7×48"
      onTouchMove={(e) => {
        if (readOnly || !brushRef.current || !e.touches[0]) return;
        const el = document.elementFromPoint(e.touches[0].clientX, e.touches[0].clientY) as HTMLElement | null;
        if (el?.dataset.day !== undefined && el.dataset.slot !== undefined) {
          paint(Number(el.dataset.day), Number(el.dataset.slot), brushRef.current);
        }
      }}
    >
      <div className="heat-row" role="row">
        <span className="heat-day" role="columnheader">
          Ngày
        </span>
        {[0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22].map((h) => (
          <span key={h} className="heat-tick" role="columnheader">
            {String(h).padStart(2, "0")}h
          </span>
        ))}
      </div>
      {WEEKDAYS_SHORT.map((lbl, d) => {
        const row = matrix[d] || "0".repeat(48);
        return (
          <div key={lbl} className="heat-row" role="row">
            <span className="heat-day" role="rowheader">
              {lbl}
            </span>
            {Array.from({ length: 48 }, (_, s) => {
              const on = row[s] === "1";
              return (
                <button
                  key={s}
                  type="button"
                  role="gridcell"
                  aria-checked={on}
                  aria-label={`${WEEKDAYS_FULL[d]} ${slotText(s)} ${on ? "được phép" : "giờ nghỉ"}`}
                  title={`${WEEKDAYS_FULL[d]} ${slotText(s)} — ${on ? "Được phép" : "Giờ nghỉ"}`}
                  data-day={d}
                  data-slot={s}
                  disabled={readOnly}
                  className="heat-cell"
                  onPointerDown={(e) => {
                    e.preventDefault();
                    const v = row[s] === "1" ? "0" : "1";
                    brushRef.current = v;
                    paint(d, s, v);
                  }}
                  onPointerEnter={() => {
                    if (brushRef.current) paint(d, s, brushRef.current);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === " " || e.key === "Enter") {
                      e.preventDefault();
                      paint(d, s);
                    }
                  }}
                />
              );
            })}
          </div>
        );
      })}
    </div>
  );
}
