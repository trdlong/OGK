import React, { useCallback, useEffect, useState } from "react";
import { HeatmapBrush } from "../components/HeatmapBrush";
import { fmtMin } from "../lib/fmt";
import { req } from "../lib/http";
import type { AppRule, PolicyConfig, PolicyEnvelopeView } from "../lib/models";
import { go, useStudio } from "../lib/store";

const GROUP_VI: Record<string, string> = {
  education: "Học tập",
  entertainment: "Giải trí",
  games: "Trò chơi",
  social: "Mạng xã hội",
};

const FALLBACK_PRESETS = {
  primary_school: {
    label: "Lịch học tiểu học",
    matrix: [
      ...Array(5).fill("0".repeat(13) + "11" + "0".repeat(17) + "1".repeat(9) + "0".repeat(7)),
      ...Array(2).fill("0".repeat(16) + "1".repeat(26) + "0".repeat(6)),
    ],
  },
  open_week: { label: "Mở cả ngày 24/7", matrix: Array(7).fill("1".repeat(48)) },
};

function cleanDom(raw: string): string {
  return raw.trim().toLowerCase().replace(/^https?:\/\//, "").split("/")[0].split("?")[0].split(":")[0].replace(/^\*\./, "").replace(/\.$/, "");
}

function AddAppRuleForm({
  mode,
  groups,
  onAdd,
}: {
  mode: "block" | "allow" | "assign";
  groups: string[];
  onAdd: (r: AppRule) => void;
}) {
  const [name, setName] = useState("");
  const [sha, setSha] = useState("");
  const [grp, setGrp] = useState(groups[0] || "games");
  const [reason, setReason] = useState("");
  const [err, setErr] = useState<string | null>(null);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    const n = name.trim().toLowerCase();
    if (!n) return setErr("Nhập tên tệp thực thi (VD: game.exe).");
    const s = sha.trim().toLowerCase();
    if (s && !/^[0-9a-f]{64}$/.test(s)) return setErr("SHA-256 phải gồm đúng 64 ký tự hex.");
    onAdd({ name: n, sha256: s || null, group: mode === "assign" ? grp : null, reason: reason.trim() });
    setName("");
    setSha("");
    setReason("");
  };

  return (
    <form className="stack-sm" onSubmit={submit} style={{ background: "var(--canvas)", padding: 14, borderRadius: 12 }}>
      {err && <div className="notice notice-coral">{err}</div>}
      <div className="grid-3">
        <div className="field">
          <label htmlFor="ar-name">Tên tệp (.exe)</label>
          <input id="ar-name" className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="VD: robloxplayerbeta.exe" required />
        </div>
        {mode === "assign" ? (
          <div className="field">
            <label htmlFor="ar-grp">Nhóm ngân sách</label>
            <select id="ar-grp" className="input" value={grp} onChange={(e) => setGrp(e.target.value)}>
              {groups.map((g) => (
                <option key={g} value={g}>
                  {GROUP_VI[g] || g}
                </option>
              ))}
            </select>
          </div>
        ) : (
          <div className="field">
            <label htmlFor="ar-rsn">Lời giải thích hiển thị cho con (NT4)</label>
            <input id="ar-rsn" className="input" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="VD: Dành cho cuối tuần nhé" />
          </div>
        )}
        <div className="field">
          <label htmlFor="ar-sha">SHA-256 chống đổi tên .exe (tùy chọn)</label>
          <input id="ar-sha" className="input mono" value={sha} onChange={(e) => setSha(e.target.value)} placeholder="64 ký tự hex" />
        </div>
      </div>
      <div className="row" style={{ justifyContent: "flex-end" }}>
        <button type="submit" className="btn btn-indigo btn-sm">
          + Thêm quy tắc ứng dụng
        </button>
      </div>
    </form>
  );
}

