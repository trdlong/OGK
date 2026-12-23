// Hộp thoại duyệt/từ chối yêu cầu của con (NT3) — dùng chung cho Tổng quan và trang Yêu cầu của con.
// Phản hồi BẮT BUỘC có lời nhắn để con hiểu lý do trên máy của mình.
import { useState } from "react";
import { api, ChildRequest } from "../api";
import { Button, Field, Modal, useToast } from "./ui";

export function DecideRequestModal({
  req,
  approve,
  onClose,
  onDone,
}: {
  req: ChildRequest;
  approve: boolean;
  onClose: () => void;
  onDone: () => void;
}) {
  const toast = useToast();
  const isApp = req.subject.endsWith(".exe");
  const [msg, setMsg] = useState(
    approve ? (req.kind === "more_time" ? "Bố mẹ đồng ý, con dùng tiếp nhé!" : isApp ? "Bố mẹ đã mở ứng dụng này cho con." : "Bố mẹ đã mở trang này cho con.") : "",
  );
  const [minutes, setMinutes] = useState(req.minutes || 15);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    try {
      await api(`/requests/${req.id}/decision`, {
        method: "POST",
        body: { approve, message: msg.trim(), minutes: req.kind === "more_time" ? minutes : null },
      });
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
          <Button variant="ghost" onClick={onClose}>
            Hủy
          </Button>
          <Button variant={approve ? "primary" : "danger"} disabled={!msg.trim()} loading={busy} onClick={submit}>
            Gửi trả lời
          </Button>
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
                <option key={m} value={m}>
                  {m} phút
                </option>
              ))}
            </select>
          </Field>
        )}
        {approve && req.kind === "wrong_block" && (
          <p className="small muted">{isApp ? `“${req.subject}” sẽ không còn bị chặn.` : `“${req.subject}” sẽ được thêm vào danh sách luôn cho phép.`}</p>
        )}
        <Field label="Lời nhắn cho con (bắt buộc)" htmlFor="dec-msg" hint="Con sẽ thấy lời nhắn này trên máy tính.">
          <textarea
            id="dec-msg"
            className="textarea"
            rows={3}
            maxLength={300}
            value={msg}
            onChange={(e) => setMsg(e.target.value)}
          />
        </Field>
      </div>
    </Modal>
  );
}
