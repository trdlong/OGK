import React, { useCallback, useEffect, useState } from "react";
import { SheetModal } from "../components/Widgets";
import { fmtDateTimeVN } from "../lib/fmt";
import { req } from "../lib/http";
import type { KidRequestView, QuestView } from "../lib/models";
import { useStudio } from "../lib/store";

export function DialogueHub() {
  const { activeKid, kids, signalTick, reloadKids, notify } = useStudio();
  const [reqs, setReqs] = useState<KidRequestView[]>([]);
  const [quests, setQuests] = useState<QuestView[]>([]);
  const [filter, setFilter] = useState("pending");

  // Reply sheet
  const [replyObj, setReplyObj] = useState<KidRequestView | null>(null);
  const [approve, setApprove] = useState(true);
  const [mins, setMins] = useState(15);
  const [replyTxt, setReplyTxt] = useState("");
  const [busyReply, setBusyReply] = useState(false);

  // New quest form
  const [qTitle, setQTitle] = useState("");
  const [qBonus, setQBonus] = useState(15);
  const [busyQ, setBusyQ] = useState(false);

  const loadAll = useCallback(async () => {
    try {
      const p = new URLSearchParams();
      if (filter !== "all") p.set("status", filter);
      const [r1, r2] = await Promise.all([
        req<{ items: KidRequestView[] }>(`/requests?${p.toString()}`),
        req<{ items: QuestView[] }>(activeKid ? `/quests?kid_id=${activeKid.id}` : "/quests"),
      ]);
      setReqs(r1.items);
      setQuests(r2.items);
    } catch (e) {
      notify((e as Error).message, "err");
    }
  }, [filter, activeKid?.id, notify]);

  useEffect(() => {
    void loadAll();
  }, [loadAll, signalTick]);

  const openReply = (r: KidRequestView, ok: boolean) => {
    setReplyObj(r);
    setApprove(ok);
    setMins(r.minutes || 15);
    setReplyTxt(
      ok
        ? r.kind === "more_time"
          ? `Đồng ý tặng con thêm ${r.minutes || 15} phút học bài nhé!`
          : `Bố mẹ đã mở lại ${r.subject} cho con rồi nhé!`
        : "Hôm nay mình nghỉ sớm giữ sức khỏe nha con, mai dùng tiếp nhé."
    );
  };

  const sendReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!replyObj) return;
    setBusyReply(true);
    try {
      await req(`/requests/${replyObj.id}/reply`, {
        method: "POST",
        body: { approve, reply_text: replyTxt.trim(), minutes: approve && replyObj.kind === "more_time" ? mins : null },
      });
      notify("Đã gửi phản hồi tôn trọng tới màn hình của con!", "ok");
      setReplyObj(null);
      await Promise.all([loadAll(), reloadKids()]);
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setBusyReply(false);
    }
  };

  const addQuest = async (e: React.FormEvent) => {
    e.preventDefault();
    const kidId = activeKid?.id || kids[0]?.id;
    if (!kidId || !qTitle.trim()) return;
    setBusyQ(true);
    try {
      await req(`/quests/${kidId}`, { method: "POST", body: { title: qTitle.trim(), bonus_minutes: qBonus } });
      setQTitle("");
      notify("Đã giao nhiệm vụ thưởng mới cho con!", "ok");
      await loadAll();
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setBusyQ(false);
    }
  };

  const decideQuest = async (q: QuestView, ok: boolean) => {
    try {
      await req(`/quests/${q.id}/decide`, { method: "POST", body: { approve: ok } });
      notify(ok ? `Đã duyệt và cộng ngay +${q.bonus_minutes} phút vào máy con!` : "Đã nhắc con hoàn thiện thêm.", "ok");
      await Promise.all([loadAll(), reloadKids()]);
    } catch (ex) {
      notify((ex as Error).message, "err");
    }
  };

  return (
    <div className="stack">
      <div>
        <h1 style={{ fontSize: "1.5rem" }}>Đối thoại NT3 &amp; Nhiệm vụ thưởng giờ</h1>
        <p className="muted" style={{ margin: "4px 0 0" }}>
          Trả lời yêu cầu xin thêm giờ / báo chặn nhầm kèm lời nhắn tử tế (NT3), và thưởng thêm thời gian khi con hoàn thành việc tốt (F1.7).
        </p>
      </div>

      <div className="grid-2" style={{ alignItems: "start" }}>
        {/* Left: NT3 Requests */}
        <section className="bento-card stack">
          <div className="row-between">
            <h2 style={{ fontSize: "1.1rem" }}>💬 Yêu cầu từ con (NT3)</h2>
            <select className="input" style={{ width: "auto" }} value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Lọc yêu cầu">
              <option value="pending">Chờ trả lời</option>
              <option value="approved">Đã đồng ý</option>
              <option value="rejected">Từ chối</option>
              <option value="all">Tất cả</option>
            </select>
          </div>

          {reqs.length === 0 ? (
            <p className="muted">Không có yêu cầu nào trong mục này.</p>
          ) : (
            reqs.map((r) => (
              <div key={r.id} style={{ background: "var(--canvas)", border: "1px solid var(--line)", borderRadius: 12, padding: 14 }} className="stack-sm">
                <div className="row-between">
                  <div className="row">
                    <strong>{r.kid_name}</strong>
                    <span className="pill pill-indigo">
                      {r.kind === "more_time" ? `🕒 Xin +${r.minutes}p` : `🛡️ Chặn nhầm: ${r.subject}`}
                    </span>
                  </div>
                  <span className="muted" style={{ fontSize: "0.78rem" }}>
                    {fmtDateTimeVN(r.created_at)}
                  </span>
                </div>
                <div style={{ fontSize: "0.92rem" }}>“{r.reason || "Con không ghi thêm lời nhắn"}”</div>
                {r.status === "pending" ? (
                  <div className="row">
                    <button type="button" className="btn btn-indigo btn-sm" onClick={() => openReply(r, true)}>
                      ✓ Đồng ý &amp; nhắn con
                    </button>
                    <button type="button" className="btn btn-sm" onClick={() => openReply(r, false)}>
                      Từ chối nhẹ nhàng
                    </button>
                  </div>
                ) : (
                  <div className="muted">
                    <strong>{r.status === "approved" ? "✓ Đã đồng ý" : "✕ Đã từ chối"}:</strong> {r.reply_text}
                  </div>
                )}
              </div>
            ))
          )}
        </section>

        {/* Right: F1.7 Star Quests */}
        <section className="bento-card stack">
          <h2 style={{ fontSize: "1.1rem" }}>⭐ Nhiệm vụ nhận sao thêm giờ {activeKid ? `— ${activeKid.nickname}` : ""}</h2>
          <form className="row" onSubmit={addQuest}>
            <input
              className="input"
              style={{ flex: 1, minWidth: 160 }}
              value={qTitle}
              onChange={(e) => setQTitle(e.target.value)}
              placeholder="VD: Dọn bàn học gọn gàng"
              required
            />
            <select className="input" style={{ width: "auto" }} value={qBonus} onChange={(e) => setQBonus(Number(e.target.value))} aria-label="Số phút thưởng">
              {[10, 15, 20, 30, 45].map((m) => (
                <option key={m} value={m}>
                  +{m}p
                </option>
              ))}
            </select>
            <button type="submit" className="btn btn-indigo btn-sm" disabled={busyQ}>
              + Giao
            </button>
          </form>

          {quests.length === 0 ? (
            <p className="muted">Chưa có nhiệm vụ nào.</p>
          ) : (
            quests.map((q) => (
              <div key={q.id} className="row-between" style={{ padding: "11px 14px", border: "1px solid var(--line)", borderRadius: 12 }}>
                <div>
                  <div className="row" style={{ gap: 6 }}>
                    <strong>{q.title}</strong>
                    <span className="pill pill-sage">+{q.bonus_minutes} phút</span>
                  </div>
                  <div className="muted" style={{ fontSize: "0.78rem" }}>
                    {q.status === "open"
                      ? "Đang thực hiện"
                      : q.status === "claimed"
                      ? "Con đã báo xong — chờ bố mẹ duyệt!"
                      : q.status === "rewarded"
                      ? "Đã cộng giờ thưởng"
                      : "Chưa đạt"}
                  </div>
                </div>
                {q.status === "claimed" && (
                  <div className="row">
                    <button type="button" className="btn btn-indigo btn-sm" onClick={() => decideQuest(q, true)}>
                      ✓ Duyệt thưởng
                    </button>
                    <button type="button" className="btn btn-sm" onClick={() => decideQuest(q, false)}>
                      Chưa xong
                    </button>
                  </div>
                )}
              </div>
            ))
          )}
        </section>
      </div>

      <SheetModal open={replyObj !== null} title={approve ? "Đồng ý yêu cầu của con" : "Nhắn lời giải thích cho con"} onClose={() => setReplyObj(null)}>
        <form className="stack" onSubmit={sendReply}>
          {approve && replyObj?.kind === "more_time" && (
            <div className="field">
              <label htmlFor="rp-min">Số phút cộng thêm</label>
              <select id="rp-min" className="input" value={mins} onChange={(e) => setMins(Number(e.target.value))}>
                {[5, 10, 15, 20, 30, 45, 60].map((m) => (
                  <option key={m} value={m}>
                    {m} phút
                  </option>
                ))}
              </select>
            </div>
          )}
          {approve && replyObj?.kind === "wrong_block" && (
            <div className="notice notice-sage">
              Hệ thống sẽ tự động mở khóa <strong>{replyObj.subject}</strong> đúng danh sách (ứng dụng hoặc website) và ký lại chính sách Ed25519!
            </div>
          )}
          <div className="field">
            <label htmlFor="rp-txt">Lời nhắn cho con (bắt buộc theo NT3)</label>
            <textarea id="rp-txt" className="input" maxLength={300} value={replyTxt} onChange={(e) => setReplyTxt(e.target.value)} required />
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-ghost" onClick={() => setReplyObj(null)}>
              Hủy
            </button>
            <button type="submit" className="btn btn-indigo" disabled={busyReply}>
              {busyReply ? "Đang gửi…" : "Gửi tới máy con"}
            </button>
          </div>
        </form>
      </SheetModal>
    </div>
  );
}
