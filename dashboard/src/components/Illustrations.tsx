// Hình minh họa của OGK (mục 8.1): logo con cú, ba tâm trạng của cú, 12 hình đại diện và bộ biểu tượng nét.
// Tệp SVG do nhóm tự vẽ bằng tools/build_brand.py — không ảnh tải về, không nhân vật có bản quyền (C3).
import bear from "../img/avatars/bear.svg";
import cat from "../img/avatars/cat.svg";
import cloud from "../img/avatars/cloud.svg";
import dog from "../img/avatars/dog.svg";
import fox from "../img/avatars/fox.svg";
import lion from "../img/avatars/lion.svg";
import moon from "../img/avatars/moon.svg";
import panda from "../img/avatars/panda.svg";
import penguin from "../img/avatars/penguin.svg";
import rabbit from "../img/avatars/rabbit.svg";
import star from "../img/avatars/star.svg";
import sun from "../img/avatars/sun.svg";
import logo from "../img/logo.svg";
import happy from "../img/mascot-happy.svg";
import oops from "../img/mascot-oops.svg";
import sleep from "../img/mascot-sleep.svg";

/** Danh sách phải khớp AVATAR_KINDS ở server/app/services/avatar_service.py. */
export const AVATARS = [
  { value: "cat", label: "Mèo", src: cat },
  { value: "dog", label: "Cún", src: dog },
  { value: "rabbit", label: "Thỏ", src: rabbit },
  { value: "bear", label: "Gấu", src: bear },
  { value: "panda", label: "Gấu trúc", src: panda },
  { value: "fox", label: "Cáo", src: fox },
  { value: "lion", label: "Sư tử", src: lion },
  { value: "penguin", label: "Chim cánh cụt", src: penguin },
  { value: "sun", label: "Mặt trời", src: sun },
  { value: "moon", label: "Mặt trăng", src: moon },
  { value: "star", label: "Ngôi sao", src: star },
  { value: "cloud", label: "Đám mây", src: cloud },
];

const MOODS = { happy, sleep, oops };

export function Logo({ size = 28 }: { size?: number }) {
  return <img src={logo} width={size} height={size} alt="" />;
}

export function Mascot({ mood = "happy", size = 64 }: { mood?: keyof typeof MOODS; size?: number }) {
  return <img src={MOODS[mood]} width={size} height={size} alt="" />;
}

/** kind = "photo" thì dùng ảnh đã tải lên (src); tên lạ thì về hình đầu tiên để không bao giờ trống. */
export function Avatar({ kind = "cat", src, size = 48 }: { kind?: string; src?: string | null; size?: number }) {
  const url = kind === "photo" && src ? src : (AVATARS.find((a) => a.value === kind) ?? AVATARS[0]).src;
  return <img className="avatar-img" src={url} width={size} height={size} alt="" />;
}

type IconName =
  | "home" | "kids" | "clock" | "apps" | "globe" | "inbox" | "chart" | "star" | "history" | "gear" | "more"
  | "lock" | "unlock" | "plus" | "logout" | "sun" | "moon" | "shield" | "check" | "x" | "download" | "upload" | "edit" | "trash";

const PATHS: Record<IconName, string> = {
  home: "M3 11 12 4l9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  kids: "M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zm8 0a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM2 20c0-3.3 2.7-6 6-6s6 2.7 6 6M12 20c0-3.3 1.8-6 4-6s6 2.7 6 6",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zm0-13v5l3 2",
  apps: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  globe: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c2.5 2.5 3.8 5.5 3.8 9S14.5 18.5 12 21c-2.5-2.5-3.8-5.5-3.8-9S9.5 5.5 12 3z",
  inbox: "M3 13h5l2 3h4l2-3h5M5 5h14l2 8v6a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-6z",
  chart: "M4 20V10M10 20V4M16 20v-7M22 20H2",
  star: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z",
  history: "M3 12a9 9 0 1 0 3-6.7M3 4v5h5M12 8v4l3 2",
  gear: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z",
  more: "M5 12h.01M12 12h.01M19 12h.01",
  lock: "M6 11h12v9H6zM8 11V8a4 4 0 1 1 8 0v3",
  unlock: "M6 11h12v9H6zM8 11V8a4 4 0 0 1 7.5-2",
  plus: "M12 5v14M5 12h14",
  logout: "M15 4h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-4M10 17l-5-5 5-5M5 12h11",
  sun: "M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4",
  moon: "M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z",
  shield: "M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z",
  check: "M5 12l5 5 9-10",
  x: "M6 6l12 12M18 6 6 18",
  download: "M12 4v11M7 10l5 5 5-5M5 20h14",
  upload: "M12 16V5M7 10l5-5 5 5M5 20h14",
  edit: "M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4",
  trash: "M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3",
};

export function Icon({ name, size = 22, label }: { name: IconName; size?: number; label?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={name === "more" ? 3.5 : 2}
      strokeLinecap="round"
      strokeLinejoin="round"
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      className="nav-icon"
    >
      <path d={PATHS[name]} />
    </svg>
  );
}

/** Hình nhỏ cho trang "OGK ghi nhận gì về em". */
export function KidPicto({ kind }: { kind: "app" | "web" | "time" | "chat" | "keys" | "screen" | "page" }) {
  const common = { width: 48, height: 48, viewBox: "0 0 48 48", "aria-hidden": true } as const;
  const stroke = "var(--color-text)";
  const no = ["chat", "keys", "screen", "page"].includes(kind);
  return (
    <svg {...common}>
      <circle cx="24" cy="24" r="22" fill="var(--color-surface)" />
      {kind === "app" && <rect x="13" y="13" width="22" height="22" rx="6" fill="var(--color-primary)" />}
      {kind === "web" && (
        <g fill="none" stroke="var(--color-primary)" strokeWidth="3">
          <circle cx="24" cy="24" r="11" />
          <path d="M13 24h22M24 13c4 4 4 18 0 22M24 13c-4 4-4 18 0 22" />
        </g>
      )}
      {kind === "time" && (
        <g fill="none" stroke="var(--color-primary)" strokeWidth="3" strokeLinecap="round">
          <circle cx="24" cy="24" r="11" />
          <path d="M24 17v7l5 3" />
        </g>
      )}
      {kind === "chat" && <path d="M12 15h24v14H22l-6 5v-5h-4z" fill="none" stroke={stroke} strokeWidth="3" strokeLinejoin="round" />}
      {kind === "keys" && (
        <g fill="none" stroke={stroke} strokeWidth="3">
          <rect x="10" y="16" width="28" height="16" rx="3" />
          <path d="M15 22h2M21 22h2M27 22h2M33 22h0M17 27h14" strokeLinecap="round" />
        </g>
      )}
      {kind === "screen" && (
        <g fill="none" stroke={stroke} strokeWidth="3">
          <rect x="11" y="13" width="26" height="17" rx="2" />
          <path d="M19 35h10M24 30v5" />
        </g>
      )}
      {kind === "page" && <path d="M16 11h12l6 6v20H16z" fill="none" stroke={stroke} strokeWidth="3" strokeLinejoin="round" />}
      {no && <path d="M10 38 38 10" stroke="var(--color-coral)" strokeWidth="4" strokeLinecap="round" />}
    </svg>
  );
}
