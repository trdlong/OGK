// Điểm vào dashboard. Phông chữ đóng gói sẵn qua @fontsource (không tải từ mạng — C3).
import "@fontsource/be-vietnam-pro/vietnamese-400.css";
import "@fontsource/be-vietnam-pro/vietnamese-500.css";
import "@fontsource/be-vietnam-pro/vietnamese-700.css";
import "@fontsource/be-vietnam-pro/latin-400.css";
import "@fontsource/be-vietnam-pro/latin-500.css";
import "@fontsource/be-vietnam-pro/latin-700.css";
import "@fontsource/nunito/vietnamese-700.css";
import "@fontsource/nunito/vietnamese-800.css";
import "@fontsource/nunito/latin-700.css";
import "@fontsource/nunito/latin-800.css";
import "./styles/tokens.css";
import "./styles/app.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";

try {
  const t = localStorage.getItem("ogk.theme");
  if (t === "dark" || t === "light") document.documentElement.dataset.theme = t;
} catch {
  /* bỏ qua */
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
