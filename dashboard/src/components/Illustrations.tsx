// Hình minh họa tự vẽ bằng SVG nội tuyến, nét tròn đơn giản (mục 8.1) — không ảnh tải về,
// không nhân vật có bản quyền. Màu lấy từ biến CSS.

export function Mascot({ mood = "happy", size = 64 }: { mood?: "happy" | "sleep" | "oops"; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 96 96" aria-hidden="true">
      <g stroke="var(--color-sun)" strokeWidth="5" strokeLinecap="round">
        {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => (
          <line key={a} x1="48" y1="6" x2="48" y2="14" transform={`rotate(${a} 48 48)`} />
        ))}
      </g>
      <circle cx="48" cy="48" r="30" fill="var(--color-sun)" />
      {mood === "sleep" ? (
        <g stroke="#1F2A2E" strokeWidth="3.5" strokeLinecap="round">
          <line x1="34" y1="44" x2="42" y2="44" />
          <line x1="54" y1="44" x2="62" y2="44" />
        </g>
      ) : (
        <g fill="#1F2A2E">
          <circle cx="38" cy="43" r="3.8" />
          <circle cx="58" cy="43" r="3.8" />
        </g>
      )}
      {mood === "oops" ? (
        <circle cx="48" cy="60" r="5" fill="none" stroke="#1F2A2E" strokeWidth="3.5" />
      ) : (
        <path d="M37 56 Q48 66 59 56" stroke="#1F2A2E" strokeWidth="3.5" fill="none" strokeLinecap="round" />
      )}
      <circle cx="31" cy="54" r="4" fill="#F59E7C" opacity="0.6" />
      <circle cx="65" cy="54" r="4" fill="#F59E7C" opacity="0.6" />
    </svg>
  );
}

export function Avatar({ kind = "sun", size = 48 }: { kind?: string; size?: number }) {
  const bg = { sun: "var(--color-sun-soft)", star: "var(--color-primary-soft)", moon: "var(--color-surface-2)", cloud: "var(--color-green-soft)" }[kind] ?? "var(--color-sun-soft)";
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="24" fill={bg} />
      {kind === "star" ? (
        <path d="M24 10 l4 9 10 1 -7.5 6.8 2.2 9.8L24 31.6 15.3 36.6l2.2-9.8L10 20l10-1z" fill="var(--color-primary)" />
      ) : kind === "moon" ? (
        <path d="M30 12a13 13 0 1 0 6 22 11 11 0 1 1-6-22z" fill="var(--chart-2)" />
      ) : kind === "cloud" ? (
        <path d="M15 31a7 7 0 0 1 1-14 9 9 0 0 1 17 2 6 6 0 0 1 0 12z" fill="var(--color-green)" />
      ) : (
        <>
          <circle cx="24" cy="24" r="11" fill="var(--color-sun)" />
          <circle cx="20" cy="22" r="1.8" fill="#1F2A2E" />
          <circle cx="28" cy="22" r="1.8" fill="#1F2A2E" />
          <path d="M19.5 27 Q24 31 28.5 27" stroke="#1F2A2E" strokeWidth="2" fill="none" strokeLinecap="round" />
        </>
      )}
    </svg>
  );
}

type IconName =
  | "home" | "kids" | "clock" | "apps" | "globe" | "inbox" | "chart" | "star" | "history" | "gear" | "more"
  | "lock" | "unlock" | "plus" | "logout" | "sun" | "moon" | "shield" | "check" | "x" | "download" | "trash";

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
