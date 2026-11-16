// Nhiệm vụ thưởng giờ (F1.7): phụ huynh giao việc → con báo xong trên trang của con → phụ huynh duyệt →
// số phút thưởng được cộng vào hôm đó (gửi lệnh add_time tới máy của con).
import { FormEvent, useState } from "react";
import { api } from "../api";
import { Icon } from "../components/Illustrations";
import { Badge, Button, Card, EmptyState, ErrorState, Field, LoadingState, useLoad, useToast } from "../components/ui";
import { dateTime } from "../format";
import { useApp, useCurrentChild } from "../state";

type Task = { id: number; title: string; reward_minutes: number; status: string; created_at: string; reported_at: string | null };
const ST: Record<string, { text: string; tone: "neutral" | "warn" | "ok" | "danger" }> = {
  assigned: { text: "Đã giao", tone: "neutral" },
  reported: { text: "Con báo đã xong", tone: "warn" },
  approved: { text: "Đã thưởng", tone: "ok" },
  rejected: { text: "Chưa duyệt", tone: "danger" },
};

export default function TasksPage() {
  const child = useCurrentChild();
  const { refreshChildren } = useApp();
  const toast = useToast();
  const [title, setTitle] = useState("");
  const [reward, setReward] = useState(15);
  const q = useLoad(() => (child ? api<{ items: Task[] }>(`/children/${child.id}/tasks`) : Promise.resolve({ items: [] })), [child?.id]);
  const add = async (e: FormEvent) => {
    e.preventDefault();
    if (!child || !title.trim()) return;
    try {
      await api(`/children/${child.id}/tasks`, { method: "POST", body: { title: title.trim(), reward_minutes: reward } });
      setTitle("");
      toast("Đã giao nhiệm vụ. Con thấy nhiệm vụ trên trang của con.");
      q.reload();
    } catch (err: any) {
      toast(err.message, "error");
    }
  };
  const decide = async (t: Task, approve: boolean) => {
    try {
      await api(`/tasks/${t.id}/decision`, { method: "POST", body: { approve } });
      toast(approve ? `Đã thưởng ${t.reward_minutes} phút cho hôm nay.` : "Đã ghi nhận.");
      q.reload();
      refreshChildren();
    } catch (err: any) {
      toast(err.message, "error");
    }
  };
  return (
    <>
      <div className="page-head">
        <div>
          <h1>Nhiệm vụ thưởng giờ</h1>
          <p>Giao việc nhỏ, con hoàn thành sẽ được cộng thêm phút dùng máy trong ngày.</p>
        </div>
      </div>
      {!child ? (
        <Card><EmptyState title="Chưa có hồ sơ trẻ" /></Card>
      ) : (
        <div className="grid grid-2">
          <Card title="Giao nhiệm vụ mới">
            <form className="stack" onSubmit={add}>
              <Field label="Nhiệm vụ" htmlFor="task-title">
                <input id="task-title" className="input" maxLength={120} placeholder="ví dụ: Dọn bàn học" value={title} onChange={(e) => setTitle(e.target.value)} />
              </Field>
              <Field label="Số phút thưởng" htmlFor="task-reward">
                <select id="task-reward" className="select" value={reward} onChange={(e) => setReward(Number(e.target.value))}>
                  {[5, 10, 15, 20, 30, 45, 60].map((m) => (
                    <option key={m} value={m}>{m} phút</option>
                  ))}
                </select>
              </Field>
              <Button type="submit" disabled={!title.trim()}><Icon name="plus" size={18} /> Giao nhiệm vụ</Button>
            </form>
          </Card>
          <Card title={`Nhiệm vụ của ${child.display_name}`}>
            {q.loading ? (
              <LoadingState />
            ) : q.error ? (
              <ErrorState text={q.error} onRetry={q.reload} />
            ) : !q.data?.items.length ? (
              <EmptyState title="Chưa có nhiệm vụ" text="Giao nhiệm vụ đầu tiên ở khung bên cạnh." />
            ) : (
              <ul className="list">
                {q.data.items.map((t) => (
                  <li key={t.id} style={{ alignItems: "flex-start" }}>
                    <div className="grow">
                      <strong>{t.title}</strong>
                      <div className="row small">
                        <Badge tone={ST[t.status]?.tone ?? "neutral"}>{ST[t.status]?.text ?? t.status}</Badge>
                        <span className="muted">+{t.reward_minutes} phút · giao {dateTime(t.created_at)}</span>
                      </div>
                    </div>
                    {t.status === "reported" && (
                      <div className="row" style={{ flexShrink: 0 }}>
                        <Button size="sm" onClick={() => decide(t, true)}>Duyệt</Button>
                        <Button size="sm" variant="ghost" onClick={() => decide(t, false)}>Chưa</Button>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}
    </>
  );
}
