// Trẻ và thiết bị (F4.1, P1): thêm trẻ, tạo mã ghép đôi (hiện to, đếm ngược 10 phút, kèm nội dung đồng ý
// theo Luật 91/2025/QH15 Điều 24; trước đây NĐ 13/2023 — phải đọc, tick đồng ý và nhập lại mật khẩu), gỡ thiết bị.
import { FormEvent, useEffect, useState } from "react";
import { api, Child } from "../api";
import { AvatarPicker, AvatarValue } from "../components/AvatarPicker";
import { Avatar, Icon } from "../components/Illustrations";
import { Badge, Button, Card, EmptyState, Field, Modal, useToast } from "../components/ui";
import { relative } from "../format";
import { useApp } from "../state";

function Countdown({ until, onExpire }: { until: number; onExpire: () => void }) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const left = Math.max(0, Math.round((until - now) / 1000));
  useEffect(() => {
    if (left === 0) onExpire();
  }, [left, onExpire]);
  const mm = String(Math.floor(left / 60)).padStart(2, "0");
  const ss = String(left % 60).padStart(2, "0");
  return (
    <p className="num" style={{ textAlign: "center", fontWeight: 700 }} aria-live="off">
      Mã hết hạn sau <span style={{ color: left < 60 ? "var(--color-coral)" : "var(--color-primary-ink)" }}>{mm}:{ss}</span>
    </p>
  );
}

function PairingModal({ child, onClose }: { child: Child; onClose: () => void }) {
  const { meta, refreshChildren } = useApp();
  const [agree, setAgree] = useState(false);
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [code, setCode] = useState<{ code: string; until: number } | null>(null);
  const [expired, setExpired] = useState(false);

  const create = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const r = await api<{ code: string; ttl_seconds: number }>(`/children/${child.id}/pairing`, {
        method: "POST",
        body: { password, consent_accepted: agree, consent_version: meta?.consent_version },
      });
      setCode({ code: r.code, until: Date.now() + r.ttl_seconds * 1000 });
      setExpired(false);
      setPassword("");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!code) return;
    const t = setInterval(refreshChildren, 4000);
    return () => clearInterval(t);
  }, [code, refreshChildren]);

  return (
    <Modal open title={`Ghép đôi máy tính của ${child.display_name}`} onClose={onClose}>
      {!code ? (
        <form className="stack" onSubmit={create}>
          <p className="small muted">Trước khi tạo mã, hãy đọc nội dung đồng ý dưới đây. Đây là bản ghi sự đồng ý của cha mẹ, được lưu kèm thời điểm và địa chỉ IP.</p>
          <div className="consent-box" tabIndex={0} aria-label="Nội dung đồng ý">
            {meta?.consent_text ?? "Đang tải…"}
            <p className="muted" style={{ marginTop: "var(--space-2)" }}>Phiên bản văn bản: {meta?.consent_version}</p>
          </div>
          <label className="row" style={{ alignItems: "flex-start", flexWrap: "nowrap", gap: "var(--space-3)", cursor: "pointer" }}>
            <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} style={{ width: 24, height: 24, marginTop: 2, flexShrink: 0 }} />
            <span style={{ flex: 1, minWidth: 0 }}>Tôi đã đọc và đồng ý. Tôi sẽ nói cho con biết về OGK trước khi cài.</span>
          </label>
          <Field label="Nhập lại mật khẩu của bạn" htmlFor="pair-pw" hint="Dùng để xác nhận và để gỡ cài đặt hợp pháp trên máy của con sau này.">
            <input id="pair-pw" type="password" className="input" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          </Field>
          {error && <div className="alert alert-danger" role="alert">{error}</div>}
          <div className="modal-actions">
            <Button type="button" variant="ghost" onClick={onClose}>Hủy</Button>
            <Button type="submit" disabled={!agree || !password} loading={busy}>Tạo mã ghép đôi</Button>
          </div>
        </form>
      ) : (
        <div className="stack">
          <p>Trên máy của con, nhập mã này vào cửa sổ <strong>OGK</strong> (hoặc cửa sổ “OGK Agent”):</p>
          <div className="pair-code" aria-label={`Mã ghép đôi ${code.code.split("").join(" ")}`}>
            {expired ? "— — — —" : code.code}
          </div>
          {expired ? (
            <div className="alert alert-warn">Mã đã hết hạn. Hãy tạo mã mới.</div>
          ) : (
            <Countdown until={code.until} onExpire={() => setExpired(true)} />
          )}
          <p className="small muted">Mã dùng một lần, hết hạn sau 10 phút. Khi máy của con ghép xong, thiết bị sẽ hiện trong danh sách.</p>
          <div className="modal-actions">
            {expired && <Button variant="secondary" onClick={() => setCode(null)}>Tạo mã mới</Button>}
            <Button onClick={onClose}>Xong</Button>
          </div>
        </div>
      )}
    </Modal>
  );
}

