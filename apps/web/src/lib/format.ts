export const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] as const;
export const WEEKDAYS_LONG = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"] as const;

export type Slot = { weekday: number; start_min: number; end_min: number };

export function clock(minute: number): string {
  const h = Math.floor(minute / 60) % 24;
  const m = minute % 60;
  const suffix = h < 12 ? "am" : "pm";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return m === 0 ? `${h12}${suffix}` : `${h12}:${String(m).padStart(2, "0")}${suffix}`;
}

export function slotLabel(s: Slot): string {
  return `${WEEKDAYS[s.weekday]} ${clock(s.start_min)}–${clock(s.end_min)}`;
}

export function hours(minutes: number): string {
  const h = Math.round((minutes / 60) * 10) / 10;
  return `${h} ${h === 1 ? "hr" : "hrs"}`;
}

export const GOAL_LABELS = { pass: "Pass", solid: "Solid understanding", mastery: "Mastery" } as const;
export const YEAR_LABELS = {
  freshman: "Freshman", sophomore: "Sophomore", junior: "Junior", senior: "Senior", graduate: "Graduate",
} as const;
export const ENV_LABELS = {
  quiet_library: "Quiet library",
  group_study_room: "Group study room",
  cafe: "Café",
  online: "Online",
  campus_lounge: "Campus lounge",
} as const;
export const GROUP_PREF_LABELS = {
  partner: "One study partner",
  group: "A study group",
  either: "Either works",
} as const;

export function relativeTime(iso: string): string {
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 7 * 86400) return `${Math.floor(diff / 86400)}d ago`;
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function scoreTone(percent: number): "high" | "mid" | "low" {
  if (percent >= 70) return "high";
  if (percent >= 50) return "mid";
  return "low";
}
