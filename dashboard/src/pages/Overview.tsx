// Tổng quan: thẻ từng trẻ (đã dùng/hạn mức hôm nay, trạng thái thiết bị, duyệt nhanh yêu cầu đang chờ)
// + nút nhanh Khóa máy / Mở khóa / +15 phút (P3 — đến máy trẻ dưới 5 giây qua WebSocket).
// Trạng thái chỉ khẳng định khi có máy đang trực tuyến; máy ngoại tuyến thì ghi rõ đó là trạng thái LẦN CUỐI.
import { useCallback, useEffect, useState } from "react";
import { api, Child, ChildRequest } from "../api";
import { DecideRequestModal } from "../components/DecideRequestModal";
import { LockModal } from "../components/LockModal";
import { UnlockChoice, UnlockModal } from "../components/UnlockModal";
import { Avatar, Icon } from "../components/Illustrations";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingState, ProgressRing, useToast } from "../components/ui";
import { minutesText, relative, timeOnly, upcoming } from "../format";
import { navigate } from "../router";
import { useApp } from "../state";

const STATE_LABEL: Record<string, { text: string; tone: "ok" | "warn" | "danger" | "info" | "neutral" }> = {
  active: { text: "Đang dùng được", tone: "ok" },
  grace: { text: "Sắp khóa máy", tone: "warn" },
  locked: { text: "Đang tạm nghỉ", tone: "danger" },
  paused: { text: "Tạm tắt kiểm soát", tone: "info" },
  unpaired: { text: "Chưa ghép đôi", tone: "neutral" },
  unknown: { text: "Chưa có dữ liệu", tone: "neutral" },
};

function formatLatency(ms: number): string {
  if (ms < 1000) return `${Math.max(1, Math.round(ms))} ms`;
  return `${(ms / 1000).toFixed(1).replace(".", ",")} giây`;
}

export async function sendCommand(
  childId: number,
  type: "lock" | "unlock" | "add_time",
  toast: (t: string, tone?: any) => void,
  minutes = 15,
  onAck?: () => void,
  scope: "day" | "keep" = "day",
  delaySec: 0 | 60 = 0,
) {
  const labels = { lock: delaySec ? "Khóa sau 60 giây" : "Khóa ngay", unlock: scope === "day" ? "Mở đến hết hôm nay" : "Mở khóa", add_time: `Cộng ${minutes} phút` };
  const t0 = performance.now();
  try {
    const r = await api<{ command_ids: number[]; delivered_live: string[] }>(`/children/${childId}/commands`, {
      method: "POST",
      body: { type, minutes, scope, delay_sec: delaySec },
    });
    const live = r.delivered_live.length > 0;
    toast(
      live
        ? `${labels[type]}: đã gửi qua WebSocket, chờ máy của con xác nhận…`
        : `${labels[type]}: đã lưu. Máy của con đang tắt hoặc mất mạng — sẽ nhận khi kết nối lại.`,
      "ok",
    );
    // Hỏi nhanh trạng thái xác nhận (mỗi 350 ms, tối đa ~5,6 giây) để phản hồi ngay khi Agent ack qua WebSocket
    if (live && r.command_ids[0]) {
      const cmdId = r.command_ids[0];
      let tries = 0;
      const pollAck = async () => {
        tries += 1;
        try {
          const s = await api<{ status: string }>(`/commands/${cmdId}`);
          if (s.status === "acked") {
            const elapsed = performance.now() - t0;
            toast(`Máy của con đã xác nhận: ${labels[type]} (${formatLatency(elapsed)}).`, "ok");
            onAck?.();
            return;
          }
        } catch {
          return;
        }
        if (tries < 16) setTimeout(pollAck, 350);
      };
      setTimeout(pollAck, 250);
    }
  } catch (e: any) {
    toast(e.message, "error");
  }
}

