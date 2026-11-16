// Hook đọc/sửa/lưu chính sách của trẻ đang chọn. Sau khi lưu: báo "Đã lưu — sẽ áp dụng trên máy của
// con trong vòng 1 phút", rồi theo dõi đến khi thiết bị xác nhận đã nhận phiên bản mới (F4.2, mục 8.2).
import { useCallback, useEffect, useRef, useState } from "react";
import { api, PolicySettings } from "./api";
import { useToast } from "./components/ui";
import { useApp } from "./state";

type PolicyResp = { version: number; settings: PolicySettings; devices: { id: string; name: string; policy_version_ack: number }[]; safe_domains: string[] };

export function usePolicy() {
  const { childId, refreshChildren } = useApp();
  const toast = useToast();
  const [data, setData] = useState<PolicyResp | null>(null);
  const [draft, setDraft] = useState<PolicySettings | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [ackPending, setAckPending] = useState(false);
  const poll = useRef<number | null>(null);

  const load = useCallback(async () => {
    if (!childId) return;
    setError(null);
    try {
      const r = await api<PolicyResp>(`/children/${childId}/policy`);
      setData(r);
      setDraft(structuredClone(r.settings));
    } catch (e: any) {
      setError(e.message);
    }
  }, [childId]);

  useEffect(() => {
    setData(null);
    setDraft(null);
    load();
    return () => {
      if (poll.current) window.clearInterval(poll.current);
    };
  }, [load]);

  const dirty = !!data && !!draft && JSON.stringify(data.settings) !== JSON.stringify(draft);

  const save = async (next?: PolicySettings) => {
    const body = next ?? draft;
    if (!childId || !body) return;
    setSaving(true);
    try {
      const r = await api<{ version: number; message: string }>(`/children/${childId}/policy`, { method: "PUT", body });
      toast(r.message, "ok");
      await load();
      refreshChildren();
      if (data?.devices.length) {
        setAckPending(true);
        const started = Date.now();
        if (poll.current) window.clearInterval(poll.current);
        poll.current = window.setInterval(async () => {
          try {
            const p = await api<PolicyResp>(`/children/${childId}/policy`);
            const done = p.devices.length > 0 && p.devices.every((d) => d.policy_version_ack >= r.version);
            if (done || Date.now() - started > 120000) {
              window.clearInterval(poll.current!);
              setAckPending(false);
              setData(p);
              if (done) toast("Máy của con đã nhận luật mới.", "ok");
            }
          } catch {
            /* thử lại lần sau */
          }
        }, 3000);
      }
    } catch (e: any) {
      toast(e.message, "error");
    } finally {
      setSaving(false);
    }
  };

  return { data, draft, setDraft, error, reload: load, save, saving, dirty, ackPending, reset: () => data && setDraft(structuredClone(data.settings)) };
}
