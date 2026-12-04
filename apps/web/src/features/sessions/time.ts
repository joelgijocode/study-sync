import type { Slot } from "@/lib/format";

/** Next start time (local) for a weekly slot, Monday = 0. Skips slots starting within `leadMinutes`. */
export function nextOccurrence(slot: Slot, now: Date = new Date(), leadMinutes = 60): Date {
  const jsDay = (slot.weekday + 1) % 7; // JS: Sunday = 0
  const d = new Date(now);
  d.setHours(Math.floor(slot.start_min / 60), slot.start_min % 60, 0, 0);
  d.setDate(d.getDate() + ((jsDay - d.getDay() + 7) % 7));
  if (d.getTime() - now.getTime() < leadMinutes * 60_000) d.setDate(d.getDate() + 7);
  return d;
}

/** Up to `n` suggested sessions from shared slots, soonest first, capped at 2 hours each. */
export function suggestTimes(slots: Slot[], now: Date = new Date(), n = 3): { start: Date; end: Date }[] {
  return slots
    .filter((s) => s.end_min - s.start_min >= 30)
    .map((s) => {
      const start = nextOccurrence(s, now);
      const end = new Date(start.getTime() + Math.min(120, s.end_min - s.start_min) * 60_000);
      return { start, end };
    })
    .sort((a, b) => a.start.getTime() - b.start.getTime())
    .slice(0, n);
}

/** Value for <input type="datetime-local"> in local time. */
export function toLocalInput(d: Date): string {
  const p = (x: number) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}

export function sessionWhen(startIso: string, endIso: string): string {
  const s = new Date(startIso);
  const e = new Date(endIso);
  const day = s.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });
  const t = (d: Date) => d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" }).replace(":00", "");
  return `${day} · ${t(s)}–${t(e)}`;
}

/** First suggested time, or tomorrow at the next whole hour for one hour. */
export function defaultTimes(slots: Slot[], now: Date = new Date()): { start: Date; end: Date } {
  const first = suggestTimes(slots, now, 1)[0];
  if (first) return first;
  const start = new Date(now.getTime() + 24 * 3600_000);
  start.setMinutes(0, 0, 0);
  return { start, end: new Date(start.getTime() + 3600_000) };
}
