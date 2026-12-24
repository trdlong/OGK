// Biểu đồ (Recharts): luôn có nhãn số trên cột và bảng dữ liệu thay thế; không chỉ dựa vào màu (mục 8.1).
import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { minutesText, shortDay } from "../format";

export function MinutesBarChart({ data, xKey, title, xFormat }: { data: { minutes: number; [k: string]: any }[]; xKey: string; title: string; xFormat?: (v: string) => string }) {
  const fmt = xFormat ?? ((v: string) => v);
  const total = data.reduce((s, d) => s + d.minutes, 0);
  return (
    <figure style={{ margin: 0 }}>
      <div className="chart-box" role="img" aria-label={`${title}. Tổng ${minutesText(total)}. Xem bảng dữ liệu bên dưới.`}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 20, right: 4, left: -16, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
            <XAxis dataKey={xKey} tickFormatter={fmt} tick={{ fontSize: 11, fill: "var(--color-text-muted)" }} interval="preserveStartEnd" tickLine={false} />
            <YAxis tick={{ fontSize: 11, fill: "var(--color-text-muted)" }} tickLine={false} axisLine={false} width={44} allowDecimals={false} />
            <Tooltip
              cursor={{ fill: "var(--color-primary-soft)" }}
              formatter={(v: any) => [minutesText(Number(v)), "Thời gian"]}
              labelFormatter={(l: any) => fmt(String(l))}
              contentStyle={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 12, color: "var(--color-text)" }}
            />
            <Bar dataKey="minutes" fill="var(--chart-1)" radius={[6, 6, 0, 0]} isAnimationActive={false}>
              <LabelList dataKey="minutes" position="top" style={{ fontSize: 10, fill: "var(--color-text)" }} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="data-table">
        <summary>Xem bảng số liệu</summary>
        <div className="table-wrap">
          <table className="table">
            <caption className="sr-only">{title}</caption>
            <thead>
              <tr>
                <th scope="col">Thời điểm</th>
                <th scope="col">Phút</th>
              </tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr key={d[xKey]}>
                  <td>{fmt(d[xKey])}</td>
                  <td className="num">{d.minutes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}

export const dayFmt = (v: string) => shortDay(v);
export const weekFmt = (v: string) => `Tuần ${shortDay(v).slice(3)}`;

export function TopList({ items, unit = "phút", empty }: { items: { subject: string; minutes: number; count: number }[]; unit?: string; empty: string }) {
  // Thanh dài theo ĐÚNG đơn vị đang hiển thị: trước đây mục "0 phút" lấy số lượt làm độ dài nên thanh của
  // bash.exe (0 phút, nhiều lượt) dài gần bằng ứng dụng dùng 7 phút. Mục dưới 1 phút bị ẩn (tiến trình nền).
  const byCount = unit === "lần";
  const val = (i: { minutes: number; count: number }) => (byCount ? i.count : i.minutes);
  const shown = items.filter((i) => val(i) >= 1);
  if (!shown.length) return <p className="muted small">{items.length ? "Chưa có mục nào dùng từ 1 phút trở lên." : empty}</p>;
  const max = Math.max(...shown.map(val), 1);
  return (
    <ol className="list top-list">
      {shown.map((it, idx) => (
        <li key={it.subject}>
          <div className="grow">
            <div className="row-between">
              <span>
                <span className="muted num">{idx + 1}.</span> <strong>{it.subject}</strong>
              </span>
              <span className="num small">
                {unit === "lần" ? `${it.count} lần` : minutesText(it.minutes)}
              </span>
            </div>
            <div className="bar" style={{ width: `${Math.max(4, (val(it) / max) * 100)}%` }} aria-hidden />
          </div>
        </li>
      ))}
    </ol>
  );
}
