// Phần của trẻ (vai trò child-view — NT1, NT5, F3.3, mục 8.3). Giọng văn cho học sinh lớp 1–5: câu ngắn,
// xưng "em", gọi "bố mẹ", không thuật ngữ, không đổ lỗi. Đăng nhập bằng mã ngắn hạn do Tray cấp.
import { useEffect, useState } from "react";
import { api, Report, setCsrf } from "../api";
import { Avatar, KidPicto, Mascot } from "../components/Illustrations";
import { Button, ErrorState, LoadingState, useLoad, useToast } from "../components/ui";
import { appName, minutesText, shortDay } from "../format";
import { navigate, Route } from "../router";

type Me = {
  display_name: string;
  avatar: string;
  avatar_url: string | null;
  rule_owner: string;
  pause_until: string | null;
  today: { minutes_today: number; top_apps: { subject: string; minutes: number }[]; top_domains: { subject: string; minutes: number; count: number }[]; blocked: { total: number }; daily: { day: string; minutes: number }[] };
  time: { quota_min: number; bonus_min: number; remaining_min: number; from_device: boolean };
  rules: { weekday_min: number; weekend_min: number; schedule: string[]; categories: Record<string, string>; games_budget_min: number | null; eye_break: boolean };
};

const PAGES = [
  { path: "/child/today", label: "Hôm nay" },
  { path: "/child/rules", label: "Luật của em" },
  { path: "/child/tasks", label: "Nhiệm vụ" },
  { path: "/child/privacy", label: "OGK ghi gì?" },
];

