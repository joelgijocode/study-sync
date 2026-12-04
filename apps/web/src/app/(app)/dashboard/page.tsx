"use client";

import Link from "next/link";
import { ArrowRight, Compass, Inbox, Users } from "lucide-react";
import { PageHeader } from "@/components/app/page-header";
import { Button } from "@/components/ui/button";
import { Avatar, Badge, Card, CardHeader, Skeleton } from "@/components/ui/primitives";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { ScorePill } from "@/features/matching/score";
import { RequestActions } from "@/features/requests/request-actions";
import { UpcomingSessions } from "@/features/sessions/sessions";
import { DeadlinesCard } from "@/features/workspace/workspace";
import { useDashboard, useMe } from "@/lib/api/hooks";
import { hours, relativeTime } from "@/lib/format";

export default function DashboardPage() {
  const { data, isLoading, isError, error, refetch } = useDashboard();
  const { data: me } = useMe();
  const first = (me?.display_name || "").split(" ")[0];

  if (isError) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <>
      <PageHeader
        title={first ? `Welcome back, ${first}` : "Dashboard"}
        description={me ? `${me.courses.map((c) => c.course.code).join(" · ")}` : undefined}
        action={<Button asChild variant="secondary"><Link href="/discover"><Compass />Find partners</Link></Button>}
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="Courses" value={data?.course_count} loading={isLoading} />
        <Stat label="Study partners" value={data?.partners.length} loading={isLoading} />
        <Stat label="Study groups" value={data?.groups.length} loading={isLoading} />
      </div>

      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <CardHeader title="Top matches" description="Your strongest fits right now."
            action={<Link href="/discover" className="inline-flex items-center gap-1 text-sm text-fg-subtle hover:text-fg">All <ArrowRight className="size-3.5" /></Link>} />
          {isLoading ? <ListSkeleton /> : data!.top_matches.length === 0 ? (
            <EmptyState icon={Compass} title="No matches yet"
              description="Nobody else in your courses has finished their profile yet. Check back soon, or add another course." />
          ) : (
            <ul className="divide-y divide-border">
              {data!.top_matches.map((m) => (
                <li key={m.student.id}>
                  <Link href={`/students/${m.student.id}`} className="flex items-center gap-3 px-5 py-3.5 hover:bg-subtle/60">
                    <Avatar name={m.student.display_name} size={34} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium">{m.student.display_name}</p>
                      <p className="truncate text-xs text-fg-subtle">
                        {m.shared_courses.map((c) => c.code).join(", ")}
                        {m.overlap_minutes > 0 && ` · ${hours(m.overlap_minutes)}/wk overlap`}
                      </p>
                    </div>
                    <ScorePill percent={m.percent} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <div className="space-y-6">
          <UpcomingSessions />
          <DeadlinesCard />
          <Card>
            <CardHeader title="Study requests" action={data && data.incoming_requests.length > 0 ? <Badge tone="accent">{data.incoming_requests.length} new</Badge> : undefined} />
            {isLoading ? <ListSkeleton rows={2} /> : data!.incoming_requests.length === 0 ? (
              <EmptyState icon={Inbox} title="No pending requests" description="Requests from classmates will appear here." className="py-8" />
            ) : (
              <ul className="divide-y divide-border">
                {data!.incoming_requests.slice(0, 4).map((c) => (
                  <li key={c.id} className="space-y-2.5 px-5 py-3.5">
                    <div className="flex items-center gap-3">
                      <Avatar name={c.other.display_name} size={28} />
                      <p className="min-w-0 flex-1 truncate text-sm">
                        <Link href={`/students/${c.other.id}`} className="font-medium hover:underline">{c.other.display_name}</Link>
                        {c.course && <span className="text-fg-subtle"> · {c.course.code}</span>}
                      </p>
                      <span className="text-xs text-fg-faint">{relativeTime(c.created_at)}</span>
                    </div>
                    {c.message && <p className="line-clamp-2 text-sm text-fg-muted">{c.message}</p>}
                    <RequestActions connection={c} />
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card>
            <CardHeader title="Your groups"
              action={<Link href="/groups" className="inline-flex items-center gap-1 text-sm text-fg-subtle hover:text-fg">Manage <ArrowRight className="size-3.5" /></Link>} />
            {isLoading ? <ListSkeleton rows={2} /> : data!.groups.length === 0 ? (
              <EmptyState icon={Users} title="No groups yet" className="py-8"
                action={<Button asChild size="sm" variant="secondary"><Link href="/groups">Browse or create a group</Link></Button>} />
            ) : (
              <ul className="divide-y divide-border">
                {data!.groups.map((g) => (
                  <li key={g.id}>
                    <Link href={`/groups/${g.id}`} className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-subtle/60">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium">{g.name}</p>
                        <p className="text-xs text-fg-subtle">{g.course.code} · {g.member_count}/{g.max_size} members</p>
                      </div>
                      <ArrowRight className="size-4 text-fg-faint" />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}

function Stat({ label, value, loading }: { label: string; value?: number; loading: boolean }) {
  return (
    <Card className="px-5 py-4">
      <p className="text-xs text-fg-subtle">{label}</p>
      {loading ? <Skeleton className="mt-2 h-7 w-10" /> : <p className="mt-1 text-2xl font-semibold tabular-nums">{value ?? 0}</p>}
    </Card>
  );
}

function ListSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3 px-5 py-4">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-3">
          <Skeleton className="size-8 rounded-full" />
          <div className="flex-1 space-y-1.5"><Skeleton className="h-3.5 w-1/3" /><Skeleton className="h-3 w-1/2" /></div>
        </div>
      ))}
    </div>
  );
}
