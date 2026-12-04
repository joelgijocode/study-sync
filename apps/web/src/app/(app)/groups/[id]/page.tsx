"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { AlertTriangle, ArrowLeft, Lock, Sparkles, Users } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ConfirmButton } from "@/components/ui/confirm";
import { Avatar, Badge, Card, CardHeader, Skeleton, Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/primitives";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { ScorePill, SlotChips } from "@/features/matching/score";
import { GroupSessions } from "@/features/sessions/sessions";
import { GroupNotes, GroupTasks } from "@/features/workspace/workspace";
import { ApiError } from "@/lib/api/client";
import { useGroup, useJoinGroup, useLeaveGroup, useSuggestions, type GroupDetail } from "@/lib/api/hooks";
import { YEAR_LABELS } from "@/lib/format";

export default function GroupPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: g, isLoading, isError, error, refetch } = useGroup(id);
  const join = useJoinGroup();
  const leave = useLeaveGroup();

  if (isError) {
    if (error instanceof ApiError && error.status === 404) {
      return <Card><EmptyState icon={Users} title="Group not available" description="It may be closed, in a course you're not taking, or deleted."
        action={<Button asChild variant="secondary" size="sm"><Link href="/groups">Back to groups</Link></Button>} /></Card>;
    }
    return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;
  }
  if (isLoading || !g) return <div className="space-y-4"><Skeleton className="h-24" /><Skeleton className="h-64" /></div>;

  const full = g.member_count >= g.max_size;

  return (
    <div className="space-y-6">
      <Link href="/groups" className="inline-flex items-center gap-1 text-sm text-fg-subtle hover:text-fg"><ArrowLeft className="size-4" />Groups</Link>
      <Card className="p-5 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-semibold tracking-tight">{g.name}</h1>
              <Badge tone="accent">{g.course.code}</Badge>
              {!g.is_open && <Badge><Lock className="size-3" />Closed</Badge>}
            </div>
            <p className="mt-1 text-sm text-fg-subtle">{g.course.title} · {g.member_count} of {g.max_size} members</p>
            {g.description && <p className="mt-3 max-w-2xl text-sm text-fg-muted">{g.description}</p>}
          </div>
          {g.is_member ? (
            <ConfirmButton
              trigger={<Button variant="secondary" loading={leave.isPending}>Leave group</Button>}
              title="Leave this group?"
              description={g.member_count === 1 ? "You're the last member, so the group will be deleted." : "You can rejoin later if there's space."}
              confirmLabel="Leave" danger
              onConfirm={() => leave.mutate(g.id, {
                onSuccess: () => { toast("You left the group"); router.replace("/groups"); },
                onError: (e) => toast.error((e as Error).message),
              })}
            />
          ) : (
            <Button disabled={full || !g.is_open} loading={join.isPending}
              onClick={() => join.mutate(g.id, { onSuccess: () => toast.success("You joined the group"), onError: (e) => toast.error((e as Error).message) })}>
              {full ? "Group is full" : "Join group"}
            </Button>
          )}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-[1.3fr_1fr]">
        <div className="space-y-6">
          {g.is_member && (
            <Tabs defaultValue="sessions">
              <TabsList>
                <TabsTrigger value="sessions">Sessions</TabsTrigger>
                <TabsTrigger value="tasks">Tasks</TabsTrigger>
                <TabsTrigger value="notes">Notes</TabsTrigger>
              </TabsList>
              <TabsContent value="sessions" className="mt-4"><GroupSessions groupId={g.id} sharedSlots={g.quality?.shared_slots ?? []} /></TabsContent>
              <TabsContent value="tasks" className="mt-4"><GroupTasks group={g} /></TabsContent>
              <TabsContent value="notes" className="mt-4"><GroupNotes groupId={g.id} /></TabsContent>
            </Tabs>
          )}
          <Card>
            <CardHeader title="Members" description={g.is_member ? "Compatibility shown is with you." : "Compatibility shown is with you, if you join."} />
            <ul className="divide-y divide-border">
              {g.members.map((m) => (
                <li key={m.profile.id} className="flex items-center gap-3 px-5 py-3">
                  <Avatar name={m.profile.display_name} size={32} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">
                      {m.compatibility_percent === null ? `${m.profile.display_name} (you)` : (
                        <Link href={`/students/${m.profile.id}`} className="hover:underline">{m.profile.display_name}</Link>
                      )}
                    </p>
                    <p className="truncate text-xs text-fg-subtle">{[m.profile.major, m.profile.year && YEAR_LABELS[m.profile.year as keyof typeof YEAR_LABELS]].filter(Boolean).join(" · ")}</p>
                  </div>
                  {m.role === "owner" && <Badge>Owner</Badge>}
                  {m.compatibility_percent !== null && <ScorePill percent={m.compatibility_percent} />}
                </li>
              ))}
            </ul>
          </Card>
          {g.is_member && !full && <Suggestions groupId={g.id} />}
        </div>
        {g.is_member && g.quality ? <QualityPanel quality={g.quality} /> : g.is_member ? (
          <Card><EmptyState icon={Users} title="Group health appears with 2+ members" description="Invite someone from the suggestions to see shared time slots and topic coverage." /></Card>
        ) : null}
      </div>
    </div>
  );
}

