import React, { useCallback, useEffect, useState } from "react";
import { UsageBarChart } from "../components/Widgets";
import { fmtDateTimeVN, fmtMin, fmtShortDay } from "../lib/fmt";
import { req, saveExport } from "../lib/http";
import type { AnalyticsView, LedgerItem } from "../lib/models";
import { go, useStudio } from "../lib/store";

export function InsightsView() {
  const { activeKid, notify } = useStudio();
  const [days, setDays] = useState(7);
  const [data, setData] = useState<AnalyticsView | null>(null);
  const [ledger, setLedger] = useState<LedgerItem[]>([]);
  const [ledgerTotal, setLedgerTotal] = useState(0);
  const [verifyRes, setVerifyRes] = useState<{ ok: boolean; checked: number; broken_id: number | null } | null>(null);
  const [verifying, setVerifying] = useState(false);

  const load = useCallback(async () => {
    if (!activeKid) return;
    try {
      const [an, lg] = await Promise.all([
        req<AnalyticsView>(`/analytics/${activeKid.id}?days=${days}`),
        req<{ items: LedgerItem[]; total: number }>(`/ledger?kid_id=${activeKid.id}&page=1&page_size=20`),
      ]);
      setData(an);
      setLedger(lg.items);
      setLedgerTotal(lg.total);
    } catch (e) {
      notify((e as Error).message, "err");
    }
  }, [activeKid?.id, days, notify]);

  useEffect(() => {
    void load();
  }, [load]);

  const checkHashChain = async () => {
    setVerifying(true);
    try {
      const res = await req<{ ok: boolean; checked: number; broken_id: number | null }>("/ledger/verify");
      setVerifyRes(res);
      notify(res.ok ? `Toàn vẹn 100%: ${res.checked} bản ghi SHA-256 hợp lệ!` : `Phát hiện sửa đổi tại bản ghi #${res.broken_id}!`, res.ok ? "ok" : "err");
    } catch (e) {
      notify((e as Error).message, "err");
    } finally {
      setVerifying(false);
    }
  };

  if (!activeKid) {
    return (
      <div className="bento-card" style={{ textAlign: "center", padding: 32 }}>
        <button type="button" className="btn btn-indigo" onClick={() => go("/")}>
          Quay về Gia đình
        </button>
      </div>
    );
  }

  const totalMin = data?.daily.reduce((s, d) => s + d.minutes, 0) || 0;
  const maxApp = Math.max(1, ...(data?.top_apps.map((a) => a.minutes || a.count) || [1]));
  const maxDom = Math.max(1, ...(data?.top_domains.map((d) => d.count) || [1]));

  return (
    <div className="stack">
      <div className="row-between">
        <div>
          <h1 style={{ fontSize: "1.5rem" }}>Thống kê &amp; Nhật ký Audit — {activeKid.nickname}</h1>
          <p className="muted" style={{ margin: "4px 0 0" }}>
            Dữ liệu tối thiểu NT2 (chỉ tên ứng dụng, tên miền cấp 2 &amp; thời lượng). Con xem đúng bộ số liệu này (NT5).
          </p>
        </div>
        <div className="row">
          {[7, 14, 30, 90].map((d) => (
            <button key={d} type="button" className={`btn btn-sm ${days === d ? "btn-indigo" : ""}`} onClick={() => setDays(d)}>
              {d} ngày
            </button>
          ))}
          <button
            type="button"
            className="btn btn-soft btn-sm"
            onClick={() => saveExport(`/analytics/${activeKid.id}/export.csv?days=${days}`, `report-${days}d.csv`).then(() => notify("Đã xuất CSV.", "ok")).catch((e) => notify((e as Error).message, "err"))}
          >
            ⬇ CSV
          </button>
          <button
            type="button"
            className="btn btn-soft btn-sm"
            onClick={() => saveExport(`/analytics/${activeKid.id}/export.pdf?days=${days}`, `report-${days}d.pdf`).then(() => notify("Đã xuất PDF.", "ok")).catch((e) => notify((e as Error).message, "err"))}
          >
            ⬇ PDF
          </button>
        </div>
      </div>

      {data && (
        <>
          <div className="grid-4">
            <div className="bento-card stack-sm">
              <span className="muted">Tổng thời lượng ({days} ngày)</span>
              <strong style={{ fontSize: "1.6rem" }}>{fmtMin(totalMin)}</strong>
              <span className="muted">Trung bình {fmtMin(Math.round(totalMin / days))}/ngày</span>
            </div>
            <div className="bento-card stack-sm">
              <span className="muted">Lượt chặn ứng dụng</span>
              <strong style={{ fontSize: "1.6rem" }}>{data.blocked.apps}</strong>
              <span className="muted">Có hộp thoại lý do NT4</span>
            </div>
            <div className="bento-card stack-sm">
              <span className="muted">Lượt chặn website</span>
              <strong style={{ fontSize: "1.6rem" }}>{data.blocked.domains}</strong>
              <span className="muted">Tại DNS proxy 127.0.0.1</span>
            </div>
            <div className="bento-card stack-sm">
              <span className="muted">Yêu cầu NT3 đã gửi</span>
              <strong style={{ fontSize: "1.6rem" }}>{data.requests.length}</strong>
              <span className="muted">Ghi nhận phản hồi hai chiều</span>
            </div>
          </div>

          <div className="grid-2">
            <div className="bento-card stack-sm">
              <h3>Biểu đồ theo ngày ({days} ngày)</h3>
              <UsageBarChart
                points={data.daily.map((d) => ({ label: fmtShortDay(d.day), value: d.minutes, hint: `${d.day}: ${fmtMin(d.minutes)}` }))}
              />
            </div>
            <div className="bento-card stack-sm">
              <h3>Xu hướng theo tuần</h3>
              <UsageBarChart
                accent="var(--coral)"
                points={data.weekly.map((w) => ({ label: `T.${fmtShortDay(w.week_start)}`, value: w.minutes }))}
              />
            </div>
          </div>

          <div className="grid-2">
            <div className="bento-card stack-sm">
              <h3>Top 10 ứng dụng</h3>
              {data.top_apps.length === 0 ? (
                <p className="muted">Chưa có dữ liệu.</p>
              ) : (
                data.top_apps.map((a) => (
                  <div key={a.subject} className="stack-sm" style={{ gap: 4 }}>
                    <div className="row-between">
                      <strong>{a.subject}</strong>
                      <span className="muted">
                        {fmtMin(a.minutes)} · {a.count} phiên
                      </span>
                    </div>
                    <div className="meter-track">
                      <div className="meter-fill" style={{ width: `${Math.max(6, Math.round(((a.minutes || a.count) / maxApp) * 100))}%` }} />
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="bento-card stack-sm">
              <h3>Top 10 tên miền cấp 2</h3>
              {data.top_domains.length === 0 ? (
                <p className="muted">Chưa có dữ liệu.</p>
              ) : (
                data.top_domains.map((d) => (
                  <div key={d.subject} className="stack-sm" style={{ gap: 4 }}>
                    <div className="row-between">
                      <strong>{d.subject}</strong>
                      <span className="muted">{d.count} lượt</span>
                    </div>
                    <div className="meter-track">
                      <div className="meter-fill" style={{ width: `${Math.max(6, Math.round((d.count / maxDom) * 100))}%` }} />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}

      {/* Integrated Tamper-Evident SHA-256 Audit Ledger */}
      <section className="bento-card stack">
        <div className="row-between">
          <div>
            <h3>🔐 Sổ cái Nhật ký Kiểm toán (Audit Ledger — SHA-256 Chain)</h3>
            <span className="muted">Ghi chỉ bổ sung (append-only), phát hiện ngay nếu bản ghi trong SQLite bị sửa đổi ({ledgerTotal} bản ghi).</span>
          </div>
          <button type="button" className="btn btn-indigo btn-sm" disabled={verifying} onClick={checkHashChain}>
            {verifying ? "Đang xác minh…" : "✓ Xác minh chuỗi băm SHA-256"}
          </button>
        </div>

        {verifyRes && (
          <div className={`notice ${verifyRes.ok ? "notice-sage" : "notice-coral"}`}>
            {verifyRes.ok
              ? `✓ Đã xác minh toàn vẹn ${verifyRes.checked}/${verifyRes.checked} bản ghi trong chuỗi băm SHA-256!`
              : `⚠ Cảnh báo: Chuỗi băm bị gián đoạn tại bản ghi #${verifyRes.broken_id}!`}
          </div>
        )}

        <div className="table-scroll">
          <table className="tbl">
            <thead>
              <tr>
                <th>Thời gian</th>
                <th>Sự kiện</th>
                <th>Chủ thể</th>
                <th>IP</th>
                <th>Hash</th>
              </tr>
            </thead>
            <tbody>
              {ledger.map((item) => (
                <tr key={item.id}>
                  <td style={{ whiteSpace: "nowrap" }}>{fmtDateTimeVN(item.ts)}</td>
                  <td>
                    <strong>{item.label}</strong>
                  </td>
                  <td>{item.actor_kind}</td>
                  <td className="mono">{item.ip || "local"}</td>
                  <td className="mono">{item.hash_short}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
