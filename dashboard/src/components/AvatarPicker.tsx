// Chọn hình đại diện cho trẻ (F4.1): 12 hình có sẵn hoặc ảnh tự tải lên.
// Ảnh được cắt vuông và thu nhỏ còn 256px NGAY trong trình duyệt rồi mới gửi. Vẽ lại qua canvas cũng làm mất
// siêu dữ liệu EXIF (vị trí GPS, kiểu máy), nên máy chủ không bao giờ nhận được chúng (NT2).
import { ChangeEvent, useRef, useState } from "react";
import { Avatar, AVATARS, Icon } from "./Illustrations";

const SIZE = 256;
const MAX_SOURCE_MB = 15;

export type AvatarValue = { avatar: string; image: string | null };

/** Đọc tệp thành data URL (CSP chỉ cho ảnh 'self' và data:, không cho blob:). */
function readFile(file: File): Promise<string> {
  return new Promise((ok, fail) => {
    const r = new FileReader();
    r.onload = () => ok(String(r.result));
    r.onerror = () => fail(new Error("Không đọc được tệp này."));
    r.readAsDataURL(file);
  });
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((ok, fail) => {
    const img = new Image();
    img.onload = () => ok(img);
    img.onerror = () => fail(new Error("Tệp này không phải ảnh mà trình duyệt đọc được. Hãy chọn ảnh PNG, JPG hoặc WebP."));
    img.src = src;
  });
}

async function shrink(file: File): Promise<string> {
  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) throw new Error("Chỉ nhận ảnh PNG, JPG hoặc WebP.");
  if (file.size > MAX_SOURCE_MB * 1024 * 1024) throw new Error(`Ảnh lớn hơn ${MAX_SOURCE_MB} MB. Hãy chọn ảnh nhỏ hơn.`);
  const img = await loadImage(await readFile(file));
  const side = Math.min(img.naturalWidth, img.naturalHeight);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = SIZE;
  const g = canvas.getContext("2d");
  if (!g || !side) throw new Error("Không xử lý được ảnh này.");
  g.imageSmoothingQuality = "high";
  g.fillStyle = "#fff"; // ảnh PNG nền trong suốt không bị đen
  g.fillRect(0, 0, SIZE, SIZE);
  g.drawImage(img, (img.naturalWidth - side) / 2, (img.naturalHeight - side) / 2, side, side, 0, 0, SIZE, SIZE);
  return canvas.toDataURL("image/jpeg", 0.88);
}

export function AvatarPicker({ value, currentUrl, onChange }: { value: AvatarValue; currentUrl?: string | null; onChange: (v: AvatarValue) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  const photo = value.image ?? currentUrl ?? null;
  const pick = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = ""; // chọn lại đúng tệp cũ vẫn kích hoạt onChange
    if (!file) return;
    setError(null);
    try {
      onChange({ avatar: "photo", image: await shrink(file) });
    } catch (err: any) {
      setError(err.message);
    }
  };
  return (
    <div className="field">
      <span style={{ fontWeight: 600, fontSize: "var(--text-sm)" }} id="avatar-label">Hình đại diện</span>
      <div className="avatar-current">
        <Avatar kind={value.avatar} src={photo} size={76} />
        <div style={{ minWidth: 0 }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => input.current?.click()}>
            <Icon name="upload" size={18} /> {photo ? "Đổi ảnh khác" : "Tải ảnh lên"}
          </button>
          <p className="small muted" style={{ marginTop: 6 }}>Ảnh được thu nhỏ, bỏ thông tin vị trí và lưu mã hóa. Có thể dùng tranh con vẽ thay cho ảnh mặt.</p>
        </div>
        <input ref={input} type="file" accept="image/png,image/jpeg,image/webp" onChange={pick} hidden aria-label="Tải ảnh đại diện lên" />
      </div>
      {error && <span className="error-text" role="alert">{error}</span>}
      <div className="avatar-grid" role="group" aria-labelledby="avatar-label">
        {photo && (
          <button type="button" aria-pressed={value.avatar === "photo"} title="Ảnh của bạn" aria-label="Ảnh của bạn" onClick={() => onChange({ ...value, avatar: "photo" })}>
            <Avatar kind="photo" src={photo} size={52} />
          </button>
        )}
        {AVATARS.map((a) => (
          <button key={a.value} type="button" aria-pressed={value.avatar === a.value} title={a.label} aria-label={a.label} onClick={() => { setError(null); onChange({ ...value, avatar: a.value }); }}>
            <Avatar kind={a.value} size={52} />
          </button>
        ))}
      </div>
    </div>
  );
}
