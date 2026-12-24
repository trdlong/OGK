// Nhật ký thay đổi (F4.4): ai, lúc nào, từ IP nào, giá trị cũ → mới; lọc theo trẻ/loại và phân trang.
// Chỉ đọc — không có nút sửa/xóa (nhật ký chỉ-thêm).
import { useState } from "react";
import { api } from "../api";
import { describeChange } from "../auditText";
import { Card, EmptyState, ErrorState, LoadingState, Pager, useLoad } from "../components/ui";
import { dateTime } from "../format";
import { useApp } from "../state";

type Row = { id: number; ts: string; actor_type: string; actor_id: string; ip: string; action: string; target: string; child_name: string; old_value: string; new_value: string };

const ACTION_VI: Record<string, string> = {
  "policy.quota": "Đổi hạn mức",
  "policy.schedule": "Đổi lịch tuần",
  "policy.web": "Đổi luật website",
  "policy.apps": "Đổi luật ứng dụng",
  "policy.update": "Cập nhật luật",
  "command.lock": "Khóa ngay",
  "command.unlock": "Mở khóa",
  "command.add_time": "Cộng giờ",
  "request.approved": "Đồng ý yêu cầu",
  "request.rejected": "Từ chối yêu cầu",
  "consent.given": "Ghi nhận đồng ý (ghép đôi)",
  "device.paired": "Ghép đôi thiết bị",
  "device.removed": "Gỡ thiết bị",
  "device.uninstalled": "Gỡ cài đặt trên máy trẻ",
  "data.wipe": "Xóa toàn bộ dữ liệu",
  "pause.start": "Tạm nghỉ kiểm soát",
  "pause.stop": "Bật lại kiểm soát",
  "login.success": "Đăng nhập",
  "login.failed": "Đăng nhập sai",
  "login.locked": "Khóa tạm tài khoản",
  "incident.clock_tamper": "Sự cố: chỉnh đồng hồ",
  "incident.policy_rejected": "Sự cố: chính sách bị từ chối",
  "incident.agent_self_stop": "Sự cố: agent tự dừng",
  "incident.tray_missing": "Sự cố: mất biểu tượng khay",
  "incident.uninstall_denied": "Sự cố: gỡ cài đặt bị từ chối",
  "incident.uninstall": "Gỡ cài đặt trên máy trẻ (lúc mất mạng)",
  "incident.admin_user_warning": "Cảnh báo: con dùng tài khoản quản trị",
  "seed.sample_data": "Nạp dữ liệu mẫu",
  "child.deleted": "Xóa hồ sơ trẻ",
  "device.replaced": "Thay bản ghi thiết bị (ghép lại cùng máy)",
  "incident.policy_expired": "Sự cố: chính sách hết hạn",
  "child.created": "Thêm hồ sơ trẻ",
  "child.updated": "Sửa hồ sơ trẻ",
  "task.created": "Giao nhiệm vụ",
  "task.reported": "Con báo xong nhiệm vụ",
  "task.approved": "Duyệt nhiệm vụ, thưởng giờ",
  "task.rejected": "Chưa duyệt nhiệm vụ",
  "account.register": "Tạo tài khoản",
  "account.password_changed": "Đổi mật khẩu",
  "account.totp_enabled": "Bật xác thực hai yếu tố",
  "account.totp_disabled": "Tắt xác thực hai yếu tố",
};
const ACTOR_VI: Record<string, string> = { parent: "Phụ huynh", device: "Thiết bị", system: "Hệ thống", child: "Con" };
const FILTERS = [
  { value: "", label: "Tất cả" },
  { value: "policy", label: "Thay đổi luật" },
  { value: "command", label: "Lệnh khẩn" },
  { value: "request", label: "Yêu cầu" },
  { value: "incident", label: "Sự cố" },
  { value: "login", label: "Đăng nhập" },
];

function ChangeCell({ row }: { row: Row }) {
  const items = describeChange(row.action, row.old_value, row.new_value);
  if (!items.length) return <span className="muted">—</span>;
  return (
    <span>
      {items.map((c, i) => (
        <span key={i} style={{ display: "block" }}>
          {c.label && <span className="muted">{c.label}: </span>}
          {c.old !== undefined && <>{c.old} → </>}
          <strong>{c.now}</strong>
        </span>
      ))}
    </span>
  );
}

export default function AuditPage() {
  const { children } = useApp();
  const [page, setPage] = useState(1);
  const [child, setChild] = useState("");
  const [action, setAction] = useState("");
  const q = useLoad(() => api<{ items: Row[]; total: number; page: number; page_size: number }>(`/audit?page=${page}&page_size=15${child ? `&child_id=${child}` : ""}${action ? `&action=${action}` : ""}`), [page, child, action]);
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Nhật ký thay đổi</h1>
          <p>Mọi thay đổi đều được ghi lại và không thể sửa hay xóa. Con xem được phần liên quan đến mình.</p>
        </div>
      </div>
      <Card>
        <div className="row" style={{ marginBottom: "var(--space-4)" }}>
          <label htmlFor="audit-child" className="sr-only">Lọc theo trẻ</label>
          <select id="audit-child" className="select" style={{ width: "auto" }} value={child} onChange={(e) => { setChild(e.target.value); setPage(1); }}>
            <option value="">Tất cả các con</option>
            {children.map((c) => (
              <option key={c.id} value={c.id}>{c.display_name}</option>
            ))}
          </select>
          <label htmlFor="audit-action" className="sr-only">Lọc theo loại</label>
          <select id="audit-action" className="select" style={{ width: "auto" }} value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }}>
            {FILTERS.map((f) => (
              <option key={f.value} value={f.value}>{f.label}</option>
            ))}
          </select>
        </div>
        {q.loading ? (
          <LoadingState rows={6} />
        ) : q.error ? (
          <ErrorState text={q.error} onRetry={q.reload} />
        ) : !q.data?.items.length ? (
          <EmptyState title="Chưa có mục nào" />
        ) : (
          <>
            <div className="table-wrap table-cards">
              <table className="table">
                <caption className="sr-only">Nhật ký thay đổi</caption>
                <thead>
                  <tr>
                    <th scope="col">Lúc</th>
                    <th scope="col">Ai</th>
                    <th scope="col">Việc</th>
                    <th scope="col">Trẻ</th>
                    <th scope="col">IP</th>
                    <th scope="col">Cũ → Mới</th>
                  </tr>
                </thead>
                <tbody>
                  {q.data.items.map((r) => (
                    <tr key={r.id}>
                      <td data-label="Lúc" className="num" style={{ whiteSpace: "nowrap" }}>{dateTime(r.ts)}</td>
                      <td data-label="Ai" style={{ whiteSpace: "nowrap" }}>{ACTOR_VI[r.actor_type] ?? r.actor_type}</td>
                      <td data-label="Việc">{ACTION_VI[r.action] ?? r.action}</td>
                      <td data-label="Trẻ">{r.child_name || "—"}</td>
                      <td data-label="IP" className="num">{r.ip || "—"}</td>
                      <td data-label="Cũ → Mới" className="wrap small">
                        <ChangeCell row={r} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pager page={q.data.page} pageSize={q.data.page_size} total={q.data.total} onPage={setPage} />
          </>
        )}
      </Card>
    </>
  );
}
