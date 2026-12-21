// Ứng dụng gốc: chọn giao diện phụ huynh hoặc phần của trẻ (child-view) theo đường dẫn và vai trò.
import { ReactNode, useState } from "react";
import { api } from "./api";
import { Icon } from "./components/Illustrations";
import { LoadingState, ToastProvider } from "./components/ui";
import { navigate, useRoute } from "./router";
import { AppProvider, useApp } from "./state";
import Login from "./pages/Login";
import Overview from "./pages/Overview";
import ChildrenPage from "./pages/Children";
import TimePage from "./pages/TimePage";
import AppsPage from "./pages/AppsPage";
import WebPage from "./pages/WebPage";
import RequestsPage from "./pages/Requests";
import ReportsPage from "./pages/Reports";
import TasksPage from "./pages/Tasks";
import AuditPage from "./pages/Audit";
import SettingsPage from "./pages/Settings";
import ChildApp from "./child/ChildApp";

type NavItem = { path: string; label: string; icon: Parameters<typeof Icon>[0]["name"]; badge?: number };

export default function App() {
  return (
    <ToastProvider>
      <AppProvider>
        <Root />
      </AppProvider>
    </ToastProvider>
  );
}

function Root() {
  const route = useRoute();
  const { me, loadingMe } = useApp();
  if (route.path === "/child" || route.path.startsWith("/child/")) return <ChildApp route={route} />;
  if (loadingMe) {
    return (
      <main className="auth-page">
        <div className="auth-card card">
          <LoadingState text="Đang mở OGK…" />
        </div>
      </main>
    );
  }
  if (!me || (me.role !== "parent" && me.role !== "admin")) return <Login />;
  return <ParentShell path={route.path} />;
}

function ThemeToggle() {
  const [theme, setTheme] = useState<string>(() => document.documentElement.dataset.theme || "");
  const isDark = theme === "dark" || (!theme && window.matchMedia?.("(prefers-color-scheme: dark)").matches);
  const toggle = () => {
    const next = isDark ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("ogk.theme", next);
    } catch {
      /* bỏ qua */
    }
    setTheme(next);
  };
  return (
    <button className="icon-btn" onClick={toggle} aria-label={isDark ? "Chuyển sang giao diện sáng" : "Chuyển sang giao diện tối"}>
      <Icon name={isDark ? "sun" : "moon"} />
    </button>
  );
}

