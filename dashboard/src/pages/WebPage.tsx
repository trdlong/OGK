// Website (F2.3–F2.5, NT6): bật/tắt theo 6 nhóm, danh sách cho phép/chặn riêng, SafeSearch, cổng trường học,
// danh sách miễn chặn vĩnh viễn hiện ở dạng khóa kèm lời giải thích vì sao không xóa được.
import { FormEvent, useState } from "react";
import { PolicySettings } from "../api";
import { Icon } from "../components/Illustrations";
import { PolicyFrame } from "../components/PolicyFrame";
import { Badge, Button, Card, Seg, Switch } from "../components/ui";
import { useApp } from "../state";

const CAT_ORDER = ["education", "entertainment", "social", "games", "inappropriate", "uncategorized"];
const CAT_HINT: Record<string, string> = {
  education: "Trang học tập, sách giáo khoa, thi trực tuyến, *.edu.vn",
  entertainment: "Hoạt hình, nhạc, báo phù hợp lứa tuổi (trong hạn mức chung)",
  social: "Facebook, TikTok, Instagram, Discord…",
  games: "Trang trò chơi — “Theo ngân sách” dùng chung với nhóm Trò chơi ở trang Ứng dụng",
  inappropriate: "Luôn chặn, không thể mở",
  uncategorized: "Trang chưa có trong bảng phân loại",
};

