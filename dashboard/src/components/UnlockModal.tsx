// Hộp thoại Mở khóa (P3, F4.2): bố mẹ chọn mở kiểu nào, thay vì bấm một nút là bỏ giới hạn cả ngày mà không biết.
import { minutesText } from "../format";
import { Button, Modal } from "./ui";

export type UnlockChoice = { minutes?: number; scope?: "day" | "keep" };

export function UnlockModal({
  name,
  remainingSec,
  onClose,
  onChoose,
}: {
  name: string;
  remainingSec: number | null; // số giây còn lại hôm nay máy con báo về; null = chưa biết
  onClose: () => void;
  onChoose: (c: UnlockChoice) => void;
}) {
  const out = remainingSec !== null && remainingSec < 60;
  const left = remainingSec !== null && !out ? minutesText(Math.floor(remainingSec / 60)) : null;
  return (
    <Modal
      open
      title={`Mở khóa máy của ${name}`}
      onClose={onClose}
      actions={
        <Button variant="ghost" onClick={onClose}>
          Hủy
        </Button>
      }
    >
      <div className="stack">
        <p>{out ? "Hôm nay con đã dùng hết giờ. Bạn cho thêm bao lâu?" : left ? `Hôm nay con còn ${left}.` : "Bạn muốn mở thế nào?"}</p>
        <div className="unlock-minutes">
          {[15, 30, 60].map((m) => (
            <Button key={m} variant={out ? "primary" : "secondary"} onClick={() => onChoose({ minutes: m })}>
              +{m} phút
            </Button>
          ))}
        </div>
        <button type="button" className="unlock-option" onClick={() => onChoose({ scope: "keep" })}>
          <strong>Chỉ mở khóa, giữ giới hạn</strong>
          <span className="small muted">
            {out
              ? "Không cho thêm giờ. Máy của con hiện màn hình đã hết giờ."
              : `Con dùng tiếp ${left ? `${left} còn lại` : "số giờ còn lại"}. Hết giờ hoặc ngoài lịch thì máy vẫn khóa.`}
          </span>
        </button>
        <button type="button" className="unlock-option" onClick={() => onChoose({ scope: "day" })}>
          <strong>Mở đến hết hôm nay</strong>
          <span className="small muted">Không nhắc, không khóa cho tới 0 giờ.</span>
        </button>
      </div>
    </Modal>
  );
}
