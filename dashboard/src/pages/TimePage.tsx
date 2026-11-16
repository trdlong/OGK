// Thời gian (F1.1, F1.2, F1.6, F3.7, P5): hạn mức ngày thường/cuối tuần, lịch tuần 7×48 có mẫu nhanh
// và sao chép ngày, nhắc nghỉ mắt 20-20-20, chế độ khi mất kết nối lâu.
import { useState } from "react";
import { PolicySettings } from "../api";
import { PolicyFrame } from "../components/PolicyFrame";
import { DAYS, ScheduleDayView, ScheduleGrid } from "../components/ScheduleGrid";
import { Button, Card, Field, Seg, Switch } from "../components/ui";
import { minutesText } from "../format";
import { useApp } from "../state";

function QuotaInput({ id, label, value, onChange }: { id: string; label: string; value: number; onChange: (v: number) => void }) {
  return (
    <Field label={label} htmlFor={id} hint={minutesText(value)}>
      <div className="row">
        <Button variant="secondary" size="sm" aria-label={`Giảm 15 phút ${label}`} onClick={() => onChange(Math.max(0, value - 15))}>−15</Button>
        <input id={id} className="input num" style={{ width: 96, textAlign: "center" }} inputMode="numeric" value={value} onChange={(e) => onChange(Math.min(1440, Number(e.target.value.replace(/\D/g, "") || 0)))} />
        <span className="small muted">phút</span>
        <Button variant="secondary" size="sm" aria-label={`Tăng 15 phút ${label}`} onClick={() => onChange(Math.min(1440, value + 15))}>+15</Button>
      </div>
    </Field>
  );
}

export default function TimePage() {
  const { meta } = useApp();
  const [copyFrom, setCopyFrom] = useState(0);
  return (
    <PolicyFrame title="Thời gian" subtitle="Hạn mức mỗi ngày và lịch giờ được dùng máy">
      {({ draft, setDraft }) => {
        const set = (fn: (d: PolicySettings) => void) => {
          const next = structuredClone(draft);
          fn(next);
          setDraft(next);
        };
        const tpl = meta?.schedule_templates ?? {};
        return (
          <>
            <Card title="Hạn mức mỗi ngày">
              <div className="grid grid-2">
                <QuotaInput id="q-weekday" label="Ngày thường (T2–T6)" value={draft.quota.weekday_min} onChange={(v) => set((d) => (d.quota.weekday_min = v))} />
                <QuotaInput id="q-weekend" label="Cuối tuần (T7, CN)" value={draft.quota.weekend_min} onChange={(v) => set((d) => (d.quota.weekend_min = v))} />
              </div>
              <p className="small muted" style={{ marginTop: "var(--space-3)" }}>
                Máy chỉ đếm khi con thật sự dùng (không tính lúc khóa màn hình hoặc không thao tác quá 5 phút). Con được nhắc trước 10, 5, 1 phút và có 60 giây để lưu bài.
              </p>
            </Card>
            <Card title="Lịch tuần" actions={<span className="small muted">Mỗi ô = 30 phút</span>}>
              <div className="stack">
                <div className="row">
                  <span className="small" style={{ fontWeight: 700 }}>Mẫu nhanh:</span>
                  <Button size="sm" variant="secondary" onClick={() => set((d) => (d.schedule = [...Array(5).fill(tpl.school_day), tpl.weekend, tpl.weekend]))}>Ngày đi học + Cuối tuần</Button>
                  <Button size="sm" variant="secondary" onClick={() => set((d) => (d.schedule = Array(7).fill(tpl.weekend)))}>Cả tuần 8h–21h</Button>
                  <Button size="sm" variant="ghost" onClick={() => set((d) => (d.schedule = Array(7).fill("1".repeat(48))))}>Không giới hạn giờ</Button>
                </div>
                <div className="row">
                  <label htmlFor="copy-from" className="small" style={{ fontWeight: 700 }}>Sao chép</label>
                  <select id="copy-from" className="select" style={{ width: "auto" }} value={copyFrom} onChange={(e) => setCopyFrom(Number(e.target.value))}>
                    {DAYS.map((d, i) => (
                      <option key={d} value={i}>{d}</option>
                    ))}
                  </select>
                  <Button size="sm" variant="secondary" onClick={() => set((d) => (d.schedule = d.schedule.map((_, i) => (i < 5 ? d.schedule[copyFrom] : d.schedule[i]))))}>sang T2–T6</Button>
                  <Button size="sm" variant="secondary" onClick={() => set((d) => (d.schedule = d.schedule.map(() => d.schedule[copyFrom])))}>sang cả tuần</Button>
                </div>
                <div className="legend" aria-hidden>
                  <span><i className="swatch" style={{ background: "var(--color-green)" }} /> Được dùng máy</span>
                  <span><i className="swatch" style={{ background: "var(--color-coral-soft)", border: "1px solid var(--color-border)" }} /> Giờ nghỉ (khóa máy)</span>
                </div>
                <div className="sched-desktop">
                  <p className="small muted" style={{ marginBottom: "var(--space-2)" }}>Kéo chuột để tô nhiều ô. Bàn phím: mũi tên để di chuyển, Space để đổi.</p>
                  <ScheduleGrid value={draft.schedule} onChange={(s) => set((d) => (d.schedule = s))} />
                </div>
                <div className="sched-mobile">
                  <ScheduleDayView value={draft.schedule} onChange={(s) => set((d) => (d.schedule = s))} />
                </div>
              </div>
            </Card>
            <div className="grid grid-2">
              <Card title="Nghỉ mắt 20-20-20">
                <Switch
                  checked={draft.eye_break.enabled}
                  onChange={(v) => set((d) => (d.eye_break.enabled = v))}
                  label="Nhắc con nghỉ mắt"
                  description="Sau mỗi 20 phút dùng liên tục, nhắc con nhìn xa 6 mét trong 20 giây."
                />
              </Card>
              <Card title="Khi máy mất kết nối lâu">
                <div className="stack">
                  <Field label="Chính sách hết hạn sau (ngày)" htmlFor="exp-days">
                    <input id="exp-days" className="input num" style={{ width: 96 }} inputMode="numeric" value={draft.offline.expiry_days} onChange={(e) => set((d) => (d.offline.expiry_days = Math.max(1, Math.min(60, Number(e.target.value.replace(/\D/g, "") || 1)))))} />
                  </Field>
                  <Seg
                    label="Khi chính sách hết hạn"
                    items={[
                      { value: "fail_closed_limited", label: "Giữ luật (khuyến nghị)" },
                      { value: "fail_open", label: "Tắt kiểm soát" },
                    ]}
                    value={draft.offline.mode}
                    onChange={(v) => set((d) => (d.offline.mode = v))}
                  />
                  <p className="small muted">“Giữ luật”: vẫn áp hạn mức và bộ lọc cũ, trang giáo dục và danh sách an toàn luôn mở, con và bạn đều được báo.</p>
                </div>
              </Card>
            </div>
          </>
        );
      }}
    </PolicyFrame>
  );
}
