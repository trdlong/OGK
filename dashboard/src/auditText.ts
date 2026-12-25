// Diễn đạt cột "Cũ → Mới" của nhật ký bằng tiếng Việt (F4.4). Server giữ nguyên JSON gốc làm bằng chứng;
// ở đây chỉ đổi cách hiển thị và chỉ nêu phần thực sự thay đổi, để phụ huynh không phải đọc cấu trúc dữ liệu.
import { minutesText, slotLabel } from "./format";

export type Change = { label: string; old?: string; now: string };

const GROUP_VI: Record<string, string> = {
  education: "Giáo dục", entertainment: "Giải trí", social: "Mạng xã hội", games: "Trò chơi",
  inappropriate: "Không phù hợp lứa tuổi", uncategorized: "Chưa phân loại",
};
const MODE_VI: Record<string, string> = { allow: "Cho phép", block: "Chặn", budget: "Theo ngân sách" };
const DAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"];

function parse(v: string): any {
  try {
    return JSON.parse(v);
  } catch {
    return null;
  }
}
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
const onOff = (v: unknown) => (v ? "Bật" : "Tắt");
const budget = (v: any) => (v?.budget_min == null ? "Không giới hạn riêng" : `${v.budget_min} phút`);

/** 48 ô nửa giờ → "06:00–07:00, 16:00–21:00". */
export function rangesText(bits: string): string {
  const out: string[] = [];
  for (let i = 0; i < bits.length; i++) {
    if (bits[i] !== "1") continue;
    let j = i;
    while (bits[j] === "1") j++;
    out.push(`${slotLabel(i)}–${slotLabel(j)}`);
    i = j;
  }
  return !out.length ? "nghỉ cả ngày" : bits.includes("0") ? out.join(", ") : "cả ngày";
}

function scheduleChanges(old: string[], now: string[]): Change[] {
  const out: (Change & { from: number; to: number })[] = [];
  now.forEach((bits, d) => {
    if (bits === old[d]) return;
    const last = out[out.length - 1];
    const c = { old: rangesText(old[d] ?? ""), now: rangesText(bits) };
    // Các ngày liền nhau đổi giống nhau thì gộp một dòng: "Thứ Hai đến Thứ Sáu".
    if (last && last.to === d - 1 && last.old === c.old && last.now === c.now) last.to = d;
    else out.push({ label: "", from: d, to: d, ...c });
  });
  return out.map((c) => ({ label: c.from === c.to ? DAYS[c.from] : `${DAYS[c.from]} đến ${DAYS[c.to]}`, old: c.old, now: c.now }));
}

/** So hai danh sách: nêu mục thêm và mục bỏ. */
function listChanges(label: string, old: any[] = [], now: any[] = [], name: (x: any) => string): Change[] {
  const key = (x: any) => JSON.stringify(x);
  const o = new Set(old.map(key)), n = new Set(now.map(key));
  const added = now.filter((x) => !o.has(key(x))).map(name);
  const gone = old.filter((x) => !n.has(key(x))).map(name);
  return [
    ...(added.length ? [{ label, now: `thêm ${added.join(", ")}` }] : []),
    ...(gone.length ? [{ label, now: `bỏ ${gone.join(", ")}` }] : []),
  ];
}

const text = (x: any) => (typeof x === "string" ? x : x?.name || x?.domain || x?.path || JSON.stringify(x));

