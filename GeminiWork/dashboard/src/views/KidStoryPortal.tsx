import React, { useCallback, useEffect, useState } from "react";
import { HeatmapBrush } from "../components/HeatmapBrush";
import { KidAvatar, ThemeButton, TimeArc, UsageBarChart } from "../components/Widgets";
import { fmtDateTimeVN, fmtMin, fmtShortDay } from "../lib/fmt";
import { req, setCsrf } from "../lib/http";
import type { AnalyticsView } from "../lib/models";
import { go, useStudio } from "../lib/store";

// StrictMode-safe one-time ticket deduplicator
const ticketLocks = new Map<string, Promise<void>>();

interface KidPortalPayload {
  kid: { id: number; nickname: string; badge: string; guardian_name: string };
  pause_until: string | null;
  today_quota_min: number;
  today_used_min: number;
  today_remaining_min: number;
  analytics: AnalyticsView;
  rules: {
    weekday_min: number;
    weekend_min: number;
    schedule: string[];
    categories: Record<string, string>;
    category_labels: Record<string, string>;
    safesearch: boolean;
    school_portals: string[];
    web_allow: string[];
    web_block: string[];
    apps_block: string[];
    games_budget_min: number | null;
    eye_break: { enabled: boolean; interval_min: number };
    nt6_safe_domains: string[];
    nt6_hotlines: { number: string; label: string }[];
  };
  history: { id: number; ts: string; story: string }[];
  quests: { id: number; title: string; bonus_minutes: number; status: string }[];
}

