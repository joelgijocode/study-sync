"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Ban, UserX } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ConfirmButton } from "@/components/ui/confirm";
import { Avatar, Badge, Card, CardHeader, Skeleton } from "@/components/ui/primitives";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { ContributionBar, ScoreBreakdown, ScorePill, SlotChips } from "@/features/matching/score";
import { RequestButton } from "@/features/matching/request-button";
import { ApiError } from "@/lib/api/client";
import { useBlock, useMatch } from "@/lib/api/hooks";
import { ENV_LABELS, GROUP_PREF_LABELS, YEAR_LABELS, hours } from "@/lib/format";

export default function StudentPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: m, isLoading, isError, error, refetch } = useMatch(id);
  const block = useBlock();

  if (isError) {
    if (error instanceof ApiError && error.status === 404) {
      return (
        <Card>
          <EmptyState icon={UserX} title="Profile not available"
            description="This student isn't in your courses, has hidden their profile, or doesn't exist."
            action={<Button asChild variant="secondary" size="sm"><Link href="/discover">Back to Discover</Link></Button>} />
        </Card>
      );
    }
    return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;
  }
  if (isLoading || !m) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-5 w-24" />
        <Card className="flex gap-4 p-6"><Skeleton className="size-14 rounded-full" /><div className="flex-1 space-y-2"><Skeleton className="h-5 w-48" /><Skeleton className="h-4 w-64" /></div></Card>
        <Skeleton className="h-72" />
      </div>
    );
  }

  const s = m.student;
  const first = s.display_name.split(" ")[0];

  function onBlock() {
    block.mutate(s.id, {
      onSuccess: () => { toast(`${first} is blocked`); router.replace("/discover"); },
      onError: (e) => toast.error((e as Error).message),
    });
  }

  return (
    <div className="space-y-6">
      <Link href="/discover" className="inline-flex items-center gap-1 text-sm text-fg-subtle hover:text-fg"><ArrowLeft className="size-4" />Discover</Link>

      <Card className="p-5 sm:p-6">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start">
          <Avatar name={s.display_name} size={56} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-semibold tracking-tight">{s.display_name}</h1>
              <ScorePill percent={m.percent} />
            </div>
            <p className="mt-0.5 text-sm text-fg-subtle">{[s.major, s.year && YEAR_LABELS[s.year]].filter(Boolean).join(" · ")}</p>
            {s.bio && <p className="mt-3 max-w-xl text-sm text-fg-muted">{s.bio}</p>}
            <div className="mt-3 flex flex-wrap gap-1.5">
              {s.courses.map((c) => <Badge key={c.id} tone={m.shared_courses.some((x) => x.id === c.id) ? "accent" : "neutral"}>{c.code}</Badge>)}
            </div>
          </div>
          <div className="flex shrink-0 gap-2">
            <RequestButton match={m} />
          </div>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr]">
        <Card>
          <CardHeader title="Why you matched" description={`Scores computed from both profiles with matching config ${m.config_version}.`} />
          <div className="space-y-5 p-5">
            <div>
              <div className="mb-2 flex items-baseline justify-between">
                <span className="text-sm font-medium">Overall compatibility</span>
                <span className="text-sm font-semibold tabular-nums">{m.percent}%</span>
              </div>
              <ContributionBar components={m.components} className="h-2" />
            </div>
            <ScoreBreakdown components={m.components} />
            <p className="border-t border-border pt-4 text-xs text-fg-subtle">
              Attendance history also affects ranking but is private and never shown on anyone&apos;s profile.
            </p>
          </div>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader title="When you're both free" description={m.overlap_minutes ? `${hours(m.overlap_minutes)} per week` : undefined} />
            <div className="p-5"><SlotChips slots={m.overlapping_slots} max={8} /></div>
          </Card>
          <Card>
            <CardHeader title="Helping each other" />
            <div className="space-y-4 p-5 text-sm">
              <HelpList title={`${first} can help you with`} items={m.they_can_help} empty="No topics yet where they're strong and you're struggling." />
              <HelpList title={`You can help ${first} with`} items={m.you_can_help} empty="No topics yet where you're strong and they're struggling." />
            </div>
          </Card>
          <Card>
            <CardHeader title="Study style" />
            <dl className="space-y-2.5 p-5 text-sm">
              <div className="flex justify-between gap-4"><dt className="text-fg-subtle">Looking for</dt><dd>{GROUP_PREF_LABELS[s.group_preference]}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-fg-subtle">Ideal size</dt><dd className="tabular-nums">{s.preferred_group_size}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-fg-subtle">Likes</dt><dd className="text-right">{s.environments.map((e) => ENV_LABELS[e]).join(", ") || "—"}</dd></div>
              {s.strengths.length > 0 && (
                <div className="flex justify-between gap-4"><dt className="text-fg-subtle">Strengths</dt><dd className="text-right">{s.strengths.join(", ")}</dd></div>
              )}
            </dl>
          </Card>
          <ConfirmButton
            trigger={<Button variant="ghost" size="sm" loading={block.isPending} className="text-fg-subtle"><Ban />Block {first}</Button>}
            title={`Block ${first}?`}
            description="You won't see each other in Discover or groups, and any request between you is cancelled. You can unblock later in Settings."
            confirmLabel="Block"
            danger
            onConfirm={onBlock}
          />
        </div>
      </div>
    </div>
  );
}

function HelpList({ title, items, empty }: { title: string; items: { course_code: string; topic_name: string }[]; empty: string }) {
  return (
    <div>
      <p className="font-medium">{title}</p>
      {items.length === 0 ? <p className="mt-1 text-fg-subtle">{empty}</p> : (
        <ul className="mt-1.5 space-y-1">
          {items.map((t) => (
            <li key={`${t.course_code}-${t.topic_name}`} className="flex items-center justify-between gap-3 text-fg-muted">
              <span>{t.topic_name}</span><span className="text-xs text-fg-faint">{t.course_code}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
