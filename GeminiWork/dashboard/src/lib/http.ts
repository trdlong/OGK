const API_BASE = "/api/v2";

let _csrf = "";

export function setCsrf(token: string) {
  _csrf = token || "";
}

export class HttpError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

function parseErr(status: number, body: unknown): string {
  if (body && typeof body === "object") {
    const d = (body as { detail?: unknown }).detail;
    if (typeof d === "string" && d.trim()) return d;
    if (d && typeof d === "object" && "message" in d && typeof (d as { message: unknown }).message === "string") {
      return (d as { message: string }).message;
    }
    if (Array.isArray(d) && d.length > 0) {
      const m = (d[0] as { msg?: string })?.msg;
      if (m) return m.replace(/^Value error,\s*/i, "");
    }
  }
  if (status === 401) return "Phiên đăng nhập đã hết hạn.";
  if (status === 403) return "Bạn không có quyền thực hiện thao tác này.";
  if (status === 429) return "Thao tác quá nhanh. Vui lòng đợi 1 phút.";
  return `Lỗi máy chủ (${status}).`;
}

export async function req<T = unknown>(
  path: string,
  opts: { method?: string; body?: unknown } = {}
): Promise<T> {
  const method = (opts.method || "GET").toUpperCase();
  const headers: Record<string, string> = {};
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method) && _csrf) headers["X-CSRF-Token"] = _csrf;

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      credentials: "same-origin",
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new HttpError(0, "Không kết nối được máy chủ OpenGuard Kids.");
  }

  let data: unknown = null;
  if ((res.headers.get("content-type") || "").includes("application/json")) {
    try {
      data = await res.json();
    } catch {
      data = null;
    }
  }
  if (!res.ok) {
    const det = data && typeof data === "object" ? (data as { detail?: unknown }).detail : data;
    throw new HttpError(res.status, parseErr(res.status, data), det);
  }
  return data as T;
}

export async function saveExport(path: string, fallback: string): Promise<void> {
  const res = await fetch(`${API_BASE}${path}`, { credentials: "same-origin" });
  if (!res.ok) throw new HttpError(res.status, "Không xuất được báo cáo.");
  const blob = await res.blob();
  const cd = res.headers.get("content-disposition") || "";
  const m = cd.match(/filename="?([^";]+)"?/i);
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = m?.[1] || fallback;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