export function describeChange(action: string, oldRaw: string, newRaw: string): Change[] {
  const o = parse(oldRaw), n = parse(newRaw);
  if (action === "policy.quota" && o && n) {
    return ([["Ngày thường", "weekday_min"], ["Cuối tuần", "weekend_min"]] as const)
      .filter(([, k]) => o[k] !== n[k])
      .map(([label, k]) => ({ label, old: `${o[k]} phút`, now: `${n[k]} phút` }));
  }
  if (action === "policy.schedule" && Array.isArray(o) && Array.isArray(n)) return scheduleChanges(o, n);
  if (action === "policy.web" && o && n) {
    return [
      ...listChanges("Luôn chặn", o.block, n.block, text),
      ...listChanges("Luôn cho phép", o.allow, n.allow, text),
      ...Object.keys(n.categories ?? {}).filter((k) => o.categories?.[k] !== n.categories[k])
        .map((k) => ({ label: `Nhóm ${GROUP_VI[k] ?? k}`, old: MODE_VI[o.categories?.[k]] ?? "—", now: MODE_VI[n.categories[k]] ?? n.categories[k] })),
      ...(!same(o.safesearch, n.safesearch) ? [{ label: "Tìm kiếm an toàn", old: onOff(o.safesearch), now: onOff(n.safesearch) }] : []),
      ...listChanges("Chặn theo đường dẫn", o.path_block, n.path_block, text),
      ...listChanges("Cổng thông tin trường", o.school_portals, n.school_portals, text),
    ];
  }
  if (action === "policy.apps" && o && n) {
    if ("block" in n || "allow" in n || "assign" in n) {
      return [
        ...listChanges("Luôn chặn", o.block, n.block, text),
        ...listChanges("Luôn cho phép", o.allow, n.allow, text),
        ...listChanges("Gán nhóm", o.assign, n.assign, (x) => `${text(x)} (${GROUP_VI[x.group] ?? "không nhóm"})`),
      ];
    }
    return Object.keys(n).filter((k) => !same(o[k], n[k]))
      .map((k) => ({ label: `Ngân sách ${GROUP_VI[k] ?? k}`, old: budget(o[k]), now: budget(n[k]) }));
  }
  if (action === "policy.update" && o && n) {
    const out: Change[] = [];
    if ("interval_min" in n) {
      if (o.enabled !== n.enabled) out.push({ label: "Nhắc nghỉ mắt", old: onOff(o.enabled), now: onOff(n.enabled) });
      if (o.interval_min !== n.interval_min) out.push({ label: "Nhắc nghỉ mắt sau", old: `${o.interval_min} phút`, now: `${n.interval_min} phút` });
    }
    if ("expiry_days" in n) {
      if (o.expiry_days !== n.expiry_days) out.push({ label: "Luật hết hạn khi mất kết nối sau", old: `${o.expiry_days} ngày`, now: `${n.expiry_days} ngày` });
      const mode = (m: string) => (m === "fail_closed_limited" ? "Giữ luật" : "Tắt kiểm soát");
      if (o.mode !== n.mode) out.push({ label: "Khi luật hết hạn", old: mode(o.mode), now: mode(n.mode) });
    }
    return out;
  }
  if (action === "command.add_time" && n) return [{ label: "Hôm nay", now: `thêm ${minutesText(n.minutes ?? 15)}` }];
  if (action === "command.lock") return [{ label: "", now: n?.delay_sec ? "Khóa sau 60 giây" : "Khóa ngay" }];
  if (action === "command.unlock") return [{ label: "", now: n?.scope === "keep" ? "Chỉ mở khóa, giữ giới hạn" : "Mở đến hết hôm nay" }];
  if (action.startsWith("request.") && n) {
    return [{ label: n.kind === "wrong_block" ? "Báo chặn nhầm" : "Xin thêm giờ", now: n.message ? `“${n.message}”` : "không kèm lời nhắn" }];
  }
  if (action === "task.created" && n) return [{ label: n.title ?? "", now: `thưởng ${minutesText(n.reward_minutes ?? 0)}` }];
  if (action === "task.approved" && n) return [{ label: "Thưởng", now: minutesText(n.reward_minutes ?? 0) }];
  if (action === "consent.given" && n) return [{ label: "Văn bản đồng ý phiên bản", now: String(n.version ?? "") }];
  if (action === "device.paired" && n) return [{ label: "", now: String(n.name ?? "") }];
  if (action === "incident.clock_tamper" && n) {
    const min = Math.round(Math.abs(Number(n.drift_sec) || 0) / 60);
    return [{ label: "", now: `Đồng hồ máy con ${Number(n.drift_sec) < 0 ? "chậm" : "nhanh"} khoảng ${minutesText(min)} so với giờ thật` }];
  }
  if (action === "incident.policy_expired" && n) return [{ label: "Mất kết nối", now: `${n.offline_days ?? "?"} ngày` }];
  // Còn lại: chuỗi thường thì để nguyên; cấu trúc dữ liệu chưa có câu riêng thì không hiện mã thô.
  return newRaw && !newRaw.startsWith("{") && !newRaw.startsWith("[") && !/^\d{4}-\d\d-\d\dT/.test(newRaw) ? [{ label: "", now: newRaw }] : [];
}