function DomainList({ id, label, items, onChange, placeholder }: { id: string; label: string; items: string[]; onChange: (v: string[]) => void; placeholder: string }) {
  const [value, setValue] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const add = (e: FormEvent) => {
    e.preventDefault();
    const v = value.trim().toLowerCase().replace(/^https?:\/\//, "").split("/")[0].replace(/^\*\./, "");
    if (!/^([a-z0-9¡-￿-]+\.)+[a-z0-9¡-￿-]{2,}$/i.test(v)) return setErr("Chỉ nhập tên miền, ví dụ: olm.vn");
    setErr(null);
    if (!items.includes(v)) onChange([...items, v]);
    setValue("");
  };
  return (
    <div className="stack" style={{ gap: "var(--space-2)" }}>
      <form className="row" onSubmit={add}>
        <label htmlFor={id} className="sr-only">{label}</label>
        <input id={id} className="input" style={{ flex: "1 1 180px", width: "auto" }} placeholder={placeholder} value={value} onChange={(e) => setValue(e.target.value)} />
        <Button type="submit" variant="secondary"><Icon name="plus" size={18} /> Thêm</Button>
      </form>
      {err && <span className="error-text" role="alert">{err}</span>}
      {items.length === 0 ? (
        <span className="small muted">Chưa có tên miền nào.</span>
      ) : (
        <div className="chips">
          {items.map((d) => (
            <span key={d} className="chip">
              {d}
              <button type="button" aria-label={`Xóa ${d}`} onClick={() => onChange(items.filter((x) => x !== d))}>
                <Icon name="x" size={14} />
              </button>
            </span>
          ))}
        </div>
      )}
      <span className="small muted">Áp dụng cho cả tên miền con (luật olm.vn cũng áp dụng cho www.olm.vn).</span>
    </div>
  );
}

function PathList({ items, onChange }: { items: string[]; onChange: (v: string[]) => void }) {
  const [value, setValue] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const add = (e: FormEvent) => {
    e.preventDefault();
    const v = value.trim().toLowerCase().replace(/^https?:\/\//, "");
    if (!/^[a-z0-9.-]+\.[a-z]{2,}\/[^\s]+$/.test(v)) return setErr("Nhập dạng ten-mien/duong-dan, ví dụ: vidu.test/tro-choi");
    setErr(null);
    if (!items.includes(v)) onChange([...items, v]);
    setValue("");
  };
  return (
    <div className="stack" style={{ gap: "var(--space-2)" }}>
      <p className="small muted">Chỉ có tác dụng với trang HTTP thường khi bật proxy cục bộ của OGK (mặc định tắt). Trang HTTPS chỉ chặn được theo tên miền vì OGK không giải mã nội dung mã hóa.</p>
      <form className="row" onSubmit={add}>
        <label htmlFor="path-rule" className="sr-only">Thêm luật đường dẫn</label>
        <input id="path-rule" className="input" style={{ flex: "1 1 180px", width: "auto" }} placeholder="vidu.test/tro-choi" value={value} onChange={(e) => setValue(e.target.value)} />
        <Button type="submit" variant="secondary"><Icon name="plus" size={18} /> Thêm</Button>
      </form>
      {err && <span className="error-text" role="alert">{err}</span>}
      {items.length > 0 && (
        <div className="chips">
          {items.map((d) => (
            <span key={d} className="chip">
              {d}
              <button type="button" aria-label={`Xóa ${d}`} onClick={() => onChange(items.filter((x) => x !== d))}><Icon name="x" size={14} /></button>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default function WebPage() {
  const { meta } = useApp();
  return (
    <PolicyFrame title="Website" subtitle="Lọc trang web theo nhóm và theo tên miền">
      {({ draft, setDraft, data }) => {
        const set = (fn: (d: PolicySettings) => void) => {
          const next = structuredClone(draft);
          fn(next);
          setDraft(next);
        };
        // Hai danh sách loại trừ nhau: "Luôn cho phép" được xét trước, nên trang nằm ở cả hai chỗ sẽ không bị chặn.
        const labels = meta?.category_labels ?? {};
        return (
          <>
            <Card title="Theo nhóm nội dung">
              {CAT_ORDER.map((cat) => {
                const locked = cat === "inappropriate";
                const items = [
                  { value: "allow", label: "Cho phép" },
                  ...(cat === "games" ? [{ value: "budget", label: "Theo ngân sách" }] : []),
                  { value: "block", label: "Chặn" },
                ];
                return (
                  <div key={cat} className="cat-row">
                    <div>
                      <strong>{labels[cat] ?? cat}</strong> {locked && <Badge tone="danger">Luôn chặn</Badge>}
                      <div className="small muted">{CAT_HINT[cat]}</div>
                    </div>
                    <Seg label={`Hành động cho nhóm ${labels[cat] ?? cat}`} items={items} value={draft.web.categories[cat] ?? "allow"} disabled={locked} onChange={(v) => set((d) => (d.web.categories[cat] = v))} />
                  </div>
                );
              })}
            </Card>
            <div className="grid grid-2">
              <Card title="Luôn cho phép">
                <DomainList id="allow-domain" label="Thêm tên miền luôn cho phép" items={draft.web.allow} placeholder="ví dụ: scratch.mit.edu" onChange={(v) => set((d) => { d.web.allow = v; d.web.block = d.web.block.filter((x) => !v.includes(x)); })} />
              </Card>
              <Card title="Luôn chặn">
                <DomainList id="block-domain" label="Thêm tên miền luôn chặn" items={draft.web.block} placeholder="ví dụ: trangkhongphuhop.test" onChange={(v) => set((d) => { d.web.block = v; d.web.allow = d.web.allow.filter((x) => !v.includes(x)); })} />
              </Card>
            </div>
            <Card title="Tìm kiếm an toàn">
              <Switch
                checked={draft.web.safesearch}
                onChange={(v) => set((d) => (d.web.safesearch = v))}
                label="Bắt buộc SafeSearch"
                description="Google, Bing, DuckDuckGo luôn lọc kết quả; YouTube bật Chế độ hạn chế."
              />
            </Card>
            <Card title="Chặn theo đường dẫn (nâng cao, tùy chọn)">
              <PathList items={draft.web.path_block ?? []} onChange={(v) => set((d) => (d.web.path_block = v))} />
            </Card>
            <Card title="Danh sách an toàn — không bao giờ bị chặn">
              <div className="alert alert-info" style={{ marginBottom: "var(--space-3)" }}>
                <Icon name="shield" size={20} />
                <span>
                  Các trang này luôn mở được để con có thể tìm sự giúp đỡ khi cần (Tổng đài bảo vệ trẻ em 111, cổng thông tin chính thức). Danh sách nằm trong mã nguồn và được ký số, nên không ai — kể cả bố mẹ — xóa được. Bạn chỉ có thể <strong>thêm</strong> cổng thông tin của trường.
                </span>
              </div>
              <ul className="list" aria-label="Trang an toàn cố định">
                {(data?.safe_domains ?? meta?.safe_domains ?? []).map((d) => (
                  <li key={d}>
                    <span className="grow">{d}</span>
                    <Badge tone="neutral">
                      <Icon name="lock" size={14} /> Cố định
                    </Badge>
                  </li>
                ))}
              </ul>
              <h3 style={{ marginTop: "var(--space-4)" }}>Cổng thông tin trường của con</h3>
              <DomainList id="school-domain" label="Thêm cổng thông tin trường học" items={draft.web.school_portals} placeholder="ví dụ: thcs-abc.edu.vn" onChange={(v) => set((d) => (d.web.school_portals = v))} />
            </Card>
          </>
        );
      }}
    </PolicyFrame>
  );
}