function ParentShell({ path }: { path: string }) {
  const { children, childId, setChildId, setMe, me } = useApp();
  const [moreOpen, setMoreOpen] = useState(false);
  const pending = children.reduce((s, c) => s + c.pending_requests, 0);
  const nav: NavItem[] = [
    { path: "/", label: "Tổng quan", icon: "home" },
    { path: "/children", label: "Trẻ và thiết bị", icon: "kids" },
    { path: "/time", label: "Thời gian", icon: "clock" },
    { path: "/apps", label: "Ứng dụng", icon: "apps" },
    { path: "/web", label: "Website", icon: "globe" },
    { path: "/requests", label: "Yêu cầu của con", icon: "inbox", badge: pending },
    { path: "/reports", label: "Báo cáo", icon: "chart" },
    { path: "/tasks", label: "Nhiệm vụ thưởng giờ", icon: "star" },
    { path: "/audit", label: "Nhật ký thay đổi", icon: "history" },
    { path: "/settings", label: "Cài đặt", icon: "gear" },
  ];
  const mobileMain = ["/", "/time", "/requests", "/reports"];
  const logout = async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      setMe(null);
      navigate("/");
    }
  };
  const pages: Record<string, ReactNode> = {
    "/": <Overview />,
    "/children": <ChildrenPage />,
    "/time": <TimePage />,
    "/apps": <AppsPage />,
    "/web": <WebPage />,
    "/requests": <RequestsPage />,
    "/reports": <ReportsPage />,
    "/tasks": <TasksPage />,
    "/audit": <AuditPage />,
    "/settings": <SettingsPage />,
  };
  const current = pages[path] ? path : "/";
  // Chỉ hiện bộ chọn trẻ trên các trang thao tác theo TỪNG trẻ (Tổng quan, Trẻ và thiết bị, Yêu cầu, Nhật ký xem tất cả)
  const showChildPicker =
    children.length > 0 && new Set(["/time", "/apps", "/web", "/reports", "/tasks", "/settings"]).has(current);
  return (
    <div className="shell">
      <a className="skip-link" href="#main">Bỏ qua điều hướng</a>
      <nav className="sidebar" aria-label="Điều hướng chính">
        <a className="brand" href="#/">
          <Brand />
        </a>
        {nav.map((n) => (
          <a key={n.path} href={`#${n.path}`} aria-current={current === n.path ? "page" : undefined}>
            <Icon name={n.icon} />
            {n.label}
            {n.badge ? <span className="count" aria-label={`${n.badge} đang chờ`}>{n.badge}</span> : null}
          </a>
        ))}
        <div className="foot">
          Đăng nhập: {me?.parent?.display_name}
          <br />
          <button className="btn btn-ghost btn-sm" onClick={logout} style={{ paddingLeft: 0 }}>
            <Icon name="logout" size={18} /> Đăng xuất
          </button>
        </div>
      </nav>
      <header className="topbar">
        <a className="brand" href="#/">
          <Brand />
        </a>
        <span className="spacer" />
        {showChildPicker && (
          <>
            <label htmlFor="child-picker" className="sr-only">Chọn trẻ</label>
            <select id="child-picker" className="child-picker" value={childId ?? ""} onChange={(e) => setChildId(Number(e.target.value))}>
              {children.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.display_name}
                </option>
              ))}
            </select>
          </>
        )}
        <ThemeToggle />
      </header>
      <main id="main" className="main" tabIndex={-1}>
        {pages[current]}
      </main>
      <nav className="bottomnav" aria-label="Điều hướng nhanh">
        {nav
          .filter((n) => mobileMain.includes(n.path))
          .map((n) => (
            <a key={n.path} href={`#${n.path}`} aria-current={current === n.path ? "page" : undefined} onClick={() => setMoreOpen(false)}>
              <Icon name={n.icon} />
              {n.label === "Yêu cầu của con" ? "Yêu cầu" : n.label}
              {n.badge ? <span className="nav-badge">{n.badge}</span> : null}
            </a>
          ))}
        <button aria-expanded={moreOpen} aria-current={!mobileMain.includes(current) ? "page" : undefined} onClick={() => setMoreOpen((v) => !v)}>
          <Icon name="more" />
          Thêm
        </button>
      </nav>
      {moreOpen && (
        <div className="more-sheet" role="menu" aria-label="Các mục khác">
          {nav
            .filter((n) => !mobileMain.includes(n.path))
            .map((n) => (
              <a key={n.path} role="menuitem" href={`#${n.path}`} onClick={() => setMoreOpen(false)}>
                <Icon name={n.icon} size={20} /> {n.label}
              </a>
            ))}
          <a role="menuitem" href="#/" onClick={(e) => { e.preventDefault(); logout(); }}>
            <Icon name="logout" size={20} /> Đăng xuất
          </a>
        </div>
      )}
    </div>
  );
}

function Brand() {
  return (
    <>
      <svg width="28" height="28" viewBox="0 0 64 64" aria-hidden>
        <circle cx="32" cy="32" r="28" fill="var(--color-sun)" />
        <circle cx="24" cy="28" r="4" fill="#1F2A2E" />
        <circle cx="40" cy="28" r="4" fill="#1F2A2E" />
        <path d="M22 38 Q32 46 42 38" stroke="#1F2A2E" strokeWidth="4" fill="none" strokeLinecap="round" />
      </svg>
      OGK <small>Bạn đồng hành</small>
    </>
  );
}