function QualityPanel({ quality: q }: { quality: NonNullable<GroupDetail["quality"]> }) {
  const rows = [
    { label: "Average compatibility", value: q.mean_compatibility, hint: "Mean of every member pair." },
    { label: "Weakest pair", value: q.weakest_pair, hint: "Groups are only as good as their least compatible pair." },
    { label: "Shared free time", value: q.shared_window, hint: "Weekly time everyone is free, against a 3-hour target." },
    { label: "Topic coverage", value: q.topic_coverage, hint: "Course topics where at least one member is strong." },
  ];
  return (
    <Card>
      <CardHeader title="Group health" description={`Overall ${Math.round(q.quality * 100)}/100`} />
      <div className="space-y-4 p-5">
        {q.warnings.map((w) => (
          <p key={w} className="flex gap-2 rounded-[var(--radius-control)] border border-amber-200 bg-warning-soft px-3 py-2 text-sm text-amber-800">
            <AlertTriangle className="mt-0.5 size-4 shrink-0" />{w}
          </p>
        ))}
        {rows.map((r) => (
          <div key={r.label}>
            <div className="flex justify-between text-sm"><span>{r.label}</span><span className="tabular-nums text-fg-muted">{Math.round(r.value * 100)}</span></div>
            <div className="mt-1.5 h-1 overflow-hidden rounded-full bg-subtle"><div className="h-full rounded-full bg-accent" style={{ width: `${r.value * 100}%` }} /></div>
            <p className="mt-1 text-xs text-fg-subtle">{r.hint}</p>
          </div>
        ))}
        <div className="border-t border-border pt-4">
          <p className="mb-2 text-sm font-medium">Times everyone is free</p>
          <SlotChips slots={q.shared_slots} max={6} />
        </div>
      </div>
    </Card>
  );
}

function Suggestions({ groupId }: { groupId: string }) {
  const { data, isLoading, isError } = useSuggestions(groupId, true);
  return (
    <Card>
      <CardHeader title={<span className="inline-flex items-center gap-1.5"><Sparkles className="size-4 text-accent" />Suggested members</span>}
        description="Ranked by how much each classmate would improve the whole group, not just their match with you." />
      {isLoading ? <div className="space-y-2 p-5"><Skeleton className="h-10" /><Skeleton className="h-10" /></div>
        : isError ? <p className="p-5 text-sm text-fg-subtle">Couldn&apos;t load suggestions.</p>
        : data!.length === 0 ? <EmptyState title="No suggestions right now" description="Everyone else in this course is already in the group or hasn't finished their profile." className="py-8" />
        : (
          <ul className="divide-y divide-border">
            {data!.map((s) => (
              <li key={s.profile.id} className="flex items-start gap-3 px-5 py-3">
                <Avatar name={s.profile.display_name} size={32} />
                <div className="min-w-0 flex-1">
                  <Link href={`/students/${s.profile.id}`} className="text-sm font-medium hover:underline">{s.profile.display_name}</Link>
                  <p className="mt-0.5 text-xs text-fg-subtle">{s.reason}</p>
                </div>
                <span className="shrink-0 text-xs tabular-nums text-fg-muted">
                  {s.quality_gain >= 0 ? "+" : ""}{Math.round(s.quality_gain * 100)} health
                </span>
              </li>
            ))}
          </ul>
        )}
      <p className="border-t border-border px-5 py-3 text-xs text-fg-subtle">Open a profile to send a study request and invite them in.</p>
    </Card>
  );
}
