// Báo cáo (F3.2, F3.6): thời lượng theo ngày và theo tuần, top 10 ứng dụng, top 10 tên miền, số lần bị
// chặn; xuất PDF/CSV. Con xem được CÙNG bộ số liệu này ở trang của con (NT5).
import { useState } from "react";
import { api, download, Report } from "../api";
import { MinutesBarChart, TopList, dayFmt, weekFmt } from "../components/Charts";
import { Icon } from "../components/Illustrations";
import { Button, Card, EmptyState, ErrorState, LoadingState, Tabs, useLoad, useToast } from "../components/ui";
import { minutesText } from "../format";
import { useCurrentChild } from "../state";

export default function ReportsPage() {
  const child = useCurrentChild();
  const toast = useToast();
  const [range, setRange] = useState<"day" | "week">("day");
  const q = useLoad(() => (child ? api<Report>(`/children/${child.id}/report?days=7`) : Promise.resolve(null)), [child?.id]);
  const exp = async (kind: "pdf" | "csv") => {
    if (!child) return;
    try {
      await download(`/children/${child.id}/report.${kind}`, `ogk-bao-cao-tuan-${child.id}.${kind}`);
    } catch (e: any) {
      toast(e.message, "error");
    }
  };
  const r = q.data;
  const week = r ? r.daily.slice(-7).reduce((s, d) => s + d.minutes, 0) : 0;
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Báo cáo</h1>
          <p>{child ? `7 ngày gần nhất của ${child.display_name}. Con cũng xem được báo cáo này.` : "Chọn một trẻ để xem báo cáo."}</p>
        </div>
        {child && (
          <div className="row">
            <Button variant="secondary" onClick={() => exp("pdf")}><Icon name="download" size={18} /> PDF</Button>
            <Button variant="secondary" onClick={() => exp("csv")}><Icon name="download" size={18} /> CSV</Button>
          </div>
        )}
      </div>
      {!child ? (
        <Card><EmptyState title="Chưa có hồ sơ trẻ" /></Card>
      ) : q.loading ? (
        <Card><LoadingState rows={5} /></Card>
      ) : q.error ? (
        <ErrorState text={q.error} onRetry={q.reload} />
      ) : r ? (
        <div className="stack">
          <div className="grid grid-3">
            <Card><div className="stat"><span className="muted small">Tổng 7 ngày</span><span className="value num">{minutesText(week)}</span></div></Card>
            <Card><div className="stat"><span className="muted small">Trung bình mỗi ngày</span><span className="value num">{minutesText(Math.round(week / 7))}</span></div></Card>
            <Card><div className="stat"><span className="muted small">Số lần bị chặn</span><span className="value num">{r.blocked.total}</span><span className="small muted">{r.blocked.apps} ứng dụng · {r.blocked.domains} trang web</span></div></Card>
          </div>
          <Card title="Thời gian dùng máy" actions={<Tabs label="Chọn khoảng" items={[{ value: "day", label: "Theo ngày" }, { value: "week", label: "Theo tuần" }]} value={range} onChange={setRange} />}>
            {range === "day" ? (
              <MinutesBarChart data={r.daily} xKey="day" xFormat={dayFmt} title="Số phút dùng máy theo ngày, 14 ngày gần nhất" />
            ) : (
              <MinutesBarChart data={r.weekly} xKey="week_start" xFormat={weekFmt} title="Số phút dùng máy theo tuần, 8 tuần gần nhất" />
            )}
          </Card>
          <div className="grid grid-2">
            <Card title="Top 10 ứng dụng">
              <TopList items={r.top_apps} empty="Chưa có dữ liệu ứng dụng." />
            </Card>
            <Card title="Top 10 tên miền">
              <TopList items={r.top_domains} empty="Chưa có dữ liệu trang web." />
              <p className="small muted" style={{ marginTop: "var(--space-2)" }}>Chỉ có tên miền cấp hai (ví dụ vnexpress.net), không có địa chỉ trang cụ thể. Thời gian ước lượng theo khoảng 5 phút.</p>
            </Card>
          </div>
          <Card title="Bị chặn nhiều nhất">
            {r.blocked.top.length ? (
              <TopList items={r.blocked.top.map((b) => ({ subject: b.subject, minutes: 0, count: b.count }))} unit="lần" empty="" />
            ) : (
              <p className="muted small">Không có lần chặn nào trong 7 ngày.</p>
            )}
          </Card>
        </div>
      ) : null}
    </>
  );
}