/** Thêm hồ sơ mới, hoặc sửa hồ sơ có sẵn (tên, năm sinh, hình đại diện) khi truyền child. */
function ChildFormModal({ child, onClose }: { child?: Child; onClose: () => void }) {
  const { refreshChildren, setChildId } = useApp();
  const toast = useToast();
  const [name, setName] = useState(child?.display_name ?? "");
  const [year, setYear] = useState(child?.birth_year ? String(child.birth_year) : "");
  const [pic, setPic] = useState<AvatarValue>({ avatar: child?.avatar ?? "cat", image: null });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body = {
      display_name: name,
      birth_year: year ? Number(year) : null,
      avatar: pic.avatar,
      avatar_image: pic.avatar === "photo" ? pic.image : null, // null khi sửa = giữ ảnh đang có
    };
    try {
      const c = await api<Child>(child ? `/children/${child.id}` : "/children", { method: child ? "PATCH" : "POST", body });
      await refreshChildren();
      if (!child) setChildId(c.id);
      toast(child ? `Đã lưu hồ sơ ${c.display_name}.` : `Đã thêm hồ sơ ${c.display_name} với chính sách mặc định cho trẻ 6–11 tuổi.`);
      onClose();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal open title={child ? "Sửa hồ sơ trẻ" : "Thêm hồ sơ trẻ"} onClose={onClose}>
      <form className="stack" onSubmit={submit}>
        <Field label="Tên gọi của con" htmlFor="child-name" hint="Chỉ cần tên gọi ở nhà. Tên được mã hóa khi lưu.">
          <input id="child-name" className="input" maxLength={40} value={name} onChange={(e) => setName(e.target.value)} required />
        </Field>
        <Field label="Năm sinh (không bắt buộc)" htmlFor="child-year">
          <input id="child-year" className="input" inputMode="numeric" maxLength={4} value={year} onChange={(e) => setYear(e.target.value.replace(/\D/g, ""))} />
        </Field>
        <AvatarPicker value={pic} currentUrl={child?.avatar_url} onChange={setPic} />
        {error && <div className="alert alert-danger" role="alert">{error}</div>}
        <div className="modal-actions">
          <Button type="button" variant="ghost" onClick={onClose}>Hủy</Button>
          <Button type="submit" disabled={!name.trim()} loading={busy}>{child ? "Lưu" : "Thêm"}</Button>
        </div>
      </form>
    </Modal>
  );
}

function DeleteChildModal({ child, onClose }: { child: Child; onClose: () => void }) {
  const { refreshChildren } = useApp();
  const toast = useToast();
  const [name, setName] = useState("");
  const [pw, setPw] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    try {
      await api(`/children/${child.id}/delete`, { method: "POST", body: { password: pw, confirm_name: name } });
      toast("Đã xóa hồ sơ và toàn bộ dữ liệu của trẻ; các thiết bị đã bị thu hồi.");
      await refreshChildren();
      onClose();
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal
      open
      title="Xóa hẳn hồ sơ trẻ?"
      onClose={onClose}
      actions={
        <>
          <Button variant="ghost" onClick={onClose}>Hủy</Button>
          <Button variant="danger" disabled={name.trim() !== child.display_name.trim() || !pw} loading={busy} onClick={submit}>Xóa hẳn</Button>
        </>
      }
    >
      <div className="stack">
        <p>Hồ sơ <strong>{child.display_name}</strong>, mọi luật, báo cáo, yêu cầu, nhiệm vụ và bản ghi đồng ý sẽ bị xóa vĩnh viễn. Các máy của con bị thu hồi ngay. Không thể hoàn tác.</p>
        <Field label={`Gõ đúng tên hồ sơ “${child.display_name}”`} htmlFor="del-name">
          <input id="del-name" className="input" value={name} onChange={(e) => setName(e.target.value)} autoComplete="off" />
        </Field>
        <Field label="Mật khẩu của bạn" htmlFor="del-pw">
          <input id="del-pw" type="password" className="input" value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="current-password" />
        </Field>
      </div>
    </Modal>
  );
}