export function RulesStudio() {
  const { activeKid, meta, reloadKids, notify } = useStudio();
  const [section, setSection] = useState<"time" | "apps" | "web">("time");
  const [appTab, setAppTab] = useState<"block" | "allow" | "assign">("block");
  const [env, setEnv] = useState<PolicyEnvelopeView | null>(null);
  const [draft, setDraft] = useState<PolicyConfig | null>(null);
  const [dirty, setDirty] = useState(false);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  // Web rule inputs + Live DNS Simulator
  const [allowIn, setAllowIn] = useState("");
  const [blockIn, setBlockIn] = useState("");
  const [schoolIn, setSchoolIn] = useState("");
  const [pathIn, setPathIn] = useState("");
  const [simDom, setSimDom] = useState("tongdai111.vn");
  const [simResult, setSimResult] = useState<{ domain: string; verdict: string; explanation: string; category: string } | null>(null);

  const load = useCallback(async () => {
    if (!activeKid) return;
    setLoading(true);
    try {
      const res = await req<PolicyEnvelopeView>(`/policies/${activeKid.id}`);
      setEnv(res);
      setDraft(structuredClone(res.config));
      setDirty(false);
    } catch (e) {
      notify((e as Error).message, "err");
    } finally {
      setLoading(false);
    }
  }, [activeKid?.id, notify]);

  useEffect(() => {
    setSimResult(null);
    void load();
  }, [load]);

  const mutate = (fn: (c: PolicyConfig) => void) => {
    setDraft((prev) => {
      if (!prev) return prev;
      const copy = structuredClone(prev);
      fn(copy);
      return copy;
    });
    setDirty(true);
  };

  const publish = async () => {
    if (!activeKid || !draft) return;
    setSaving(true);
    try {
      const res = await req<{ version: number; message: string }>(`/policies/${activeKid.id}`, {
        method: "PUT",
        body: draft,
      });
      notify(res.message, "ok");
      await Promise.all([load(), reloadKids()]);
    } catch (e) {
      notify((e as Error).message, "err");
    } finally {
      setSaving(false);
    }
  };

  const runSim = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeKid || !simDom.trim()) return;
    try {
      const r = await req<{ domain: string; verdict: string; explanation: string; category: string }>(
        `/policies/${activeKid.id}/simulate-domain`,
        { method: "POST", body: { domain: simDom } }
      );
      setSimResult(r);
    } catch (ex) {
      notify((ex as Error).message, "err");
    }
  };

  if (!activeKid) {
    return (
      <div className="bento-card" style={{ textAlign: "center", padding: 32 }}>
        <h3>Chọn hoặc tạo hồ sơ trẻ</h3>
        <button type="button" className="btn btn-indigo" onClick={() => go("/")}>
          Quay về Không gian gia đình
        </button>
      </div>
    );
  }

  const presets = meta?.schedule_presets || FALLBACK_PRESETS;
  const safeDoms = env?.nt6_safe_domains || meta?.nt6_safe_domains || [];
  const catLabels = meta?.categories || {
    education: "Học tập & Tra cứu",
    entertainment: "Giải trí lành mạnh",
    social: "Mạng xã hội",
    games: "Trò chơi trực tuyến",
    inappropriate: "Không phù hợp lứa tuổi",
    uncategorized: "Chưa phân loại",
  };

  const addWebDom = (field: "allow" | "block" | "school_portals", raw: string, clear: () => void) => {
    const dom = cleanDom(raw);
    if (!dom || !dom.includes(".")) return notify("Tên miền không hợp lệ.", "err");
    if (field === "block" && safeDoms.some((s) => dom === s || dom.endsWith("." + s))) {
      return notify(`"${dom}" nằm trong lá chắn NT6 — không thể chặn!`, "err");
    }
    mutate((c) => {
      if (!c.web[field].includes(dom)) c.web[field].push(dom);
      if (field === "allow") c.web.block = c.web.block.filter((x) => x !== dom);
    });
    clear();
  };

  const devices = env?.devices || [];
  const syncedOnline = devices.filter((d) => d.online && d.acked_policy_ver >= (env?.version || 0)).length;

  return (
    <div className="stack">
      <div className="row-between">
        <div>
          <h1 style={{ fontSize: "1.5rem" }}>Quy tắc &amp; Lịch — {activeKid.nickname}</h1>
          <p className="muted" style={{ margin: "4px 0 0" }}>
            Thiết lập hạn mức, khung giờ 7×48, ứng dụng và bộ lọc DNS cục bộ. Mọi thay đổi được ký số Ed25519.
          </p>
        </div>
        {env && (
          <div className="row">
            <span className="pill pill-indigo">v{env.version} · Ed25519 ({env.signature_preview})</span>
            <span className={`pill ${syncedOnline > 0 ? "pill-sage" : "pill-neutral"}`}>
              {devices.length === 0 ? "Chưa ghép thiết bị" : `${syncedOnline}/${devices.length} máy trực tuyến đã áp dụng`}
            </span>
          </div>
        )}
      </div>

      {/* Section Switcher */}
      <div className="sub-pills" role="tablist">
        <button type="button" role="tab" className="sub-pill" aria-selected={section === "time"} onClick={() => setSection("time")}>
          🕒 Thời gian &amp; Lịch 7×48
        </button>
        <button type="button" role="tab" className="sub-pill" aria-selected={section === "apps"} onClick={() => setSection("apps")}>
          📦 Ứng dụng &amp; Ngân sách
        </button>
        <button type="button" role="tab" className="sub-pill" aria-selected={section === "web"} onClick={() => setSection("web")}>
          🌐 Bộ lọc Web &amp; NT6 Shield
        </button>
      </div>

      {loading && !draft && <div className="bento-card">Đang tải chính sách…</div>}

      {/* SECTION 1: TIME & SCHEDULE */}
      {draft && section === "time" && (
        <div className="stack">
          <div className="grid-2">
            <div className="bento-card stack">
              <h3>Hạn mức thời gian mỗi ngày (F1.1)</h3>
              <div className="field">
                <label htmlFor="sl-wd">
                  Ngày đi học (T2–T6): <strong>{fmtMin(draft.quota.weekday_min)}</strong>
                </label>
                <input
                  id="sl-wd"
                  type="range"
                  min={0}
                  max={480}
                  step={15}
                  value={draft.quota.weekday_min}
                  onChange={(e) => mutate((c) => (c.quota.weekday_min = Number(e.target.value)))}
                />
              </div>
              <div className="field">
                <label htmlFor="sl-we">
                  Cuối tuần (T7–CN): <strong>{fmtMin(draft.quota.weekend_min)}</strong>
                </label>
                <input
                  id="sl-we"
                  type="range"
                  min={0}
                  max={600}
                  step={15}
                  value={draft.quota.weekend_min}
                  onChange={(e) => mutate((c) => (c.quota.weekend_min = Number(e.target.value)))}
                />
              </div>
              <span className="muted">Tự dừng đếm khi máy nghỉ quá 5 phút (sai số ≤ ±30s/giờ) · Báo trước 10/5/1p + ân hạn 60s.</span>
            </div>

            <div className="bento-card stack">
              <h3>Nhắc nghỉ mắt 20-20-20 &amp; Chế độ Ngoại tuyến</h3>
              <label className="row" style={{ cursor: "pointer" }}>
                <input
                  type="checkbox"
                  checked={draft.eye_break.enabled}
                  onChange={(e) => mutate((c) => (c.eye_break.enabled = e.target.checked))}
                  style={{ width: 20, height: 20 }}
                />
                <span>Nhắc con nhìn xa 20 giây mỗi {draft.eye_break.interval_min} phút</span>
              </label>
              {draft.eye_break.enabled && (
                <input
                  type="range"
                  min={15}
                  max={60}
                  step={5}
                  aria-label="Chu kỳ nhắc nghỉ mắt"
                  value={draft.eye_break.interval_min}
                  onChange={(e) => mutate((c) => (c.eye_break.interval_min = Number(e.target.value)))}
                />
              )}
              <div className="grid-2">
                <div className="field">
                  <label htmlFor="off-d">Hạn ngoại tuyến (ngày)</label>
                  <input
                    id="off-d"
                    type="number"
                    min={1}
                    max={60}
                    className="input"
                    value={draft.offline.expiry_days}
                    onChange={(e) => mutate((c) => (c.offline.expiry_days = Math.max(1, Math.min(60, Number(e.target.value) || 7))))}
                  />
                </div>
                <div className="field">
                  <label htmlFor="off-m">Hành vi sau khi hết hạn</label>
                  <select
                    id="off-m"
                    className="input"
                    value={draft.offline.mode}
                    onChange={(e) => mutate((c) => (c.offline.mode = e.target.value as "fail_closed_limited" | "fail_open"))}
                  >
                    <option value="fail_closed_limited">Fail-closed an toàn (Khuyên dùng)</option>
                    <option value="fail_open">Fail-open tạm mở</option>
                  </select>
                </div>
              </div>
            </div>
          </div>

          <div className="bento-card stack">
            <div className="row-between">
              <div>
                <h3>Biểu đồ nhiệt khung giờ tuần (7×48 ô · mỗi ô 30 phút)</h3>
                <span className="muted">Kéo chuột hoặc chạm trực tiếp để tô khung giờ được phép dùng máy.</span>
              </div>
              <div className="row">
                {Object.entries(presets).map(([key, p]) => (
                  <button
                    key={key}
                    type="button"
                    className="btn btn-soft btn-sm"
                    onClick={() => mutate((c) => (c.schedule = [...p.matrix]))}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>
            <HeatmapBrush matrix={draft.schedule} onChange={(next) => mutate((c) => (c.schedule = next))} />
          </div>
        </div>
      )}

      {/* SECTION 2: APPS & BUDGETS */}
      {draft && section === "apps" && (
        <div className="stack">
          <div className="bento-card stack">
            <h3>Ngân sách thời gian theo nhóm ứng dụng (F1.6 — phút/ngày)</h3>
            <div className="grid-4">
              {Object.entries(draft.app_groups).map(([k, cfg]) => (
                <div key={k} className="field">
                  <label htmlFor={`bg-${k}`}>{GROUP_VI[k] || k}</label>
                  <input
                    id={`bg-${k}`}
                    type="number"
                    min={0}
                    max={600}
                    className="input"
                    placeholder="Không giới hạn"
                    value={cfg.budget_min ?? ""}
                    onChange={(e) =>
                      mutate((c) => {
                        const raw = e.target.value.trim();
                        c.app_groups[k] = { budget_min: raw === "" ? null : Math.max(0, Number(raw)) };
                      })
                    }
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="bento-card stack">
            <div className="sub-pills" role="tablist">
              {(["block", "allow", "assign"] as const).map((t) => (
                <button key={t} type="button" role="tab" className="sub-pill" aria-selected={appTab === t} onClick={() => setAppTab(t)}>
                  {t === "block"
                    ? `Chặn (${draft.apps.block.length})`
                    : t === "allow"
                    ? `Luôn mở (${draft.apps.allow.length})`
                    : `Phân nhóm (${draft.apps.assign.length})`}
                </button>
              ))}
            </div>
            <AddAppRuleForm
              key={appTab}
              mode={appTab}
              groups={Object.keys(draft.app_groups)}
              onAdd={(r) =>
                mutate((c) => {
                  c.apps[appTab] = [...c.apps[appTab].filter((x) => x.name !== r.name), r];
                })
              }
            />
            {draft.apps[appTab].length === 0 ? (
              <p className="muted" style={{ margin: 0 }}>
                Chưa có quy tắc nào trong danh sách này.
              </p>
            ) : (
              <div className="table-scroll">
                <table className="tbl">
                  <thead>
                    <tr>
                      <th>Tệp thực thi</th>
                      <th>{appTab === "assign" ? "Nhóm" : "Lý do NT4"}</th>
                      <th>SHA-256</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {draft.apps[appTab].map((r, i) => (
                      <tr key={`${r.name}-${i}`}>
                        <td>
                          <strong>{r.name}</strong>
                        </td>
                        <td>{appTab === "assign" ? GROUP_VI[r.group || ""] || r.group : r.reason || "—"}</td>
                        <td className="mono">{r.sha256 ? `${r.sha256.slice(0, 14)}…` : "—"}</td>
                        <td style={{ textAlign: "right" }}>
                          <button
                            type="button"
                            className="btn btn-coral-soft btn-sm"
                            onClick={() => mutate((c) => (c.apps[appTab] = c.apps[appTab].filter((_, idx) => idx !== i)))}
                          >
                            Gỡ
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* SECTION 3: WEB FILTER, NT6 SHIELD & LIVE SIMULATOR */}
      {draft && section === "web" && (
        <div className="stack">
          <div className="bento-card stack">
            <div className="row-between">
              <h3>6 Nhóm phân loại Website tại DNS cục bộ (F2.4)</h3>
              <label className="row" style={{ cursor: "pointer" }}>
                <input
                  type="checkbox"
                  checked={draft.web.safesearch}
                  onChange={(e) => mutate((c) => (c.web.safesearch = e.target.checked))}
                  style={{ width: 20, height: 20 }}
                />
                <strong>Cưỡng chế SafeSearch (Google, Bing, YouTube)</strong>
              </label>
            </div>
            <div className="grid-3">
              {Object.entries(draft.web.categories).map(([cat, act]) => {
                const locked = cat === "inappropriate";
                return (
                  <div key={cat} style={{ background: "var(--canvas)", border: "1px solid var(--line)", borderRadius: 12, padding: 12 }} className="stack-sm">
                    <div className="row-between">
                      <strong style={{ fontSize: "0.9rem" }}>{catLabels[cat] || cat}</strong>
                      {locked && <span className="pill pill-coral">Khóa chặn</span>}
                    </div>
                    <select
                      className="input"
                      disabled={locked}
                      value={act}
                      onChange={(e) => mutate((c) => (c.web.categories[cat] = e.target.value))}
                    >
                      <option value="allow">Cho phép</option>
                      <option value="budget">Theo ngân sách</option>
                      <option value="block">Chặn</option>
                    </select>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="grid-2">
            <div className="bento-card stack-sm">
              <h3>Luôn cho phép &amp; Cổng trường học</h3>
              <div className="row">
                <input className="input" style={{ flex: 1 }} value={allowIn} onChange={(e) => setAllowIn(e.target.value)} placeholder="VD: khanacademy.org" />
                <button type="button" className="btn btn-indigo btn-sm" onClick={() => addWebDom("allow", allowIn, () => setAllowIn(""))}>
                  Thêm mở
                </button>
              </div>
              <div className="chip-wrap">
                {draft.web.allow.map((d) => (
                  <span key={d} className="tag-chip">
                    {d} <button type="button" onClick={() => mutate((c) => (c.web.allow = c.web.allow.filter((x) => x !== d)))}>×</button>
                  </span>
                ))}
              </div>
              <div className="row" style={{ marginTop: 6 }}>
                <input className="input" style={{ flex: 1 }} value={schoolIn} onChange={(e) => setSchoolIn(e.target.value)} placeholder="Cổng trường (VD: olm.vn)" />
                <button type="button" className="btn btn-soft btn-sm" onClick={() => addWebDom("school_portals", schoolIn, () => setSchoolIn(""))}>
                  🎓 Thêm trường
                </button>
              </div>
              <div className="chip-wrap">
                {draft.web.school_portals.map((d) => (
                  <span key={d} className="tag-chip">
                    🎓 {d} <button type="button" onClick={() => mutate((c) => (c.web.school_portals = c.web.school_portals.filter((x) => x !== d)))}>×</button>
                  </span>
                ))}
              </div>
            </div>

            <div className="bento-card stack-sm">
              <h3>Chặn tên miền &amp; Chặn đường dẫn HTTP</h3>
              <div className="row">
                <input className="input" style={{ flex: 1 }} value={blockIn} onChange={(e) => setBlockIn(e.target.value)} placeholder="VD: blocked-sim-01.example" />
                <button type="button" className="btn btn-coral-soft btn-sm" onClick={() => addWebDom("block", blockIn, () => setBlockIn(""))}>
                  Chặn
                </button>
              </div>
              <div className="chip-wrap">
                {draft.web.block.map((d) => (
                  <span key={d} className="tag-chip">
                    {d} <button type="button" onClick={() => mutate((c) => (c.web.block = c.web.block.filter((x) => x !== d)))}>×</button>
                  </span>
                ))}
              </div>
              <div className="row" style={{ marginTop: 6 }}>
                <input className="input" style={{ flex: 1 }} value={pathIn} onChange={(e) => setPathIn(e.target.value)} placeholder="Đường dẫn (VD: example.com/games)" />
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => {
                    const p = pathIn.trim().toLowerCase().replace(/^https?:\/\//, "").replace(/\/+$/, "");
                    if (!p.includes("/")) return notify("Nhập dạng ten-mien/duong-dan.", "err");
                    mutate((c) => {
                      if (!c.web.path_block.includes(p)) c.web.path_block.push(p);
                    });
                    setPathIn("");
                  }}
                >
                  Thêm luật path
                </button>
              </div>
              <div className="chip-wrap">
                {draft.web.path_block.map((p) => (
                  <span key={p} className="tag-chip">
                    {p} <button type="button" onClick={() => mutate((c) => (c.web.path_block = c.web.path_block.filter((x) => x !== p)))}>×</button>
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Interactive Live DNS Policy Simulator + NT6 Vault */}
          <div className="grid-2">
            <form className="bento-card stack-sm" onSubmit={runSim}>
              <h3>🧪 Kiểm thử chính sách DNS trực tiếp (Demo)</h3>
              <p className="muted" style={{ margin: 0 }}>
                Nhập bất kỳ tên miền nào (VD: <code>tongdai111.vn</code>, <code>facebook.com</code>, <code>blocked-sim-01.example</code>) để xem máy chủ quyết định ra sao.
              </p>
              <div className="row">
                <input className="input" style={{ flex: 1 }} value={simDom} onChange={(e) => setSimDom(e.target.value)} />
                <button type="submit" className="btn btn-indigo btn-sm">
                  Kiểm thử
                </button>
              </div>
              {simResult && (
                <div className={`notice ${simResult.verdict === "allow" ? "notice-sage" : simResult.verdict === "block" ? "notice-coral" : "notice-gold"}`}>
                  <div>
                    <strong>
                      {simResult.domain} → {simResult.verdict.toUpperCase()}
                    </strong>
                    <div style={{ fontSize: "0.84rem" }}>{simResult.explanation}</div>
                  </div>
                </div>
              )}
            </form>

            <div className="bento-card stack-sm" style={{ borderColor: "var(--sage-border)" }}>
              <h3>🛡️ Lá chắn an toàn NT6 (Bất khả xâm phạm)</h3>
              <p className="muted" style={{ margin: 0 }}>
                Các trang trợ giúp khẩn cấp và giáo dục quốc gia luôn mở ở cả máy chủ lẫn máy con — không quy tắc nào có thể chặn.
              </p>
              <div className="chip-wrap">
                {safeDoms.map((d) => (
                  <span key={d} className="pill pill-sage">
                    ✓ {d}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {dirty && (
        <div className="sticky-bar">
          <div>
            <strong>Chính sách của {activeKid.nickname} có thay đổi chưa xuất bản</strong>
            <div className="muted">Lưu để ký số Ed25519 và đẩy ngay tới máy tính của con.</div>
          </div>
          <div className="row">
            <button type="button" className="btn btn-ghost" disabled={saving} onClick={() => void load()}>
              Hoàn tác
            </button>
            <button type="button" className="btn btn-indigo" disabled={saving} onClick={publish}>
              {saving ? "Đang ký số…" : "Lưu & Ký số Ed25519"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
