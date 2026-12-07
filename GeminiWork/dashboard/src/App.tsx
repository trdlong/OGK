import React, { useRef } from "react";
import { ThemeButton } from "./components/Widgets";
import { badgeMeta } from "./lib/fmt";
import { go, useStudio } from "./lib/store";
import { AuthPortal } from "./views/AuthPortal";
import { DialogueHub } from "./views/DialogueHub";
import { FamilyHub } from "./views/FamilyHub";
import { InsightsView } from "./views/InsightsView";
import { KidStoryPortal } from "./views/KidStoryPortal";
import { OpsAdminView } from "./views/OpsAdminView";
import { RulesStudio } from "./views/RulesStudio";
import { SecurityLab } from "./views/SecurityLab";

export function App() {
  const { route, booting, session, account, kids, activeKid, pickKid, signOut } = useStudio();
  const mainRef = useRef<HTMLElement | null>(null);

  if (route.path === "/kid" || route.path.startsWith("/kid/")) {
    return <KidStoryPortal />;
  }

  if (booting) {
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center" }}>
        <div className="bento-card">Đang khởi tạo OpenGuard Kids…</div>
      </div>
    );
  }

  if (!session?.authenticated) {
    return <AuthPortal />;
  }

  if (session.role === "child-view") {
    return <KidStoryPortal />;
  }

  if (session.role === "admin") {
    return (
      <div className="studio-shell">
        <header className="cmd-header">
          <div className="cmd-header-inner">
            <a href="#/ops" className="brand-mark">
              <span className="brand-emblem">OGK</span>
              <span>OpenGuard Kids · Ops Admin</span>
            </a>
            <div className="row">
              <span className="muted">{account?.email}</span>
              <ThemeButton />
              <button
                type="button"
                className="btn btn-sm"
                onClick={async () => {
                  await signOut();
                  go("/");
                }}
              >
                Đăng xuất
              </button>
            </div>
          </div>
        </header>
        <main className="workspace-body">
          <OpsAdminView />
        </main>
      </div>
    );
  }

  const badgeCount = kids.reduce((s, k) => s + k.open_requests + k.claimed_quests, 0);

  const tabs = [
    { path: "/", label: "Gia đình", icon: "🏠" },
    { path: "/rules", label: "Quy tắc", icon: "🎛️" },
    { path: "/dialogue", label: "Đối thoại", icon: "💬", count: badgeCount || undefined },
    { path: "/insights", label: "Thống kê", icon: "📈" },
    { path: "/security", label: "Bảo mật", icon: "🔐" },
  ];

  const renderView = () => {
    switch (route.path) {
      case "/rules":
        return <RulesStudio />;
      case "/dialogue":
        return <DialogueHub />;
      case "/insights":
        return <InsightsView />;
      case "/security":
        return <SecurityLab />;
      default:
        return <FamilyHub />;
    }
  };

  return (
    <div className="studio-shell">
      <header className="cmd-header">
        <div className="cmd-header-inner">
          <a href="#/" className="brand-mark">
            <span className="brand-emblem" aria-hidden="true">
              OGK
            </span>
            <span>OpenGuard Kids</span>
          </a>

          <nav className="seg-nav" aria-label="Điều hướng chính">
            {tabs.map((t) => (
              <a key={t.path} href={`#${t.path}`} className={`seg-tab ${route.path === t.path ? "active" : ""}`}>
                <span aria-hidden="true">{t.icon}</span>
                <span>{t.label}</span>
                {t.count ? <span className="pill-count">{t.count}</span> : null}
              </a>
            ))}
          </nav>

          <div className="row">
            {kids.length > 0 && route.path !== "/" && (
              <select
                className="input"
                style={{ width: "auto", minHeight: 36, padding: "4px 10px" }}
                aria-label="Chọn hồ sơ con đang chỉnh sửa"
                value={activeKid?.id ?? ""}
                onChange={(e) => pickKid(Number(e.target.value))}
              >
                {kids.map((k) => (
                  <option key={k.id} value={k.id}>
                    {badgeMeta(k.badge).emoji} {k.nickname}
                  </option>
                ))}
              </select>
            )}
            <ThemeButton />
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={async () => {
                await signOut();
                go("/");
              }}
            >
              Đăng xuất
            </button>
          </div>
        </div>
      </header>

      <main ref={mainRef} tabIndex={-1} className="workspace-body">
        {renderView()}
      </main>

      {/* Mobile Floating Dock */}
      <nav className="mobile-dock" aria-label="Điều hướng di động">
        {tabs.map((t) => (
          <a key={t.path} href={`#${t.path}`} className={`dock-btn ${route.path === t.path ? "active" : ""}`}>
            <span style={{ fontSize: "1.1rem" }} aria-hidden="true">
              {t.icon}
            </span>
            <span>{t.label}</span>
            {t.count ? (
              <span className="pill-count" style={{ position: "absolute", top: 2, right: 8 }}>
                {t.count}
              </span>
            ) : null}
          </a>
        ))}
      </nav>
    </div>
  );
}
