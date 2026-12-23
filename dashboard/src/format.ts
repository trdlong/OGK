// Định dạng thời gian/ngày bằng tiếng Việt, theo giờ Việt Nam.
const TZ = "Asia/Ho_Chi_Minh";

export function minutesText(min: number): string {
  if (min < 60) return `${min} phút`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  return m ? `${h} giờ ${m} phút` : `${h} giờ`;
}

export function dateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("vi-VN", { timeZone: TZ, hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" });
}

export function timeOnly(iso: string | null | undefined): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString("vi-VN", { timeZone: TZ, hour: "2-digit", minute: "2-digit" });
}

/** Mốc giờ còn ở tương lai không (vd "tạm nghỉ đến 15:00" đã qua thì không hiện nữa). */
export function upcoming(iso: string | null | undefined): string | null {
  return iso && new Date(iso).getTime() > Date.now() ? iso : null;
}

export function relative(iso: string | null | undefined): string {
  if (!iso) return "chưa kết nối";
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 90) return "vừa xong";
  if (diff < 3600) return `${Math.round(diff / 60)} phút trước`;
  if (diff < 86400) return `${Math.round(diff / 3600)} giờ trước`;
  return `${Math.round(diff / 86400)} ngày trước`;
}

const WEEKDAY = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
export function shortDay(day: string): string {
  const d = new Date(day + "T00:00:00");
  return `${WEEKDAY[d.getDay()]} ${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export function slotLabel(i: number): string {
  const h = Math.floor(i / 2);
  return `${String(h).padStart(2, "0")}:${i % 2 ? "30" : "00"}`;
}

// Tên dễ đọc cho trẻ thay cho tên tệp (chrome.exe → Google Chrome). Chỉ đổi cách hiển thị; dữ liệu gốc giữ nguyên
// và hiện khi rê chuột. Ứng dụng lạ: bỏ ".exe", viết hoa chữ đầu.
const APP_NAMES: Record<string, string> = {
  "chrome.exe": "Google Chrome", "msedge.exe": "Microsoft Edge", "firefox.exe": "Firefox", "brave.exe": "Brave",
  "opera.exe": "Opera", "coccoc.exe": "Cốc Cốc", "minecraft.exe": "Minecraft", "minecraftlauncher.exe": "Minecraft",
  "javaw.exe": "Minecraft (Java)", "scratch.exe": "Scratch", "scratch 3.exe": "Scratch", "geogebra.exe": "GeoGebra",
  "winword.exe": "Word", "excel.exe": "Excel", "powerpnt.exe": "PowerPoint", "onenote.exe": "OneNote",
  "notepad.exe": "Notepad", "mspaint.exe": "Paint", "zoom.exe": "Zoom", "ms-teams.exe": "Microsoft Teams",
  "teams.exe": "Microsoft Teams", "explorer.exe": "File Explorer", "code.exe": "Visual Studio Code",
  "robloxplayerbeta.exe": "Roblox", "steam.exe": "Steam", "vlc.exe": "VLC", "spotify.exe": "Spotify",
};
export function appName(exe: string): string {
  const k = exe.toLowerCase();
  if (APP_NAMES[k]) return APP_NAMES[k];
  const base = exe.replace(/\.exe$/i, "");
  return base.charAt(0).toUpperCase() + base.slice(1);
}

