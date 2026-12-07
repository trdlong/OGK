import React, { useEffect, useState } from "react";
import { req } from "../lib/http";
import type { OpsMetricsView } from "../lib/models";

export function OpsAdminView() {
  const [m, setM] = useState<OpsMetricsView | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const load = async () => {
    setErr(null);
    try {
      setM(await req<OpsMetricsView>("/ops/metrics"));
    } catch (ex) {
      setErr((ex as Error).message);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <div className="stack">
      <div className="bento-hero">
        <div className="row-between">
          <div>
            <span className="pill" style={{ background: "rgba(255,255,255,0.16)", color: "#fff" }}>
              RBAC Role: Admin · F5.6 Zero-PII
            </span>
            <h1 style={{ marginTop: 8 }}>Bảng vận hành phòng Lab (Ops Admin)</h1>
            <p style={{ margin: "4px 0 0", opacity: 0.85 }}>
              Chỉ hiển thị chỉ số vận hành ẩn danh — mọi API đọc hồ sơ gia đình hoặc lịch sử sử dụng của trẻ bị chặn HTTP 403 ở tầng máy chủ.
            </p>
          </div>
          <button type="button" className="btn" style={{ background: "#E05A47", borderColor: "#E05A47", color: "#fff" }} onClick={load}>
            ↻ Làm mới
          </button>
        </div>
      </div>

      {err && <div className="notice notice-coral">{err}</div>}

      {m && (
        <>
          <div className="grid-4">
            <div className="bento-card stack-sm">
              <span className="muted">Tổng tài khoản</span>
              <strong style={{ fontSize: "1.8rem" }}>{m.accounts_total}</strong>
            </div>
            <div className="bento-card stack-sm">
              <span className="muted">Hồ sơ trẻ</span>
              <strong style={{ fontSize: "1.8rem" }}>{m.kids_total}</strong>
            </div>
            <div className="bento-card stack-sm">
              <span className="muted">Thiết bị WS trực tuyến</span>
              <strong style={{ fontSize: "1.8rem" }}>
                {m.devices_online_ws}/{m.devices_active}
              </strong>
            </div>
            <div className="bento-card stack-sm">
              <span className="muted">Chu kỳ tự xóa (F3.4)</span>
              <strong style={{ fontSize: "1.8rem" }}>{m.retention_days} ngày</strong>
            </div>
          </div>

          <div className="grid-2">
            <div className="bento-card stack-sm">
              <span className="muted">Số bản ghi sự kiện NT2 (7 trường)</span>
              <strong style={{ fontSize: "1.6rem" }}>{m.events_count.toLocaleString("vi-VN")}</strong>
            </div>
            <div className="bento-card stack-sm">
              <span className="muted">Số bản ghi sổ cái SHA-256</span>
              <strong style={{ fontSize: "1.6rem" }}>{m.ledger_count.toLocaleString("vi-VN")}</strong>
            </div>
          </div>

          <div className="bento-card stack-sm">
            <h3>Khóa công khai Ed25519 của máy chủ</h3>
            <div className="mono" style={{ background: "var(--canvas)", padding: 12, borderRadius: 10 }}>
              {m.policy_public_key}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
