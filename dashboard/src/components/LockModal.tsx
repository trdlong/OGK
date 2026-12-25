// Hộp thoại Khóa máy (P3, F4.2): cho con 60 giây lưu bài, hay khóa liền khi cần gấp.
import { Button, Modal } from "./ui";

export function LockModal({ name, onClose, onChoose }: { name: string; onClose: () => void; onChoose: (delaySec: 0 | 60) => void }) {
  return (
    <Modal
      open
      title={`Khóa máy của ${name}`}
      onClose={onClose}
      actions={
        <Button variant="ghost" onClick={onClose}>
          Hủy
        </Button>
      }
    >
      <div className="stack">
        <button type="button" className="unlock-option" onClick={() => onChoose(60)}>
          <strong>Khóa sau 60 giây</strong>
          <span className="small muted">Con thấy đồng hồ đếm ngược và kịp lưu bài.</span>
        </button>
        <button type="button" className="unlock-option" onClick={() => onChoose(0)}>
          <strong>Khóa ngay</strong>
          <span className="small muted">Khóa liền khi cần gấp. Bài con đang làm vẫn còn nguyên.</span>
        </button>
        <p className="small muted">Máy khóa cho tới khi bạn bấm Mở khóa hoặc cho thêm giờ.</p>
      </div>
    </Modal>
  );
}
