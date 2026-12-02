"use client";

import * as React from "react";
import { WEEKDAYS, clock, hours, type Slot } from "@/lib/format";
import { cn } from "@/lib/utils";

const START = 7 * 60; // 7:00 am
const END = 23 * 60; // 11:00 pm
const STEP = 30;
const ROWS = (END - START) / STEP;

const key = (day: number, row: number) => `${day}:${row}`;

export function slotsToCells(slots: Slot[]): Set<string> {
  const cells = new Set<string>();
  for (const s of slots) {
    for (let row = 0; row < ROWS; row++) {
      const t = START + row * STEP;
      if (t >= s.start_min && t + STEP <= s.end_min) cells.add(key(s.weekday, row));
    }
  }
  return cells;
}

export function cellsToSlots(cells: Set<string>): Slot[] {
  const slots: Slot[] = [];
  for (let day = 0; day < 7; day++) {
    let runStart: number | null = null;
    for (let row = 0; row <= ROWS; row++) {
      const on = row < ROWS && cells.has(key(day, row));
      if (on && runStart === null) runStart = row;
      if (!on && runStart !== null) {
        slots.push({ weekday: day, start_min: START + runStart * STEP, end_min: START + row * STEP });
        runStart = null;
      }
    }
  }
  return slots;
}

/** Drag to paint weekly free time. Times are local to the university (Pacific for UW). */
export function AvailabilityGrid({ value, onChange }: { value: Slot[]; onChange: (slots: Slot[]) => void }) {
  const [cells, setCells] = React.useState(() => slotsToCells(value));
  const painting = React.useRef<null | boolean>(null);
  const cellsRef = React.useRef(cells);
  React.useEffect(() => {
    cellsRef.current = cells;
  }, [cells]);

  React.useEffect(() => {
    const stop = () => {
      if (painting.current !== null) {
        painting.current = null;
        // let the last pointerenter's state update land before reporting
        requestAnimationFrame(() => onChange(cellsToSlots(cellsRef.current)));
      }
    };
    window.addEventListener("pointerup", stop);
    window.addEventListener("pointercancel", stop);
    return () => {
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
    };
  }, [onChange]);

  function apply(k: string, on: boolean) {
    setCells((prev) => {
      if (prev.has(k) === on) return prev;
      const next = new Set(prev);
      if (on) next.add(k); else next.delete(k);
      return next;
    });
  }

  function onDown(e: React.PointerEvent, k: string) {
    e.preventDefault();
    (e.target as HTMLElement).releasePointerCapture?.(e.pointerId);
    painting.current = !cells.has(k);
    apply(k, painting.current);
  }

  function toggleKey(e: React.KeyboardEvent, k: string) {
    if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      const next = new Set(cells);
      if (next.has(k)) next.delete(k); else next.add(k);
      setCells(next);
      onChange(cellsToSlots(next));
    }
  }

  const total = cells.size * STEP;

  return (
    <div>
      <div className="overflow-x-auto rounded-[var(--radius-card)] border border-border bg-surface">
        <div className="grid min-w-[560px] select-none grid-cols-[52px_repeat(7,1fr)]" style={{ touchAction: "none" }}>
          <div className="border-b border-border" />
          {WEEKDAYS.map((d) => (
            <div key={d} className="border-b border-l border-border py-2 text-center text-xs font-medium text-fg-muted">{d}</div>
          ))}
          {Array.from({ length: ROWS }, (_, row) => {
            const t = START + row * STEP;
            const onHour = t % 60 === 0;
            return (
              <React.Fragment key={row}>
                <div className="relative pr-2 text-right text-[10px] tabular-nums text-fg-faint" style={{ height: 14 }}>
                  {onHour && <span className="absolute -top-1.5 right-2">{clock(t)}</span>}
                </div>
                {WEEKDAYS.map((d, day) => {
                  const k = key(day, row);
                  const on = cells.has(k);
                  return (
                    <div
                      key={k}
                      role="checkbox"
                      aria-checked={on}
                      aria-label={`${d} ${clock(t)}`}
                      tabIndex={row === 0 && day === 0 ? 0 : -1}
                      onKeyDown={(e) => toggleKey(e, k)}
                      onPointerDown={(e) => onDown(e, k)}
                      onPointerEnter={() => painting.current !== null && apply(k, painting.current)}
                      className={cn(
                        "cursor-pointer border-l border-border",
                        onHour ? "border-t border-t-border" : "border-t border-t-border/40",
                        on ? "bg-accent/80 hover:bg-accent" : "hover:bg-accent-soft",
                      )}
                      style={{ height: 14 }}
                    />
                  );
                })}
              </React.Fragment>
            );
          })}
        </div>
      </div>
      <div className="mt-2 flex items-center justify-between text-xs text-fg-subtle">
        <span>Drag to mark when you&apos;re free. Times are Pacific (UW local time).</span>
        <span className="tabular-nums">{total > 0 ? `${hours(total)} per week` : "Nothing selected"}</span>
      </div>
      {cells.size > 0 && (
        <button
          type="button"
          className="mt-1 cursor-pointer text-xs text-fg-subtle underline-offset-2 hover:text-fg hover:underline"
          onClick={() => { const empty = new Set<string>(); setCells(empty); onChange([]); }}
        >
          Clear all
        </button>
      )}
    </div>
  );
}
