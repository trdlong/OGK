// Yêu cầu của con (NT3): hộp thư "Xin thêm giờ" và "Bị chặn nhầm"; duyệt/từ chối BẮT BUỘC có lời nhắn
// phản hồi — lời nhắn hiện lại trên máy của con.
import { useState } from "react";
import { api, ChildRequest } from "../api";
import { Badge, Button, Card, EmptyState, ErrorState, Field, LoadingState, Modal, Pager, Tabs, useLoad, useToast } from "../components/ui";
import { dateTime } from "../format";
import { useApp } from "../state";

const STATUS: Record<string, { text: string; tone: "warn" | "ok" | "danger" }> = {
  pending: { text: "Đang chờ", tone: "warn" },
  approved: { text: "Đã đồng ý", tone: "ok" },
  rejected: { text: "Chưa đồng ý", tone: "danger" },
};

function DecideModal({ req, approve, onClose, onDone }: { req: ChildRequest; approve: boolean; onClose: () => void; onDone: () => void }) {
  const toast = useToast();
  const [msg, setMsg] = useState(approve ? (req.kind === "more_time" ? "Bố mẹ đồng ý, con dùng tiếp nhé!" : "Bố mẹ đã mở trang này cho con.") : "");
  const [minutes, setMinutes] = useState(req.minutes || 15);
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    try {
      await api(`/requests/${req.id}/decision`, { method: "POST", body: { approve, message: msg.trim(), minutes: req.kind === "more_time" ? minutes : null } });
      toast(approve ? "Đã đồng ý. Máy của con sẽ cập nhật trong vài giây." : "Đã trả lời con.");
      onDone();
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal
      open
      title={approve ? "Đồng ý yêu cầu" : "Chưa đồng ý yêu cầu"}
      onClose={onClose}
      actions={
        <>
          <Button variant="ghost" onClick={onClose}>Hủy</Button>
          <Button variant={approve ? "primary" : "danger"} disabled={!msg.trim()} loading={busy} onClick={submit}>Gửi trả lời</Button>
        </>
      }
    >
      <div className="stack">
        <p>
          {req.child_name}: {req.kind === "more_time" ? `xin thêm ${req.minutes} phút` : `báo chặn nhầm ${req.subject}`}
          {req.reason && <> — “{req.reason}”</>}
        </p>
        {approve && req.kind === "more_time" && (
          <Field label="Số phút cộng thêm" htmlFor="dec-min">
            <select id="dec-min" className="select" value={minutes} onChange={(e) => setMinutes(Number(e.target.value))}>
              {[10, 15, 30, 45, 60].map((m) => (
                <option key={m} value={m}>{m} phút</option>
              ))}
            </select>
          </Field>
        )}
        {approve && req.kind === "wrong_block" && <p className="small muted">“{req.subject}” sẽ được thêm vào danh sách luôn cho phép.</p>}
        <Field label="Lời nhắn cho con (bắt buộc)" htmlFor="dec-msg" hint="Con sẽ thấy lời nhắn này trên máy tính.">
          <textarea id="dec-msg" className="textarea" rows={3} maxLength={300} value={msg} onChange={(e) => setMsg(e.target.value)} />
        </Field>
      </div>
    </Modal>
  );
}

export default function RequestsPage() {
  const { refreshChildren } = useApp();
  const [status, setStatus] = useState<"pending" | "all">("pending");
  const [page, setPage] = useState(1);
  const [deciding, setDeciding] = useState<{ req: ChildRequest; approve: boolean } | null>(null);
  const q = useLoad(() => api<{ items: ChildRequest[]; total: number; page: number; page_size: number }>(`/requests?page=${page}&page_size=10${status === "pending" ? "&status=pending" : ""}`), [status, page]);
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Yêu cầu của con</h1>
          <p>Mọi yêu cầu đều cần một lời trả lời — kể cả khi bạn chưa đồng ý.</p>
        </div>
        <Tabs label="Lọc yêu cầu" items={[{ value: "pending", label: "Đang chờ" }, { value: "all", label: "Tất cả" }]} value={status} onChange={(v) => { setStatus(v); setPage(1); }} />
      </div>
      <Card>
        {q.loading ? (
          <LoadingState />
        ) : q.error ? (
          <ErrorState text={q.error} onRetry={q.reload} />
        ) : !q.data || q.data.items.length === 0 ? (
          <EmptyState title={status === "pending" ? "Không có yêu cầu nào đang chờ" : "Chưa có yêu cầu nào"} text="Khi con bấm “Xin thêm giờ” hoặc “Em nghĩ trang này bị chặn nhầm”, yêu cầu sẽ hiện ở đây." />
        ) : (
          <>
            <ul className="list">
              {q.data.items.map((r) => (
                <li key={r.id} style={{ alignItems: "flex-start" }}>
                  <div className="grow stack" style={{ gap: "var(--space-1)" }}>
                    <div className="row">
                      <strong>{r.child_name}</strong>
                      <Badge tone={r.kind === "more_time" ? "info" : "neutral"}>{r.kind === "more_time" ? `Xin thêm ${r.minutes} phút` : "Báo chặn nhầm"}</Badge>
                      <Badge tone={STATUS[r.status].tone}>{STATUS[r.status].text}</Badge>
                    </div>
                    {r.subject && <span className="small">Trang/ứng dụng: <strong>{r.subject}</strong></span>}
                    {r.reason && <span>“{r.reason}”</span>}
                    <span className="small muted">{dateTime(r.created_at)}</span>
                    {r.response_message && <span className="small">Bạn đã trả lời: “{r.response_message}”</span>}
                  </div>
                  {r.status === "pending" && (
                    <div className="row" style={{ flexShrink: 0 }}>
                      <Button size="sm" onClick={() => setDeciding({ req: r, approve: true })}>Đồng ý</Button>
                      <Button size="sm" variant="secondary" onClick={() => setDeciding({ req: r, approve: false })}>Từ chối</Button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
            <Pager page={q.data.page} pageSize={q.data.page_size} total={q.data.total} onPage={setPage} />
          </>
        )}
      </Card>
      {deciding && (
        <DecideModal
          req={deciding.req}
          approve={deciding.approve}
          onClose={() => setDeciding(null)}
          onDone={() => {
            setDeciding(null);
            q.reload();
            refreshChildren();
          }}
        />
      )}
    </>
  );
}