export default function ChildrenPage() {
  const { children, refreshChildren } = useApp();
  const [deleting, setDeleting] = useState<Child | null>(null);
  const toast = useToast();
  const [adding, setAdding] = useState(false);
  const [editing, setEditing] = useState<Child | null>(null);
  const [pairing, setPairing] = useState<Child | null>(null);
  const [removing, setRemoving] = useState<{ id: string; name: string } | null>(null);

  const removeDevice = async () => {
    if (!removing) return;
    try {
      await api(`/devices/${removing.id}`, { method: "DELETE" });
      toast(`Đã gỡ “${removing.name}”. Token của thiết bị đã bị thu hồi.`);
      refreshChildren();
    } catch (e: any) {
      toast(e.message, "error");
    }
    setRemoving(null);
  };

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Trẻ và thiết bị</h1>
          <p>Mỗi trẻ có thể có nhiều máy tính. Ghép đôi bằng mã 8 ký tự.</p>
        </div>
        <Button onClick={() => setAdding(true)}>
          <Icon name="plus" size={18} /> Thêm trẻ
        </Button>
      </div>
      {children.length === 0 ? (
        <Card>
          <EmptyState title="Chưa có hồ sơ trẻ" text="Bắt đầu bằng việc thêm hồ sơ cho con." action={<Button onClick={() => setAdding(true)}>Thêm trẻ</Button>} />
        </Card>
      ) : (
        <div className="grid grid-2">
          {children.map((c) => (
            <Card key={c.id} as="article">
              <div className="row-between" style={{ marginBottom: "var(--space-3)" }}>
                <div className="row" style={{ minWidth: 0, flexWrap: "nowrap" }}>
                  <Avatar kind={c.avatar} src={c.avatar_url} size={48} />
                  <div style={{ minWidth: 0 }}>
                    <h3 style={{ margin: 0, wordBreak: "break-word" }}>{c.display_name}</h3>
                    <span className="small muted">{c.birth_year ? `Sinh năm ${c.birth_year} · ` : ""}Chính sách phiên bản {c.policy_version}</span>
                  </div>
                </div>
                <div className="row">
                  <Button variant="light" size="sm" onClick={() => setPairing(c)}>Tạo mã ghép đôi</Button>
                  <Button variant="ghost" size="sm" onClick={() => setEditing(c)} aria-label={`Sửa hồ sơ ${c.display_name}`}>
                    <Icon name="edit" size={18} /> Sửa
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setDeleting(c)} aria-label={`Xóa hồ sơ ${c.display_name}`}>
                    <Icon name="trash" size={18} /> Xóa hồ sơ
                  </Button>
                </div>
              </div>
              {c.devices.length === 0 ? (
                <p className="muted small">Chưa có thiết bị nào.</p>
              ) : (
                <ul className="list">
                  {c.devices.map((d) => (
                    <li key={d.id}>
                      <div className="grow">
                        <strong>{d.name}</strong>
                        <div className="row small muted">
                          <Badge tone={d.online ? "ok" : "neutral"}>{d.online ? "Trực tuyến" : "Ngoại tuyến"}</Badge>
                          <span>Thấy lần cuối {relative(d.last_seen)}</span>
                          <span>· luật v{d.policy_version_ack}</span>
                          {d.pending_wipe && <Badge tone="warn">Đang chờ xóa dữ liệu</Badge>}
                        </div>
                      </div>
                      <Button variant="ghost" size="sm" onClick={() => setRemoving({ id: d.id, name: d.name })} aria-label={`Gỡ thiết bị ${d.name}`}>
                        <Icon name="trash" size={18} /> Gỡ
                      </Button>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          ))}
        </div>
      )}
      {adding && <ChildFormModal onClose={() => setAdding(false)} />}
      {editing && <ChildFormModal child={editing} onClose={() => setEditing(null)} />}
      {pairing && <PairingModal child={pairing} onClose={() => setPairing(null)} />}
      {deleting && <DeleteChildModal child={deleting} onClose={() => setDeleting(null)} />}
      <Modal
        open={!!removing}
        title="Gỡ thiết bị?"
        onClose={() => setRemoving(null)}
        actions={
          <>
            <Button variant="ghost" onClick={() => setRemoving(null)}>Hủy</Button>
            <Button variant="danger" onClick={removeDevice}>Gỡ thiết bị</Button>
          </>
        }
      >
        <p>
          “{removing?.name}” sẽ không nhận luật mới nữa và token của máy bị thu hồi ngay. Để gỡ hẳn OGK khỏi máy của con, chạy <code>uninstall_agent.bat</code> trên máy đó và nhập mật khẩu của bạn.
        </p>
      </Modal>
    </>
  );
}