export default function ChildApp({ route }: { route: Route }) {
  // Phiên của em tách khỏi phiên phụ huynh: demo một máy thì cả hai cùng mở trong một trình duyệt.
  const [session, setSession] = useState<"loading" | "ok" | "none">("loading");
  const [loginError, setLoginError] = useState<string | null>(null);
  const code = route.query.get("code");

  useEffect(() => {
    if (route.path !== "/child/login" || !code) return;
    api<any>("/child/login", { method: "POST", body: { code } })
      .then(async (r) => {
        setCsrf(r.csrf_token, "child");
        setSession("ok");
        const next = route.query.get("next") || "today";
        navigate(`/child/${next}`);
      })
      .catch((e) => setLoginError(e.message));
    // chỉ chạy một lần cho mỗi mã
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code]);

  useEffect(() => {
    if (route.path === "/child/login" && code) return;
    api<{ csrf_token: string }>("/child/session")
      .then((r) => {
        setCsrf(r.csrf_token, "child");
        setSession("ok");
      })
      .catch(() => setSession((s) => (s === "ok" ? s : "none")));
    // chỉ hỏi một lần khi mở trang
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (route.path === "/child/login" && !loginError) {
    return (
      <div className="kid auth-page">
        <div className="auth-card card" style={{ textAlign: "center" }}>
          <Mascot size={96} />
          <h1 style={{ fontFamily: "var(--font-kid)" }}>Chào em!</h1>
          <LoadingState text="Đang mở trang của em…" rows={1} />
        </div>
      </div>
    );
  }
  if (session === "loading" && !loginError) return <div className="kid auth-page"><LoadingState /></div>;
  if (loginError || session !== "ok") {
    return (
      <div className="kid auth-page">
        <div className="auth-card card stack" style={{ textAlign: "center", alignItems: "center" }}>
          <Mascot mood="sleep" size={96} />
          <h1 style={{ fontFamily: "var(--font-kid)" }}>Em mở lại từ biểu tượng OGK nhé</h1>
          <p>{loginError ?? "Trang này dành cho em. Em bấm vào biểu tượng OGK ở góc màn hình, rồi chọn “Hôm nay em đã dùng gì”."}</p>
        </div>
      </div>
    );
  }
  return <ChildShell path={route.path} />;
}

function ChildShell({ path }: { path: string }) {
  const q = useLoad(() => api<Me>("/child/me"), []);
  const current = PAGES.some((p) => p.path === path) ? path : "/child/today";
  return (
    <div className="kid">
      <header className="kid-top">
        {q.data ? <Avatar kind={q.data.avatar} src={q.data.avatar_url} size={52} /> : <Mascot size={52} />}
        <div style={{ minWidth: 0 }}>
          <h1>{q.data ? `Chào ${q.data.display_name.replace(/\s*\(dữ liệu mẫu\)/, "")}!` : "Chào em!"}</h1>
          <p className="small" style={{ fontFamily: "var(--font-body)" }}>OGK là bạn đồng hành giúp em dùng máy tính hợp lý.</p>
        </div>
      </header>
      <nav className="kid-nav" aria-label="Các trang của em">
        {PAGES.map((p) => (
          <a key={p.path} href={`#${p.path}`} aria-current={current === p.path ? "page" : undefined}>
            {p.label}
          </a>
        ))}
      </nav>
      <main className="kid-main" id="main">
        {q.loading ? (
          <div className="card"><LoadingState /></div>
        ) : q.error ? (
          <ErrorState text={q.error} onRetry={q.reload} />
        ) : q.data ? (
          <>
            {q.data.pause_until && <div className="alert alert-info">Bố mẹ đang tạm tắt kiểm soát một lúc.</div>}
            {current === "/child/today" && <Today me={q.data} />}
            {current === "/child/rules" && <Rules me={q.data} />}
            {current === "/child/tasks" && <Tasks />}
            {current === "/child/privacy" && <Privacy />}
          </>
        ) : null}
      </main>
    </div>
  );
}

function KidBars({ items, unit = "phút", name = (s: string) => s }: { items: { subject: string; minutes: number; count?: number }[]; unit?: string; name?: (s: string) => string }) {
  // Ẩn mục dưới 1 phút giống hệt trang của bố mẹ (Charts.tsx::TopList), để hai bên cùng một danh sách (NT5)
  const shown = items.filter((i) => i.minutes >= 1);
  if (!shown.length) return <p>Hôm nay chưa có gì cả.</p>;
  const max = Math.max(...shown.map((i) => i.minutes), 1);
  return (
    <div className="kid-bars">
      {shown.map((i) => (
        <div key={i.subject} className="kid-bar">
          <div className="label">
            <span style={{ wordBreak: "break-word" }} title={i.subject}>{name(i.subject)}</span>
            <span className="num">{unit === "phút" ? minutesText(i.minutes) : `${i.count} lần`}</span>
          </div>
          <div className="track" aria-hidden>
            <div className="fill" style={{ width: `${Math.max(6, (i.minutes / max) * 100)}%` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

function Today({ me }: { me: Me }) {
  const t = me.today;
  const full = useLoad(() => api<Report>("/child/report"), []);
  const week = t.daily;
  const maxDay = Math.max(...week.map((d) => d.minutes), 1);
  return (
    <>
      <section className="card">
        {/* Điều trẻ quan tâm nhất là còn bao lâu — đặt lên đầu, cùng con số với "Màn hình của em" trên máy */}
        <h2>Hôm nay em còn</h2>
        <p className="kid-big num">{me.pause_until ? "Không tính giờ" : minutesText(me.time.remaining_min)}</p>
        <div className="track kid-quota" aria-hidden>
          <div className="fill" style={{ width: `${Math.min(100, (me.time.remaining_min / Math.max(1, me.time.quota_min)) * 100)}%` }} />
        </div>
        <p>
          Em đã dùng {minutesText(t.minutes_today)} trên {minutesText(me.time.quota_min)} hôm nay
          {me.time.bonus_min > 0 ? ` (gồm ${minutesText(me.time.bonus_min)} bố mẹ cho thêm)` : ""}.
        </p>
        <p>{t.blocked.total ? `Có ${t.blocked.total} lần OGK nhắc em một trang hoặc ứng dụng đang tạm nghỉ.` : "Hôm nay không có trang nào bị tạm nghỉ. Giỏi lắm!"}</p>
      </section>
      <div className="kid-cols">
        <section className="card">
          <h2>Ứng dụng em dùng nhiều nhất hôm nay</h2>
          <KidBars items={t.top_apps} name={appName} />
        </section>
        <section className="card">
          <h2>Trang web nhiều nhất hôm nay</h2>
          <KidBars items={t.top_domains} />
        </section>
      </div>
      <section className="card">
        <h2>7 ngày vừa qua</h2>
        <div className="kid-bars">
          {week.map((d) => (
            <div key={d.day} className="kid-bar">
              <div className="label">
                <span>{shortDay(d.day)}</span>
                <span className="num">{minutesText(d.minutes)}</span>
              </div>
              <div className="track" aria-hidden>
                <div className="fill" style={{ width: `${Math.max(3, (d.minutes / maxDay) * 100)}%`, background: "var(--color-primary)" }} />
              </div>
            </div>
          ))}
        </div>
      </section>
      <section className="card">
        <h2>Bố mẹ xem gì, em xem nấy</h2>
        <p>Đây là cùng bộ số liệu bố mẹ xem. Tuần này: {full.data ? `${full.data.top_apps.filter((i) => i.minutes >= 1).length} ứng dụng, ${full.data.top_domains.filter((i) => i.minutes >= 1).length} trang web, ${full.data.blocked.total} lần bị tạm nghỉ.` : "đang tải…"}</p>
      </section>
    </>
  );
}

const CAT_KID: Record<string, string> = {
  education: "Trang học tập",
  entertainment: "Trang giải trí cho thiếu nhi",
  social: "Mạng xã hội",
  games: "Trang trò chơi",
  inappropriate: "Trang không hợp với lứa tuổi",
  uncategorized: "Các trang khác",
};
const ACTION_KID: Record<string, string> = { allow: "được mở", block: "đang tạm nghỉ", budget: "mở theo giờ chơi game" };

function Rules({ me }: { me: Me }) {
  const a = useLoad(() => api<{ items: { id: number; text: string }[] }>("/child/audit"), []);
  const r = me.rules;
  return (
    <>
      <section className="card">
        <h2>Luật của em</h2>
        <ul style={{ paddingLeft: "var(--space-5)", margin: 0 }}>
          <li>Ngày đi học: em dùng máy tối đa <strong>{minutesText(r.weekday_min)}</strong> mỗi ngày.</li>
          <li>Thứ Bảy, Chủ Nhật: tối đa <strong>{minutesText(r.weekend_min)}</strong> mỗi ngày.</li>
          {r.games_budget_min !== null && <li>Chơi game: tối đa <strong>{minutesText(r.games_budget_min)}</strong> mỗi ngày.</li>}
          {Object.entries(r.categories).map(([k, v]) => (
            <li key={k}>
              {CAT_KID[k] ?? k}: {ACTION_KID[v] ?? v}.
            </li>
          ))}
          {r.eye_break && <li>Cứ 20 phút, OGK nhắc em nghỉ mắt 20 giây.</li>}
        </ul>
        <p className="small muted" style={{ marginTop: "var(--space-3)" }}>Luật do {me.rule_owner} đặt. Nếu em thấy chưa hợp lý, em có thể nói với bố mẹ hoặc bấm “Xin thêm giờ”.</p>
      </section>
      <section className="card">
        <h2>Ai đã đổi luật?</h2>
        {a.loading ? (
          <LoadingState />
        ) : a.error ? (
          <ErrorState text={a.error} onRetry={a.reload} />
        ) : !a.data?.items.length ? (
          <p>Chưa có thay đổi nào.</p>
        ) : (
          <ul className="timeline">
            {a.data.items.slice(0, 20).map((x) => (
              <li key={x.id}>{x.text}</li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

function Tasks() {
  const toast = useToast();
  const q = useLoad(() => api<{ items: { id: number; title: string; reward_minutes: number; status: string }[] }>("/child/tasks"), []);
  const done = async (id: number) => {
    try {
      await api(`/child/tasks/${id}/report`, { method: "POST", body: {} });
      toast("Em đã báo xong! Bố mẹ sẽ xem nhé.");
      q.reload();
    } catch (e: any) {
      toast(e.message, "error");
    }
  };
  const label: Record<string, string> = { assigned: "Chưa làm", reported: "Đang chờ bố mẹ xem", approved: "Đã được thưởng", rejected: "Bố mẹ chưa duyệt, em làm lại rồi báo nhé" };
  return (
    <section className="card">
      <h2>Nhiệm vụ của em</h2>
      {q.loading ? (
        <LoadingState />
      ) : !q.data?.items.length ? (
        <div className="state"><Mascot size={72} /><p>Bố mẹ chưa giao nhiệm vụ nào.</p></div>
      ) : (
        <ul className="list">
          {q.data.items.map((t) => (
            <li key={t.id}>
              <div className="grow">
                <strong style={{ fontSize: "var(--text-lg)" }}>{t.title}</strong>
                <div className="small">Thưởng {t.reward_minutes} phút · {label[t.status] ?? t.status}</div>
              </div>
              {(t.status === "assigned" || t.status === "rejected") && <Button variant="sun" onClick={() => done(t.id)}>Em làm xong rồi</Button>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Privacy() {
  const yes: { kind: "app" | "web" | "time"; text: string }[] = [
    { kind: "app", text: "Tên ứng dụng em mở (ví dụ: Scratch)" },
    { kind: "web", text: "Tên trang web (ví dụ: olm.vn)" },
    { kind: "time", text: "Em dùng bao lâu và lúc nào" },
  ];
  const no: { kind: "chat" | "keys" | "screen" | "page"; text: string }[] = [
    { kind: "chat", text: "Tin nhắn của em" },
    { kind: "keys", text: "Chữ em gõ" },
    { kind: "screen", text: "Hình màn hình của em" },
    { kind: "page", text: "Trang cụ thể em đang xem" },
  ];
  return (
    <>
      <section className="card">
        <h2>Ứng dụng này ghi nhận gì về em?</h2>
        <p>OGK giúp bố mẹ và em cùng dùng máy tính hợp lý. OGK không lén lút: em luôn thấy biểu tượng OGK ở góc màn hình.</p>
      </section>
      <div className="kid-cols">
        <section className="card kid-yes">
          <h2>OGK có ghi</h2>
          {yes.map((y) => (
            <div key={y.text} className="kid-item">
              <KidPicto kind={y.kind} />
              <p>{y.text}</p>
            </div>
          ))}
        </section>
        <section className="card kid-no">
          <h2>OGK không ghi</h2>
          {no.map((y) => (
            <div key={y.text} className="kid-item">
              <KidPicto kind={y.kind} />
              <p>{y.text}</p>
            </div>
          ))}
        </section>
      </div>
      <section className="card">
        <h2>Em có quyền</h2>
        <ul style={{ paddingLeft: "var(--space-5)", margin: 0 }}>
          <li>Xem mọi thứ bố mẹ xem về em.</li>
          <li>Xin thêm giờ, hoặc báo khi em nghĩ một trang bị chặn nhầm. Bố mẹ luôn trả lời em.</li>
          <li>Biết ai đã đổi luật và đổi lúc nào.</li>
          <li>Khi cần giúp đỡ, em gọi <strong>111</strong> (Tổng đài bảo vệ trẻ em). Trang của tổng đài luôn mở được.</li>
        </ul>
        <p className="small muted" style={{ marginTop: "var(--space-3)" }}>Thông tin được giữ 90 ngày rồi tự xóa. Bố mẹ có thể xóa hết bất cứ lúc nào.</p>
      </section>
    </>
  );
}
