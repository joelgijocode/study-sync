import { CalendarClock, BookOpen, Repeat2, Target, Armchair } from "lucide-react";
import { cn } from "@/lib/utils";
import { scoreTone, slotLabel, type Slot } from "@/lib/format";

export type ComponentScore = { name: string; label: string; score: number; weight: number; explanation: string };

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  schedule: CalendarClock,
  complementarity: Repeat2,
  shared_courses: BookOpen,
  goals: Target,
  preferences: Armchair,
};

export function ScorePill({ percent, className }: { percent: number; className?: string }) {
  const tone = scoreTone(percent);
  return (
    <span
      className={cn(
        "inline-flex h-6 items-center rounded-[var(--radius-control)] px-2 text-sm font-semibold tabular-nums",
        tone === "high" && "bg-accent-soft text-accent-fg",
        tone === "mid" && "bg-subtle text-fg",
        tone === "low" && "bg-subtle text-fg-subtle",
        className,
      )}
      aria-label={`${percent}% compatible`}
    >
      {percent}%
    </span>
  );
}

/** One horizontal bar segmented by each component's weighted contribution. */
export function ContributionBar({ components, className }: { components: ComponentScore[]; className?: string }) {
  const shades = ["bg-accent", "bg-indigo-400", "bg-indigo-300", "bg-indigo-200", "bg-indigo-100"];
  return (
    <div className={cn("flex h-1.5 w-full overflow-hidden rounded-full bg-subtle", className)} aria-hidden>
      {components.map((c, i) => (
        <div key={c.name} className={shades[i % shades.length]} style={{ width: `${c.score * c.weight * 100}%` }} />
      ))}
    </div>
  );
}

export function ScoreBreakdown({ components }: { components: ComponentScore[] }) {
  return (
    <ul className="divide-y divide-border">
      {components.map((c) => {
        const Icon = ICONS[c.name] ?? Target;
        const pct = Math.round(c.score * 100);
        return (
          <li key={c.name} className="flex gap-3 py-3.5 first:pt-0 last:pb-0">
            <Icon className="mt-0.5 size-4 shrink-0 text-fg-subtle" />
            <div className="min-w-0 flex-1">
              <div className="flex items-baseline justify-between gap-3">
                <p className="text-sm font-medium">{c.label}</p>
                <p className="text-xs tabular-nums text-fg-subtle">
                  <span className="font-medium text-fg">{pct}</span>/100 · weight {Math.round(c.weight * 100)}%
                </p>
              </div>
              <div className="mt-1.5 h-1 w-full overflow-hidden rounded-full bg-subtle" aria-hidden>
                <div className="h-full rounded-full bg-accent" style={{ width: `${pct}%` }} />
              </div>
              <p className="mt-1.5 text-sm text-fg-muted">{c.explanation}</p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

export function SlotChips({ slots, max = 4 }: { slots: Slot[]; max?: number }) {
  if (!slots.length) return <p className="text-sm text-fg-subtle">No shared hour-long blocks yet.</p>;
  return (
    <div className="flex flex-wrap gap-1.5">
      {slots.slice(0, max).map((s) => (
        <span key={`${s.weekday}-${s.start_min}`} className="rounded-[4px] border border-border bg-subtle px-1.5 py-0.5 text-xs tabular-nums text-fg-muted">
          {slotLabel(s)}
        </span>
      ))}
      {slots.length > max && <span className="px-1 py-0.5 text-xs text-fg-subtle">+{slots.length - max} more</span>}
    </div>
  );
}
