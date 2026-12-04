"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Avatar, Field, Input, NativeSelect, Skeleton } from "@/components/ui/primitives";
import { ScorePill, SlotChips } from "@/features/matching/score";
import { useAutoGroup, useCreateAutoGroup, useMe } from "@/lib/api/hooks";

export function AutoGroupDialog({ defaultCourseId }: { defaultCourseId?: string | null }) {
  const { data: me } = useMe();
  const [open, setOpen] = React.useState(false);
  const [courseId, setCourseId] = React.useState<string>(defaultCourseId ?? me?.courses[0]?.course.id ?? "");
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild><Button variant="secondary"><Sparkles />Find me a group</Button></DialogTrigger>
      <DialogContent title="Find me a group"
        description="StudySync partitions everyone in the course who doesn't have a group yet, maximizing compatibility, shared free time and topic coverage for every group, then shows you yours.">
        <Field label="Course" htmlFor="ag-course">
          <NativeSelect id="ag-course" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
            {me?.courses.map((c) => <option key={c.course.id} value={c.course.id}>{c.course.code}</option>)}
          </NativeSelect>
        </Field>
        {open && courseId && <Proposal key={courseId} courseId={courseId} onDone={() => setOpen(false)} />}
      </DialogContent>
    </Dialog>
  );
}

function Proposal({ courseId, onDone }: { courseId: string; onDone: () => void }) {
  const router = useRouter();
  const { data, isLoading, isError, error } = useAutoGroup(courseId);
  const create = useCreateAutoGroup();
  const [name, setName] = React.useState("");
  const [skip, setSkip] = React.useState<Set<string>>(new Set());

  if (isLoading) return <div className="mt-4 space-y-2"><Skeleton className="h-10" /><Skeleton className="h-10" /><Skeleton className="h-10" /></div>;
  if (isError) return <p className="mt-4 text-sm text-danger">{(error as Error).message}</p>;
  if (!data || data.members.length === 0) {
    return <p className="mt-4 rounded-[var(--radius-control)] border border-border bg-subtle px-3 py-2 text-sm text-fg-muted">{data?.message}</p>;
  }
  const others = data.members.filter((m) => !m.is_you);
  const invite = others.filter((m) => !skip.has(m.profile.id)).map((m) => m.profile.id);
  const groupName = name.trim() || `${data.course_code} study group`;

  async function submit() {
    try {
      const g = await create.mutateAsync({ courseId, body: { name: groupName, member_ids: invite } });
      toast.success(`Group created. ${invite.length} ${invite.length === 1 ? "classmate was" : "classmates were"} invited.`);
      onDone();
      router.push(`/groups/${g.id}`);
    } catch (err) {
      toast.error((err as Error).message);
    }
  }

  return (
    <div className="mt-4 space-y-4">
      <div>
        <p className="mb-1.5 text-xs font-medium text-fg-muted">
          Your best group of {data.members.length}, from {data.pool_size} classmates without a {data.course_code} group
        </p>
        <ul className="divide-y divide-border rounded-[var(--radius-control)] border border-border">
          {data.members.map((m) => (
            <li key={m.profile.id} className="flex items-center gap-3 px-3 py-2">
              {!m.is_you && (
                <input type="checkbox" className="size-4 cursor-pointer accent-[var(--color-accent)]" checked={!skip.has(m.profile.id)}
                  aria-label={`Invite ${m.profile.display_name}`}
                  onChange={() => setSkip((s) => { const n = new Set(s); if (n.has(m.profile.id)) n.delete(m.profile.id); else n.add(m.profile.id); return n; })} />
              )}
              <Avatar name={m.profile.display_name} size={26} />
              <span className="flex-1 text-sm">{m.is_you ? `${m.profile.display_name} (you)` : m.profile.display_name}</span>
              {m.compatibility_percent != null && <ScorePill percent={m.compatibility_percent} />}
            </li>
          ))}
        </ul>
      </div>
      {data.quality && (
        <div className="grid grid-cols-3 gap-2 text-center">
          {[["Group health", data.quality.quality], ["Weakest pair", data.quality.weakest_pair], ["Topic coverage", data.quality.topic_coverage]].map(([l, v]) => (
            <div key={l as string} className="rounded-[var(--radius-control)] bg-subtle px-2 py-2">
              <p className="text-lg font-semibold tabular-nums">{Math.round((v as number) * 100)}</p>
              <p className="text-[11px] text-fg-subtle">{l}</p>
            </div>
          ))}
        </div>
      )}
      {data.quality && data.quality.shared_slots.length > 0 && (
        <div><p className="mb-1.5 text-xs font-medium text-fg-muted">Everyone is free</p><SlotChips slots={data.quality.shared_slots} max={4} /></div>
      )}
      {data.course_groups != null && data.course_groups_workable != null && data.baseline_groups_workable != null && (
        <p className="text-xs text-fg-subtle">
          Across {data.course_code}, StudySync formed {data.course_groups} {data.course_groups === 1 ? "group" : "groups"};{" "}
          {data.course_groups_workable} of them {data.course_groups_workable === 1 ? "has" : "have"} a time everyone is free. Grouping each student with their own top
          matches would give {data.baseline_groups_workable} of {data.baseline_groups}.
        </p>
      )}
      <Field label="Group name" htmlFor="ag-name">
        <Input id="ag-name" value={name} maxLength={80} placeholder={groupName} onChange={(e) => setName(e.target.value)} />
      </Field>
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs text-fg-subtle">Invited classmates get a notification and choose whether to join.</p>
        <Button onClick={submit} loading={create.isPending} disabled={invite.length === 0}>Create and invite</Button>
      </div>
    </div>
  );
}