function ChildCard({
  child,
  pending,
  onDecide,
}: {
  child: Child;
  pending: ChildRequest[];
  onDecide: (req: ChildRequest, approve: boolean) => void;
}) {
  const toast = useToast();
  const { refreshChildren } = useApp();
  const [busy, setBusy] = useState<string | null>(null);
  const live = child.devices.find((d) => d.online);
  const dev = live ?? [...child.devices].sort((a, b) => (b.last_seen ?? "").localeCompare(a.last_seen ?? ""))[0];
  const known = STATE_LABEL[dev?.state ?? "unpaired"] ?? STATE_LABEL.unknown;
  const state = !dev || live ? known : { text: "Máy đang tắt hoặc mất mạng", tone: "neutral" as const };
  const [unlocking, setUnlocking] = useState(false);
  const [locking, setLocking] = useState(false);
  const run = async (t: "lock" | "unlock" | "add_time", minutes = 15, scope: "day" | "keep" = "day", delaySec: 0 | 60 = 0) => {
    setBusy(t);
    await sendCommand(child.id, t, toast, minutes, refreshChildren, scope, delaySec);
    setBusy(null);
    setTimeout(refreshChildren, 2500);
  };
  const unlock = (c: UnlockChoice) => {
    setUnlocking(false);
    if (c.minutes) run("add_time", c.minutes);
    else run("unlock", 15, c.scope);
  };
  const noDevice = child.devices.length === 0;
  const firstReq = pending[0];

  return (
    <Card as="article" className="child-card">
      <div className="top">
        <div className="avatar">
          <Avatar kind={child.avatar} src={child.avatar_url} size={56} />
        </div>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div className="name">{child.display_name}</div>
          <Badge tone={state.tone}>
            <span className="dot" aria-hidden /> {state.text}
          </Badge>
          {dev && !live && dev.last_seen && (
            <div className="small muted" style={{ marginTop: 4 }}>
              Lần cuối ({relative(dev.last_seen)}): {known.text.toLowerCase()}
            </div>
          )}
        </div>
      </div>
      <div className="ring-wrap">
        <ProgressRing
          value={child.used_today_min}
          max={child.quota_today_min}
          label={`Đã dùng ${child.used_today_min} trên ${child.quota_today_min} phút hôm nay`}
        />
        <div className="ring-label">
          <span className="muted small">Hôm nay đã dùng</span>
          <strong className="num">{minutesText(child.used_today_min)}</strong>
          <span className="muted small">trên hạn mức {minutesText(child.quota_today_min)}</span>
          {child.bonus_today_min > 0 && (
            <span className="muted small">(đã cho thêm {minutesText(child.bonus_today_min)})</span>
          )}
        </div>
      </div>
      <div className="stack" style={{ gap: "var(--space-2)" }}>
        {noDevice ? (
          <p className="small muted">Chưa có máy tính nào được ghép đôi.</p>
        ) : (
          child.devices.map((d) => (
            <div key={d.id} className="device-line">
              {/* Một máy ngoại tuyến: huy hiệu trên đầu thẻ đã nói rồi, không lặp lại "Ngoại tuyến" */}
              {(d.online || child.devices.length > 1) && (
                <Badge tone={d.online ? "ok" : "neutral"}>
                  <span className="dot" aria-hidden /> {d.online ? "Trực tuyến" : "Ngoại tuyến"}
                </Badge>
              )}
              <span style={{ wordBreak: "break-word" }}>{d.name}</span>
              {!d.online && <span className="muted">· {relative(d.last_seen)}</span>}
            </div>
          ))
        )}
        {firstReq ? (
          <div className="pending-req-box">
            <div className="pending-req-head">
              <Icon name="inbox" size={18} />
              <div style={{ minWidth: 0, flex: 1 }}>
                <strong>
                  {firstReq.kind === "more_time"
                    ? `Xin thêm ${firstReq.minutes} phút`
                    : `Báo chặn nhầm ${firstReq.subject}`}
                </strong>
                {firstReq.reason && <div className="small">“{firstReq.reason}”</div>}
              </div>
            </div>
            <div className="pending-req-actions">
              <Button size="sm" variant="primary" onClick={() => onDecide(firstReq, true)}>
                Đồng ý
              </Button>
              <Button size="sm" variant="secondary" onClick={() => onDecide(firstReq, false)}>
                Từ chối
              </Button>
              {child.pending_requests > 1 && (
                <a href="#/requests" className="small" style={{ marginLeft: "auto", fontWeight: 600 }}>
                  +{child.pending_requests - 1} khác →
                </a>
              )}
            </div>
          </div>
        ) : child.pending_requests > 0 ? (
          <a href="#/requests" className="alert alert-warn" style={{ textDecoration: "none" }}>
            <Icon name="inbox" size={18} /> {child.pending_requests} yêu cầu của con đang chờ bạn trả lời
          </a>
        ) : null}
      </div>
      {noDevice ? (
        <Button variant="light" onClick={() => navigate("/children")}>
          <Icon name="plus" size={18} /> Ghép đôi máy tính
        </Button>
      ) : (
        <div className="quick-actions">
          <Button
            variant="danger"
            onClick={() => setLocking(true)}
            loading={busy === "lock"}
            aria-label={`Khóa máy của ${child.display_name}`}
          >
            <Icon name="lock" size={18} /> Khóa máy
          </Button>
          <Button
            variant="secondary"
            onClick={() => setUnlocking(true)}
            loading={busy === "unlock"}
            aria-label={`Mở khóa máy của ${child.display_name}`}
          >
            <Icon name="unlock" size={18} /> Mở khóa
          </Button>
          <Button
            variant="primary"
            onClick={() => run("add_time")}
            loading={busy === "add_time"}
            aria-label={`Cộng 15 phút cho ${child.display_name}`}
          >
            +15 phút
          </Button>
        </div>
      )}
      {locking && (
        <LockModal
          name={child.display_name}
          onClose={() => setLocking(false)}
          onChoose={(d) => {
            setLocking(false);
            run("lock", 15, "day", d);
          }}
        />
      )}
      {unlocking && (
        <UnlockModal
          name={child.display_name}
          remainingSec={dev?.remaining_sec ?? null}
          onClose={() => setUnlocking(false)}
          onChoose={unlock}
        />
      )}
    </Card>
  );
}

