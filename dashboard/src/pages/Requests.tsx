// Yêu cầu của con (NT3): hộp thư "Xin thêm giờ" và "Bị chặn nhầm"; duyệt/từ chối BẮT BUỘC có lời nhắn
// phản hồi — lời nhắn hiện lại trên máy của con.
import { useState } from "react";
import { api, ChildRequest } from "../api";
import { DecideRequestModal } from "../components/DecideRequestModal";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingState, Pager, Tabs, useLoad } from "../components/ui";
import { dateTime } from "../format";
import { useApp } from "../state";

const STATUS: Record<string, { text: string; tone: "warn" | "ok" | "danger" }> = {
  pending: { text: "Đang chờ", tone: "warn" },
  approved: { text: "Đã đồng ý", tone: "ok" },
  rejected: { text: "Chưa đồng ý", tone: "danger" },
};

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
        <DecideRequestModal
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
