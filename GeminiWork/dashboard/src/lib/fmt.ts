export const KID_BADGES: { id: string; label: string; emoji: string; tint: string }[] = [
  { id: "owl", label: "Cú thông thái", emoji: "🦉", tint: "#EBEFFA" },
  { id: "rocket", label: "Tên lửa", emoji: "🚀", tint: "#FDECE9" },
  { id: "fox", label: "Cáo lanh lợi", emoji: "🦊", tint: "#FDF2E2" },
  { id: "sprout", label: "Chồi xanh", emoji: "🌱", tint: "#E4F4EC" },
  { id: "comet", label: "Sao chổi", emoji: "☄️", tint: "#F0EBF9" },
  { id: "panda", label: "Gấu trúc", emoji: "🐼", tint: "#EDF2F7" },
];

export function badgeMeta(id?: string | null) {
  return KID_BADGES.find((b) => b.id === id) || KID_BADGES[0];
}

export function fmtMin(min: number): string {
  const n = Math.max(0, Math.round(min));
  const h = Math.floor(n / 60);
  const m = n % 60;
  if (h === 0) return `${m} phút`;
  if (m === 0) return `${h} giờ`;
  return `${h}g ${m}p`;
}

export function fmtDateTimeVN(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("vi-VN", {
    timeZone: "Asia/Ho_Chi_Minh",
    hour12: false,
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function fmtShortDay(isoDay: string): string {
  const parts = isoDay.split("-");
  return parts.length === 3 ? `${parts[2]}/${parts[1]}` : isoDay;
}

export function statusInfo(status: string): { label: string; cls: string } {
  switch (status) {
    case "active":
      return { label: "Đang hoạt động", cls: "pill-sage" };
    case "grace":
      return { label: "Ân hạn 60s", cls: "pill-gold" };
    case "locked":
      return { label: "Đang khóa", cls: "pill-coral" };
    case "paused":
      return { label: "Tạm nghỉ", cls: "pill-indigo" };
    default:
      return { label: "Chờ ghép nối", cls: "pill-neutral" };
  }
}

export const WEEKDAYS_SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
export const WEEKDAYS_FULL = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"];
