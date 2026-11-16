// Ứng dụng (F2.1, F1.6): danh sách chặn/cho phép theo tên + SHA-256, gán nhóm và ngân sách theo nhóm.
import { FormEvent, useState } from "react";
import { AppRule, PolicySettings } from "../api";
import { Icon } from "../components/Illustrations";
import { PolicyFrame } from "../components/PolicyFrame";
import { Badge, Button, Card, Field, Switch, Tabs } from "../components/ui";

const GROUPS: Record<string, string> = { education: "Học tập", entertainment: "Giải trí", games: "Trò chơi", social: "Mạng xã hội" };
type ListKey = "block" | "allow" | "assign";
const LIST_INFO: Record<ListKey, { title: string; hint: string }> = {
  block: { title: "Luôn chặn", hint: "Ứng dụng bị đóng ngay và con thấy lời giải thích. Khớp theo SHA-256 nên đổi tên tệp vẫn bị nhận ra." },
  allow: { title: "Luôn cho phép", hint: "Không bị chặn khi nhóm hết ngân sách. Nếu có SHA-256, chỉ đúng tệp đó mới được cho phép." },
  assign: { title: "Gán nhóm", hint: "Xếp ứng dụng vào nhóm để tính ngân sách riêng (ví dụ trò chơi 45 phút/ngày)." },
};

function RuleForm({ kind, onAdd }: { kind: ListKey; onAdd: (r: AppRule) => void }) {
  const [name, setName] = useState("");
  const [sha, setSha] = useState("");
  const [group, setGroup] = useState(kind === "assign" ? "games" : "");
  const [reason, setReason] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const n = name.trim().toLowerCase();
    if (!/^[\w .()-]+\.exe$/i.test(n)) return setErr("Nhập tên tệp chạy, ví dụ: roblox.exe");
    if (sha && !/^[0-9a-f]{64}$/i.test(sha.trim())) return setErr("SHA-256 phải gồm đúng 64 ký tự 0–9, a–f.");
    setErr(null);
    onAdd({ name: n, sha256: sha.trim().toLowerCase() || null, group: group || null, reason: reason.trim() });
    setName("");
    setSha("");
    setReason("");
  };
  return (
    <form className="stack" onSubmit={submit} style={{ gap: "var(--space-3)" }}>
      <div className="grid grid-2">
        <Field label="Tên tệp chạy" htmlFor={`${kind}-name`}>
          <input id={`${kind}-name`} className="input" placeholder="ví dụ: roblox.exe" value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <Field label="SHA-256 (không bắt buộc)" htmlFor={`${kind}-sha`} hint="PowerShell: Get-FileHash .\tep.exe">
          <input id={`${kind}-sha`} className="input" style={{ fontFamily: "monospace" }} value={sha} onChange={(e) => setSha(e.target.value)} />
        </Field>
        {kind !== "block" && (
          <Field label="Nhóm" htmlFor={`${kind}-group`}>
            <select id={`${kind}-group`} className="select" value={group} onChange={(e) => setGroup(e.target.value)}>
              {kind === "allow" && <option value="">— Không nhóm —</option>}
              {Object.entries(GROUPS).map(([k, v]) => (
                <option key={k} value={k}>{v}</option>
              ))}
            </select>
          </Field>
        )}
        {kind === "block" && (
          <Field label="Lý do hiện cho con" htmlFor="block-reason" hint="Ví dụ: Chỉ chơi game sau 5 giờ chiều.">
            <input id="block-reason" className="input" maxLength={120} value={reason} onChange={(e) => setReason(e.target.value)} />
          </Field>
        )}
      </div>
      {err && <span className="error-text" role="alert">{err}</span>}
      <div>
        <Button type="submit" variant="secondary"><Icon name="plus" size={18} /> Thêm</Button>
      </div>
    </form>
  );
}

export default function AppsPage() {
  const [tab, setTab] = useState<ListKey>("block");
  return (
    <PolicyFrame title="Ứng dụng" subtitle="Chặn, cho phép và ngân sách theo nhóm ứng dụng">
      {({ draft, setDraft }) => {
        const set = (fn: (d: PolicySettings) => void) => {
          const next = structuredClone(draft);
          fn(next);
          setDraft(next);
        };
        const list = draft.apps[tab];
        return (
          <>
            <Card title="Danh sách ứng dụng">
              <div className="stack">
                <Tabs label="Loại danh sách" items={(Object.keys(LIST_INFO) as ListKey[]).map((k) => ({ value: k, label: `${LIST_INFO[k].title} (${draft.apps[k].length})` }))} value={tab} onChange={setTab} />
                <p className="small muted">{LIST_INFO[tab].hint}</p>
                {list.length === 0 ? (
                  <p className="muted small">Danh sách đang trống.</p>
                ) : (
                  <ul className="list">
                    {list.map((r, i) => (
                      <li key={`${r.name}-${i}`}>
                        <div className="grow">
                          <strong>{r.name}</strong> {r.group && <Badge tone="info">{GROUPS[r.group] ?? r.group}</Badge>}
                          <div className="small muted" style={{ fontFamily: r.sha256 ? "monospace" : undefined, wordBreak: "break-all" }}>
                            {r.sha256 ? `SHA-256: ${r.sha256}` : "Khớp theo tên tệp"}
                          </div>
                          {r.reason && <div className="small">Lý do: {r.reason}</div>}
                        </div>
                        <Button variant="ghost" size="sm" aria-label={`Xóa ${r.name}`} onClick={() => set((d) => d.apps[tab].splice(i, 1))}>
                          <Icon name="x" size={18} />
                        </Button>
                      </li>
                    ))}
                  </ul>
                )}
                <RuleForm kind={tab} onAdd={(r) => set((d) => d.apps[tab].push(r))} />
              </div>
            </Card>
            <Card title="Ngân sách theo nhóm">
              <p className="small muted" style={{ marginBottom: "var(--space-3)" }}>Mỗi nhóm có bộ đếm riêng, độc lập với hạn mức chung. Nhóm “Trò chơi” cũng áp dụng cho các trang trò chơi.</p>
              <ul className="list">
                {Object.entries(GROUPS).map(([g, label]) => {
                  const budget = draft.app_groups[g]?.budget_min ?? null;
                  return (
                    <li key={g}>
                      <div className="grow">
                        <Switch
                          checked={budget !== null}
                          label={label}
                          description={budget === null ? "Không giới hạn riêng" : `Tối đa ${budget} phút/ngày`}
                          onChange={(on) => set((d) => (d.app_groups[g] = { budget_min: on ? 45 : null }))}
                        />
                      </div>
                      {budget !== null && (
                        <div className="row">
                          <label className="sr-only" htmlFor={`b-${g}`}>Số phút cho nhóm {label}</label>
                          <input id={`b-${g}`} className="input num" style={{ width: 80 }} inputMode="numeric" value={budget} onChange={(e) => set((d) => (d.app_groups[g] = { budget_min: Math.min(1440, Number(e.target.value.replace(/\D/g, "") || 0)) }))} />
                          <span className="small muted">phút</span>
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            </Card>
          </>
        );
      }}
    </PolicyFrame>
  );
}
