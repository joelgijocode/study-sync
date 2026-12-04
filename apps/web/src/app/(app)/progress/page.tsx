"use client";

import Link from "next/link";
import { BarChart3, EyeOff } from "lucide-react";
import { PageHeader } from "@/components/app/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, Skeleton } from "@/components/ui/primitives";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { WeeklyHoursChart } from "@/features/analytics/weekly-chart";
import { useAnalytics } from "@/lib/api/hooks";
import { hours } from "@/lib/format";

export default function ProgressPage() {
  const { data, isLoading, isError, error, refetch } = useAnalytics();
  if (isError) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  const rate = data?.attendance_rate;
  return (
    <>
      <PageHeader title="Progress" description="Your study activity. Only you can see this page." />
      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Tile label="Hours studied" value={data ? String(data.hours_studied) : undefined} sub={data && `${data.sessions_attended} sessions checked in`} />
        <Tile label="Show-up rate" value={data ? (rate == null ? "—" : `${Math.round(rate * 100)}%`) : undefined}
          sub={data && (rate == null ? "After your first finished session" : `${Math.round(rate * data.sessions_scheduled)} of ${data.sessions_scheduled} you RSVP'd to`)} />
        <Tile label="Tasks done" value={data ? String(data.tasks_done) : undefined} sub={data && `${data.tasks_open} still open`} />
        <Tile label="Study network" value={data ? String(data.study_partners + data.groups) : undefined}
          sub={data && `${data.study_partners} ${data.study_partners === 1 ? "partner" : "partners"} · ${data.groups} ${data.groups === 1 ? "group" : "groups"}`} />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <CardHeader title="Hours per week" description="Sessions you checked in to, last 8 weeks." />
          <div className="p-5">
            {isLoading ? <Skeleton className="h-44" /> : data!.sessions_attended === 0 ? (
              <EmptyState icon={BarChart3} title="No sessions yet" description="Check in at a group session and your study time shows up here."
                action={<Button asChild size="sm" variant="secondary"><Link href="/groups">Go to groups</Link></Button>} className="py-6" />
            ) : <WeeklyHoursChart weeks={data!.weekly} />}
          </div>
        </Card>

        <Card>
          <CardHeader title="Confidence by course" description="From your topic self-ratings (1–5)." />
          <div className="space-y-5 p-5">
            {isLoading ? <Skeleton className="h-24" /> : data!.courses.map((c) => (
              <div key={c.course_code}>
                <div className="flex items-baseline justify-between text-sm">
                  <span className="font-medium">{c.course_code}</span>
                  <span className="tabular-nums text-fg-muted">{c.average_level == null ? "Not rated" : `${c.average_level.toFixed(1)} / 5`}</span>
                </div>
                <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-subtle">
                  <div className="h-full rounded-full bg-accent" style={{ width: `${((c.average_level ?? 0) / 5) * 100}%` }} />
                </div>
                <p className="mt-1 text-xs text-fg-subtle">
                  {c.rated_topics} of {c.total_topics} topics rated · {c.strong_topics} strong · {c.weak_topics} to work on
                </p>
              </div>
            ))}
            {data && (
              <p className="border-t border-border pt-4 text-xs text-fg-subtle">
                You&apos;re free {hours(data.weekly_free_minutes)} a week. More overlap with classmates means better matches.{" "}
                <Link href="/settings" className="text-accent hover:underline">Update ratings or availability</Link>
              </p>
            )}
          </div>
        </Card>
      </div>
      <p className="mt-6 flex items-center gap-1.5 text-xs text-fg-subtle">
        <EyeOff className="size-3.5" />Your show-up rate quietly improves who you&apos;re matched with. Classmates never see it.
      </p>
    </>
  );
}

function Tile({ label, value, sub }: { label: string; value?: string; sub?: string | false | null }) {
  return (
    <Card className="px-4 py-3 sm:px-5 sm:py-4">
      <p className="text-xs text-fg-subtle">{label}</p>
      {value === undefined ? <Skeleton className="mt-2 h-7 w-14" /> : <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>}
      {sub && <p className="mt-0.5 text-xs text-fg-subtle">{sub}</p>}
    </Card>
  );
}
