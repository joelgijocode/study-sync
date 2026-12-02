"use client";

import * as React from "react";
import Link from "next/link";
import { Compass, SlidersHorizontal } from "lucide-react";
import { PageHeader } from "@/components/app/page-header";
import { Button } from "@/components/ui/button";
import { Card, Skeleton } from "@/components/ui/primitives";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { MatchCard } from "@/features/matching/match-card";
import { useMatches, useMe } from "@/lib/api/hooks";
import { cn } from "@/lib/utils";

export default function DiscoverPage() {
  const { data: me } = useMe();
  const [courseId, setCourseId] = React.useState<string | null>(null);
  const { data, isLoading, isError, error, refetch, isFetching } = useMatches(courseId);
  const courses = me?.courses ?? [];

  return (
    <>
      <PageHeader
        title="Discover"
        description="Classmates ranked by compatibility. Open anyone to see exactly why you matched."
      />
      <div className="mb-5 flex flex-wrap items-center gap-1.5" role="tablist" aria-label="Filter by course">
        <SlidersHorizontal className="mr-1 size-4 text-fg-subtle" />
        {[{ id: null, label: "All courses" }, ...courses.map((c) => ({ id: c.course.id, label: c.course.code }))].map((f) => (
          <button
            key={f.id ?? "all"}
            role="tab"
            aria-selected={courseId === f.id}
            onClick={() => setCourseId(f.id)}
            className={cn(
              "h-8 cursor-pointer rounded-full border px-3 text-sm transition-colors",
              courseId === f.id ? "border-fg bg-fg text-white" : "border-border bg-surface text-fg-muted hover:border-border-strong",
            )}
          >
            {f.label}
          </button>
        ))}
        {isFetching && !isLoading && <span className="ml-2 text-xs text-fg-faint">Updating…</span>}
      </div>

      {isError ? (
        <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
      ) : isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }, (_, i) => (
            <Card key={i} className="space-y-3 p-4">
              <div className="flex gap-3"><Skeleton className="size-9 rounded-full" /><div className="flex-1 space-y-1.5"><Skeleton className="h-4 w-1/2" /><Skeleton className="h-3 w-1/3" /></div></div>
              <Skeleton className="h-1.5" /><Skeleton className="h-4 w-3/4" />
            </Card>
          ))}
        </div>
      ) : data!.items.length === 0 ? (
        <Card>
          <EmptyState
            icon={Compass}
            title={courseId ? "No matches in this course yet" : "No matches yet"}
            description="Matches appear when classmates in your courses finish their profiles and are visible in Discover. More free time on your schedule also helps."
            action={<Button asChild variant="secondary" size="sm"><Link href="/settings">Edit availability</Link></Button>}
          />
        </Card>
      ) : (
        <>
          <p className="mb-3 text-xs text-fg-subtle">{data!.total} {data!.total === 1 ? "match" : "matches"}, best first</p>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {data!.items.map((m) => <MatchCard key={m.student.id} match={m} />)}
          </div>
        </>
      )}
    </>
  );
}
