import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { req, setCsrf } from "./http";
import type { AccountView, KidView, MetaView, SessionView } from "./models";

export interface RouteLoc {
  path: string;
  query: URLSearchParams;
}

export function readHash(): RouteLoc {
  const raw = window.location.hash.replace(/^#/, "") || "/";
  const [p, qs = ""] = raw.split("?");
  return { path: p.startsWith("/") ? p : "/" + p, query: new URLSearchParams(qs) };
}

export function go(to: string) {
  window.location.hash = "#" + (to.startsWith("/") ? to : "/" + to);
}

interface ToastNote {
  id: number;
  text: string;
  kind: "info" | "ok" | "err";
}

interface StudioState {
  route: RouteLoc;
  booting: boolean;
  session: SessionView | null;
  account: AccountView | null;
  kids: KidView[];
  kidsReady: boolean;
  activeKidId: number | null;
  activeKid: KidView | null;
  pickKid: (id: number) => void;
  meta: MetaView | null;
  liveStream: boolean;
  signalTick: number;
  theme: "light" | "dark";
  flipTheme: () => void;
  reloadSession: () => Promise<SessionView | null>;
  reloadKids: () => Promise<void>;
  signOut: () => Promise<void>;
  notify: (text: string, kind?: "info" | "ok" | "err") => void;
}

const Ctx = createContext<StudioState | null>(null);
const KEY_KID = "ogk_v3_kid";
const KEY_THEME = "ogk_v3_theme";

function defaultTheme(): "light" | "dark" {
  try {
    const v = localStorage.getItem(KEY_THEME);
    if (v === "dark" || v === "light") return v;
  } catch {
    /* ignore */
  }
  return "light";
}

export function StudioProvider({ children }: { children: React.ReactNode }) {
  const [route, setRoute] = useState<RouteLoc>(readHash);
  const [booting, setBooting] = useState(true);
  const [session, setSession] = useState<SessionView | null>(null);
  const [kids, setKids] = useState<KidView[]>([]);
  const [kidsReady, setKidsReady] = useState(false);
  const [activeKidId, setActiveKidId] = useState<number | null>(() => {
    try {
      const s = localStorage.getItem(KEY_KID);
      return s ? Number(s) : null;
    } catch {
      return null;
    }
  });
  const [meta, setMeta] = useState<MetaView | null>(null);
  const [liveStream, setLiveStream] = useState(false);
  const [signalTick, setSignalTick] = useState(0);
  const [theme, setTheme] = useState<"light" | "dark">(defaultTheme);
  const [toasts, setToasts] = useState<ToastNote[]>([]);
  const seq = useRef(1);

  useEffect(() => {
    const onHash = () => setRoute(readHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(KEY_THEME, theme);
    } catch {
      /* ignore */
    }
  }, [theme]);

  const flipTheme = useCallback(() => setTheme((t) => (t === "light" ? "dark" : "light")), []);

  const notify = useCallback((text: string, kind: "info" | "ok" | "err" = "info") => {
    const id = seq.current++;
    setToasts((prev) => [...prev.slice(-3), { id, text, kind }]);
    window.setTimeout(() => setToasts((prev) => prev.filter((x) => x.id !== id)), 4000);
  }, []);

  const pickKid = useCallback((id: number) => {
    setActiveKidId(id);
    try {
      localStorage.setItem(KEY_KID, String(id));
    } catch {
      /* ignore */
    }
  }, []);

  const reloadKids = useCallback(async () => {
    try {
      const res = await req<{ items: KidView[] }>("/family/kids");
      setKids(res.items);
      setKidsReady(true);
      setActiveKidId((cur) => {
        if (res.items.length === 0) return null;
        if (cur && res.items.some((k) => k.id === cur)) return cur;
        const first = res.items[0].id;
        try {
          localStorage.setItem(KEY_KID, String(first));
        } catch {
          /* ignore */
        }
        return first;
      });
    } catch {
      setKidsReady(true);
    }
  }, []);

  const reloadSession = useCallback(async () => {
    try {
      const s = await req<SessionView>("/auth/session");
      setCsrf(s.csrf_token || "");
      setSession(s);
      const onKidRoute = readHash().path === "/kid" || readHash().path.startsWith("/kid/");
      if (s.authenticated && s.role === "parent" && !onKidRoute) {
        const [, m] = await Promise.all([reloadKids(), req<MetaView>("/family/meta").catch(() => null)]);
        if (m) setMeta(m);
      } else if (s.authenticated && s.role === "admin") {
        const m = await req<MetaView>("/family/meta").catch(() => null);
        if (m) setMeta(m);
        setKids([]);
      } else {
        setKids([]);
        setKidsReady(false);
      }
      return s;
    } catch {
      setSession({ authenticated: false, csrf_token: "", role: null, kid_id: null, account: null });
      return null;
    } finally {
      setBooting(false);
    }
  }, [reloadKids]);

  useEffect(() => {
    const cur = readHash();
    if (cur.path === "/kid" && cur.query.has("code")) {
      setBooting(false);
      return;
    }
    void reloadSession();
  }, [reloadSession]);

  // Live SSE stream for parent workspaces (never on /kid preview tab!)
  useEffect(() => {
    const onKidRoute = route.path === "/kid" || route.path.startsWith("/kid/");
    if (!session?.authenticated || session.role !== "parent" || onKidRoute) {
      setLiveStream(false);
      return;
    }
    let closed = false;
    let es: EventSource | null = null;
    try {
      es = new EventSource("/api/v2/family/stream", { withCredentials: true });
      es.addEventListener("connected", () => !closed && setLiveStream(true));
      const bump = () => {
        if (closed) return;
        setSignalTick(Date.now());
        void reloadKids();
      };
      ["family_changed", "policy_updated", "dialogue_changed", "heartbeat", "device_presence", "pause_changed"].forEach(
        (ev) => es?.addEventListener(ev, bump)
      );
      es.onerror = () => !closed && setLiveStream(false);
    } catch {
      setLiveStream(false);
    }
    const fallback = window.setInterval(() => {
      if (document.visibilityState === "visible") void reloadKids();
    }, 25000);
    return () => {
      closed = true;
      es?.close();
      window.clearInterval(fallback);
    };
  }, [session?.authenticated, session?.role, route.path, reloadKids]);

  const signOut = useCallback(async () => {
    try {
      await req("/auth/logout", { method: "POST" });
    } catch {
      /* ignore */
    }
    setCsrf("");
    setSession({ authenticated: false, csrf_token: "", role: null, kid_id: null, account: null });
    setKids([]);
    setKidsReady(false);
    setActiveKidId(null);
    setLiveStream(false);
    try {
      localStorage.removeItem(KEY_KID);
    } catch {
      /* ignore */
    }
  }, []);

  const activeKid = useMemo(
    () => kids.find((k) => k.id === activeKidId) || kids[0] || null,
    [kids, activeKidId]
  );

  return (
    <Ctx.Provider
      value={{
        route,
        booting,
        session,
        account: session?.account || null,
        kids,
        kidsReady,
        activeKidId: activeKid?.id ?? null,
        activeKid,
        pickKid,
        meta,
        liveStream,
        signalTick,
        theme,
        flipTheme,
        reloadSession,
        reloadKids,
        signOut,
        notify,
      }}
    >
      {children}
      <div className="toast-tray" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast-msg ${t.kind}`}>
            {t.text}
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}

export function useStudio(): StudioState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useStudio outside StudioProvider");
  return v;
}
