export interface AccountView {
  id: number;
  email: string;
  full_name: string;
  role: "parent" | "admin";
  totp_active: boolean;
  pause_until: string | null;
}

export interface SessionView {
  authenticated: boolean;
  csrf_token: string;
  role: "parent" | "admin" | "child-view" | null;
  kid_id: number | null;
  account: AccountView | null;
}

export interface DeviceView {
  id: string;
  label: string;
  online: boolean;
  ws_live: boolean;
  status: string;
  acked_policy_ver: number;
  used_today_sec: number;
  remaining_sec: number;
  pending_wipe: boolean;
  last_seen: string | null;
}

export interface KidView {
  id: number;
  nickname: string;
  birth_year: number | null;
  badge: string;
  policy_version: number;
  quota_today_min: number;
  used_today_min: number;
  open_requests: number;
  claimed_quests: number;
  devices: DeviceView[];
}

export interface MetaView {
  consent_text: string;
  consent_version: string;
  categories: Record<string, string>;
  schedule_presets: Record<string, { label: string; matrix: string[] }>;
  nt6_safe_domains: string[];
  nt6_hotlines: { number: string; label: string }[];
  wipe_phrase: string;
}

export interface AppRule {
  name: string;
  sha256: string | null;
  group: string | null;
  reason: string;
}

export interface PolicyConfig {
  quota: { weekday_min: number; weekend_min: number };
  schedule: string[];
  app_groups: Record<string, { budget_min: number | null }>;
  apps: { block: AppRule[]; allow: AppRule[]; assign: AppRule[] };
  web: {
    categories: Record<string, string>;
    allow: string[];
    block: string[];
    safesearch: boolean;
    school_portals: string[];
    path_block: string[];
  };
  offline: { expiry_days: number; mode: "fail_closed_limited" | "fail_open" };
  eye_break: { enabled: boolean; interval_min: number };
}

export interface PolicyEnvelopeView {
  version: number;
  signature_preview: string;
  public_key: string;
  config: PolicyConfig;
  nt6_safe_domains: string[];
  devices: { id: string; label: string; online: boolean; acked_policy_ver: number }[];
}

export interface KidRequestView {
  id: number;
  kid_id: number;
  kid_name: string;
  kind: "more_time" | "wrong_block";
  minutes: number;
  subject: string;
  reason: string;
  status: "pending" | "approved" | "rejected";
  reply_text: string;
  created_at: string;
  decided_at: string | null;
}

export interface QuestView {
  id: number;
  kid_id: number;
  kid_name: string;
  title: string;
  bonus_minutes: number;
  status: "open" | "claimed" | "rewarded" | "declined";
  created_at: string;
}

export interface AnalyticsView {
  days: number;
  today: string;
  today_minutes: number;
  daily: { day: string; minutes: number }[];
  weekly: { week_start: string; minutes: number }[];
  top_apps: { subject: string; minutes: number; count: number }[];
  top_domains: { subject: string; minutes: number; count: number }[];
  blocked: { apps: number; domains: number; total: number; top: { subject: string; type: string; count: number }[] };
  requests: KidRequestView[];
}

export interface LedgerItem {
  id: number;
  ts: string;
  actor_kind: string;
  ip: string;
  event_code: string;
  label: string;
  kid_id: number | null;
  kid_name: string;
  subject_ref: string;
  after_json: string | null;
  hash_short: string;
}

export interface OpsMetricsView {
  accounts_total: number;
  kids_total: number;
  devices_active: number;
  devices_online_ws: number;
  events_count: number;
  ledger_count: number;
  retention_days: number;
  policy_public_key: string;
}