export default function Overview() {
  const { children, childrenError, childrenLoaded, refreshChildren, me } = useApp();
  const [pendingReqs, setPendingReqs] = useState<ChildRequest[]>([]);
  const [deciding, setDeciding] = useState<{ req: ChildRequest; approve: boolean } | null>(null);
  const pause = upcoming(me?.parent?.pause_until);
  const pendingTotal = children.reduce((s, c) => s + c.pending_requests, 0);

  const loadPending = useCallback(async () => {
    if (pendingTotal === 0) {
      setPendingReqs([]);
      return;
    }
    try {
      const r = await api<{ items: ChildRequest[] }>("/requests?status=pending&page_size=20");
      setPendingReqs(r.items);
    } catch {
      /* giữ nguyên liên kết dự phòng sang #/requests */
    }
  }, [pendingTotal]);

  useEffect(() => {
    loadPending();
  }, [loadPending, children]);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Chào {me?.parent?.display_name}!</h1>
          <p>Hôm nay của các con trên máy tính. Nút nhanh có hiệu lực trong vài giây.</p>
        </div>
      </div>
      {pause && (
        <div className="alert alert-info" style={{ marginBottom: "var(--space-4)" }}>
          Bạn đang tạm tắt kiểm soát đến {timeOnly(pause)}. Các con thấy thông báo này trên máy.
        </div>
      )}
      {childrenError ? (
        <ErrorState text={childrenError} onRetry={refreshChildren} />
      ) : !childrenLoaded ? (
        <Card>
          <LoadingState />
        </Card>
      ) : children.length === 0 ? (
        <Card>
          <EmptyState
            title="Chưa có hồ sơ trẻ nào"
            text="Thêm hồ sơ cho con, rồi ghép đôi máy tính của con bằng mã 8 ký tự."
            action={<Button onClick={() => navigate("/children")}>Thêm trẻ</Button>}
          />
        </Card>
      ) : (
        <div className="grid child-grid">
          {children.map((c) => (
            <ChildCard
              key={c.id}
              child={c}
              pending={pendingReqs.filter((r) => r.child_id === c.id)}
              onDecide={(req, approve) => setDeciding({ req: { ...req, child_name: req.child_name ?? c.display_name }, approve })}
            />
          ))}
        </div>
      )}
      {deciding && (
        <DecideRequestModal
          req={deciding.req}
          approve={deciding.approve}
          onClose={() => setDeciding(null)}
          onDone={() => {
            setDeciding(null);
            refreshChildren();
            loadPending();
          }}
        />
      )}
    </>
  );
}
