import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { StudioProvider } from "./lib/store";
import "./styles/theme.css";

class CrashBoundary extends React.Component<{ children: React.ReactNode }, { err: string | null }> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { err: null };
  }
  static getDerivedStateFromError(e: Error) {
    return { err: e?.message || "Lỗi hiển thị." };
  }
  render() {
    if (this.state.err) {
      return (
        <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: 24 }}>
          <div className="bento-card stack" style={{ maxWidth: 420 }}>
            <h2>Đã xảy ra sự cố</h2>
            <p className="muted">{this.state.err}</p>
            <button type="button" className="btn btn-indigo" onClick={() => window.location.reload()}>
              Tải lại trang
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <CrashBoundary>
      <StudioProvider>
        <App />
      </StudioProvider>
    </CrashBoundary>
  </React.StrictMode>
);