export function KidStoryPortal() {
  const { route, reloadSession, signOut, notify } = useStudio();
  const code = route.query.get("code") || "";

  const [ready, setReady] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [data, setData] = useState<KidPortalPayload | null>(null);
  const [tab, setTab] = useState<"today" | "rules" | "story" | "quests" | "privacy">("today");
  const [days, setDays] = useState(7);
  const [claiming, setClaiming] = useState<number | null>(null);

  const loadData = useCallback(async (d: number) => {
    const res = await req<KidPortalPayload>(`/kid/overview?days=${d}`);
    setData(res);
  }, []);

  useEffect(() => {
    let dead = false;
    async function boot() {
      setErr(null);
      try {
        if (code) {
          let p = ticketLocks.get(code);
          if (!p) {
            p = req<{ csrf_token: string }>("/kid/login", { method: "POST", body: { code } }).then((r) => setCsrf(r.csrf_token));
            ticketLocks.set(code, p);
          }
          await p;
          if (dead) return;
          window.history.replaceState(null, "", "#/kid");
          await reloadSession();
        }
        await loadData(days);
        if (!dead) setReady(true);
      } catch (ex) {
        if (!dead) {
          setErr((ex as Error).message || "Phiên xem chưa mở. Em bấm vào biểu tượng OpenGuard Kids ở khay hệ thống nhé!");
          setReady(true);
        }
      }
    }
    void boot();
    return () => {
      dead = true;
    };
  }, [code, days, loadData, reloadSession]);

  const claimQuest = async (qid: number) => {
    setClaiming(qid);
    try {
      await req(`/kid/quests/${qid}/claim`, { method: "POST" });
      notify("Tuyệt vời! Đã báo bố mẹ để duyệt cộng thêm giờ cho em 🌟", "ok");
      await loadData(days);
    } catch (ex) {
      notify((ex as Error).message, "err");
    } finally {
      setClaiming(null);
    }
  };

  if (!ready) {
    return (
      <div className="kid-canvas" style={{ display: "grid", placeItems: "center" }}>
        <div className="bento-card" style={{ textAlign: "center", maxWidth: 400 }}>
          <h2>Đang mở góc minh bạch của em…</h2>
        </div>
      </div>
    );
  }

  if (err || !data) {
    return (
      <div className="kid-canvas" style={{ display: "grid", placeItems: "center", padding: 20 }}>
        <div className="bento-card stack" style={{ maxWidth: 460 }}>
          <div className="row-between">
            <h2>Góc nhìn minh bạch của em</h2>
            <ThemeButton />
          </div>
          <div className="notice notice-indigo">{err}</div>
          <button type="button" className="btn btn-indigo" onClick={() => go("/")}>
            Quay về trang đăng nhập phụ huynh
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="kid-canvas">
      <div className="kid-container">
        {/* Friendly Storybook Hero */}
        <header className="bento-hero">
          <div className="row-between">
            <div className="row" style={{ gap: 14 }}>
              <KidAvatar badge={data.kid.badge} size={58} />
              <div>
                <span className="pill" style={{ background: "rgba(255,255,255,0.18)", color: "#fff" }}>
                  Minh bạch hai chiều (NT5)
                </span>
                <h1 style={{ fontSize: "1.6rem", marginTop: 6 }}>Chào {data.kid.nickname}!</h1>
                <p style={{ margin: "2px 0 0", opacity: 0.88, fontSize: "0.92rem" }}>
                  Em nhìn thấy <strong>đúng 100% số liệu</strong> giống hệt {data.kid.guardian_name} đang xem.
                </p>
              </div>
            </div>
            <div className="row">
              <ThemeButton />
              <button
                type="button"
                className="btn btn-sm"
                style={{ background: "rgba(255,255,255,0.16)", borderColor: "transparent", color: "#fff" }}
                onClick={async () => {
                  await signOut();
                  go("/");
                }}
              >
                Thoát
              </button>
            </div>
          </div>
        </header>

        {data.pause_until && (
          <div className="notice notice-gold">
            ☕ <strong>{data.kid.guardian_name} đang bật chế độ Tạm nghỉ</strong> đến {fmtDateTimeVN(data.pause_until)}.
          </div>
        )}

        {/* Friendly Navigation */}
        <div className="sub-pills" role="tablist">
          <button type="button" role="tab" className="sub-pill" aria-selected={tab === "today"} onClick={() => setTab("today")}>
            📊 Hôm nay &amp; Báo cáo
          </button>
          <button type="button" role="tab" className="sub-pill" aria-selected={tab === "rules"} onClick={() => setTab("rules")}>
            🕒 Lịch &amp; Luật nhà mình
          </button>
          <button type="button" role="tab" className="sub-pill" aria-selected={tab === "story"} onClick={() => setTab("story")}>
            📝 Ai vừa đổi luật?
          </button>
          <button type="button" role="tab" className="sub-pill" aria-selected={tab === "quests"} onClick={() => setTab("quests")}>
            ⭐ Nhiệm vụ ({data.quests.filter((q) => q.status === "open").length})
          </button>
          <button type="button" role="tab" className="sub-pill" aria-selected={tab === "privacy"} onClick={() => setTab("privacy")}>
            🛡️ OGK ghi gì về em?
          </button>
        </div>

        {/* TAB 1: Shared Reports */}
        {tab === "today" && (
          <div className="stack">
            <div className="grid-3">
              <div className="bento-card row" style={{ gap: 14 }}>
                <TimeArc used={data.today_used_min} quota={data.today_quota_min} size={86} />
                <div className="stack-sm" style={{ gap: 2 }}>
                  <span className="muted">Hôm nay em đã dùng</span>
                  <strong style={{ fontSize: "1.35rem" }}>{fmtMin(data.today_used_min)}</strong>
                  <span className="muted">Còn lại: {fmtMin(data.today_remaining_min)}</span>
                </div>
              </div>
              <div className="bento-card stack-sm">
                <span className="muted">Nhắc nghỉ mắt 20-20-20</span>
                <strong style={{ fontSize: "1.2rem" }}>
                  {data.rules.eye_break.enabled ? `Mỗi ${data.rules.eye_break.interval_min} phút` : "Đang tắt"}
                </strong>
                <span className="muted">Nhìn xa 6 mét 20 giây để mắt luôn sáng</span>
              </div>
              <div className="bento-card stack-sm">
                <span className="muted">Số lượt chặn ({days} ngày)</span>
                <strong style={{ fontSize: "1.35rem" }}>{data.analytics.blocked.total}</strong>
                <span className="muted">
                  {data.analytics.blocked.apps} ứng dụng · {data.analytics.blocked.domains} web
                </span>
              </div>
            </div>

            <div className="row-between">
              <h2 style={{ fontSize: "1.1rem" }}>Biểu đồ chung giữa em và {data.kid.guardian_name}</h2>
              <div className="row">
                {[7, 14, 30].map((d) => (
                  <button key={d} type="button" className={`btn btn-sm ${days === d ? "btn-indigo" : ""}`} onClick={() => setDays(d)}>
                    {d} ngày
                  </button>
                ))}
              </div>
            </div>

            <div className="grid-2">
              <div className="bento-card stack-sm">
                <h3>Theo từng ngày</h3>
                <UsageBarChart points={data.analytics.daily.map((d) => ({ label: fmtShortDay(d.day), value: d.minutes }))} />
              </div>
              <div className="bento-card stack-sm">
                <h3>Theo từng tuần</h3>
                <UsageBarChart accent="var(--coral)" points={data.analytics.weekly.map((w) => ({ label: `T.${fmtShortDay(w.week_start)}`, value: w.minutes }))} />
              </div>
            </div>

            <div className="grid-2">
              <div className="bento-card stack-sm">
                <h3>Top ứng dụng ({days} ngày)</h3>
                {data.analytics.top_apps.map((a) => (
                  <div key={a.subject} className="row-between">
                    <strong>{a.subject}</strong>
                    <span className="muted">{fmtMin(a.minutes)}</span>
                  </div>
                ))}
              </div>
              <div className="bento-card stack-sm">
                <h3>Top website ({days} ngày — chỉ tên miền cấp 2)</h3>
                {data.analytics.top_domains.map((d) => (
                  <div key={d.subject} className="row-between">
                    <strong>{d.subject}</strong>
                    <span className="muted">{d.count} lượt</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bento-card stack-sm">
              <h3>Lịch sử yêu cầu em đã gửi (NT3)</h3>
              {data.analytics.requests.length === 0 ? (
                <p className="muted">Em chưa gửi yêu cầu nào.</p>
              ) : (
                data.analytics.requests.map((r) => (
                  <div key={r.id} style={{ padding: "10px 12px", border: "1px solid var(--line)", borderRadius: 10 }} className="stack-sm">
                    <div className="row-between">
                      <strong>{r.kind === "more_time" ? `Xin thêm ${r.minutes} phút` : `Báo chặn nhầm: ${r.subject}`}</strong>
                      <span className={`pill ${r.status === "approved" ? "pill-sage" : r.status === "pending" ? "pill-gold" : "pill-neutral"}`}>
                        {r.status === "approved" ? "Đã đồng ý" : r.status === "pending" ? "Đang chờ trả lời" : "Chưa đồng ý"}
                      </span>
                    </div>
                    {r.reply_text && <div className="muted">💬 {data.kid.guardian_name}: “{r.reply_text}”</div>}
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* TAB 2: Rules & Weekly Schedule */}
        {tab === "rules" && (
          <div className="stack">
            <div className="bento-card stack-sm">
              <h3>Hạn mức của em (do {data.kid.guardian_name} đặt)</h3>
              <div className="grid-3">
                <div className="notice notice-indigo">Ngày học (T2–T6): <strong>{fmtMin(data.rules.weekday_min)}</strong></div>
                <div className="notice notice-indigo">Cuối tuần (T7–CN): <strong>{fmtMin(data.rules.weekend_min)}</strong></div>
                <div className="notice notice-sage">SafeSearch: <strong>{data.rules.safesearch ? "Đang bật" : "Đang tắt"}</strong></div>
              </div>
            </div>
            <div className="bento-card stack-sm">
              <h3>Lịch khung giờ được dùng máy trong tuần</h3>
              <HeatmapBrush matrix={data.rules.schedule} readOnly />
            </div>
          </div>
        )}

        {/* TAB 3: Friendly Storybook History */}
        {tab === "story" && (
          <div className="bento-card stack-sm">
            <h3>Ai vừa thay đổi quy tắc?</h3>
            {data.history.length === 0 ? (
              <p className="muted">Chưa có thay đổi nào gần đây.</p>
            ) : (
              data.history.map((h) => (
                <div key={h.id} style={{ padding: "10px 12px", borderBottom: "1px solid var(--line)" }}>
                  {h.story}
                </div>
              ))
            )}
          </div>
        )}

        {/* TAB 4: Star Quests */}
        {tab === "quests" && (
          <div className="bento-card stack-sm">
            <h3>⭐ Nhiệm vụ nhận sao thêm thời gian</h3>
            {data.quests.length === 0 ? (
              <p className="muted">Hiện chưa có nhiệm vụ nào.</p>
            ) : (
              data.quests.map((q) => (
                <div key={q.id} className="row-between" style={{ padding: "12px 14px", border: "1px solid var(--line)", borderRadius: 12 }}>
                  <div>
                    <strong>{q.title}</strong>
                    <div className="muted">Thưởng +{q.bonus_minutes} phút khi hoàn thành</div>
                  </div>
                  {q.status === "open" ? (
                    <button type="button" className="btn btn-indigo btn-sm" disabled={claiming === q.id} onClick={() => claimQuest(q.id)}>
                      {claiming === q.id ? "Đang báo…" : "✓ Em làm xong rồi!"}
                    </button>
                  ) : (
                    <span className={`pill ${q.status === "rewarded" ? "pill-sage" : q.status === "claimed" ? "pill-gold" : "pill-neutral"}`}>
                      {q.status === "rewarded" ? "Đã cộng giờ!" : q.status === "claimed" ? "Chờ bố mẹ duyệt" : "Chưa đạt"}
                    </span>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {/* TAB 5: NT1 Transparency Promise */}
        {tab === "privacy" && (
          <div className="grid-2">
            <div className="bento-card stack-sm" style={{ borderColor: "var(--sage-border)" }}>
              <h3 style={{ color: "var(--sage)" }}>✓ OpenGuard Kids CHỈ ghi 3 điều nhỏ:</h3>
              <ul style={{ margin: 0, paddingLeft: 20 }}>
                <li>Tổng thời gian dùng máy mỗi ngày (dừng đếm khi em rời máy 5 phút).</li>
                <li>Tên ứng dụng em mở (ví dụ: <code>scratch.exe</code>) và thời lượng.</li>
                <li>Tên miền chính của trang web (ví dụ: <code>wikipedia.org</code>) — không lưu đường dẫn chi tiết.</li>
              </ul>
            </div>
            <div className="bento-card stack-sm" style={{ borderColor: "var(--coral-border)" }}>
              <h3 style={{ color: "var(--coral)" }}>✕ OpenGuard Kids KHÔNG BAO GIỜ:</h3>
              <ul style={{ margin: 0, paddingLeft: 20 }}>
                <li>Không đọc tin nhắn, email, bài làm hay nội dung chat của em.</li>
                <li>Không chụp ảnh màn hình, không bật camera, không ghi âm.</li>
                <li>Không ghi phím gõ, không đọc tiêu đề cửa sổ, không chạy ẩn lén lút.</li>
              </ul>
            </div>
          </div>
        )}

        {/* Permanent NT6 Safety Strip */}
        <footer className="nt6-strip" role="region" aria-label="Hỗ trợ khẩn cấp NT6">
          <div>
            <strong>🛡️ Kênh trợ giúp khẩn cấp LUÔN MỞ (NT6):</strong>
            <div className="muted">Không một quy tắc nào trong OpenGuard Kids được phép chặn các số này.</div>
          </div>
          <div className="row">
            {data.rules.nt6_hotlines.map((em) => (
              <span key={em.number} className="pill pill-sage" style={{ fontSize: "0.84rem" }}>
                ☎ {em.number} · {em.label}
              </span>
            ))}
          </div>
        </footer>
      </div>
    </div>
  );
}
