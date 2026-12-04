"use client";

import * as React from "react";
import type { Analytics } from "@/lib/api/hooks";
import { cn } from "@/lib/utils";

/** Single-series bar chart: study hours per week. Bars round only at the top and sit on the baseline. */
export function WeeklyHoursChart({ weeks }: { weeks: Analytics["weekly"] }) {
  const [hover, setHover] = React.useState<number | null>(null);
  const max = Math.max(2, ...weeks.map((w) => w.hours));
  const top = Math.ceil(max);
  const label = (iso: string) => new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });

  return (
    <figure>
      <div className="relative h-44 pl-8">
        {[top, top / 2, 0].map((v) => (
          <div key={v} className="absolute inset-x-0 flex translate-y-1/2 items-center gap-2" style={{ bottom: `${(v / top) * 100}%` }}>
            <span className="w-6 -translate-y-px text-right text-[10px] tabular-nums text-fg-subtle">{Number.isInteger(v) ? v : v.toFixed(1)}</span>
            <span className={cn("h-px flex-1", v === 0 ? "bg-border" : "bg-border/50")} />
          </div>
        ))}
        <div className="absolute inset-y-0 left-8 right-0 flex items-end gap-[2px]">
          {weeks.map((w, i) => (
            <div key={w.week_start} className="relative flex h-full flex-1 items-end justify-center"
              onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}
              onFocus={() => setHover(i)} onBlur={() => setHover(null)} tabIndex={0}
              aria-label={`Week of ${label(w.week_start)}: ${w.hours} hours, ${w.sessions} sessions`}>
              <div className={cn("w-full max-w-9 rounded-t-[4px] bg-accent transition-opacity", hover !== null && hover !== i && "opacity-50")}
                style={{ height: `${(w.hours / top) * 100}%`, minHeight: w.hours > 0 ? 2 : 0 }} />
              {hover === i && (
                <div className="pointer-events-none absolute bottom-full z-10 mb-1 whitespace-nowrap rounded-[var(--radius-control)] border border-border bg-surface px-2 py-1 text-xs shadow-sm">
                  <p className="font-medium">Week of {label(w.week_start)}</p>
                  <p className="tabular-nums text-fg-muted">{w.hours} hrs · {w.sessions} {w.sessions === 1 ? "session" : "sessions"}</p>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
      <div className="mt-1.5 flex gap-[2px] pl-8">
        {weeks.map((w, i) => (
          <span key={w.week_start} className="flex-1 text-center text-[10px] text-fg-subtle">
            {i % 2 === weeks.length % 2 ? label(w.week_start) : ""}
          </span>
        ))}
      </div>
      <figcaption className="sr-only">Hours studied in checked-in sessions per week, last 8 weeks.</figcaption>
      <table className="sr-only">
        <thead><tr><th>Week of</th><th>Hours</th><th>Sessions</th></tr></thead>
        <tbody>{weeks.map((w) => <tr key={w.week_start}><td>{label(w.week_start)}</td><td>{w.hours}</td><td>{w.sessions}</td></tr>)}</tbody>
      </table>
    </figure>
  );
}
