"use client";

import * as React from "react";
import Link from "next/link";
import { Lock, Users } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/app/page-header";
import { Button } from "@/components/ui/button";
import { Badge, Card, NativeSelect, Skeleton } from "@/components/ui/primitives";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { AutoGroupDialog } from "@/features/groups/auto-group-dialog";
import { CreateGroupDialog } from "@/features/groups/create-group-dialog";
import { useGroups, useJoinGroup, useMe, type Group } from "@/lib/api/hooks";

export default function GroupsPage() {
  const { data: me } = useMe();
  const [courseId, setCourseId] = React.useState<string | null>(null);
  const groups = useGroups(courseId);
  const mine = groups.data?.filter((g) => g.is_member) ?? [];
  const open = groups.data?.filter((g) => !g.is_member) ?? [];

  return (
    <>
      <PageHeader title="Groups" description="Study groups of 3–5 in your courses." action={<div className="flex gap-2"><AutoGroupDialog defaultCourseId={courseId} /><CreateGroupDialog defaultCourseId={courseId} /></div>} />
      <div className="mb-6 max-w-xs">
        <NativeSelect aria-label="Filter by course" value={courseId ?? ""} onChange={(e) => setCourseId(e.target.value || null)}>
          <option value="">All my courses</option>
          {me?.courses.map((c) => <option key={c.course.id} value={c.course.id}>{c.course.code}</option>)}
        </NativeSelect>
      </div>

      {groups.isError ? <ErrorState message={(groups.error as Error).message} onRetry={() => groups.refetch()} /> : (
        <div className="space-y-8">
          <Section title="Your groups" loading={groups.isLoading} groups={mine}
            empty={<EmptyState icon={Users} title="You're not in a group yet" description="Join one below or create your own and invite matches." />} />
          <Section title="Open groups in your courses" loading={groups.isLoading} groups={open}
            empty={<EmptyState icon={Users} title="No open groups yet" description="Be the first: create a group and StudySync will suggest classmates who fit." />} />
        </div>
      )}
    </>
  );
}

function Section({ title, groups, loading, empty }: { title: string; groups: Group[]; loading: boolean; empty: React.ReactNode }) {
  return (
    <section>
      <h2 className="mb-3 text-sm font-semibold text-fg-muted">{title}</h2>
      {loading ? (
        <div className="grid gap-4 md:grid-cols-2"><Skeleton className="h-28" /><Skeleton className="h-28" /></div>
      ) : groups.length === 0 ? <Card>{empty}</Card> : (
        <div className="grid gap-4 md:grid-cols-2">{groups.map((g) => <GroupCard key={g.id} group={g} />)}</div>
      )}
    </section>
  );
}

function GroupCard({ group: g }: { group: Group }) {
  const join = useJoinGroup();
  const full = g.member_count >= g.max_size;
  return (
    <Card className="flex flex-col p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <Link href={`/groups/${g.id}`} className="block truncate text-sm font-semibold hover:underline">{g.name}</Link>
          <p className="mt-0.5 text-xs text-fg-subtle">{g.course.code} · {g.course.title}</p>
        </div>
        <div className="flex shrink-0 gap-1.5">
          {!g.is_open && <Badge><Lock className="size-3" />Closed</Badge>}
          {g.my_role === "owner" && <Badge tone="accent">Owner</Badge>}
        </div>
      </div>
      {g.description && <p className="mt-2 line-clamp-2 text-sm text-fg-muted">{g.description}</p>}
      <div className="mt-4 flex flex-1 items-end justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="flex gap-0.5" aria-hidden>
            {Array.from({ length: g.max_size }, (_, i) => (
              <span key={i} className={i < g.member_count ? "h-1.5 w-4 rounded-full bg-accent" : "h-1.5 w-4 rounded-full bg-muted"} />
            ))}
          </div>
          <span className="text-xs tabular-nums text-fg-subtle">{g.member_count}/{g.max_size}</span>
        </div>
        {g.is_member ? (
          <Button asChild size="sm" variant="secondary"><Link href={`/groups/${g.id}`}>Open</Link></Button>
        ) : (
          <div className="flex gap-2">
            <Button asChild size="sm" variant="ghost"><Link href={`/groups/${g.id}`}>View</Link></Button>
            <Button size="sm" disabled={full} loading={join.isPending}
              onClick={() => join.mutate(g.id, { onSuccess: () => toast.success(`Joined ${g.name}`), onError: (e) => toast.error((e as Error).message) })}>
              {full ? "Full" : "Join"}
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}
