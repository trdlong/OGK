// Lớp gọi API của OGK-Server. Cookie phiên HttpOnly do trình duyệt tự gửi; mã CSRF giữ trong bộ nhớ
// và gửi qua header X-CSRF-Token cho mọi thao tác ghi (F5.2). Chỉ gọi tới chính máy chủ (C3).

// Phụ huynh và trang của trẻ là hai phiên (hai cookie) có thể cùng mở trong một trình duyệt khi demo một máy, nên mỗi
// phiên giữ mã CSRF riêng.
const csrf = { parent: "", child: "" };

export function setCsrf(token: string, who: "parent" | "child" = "parent") {
  csrf[who] = token;
}

export class ApiError extends Error {
  status: number;
  data: any;
  constructor(status: number, message: string, data?: any) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

function messageFrom(status: number, data: any): string {
  const d = data?.detail;
  if (typeof d === "string") return d;
  if (d && typeof d === "object" && !Array.isArray(d) && d.message) return d.message;
  if (Array.isArray(d) && d.length) {
    const first = d[0];
    const field = Array.isArray(first?.loc) ? first.loc[first.loc.length - 1] : "";
    return `Dữ liệu chưa hợp lệ${field ? ` (${field})` : ""}: ${String(first?.msg ?? "").replace("Value error, ", "")}`;
  }
  if (status === 0) return "Không kết nối được máy chủ OGK. Kiểm tra mạng rồi thử lại.";
  if (status >= 500) return "Máy chủ đang gặp sự cố. Vui lòng thử lại sau.";
  return "Có lỗi xảy ra. Vui lòng thử lại.";
}

export async function api<T = any>(path: string, options: { method?: string; body?: any } = {}): Promise<T> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  const token = path.startsWith("/child/") ? csrf.child : csrf.parent;
  if (method !== "GET" && token) headers["X-CSRF-Token"] = token;
  let res: Response;
  try {
    res = await fetch(`/api/v1${path}`, {
      method,
      headers,
      credentials: "same-origin",
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    });
  } catch {
    throw new ApiError(0, messageFrom(0, null));
  }
  const text = await res.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) throw new ApiError(res.status, messageFrom(res.status, data), data);
  return data as T;
}

/** Tải tệp (PDF/CSV) qua fetch để giữ cookie và báo lỗi rõ ràng. */
export async function download(path: string, filename: string) {
  const res = await fetch(`/api/v1${path}`, { credentials: "same-origin" });
  if (!res.ok) throw new ApiError(res.status, "Không tải được tệp báo cáo.");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

// ----- Kiểu dữ liệu chính -----
export type Device = {
  id: string;
  name: string;
  online: boolean;
  last_seen: string | null;
  state: string;
  policy_version_ack: number;
  used_today_sec: number;
  remaining_sec: number | null;
  pending_wipe: boolean;
};

export type Child = {
  id: number;
  display_name: string;
  birth_year: number | null;
  avatar: string;
  avatar_url: string | null;
  policy_version: number;
  quota_today_min: number; // đã gồm giờ cho thêm của riêng hôm nay
  bonus_today_min: number;
  used_today_min: number;
  devices: Device[];
  pending_requests: number;
  tasks_to_review: number;
};

export type PolicySettings = {
  quota: { weekday_min: number; weekend_min: number };
  schedule: string[];
  app_groups: Record<string, { budget_min: number | null }>;
  apps: { block: AppRule[]; allow: AppRule[]; assign: AppRule[] };
  web: {
    categories: Record<string, string>;
    allow: string[];
    block: string[];
    safesearch: boolean;
    school_portals: string[];
    path_block?: string[];
  };
  offline: { expiry_days: number; mode: string };
  eye_break: { enabled: boolean; interval_min: number };
};

export type AppRule = { name: string; sha256?: string | null; group?: string | null; reason?: string };

export type Meta = {
  consent_text: string;
  consent_version: string;
  category_labels: Record<string, string>;
  schedule_templates: Record<string, string>;
  safe_domains: string[];
  emergency_numbers: { number: string; label: string }[];
  wipe_confirm_text: string;
};

export type ChildRequest = {
  id: number;
  child_id: number;
  child_name?: string;
  kind: "more_time" | "wrong_block";
  minutes: number;
  subject: string;
  reason: string;
  status: "pending" | "approved" | "rejected";
  response_message: string;
  created_at: string;
  responded_at: string | null;
};

export type Report = {
  days: number;
  today: string;
  daily: { day: string; minutes: number }[];
  weekly: { week_start: string; minutes: number }[];
  top_apps: { subject: string; minutes: number; count: number }[];
  top_domains: { subject: string; minutes: number; count: number }[];
  blocked: { apps: number; domains: number; total: number; top: { subject: string; count: number }[] };
  requests: ChildRequest[];
};
