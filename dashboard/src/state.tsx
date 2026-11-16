// Trạng thái dùng chung: người dùng đang đăng nhập, danh sách trẻ, trẻ đang chọn, dữ liệu tĩnh (meta).
import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { api, Child, Meta, setCsrf } from "./api";

export type Me = {
  role: string | null;
  child_id: number | null;
  parent: { id: number; email: string; display_name: string; totp_enabled: boolean; pause_until: string | null } | null;
};

type Ctx = {
  me: Me | null;
  loadingMe: boolean;
  setMe: (m: Me | null) => void;
  refreshMe: () => Promise<void>;
  children: Child[];
  refreshChildren: () => Promise<void>;
  childrenError: string | null;
  childrenLoaded: boolean;
  childId: number | null;
  setChildId: (id: number) => void;
  meta: Meta | null;
};

const AppCtx = createContext<Ctx>(null as any);

function readStoredChild(): number | null {
  try {
    const v = localStorage.getItem("ogk.child");
    return v ? Number(v) : null;
  } catch {
    return null;
  }
}

export function AppProvider({ children: kids }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loadingMe, setLoadingMe] = useState(true);
  const [children, setChildren] = useState<Child[]>([]);
  const [childrenError, setChildrenError] = useState<string | null>(null);
  const [childrenLoaded, setChildrenLoaded] = useState(false);
  const [childId, setChildIdState] = useState<number | null>(readStoredChild);
  const [meta, setMeta] = useState<Meta | null>(null);

  const refreshMe = useCallback(async () => {
    try {
      const r = await api<any>("/auth/me");
      setCsrf(r.csrf_token);
      setMe(r.authenticated ? r : null);
    } catch {
      setMe(null);
    } finally {
      setLoadingMe(false);
    }
  }, []);

  const refreshChildren = useCallback(async () => {
    try {
      const r = await api<{ items: Child[] }>("/children");
      setChildren(r.items);
      setChildrenError(null);
      setChildrenLoaded(true);
      setChildIdState((cur) => (cur && r.items.some((c) => c.id === cur) ? cur : r.items[0]?.id ?? null));
    } catch (e: any) {
      setChildrenError(e.message);
    }
  }, []);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  useEffect(() => {
    if (me?.role === "parent" || me?.role === "admin") {
      refreshChildren();
      api<Meta>("/meta").then(setMeta).catch(() => {});
      const t = setInterval(refreshChildren, 15000);
      return () => clearInterval(t);
    }
  }, [me, refreshChildren]);

  const setChildId = (id: number) => {
    setChildIdState(id);
    try {
      localStorage.setItem("ogk.child", String(id));
    } catch {
      /* trình duyệt chặn lưu trữ: bỏ qua */
    }
  };

  return (
    <AppCtx.Provider value={{ me, loadingMe, setMe, refreshMe, children, refreshChildren, childrenError, childrenLoaded, childId, setChildId, meta }}>
      {kids}
    </AppCtx.Provider>
  );
}

export const useApp = () => useContext(AppCtx);

export function useCurrentChild(): Child | null {
  const { children, childId } = useApp();
  return children.find((c) => c.id === childId) ?? null;
}
