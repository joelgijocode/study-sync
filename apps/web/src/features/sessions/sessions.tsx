"use client";

import * as React from "react";
import Link from "next/link";
import { CalendarPlus, CheckCircle2, MapPin, ThumbsDown, ThumbsUp, Video } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ConfirmButton } from "@/components/ui/confirm";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Avatar, Badge, Card, CardHeader, Field, Input, NativeSelect, Skeleton, Textarea } from "@/components/ui/primitives";
import { EmptyState } from "@/components/ui/states";
import {
  useCheckIn, useCreateSession, useGroupSessions, useRsvp, useSessionFeedback, useUpcomingSessions, useUpdateSession,
  type StudySession,
} from "@/lib/api/hooks";
import type { Slot } from "@/lib/format";
import { cn } from "@/lib/utils";
import { defaultTimes, sessionWhen, suggestTimes, toLocalInput } from "./time";

const STATUS_TONE = { upcoming: "accent", live: "success", ended: "neutral", cancelled: "danger" } as const;
const STATUS_LABEL = { upcoming: "Upcoming", live: "Happening now", ended: "Ended", cancelled: "Cancelled" } as const;

export function ScheduleSessionDialog({ groupId, sharedSlots }: { groupId: string; sharedSlots: Slot[] }) {
  const create = useCreateSession();
  const [open, setOpen] = React.useState(false);
  const suggestions = React.useMemo(() => suggestTimes(sharedSlots), [sharedSlots]);
  const [initial] = React.useState(() => defaultTimes(sharedSlots));
  const [title, setTitle] = React.useState("Study session");
  const [start, setStart] = React.useState(toLocalInput(initial.start));
  const [end, setEnd] = React.useState(toLocalInput(initial.end));
  const [mode, setMode] = React.useState<"in_person" | "online">("in_person");
  const [location, setLocation] = React.useState("");
  const [agenda, setAgenda] = React.useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await create.mutateAsync({
        groupId,
        body: {
          title: title.trim(), starts_at: new Date(start).toISOString(), ends_at: new Date(end).toISOString(),
          mode, location: location.trim() || null, agenda: agenda.trim() || null,
        },
      });
      toast.success("Session scheduled. Your group has been notified.");
      setOpen(false);
    } catch (err) {
      toast.error((err as Error).message);
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild><Button size="sm"><CalendarPlus />Schedule</Button></DialogTrigger>
      <DialogContent title="Schedule a study session" description="Everyone in the group gets a notification and can RSVP.">
        <form onSubmit={submit} className="space-y-4">
          {suggestions.length > 0 && (
            <div>
              <p className="mb-1.5 text-xs font-medium text-fg-muted">When everyone is free</p>
              <div className="flex flex-wrap gap-1.5">
                {suggestions.map((s) => {
                  const v = toLocalInput(s.start);
                  return (
                    <button key={v} type="button"
                      onClick={() => { setStart(v); setEnd(toLocalInput(s.end)); }}
                      className={cn("cursor-pointer rounded-full border px-2.5 py-1 text-xs",
                        start === v ? "border-accent bg-accent-soft text-accent-fg" : "border-border hover:bg-subtle")}>
                      {sessionWhen(s.start.toISOString(), s.end.toISOString())}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
          <Field label="Title" htmlFor="s-title">
            <Input id="s-title" value={title} maxLength={100} onChange={(e) => setTitle(e.target.value)} required />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Starts" htmlFor="s-start">
              <Input id="s-start" type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} required />
            </Field>
            <Field label="Ends" htmlFor="s-end">
              <Input id="s-end" type="datetime-local" value={end} onChange={(e) => setEnd(e.target.value)} required />
            </Field>
          </div>
          <div className="grid gap-3 sm:grid-cols-[140px_1fr]">
            <Field label="Where" htmlFor="s-mode">
              <NativeSelect id="s-mode" value={mode} onChange={(e) => setMode(e.target.value as typeof mode)}>
                <option value="in_person">In person</option>
                <option value="online">Online</option>
              </NativeSelect>
            </Field>
            <Field label={mode === "online" ? "Meeting link" : "Location"} htmlFor="s-loc">
              <Input id="s-loc" value={location} maxLength={200} onChange={(e) => setLocation(e.target.value)}
                placeholder={mode === "online" ? "Zoom or Meet link" : "Odegaard 220"} />
            </Field>
          </div>
          <Field label="Agenda" htmlFor="s-agenda" hint="Optional. What will you cover?">
            <Textarea id="s-agenda" rows={3} value={agenda} maxLength={1000} onChange={(e) => setAgenda(e.target.value)}
              placeholder="Go over HW 4 recursion problems, then practice exam Q3." />
          </Field>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" loading={create.isPending} disabled={!title.trim()}>Schedule</Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function Place({ s }: { s: StudySession }) {
  if (!s.location) return null;
  const isLink = s.mode === "online" && /^https?:\/\//.test(s.location);
  return (
    <span className="inline-flex items-center gap-1">
      {s.mode === "online" ? <Video className="size-3.5" /> : <MapPin className="size-3.5" />}
      {isLink ? <a href={s.location} target="_blank" rel="noreferrer" className="text-accent hover:underline">Join link</a> : s.location}
    </span>
  );
}

function FeedbackPrompt({ s }: { s: StudySession }) {
  const send = useSessionFeedback();
  const [answers, setAnswers] = React.useState<Record<string, boolean>>({});
  const done = s.to_rate.every((p) => p.id in answers);
  return (
    <div className="mt-3 rounded-[var(--radius-control)] border border-border bg-subtle/60 p-3">
      <p className="text-sm font-medium">Was studying with them helpful?</p>
      <p className="text-xs text-fg-subtle">Private. Only used to improve your future matches.</p>
      <ul className="mt-2 space-y-1.5">
        {s.to_rate.map((p) => (
          <li key={p.id} className="flex items-center gap-2 text-sm">
            <Avatar name={p.display_name} size={22} />
            <span className="flex-1">{p.display_name}</span>
            {[true, false].map((v) => (
              <button key={String(v)} type="button" aria-label={`${v ? "Helpful" : "Not helpful"}: ${p.display_name}`}
                aria-pressed={answers[p.id] === v}
                onClick={() => setAnswers((a) => ({ ...a, [p.id]: v }))}
                className={cn("cursor-pointer rounded p-1.5", answers[p.id] === v ? "bg-accent-soft text-accent" : "text-fg-subtle hover:bg-surface")}>
                {v ? <ThumbsUp className="size-4" /> : <ThumbsDown className="size-4" />}
              </button>
            ))}
          </li>
        ))}
      </ul>
      <Button size="sm" className="mt-2" disabled={!done} loading={send.isPending}
        onClick={() => send.mutate(
          { id: s.id, items: Object.entries(answers).map(([profile_id, helpful]) => ({ profile_id, helpful })) },
          { onSuccess: () => toast.success("Thanks! Feedback saved."), onError: (e) => toast.error((e as Error).message) },
        )}>
        Submit
      </Button>
    </div>
  );
}

export function SessionItem({ s, showGroup = false }: { s: StudySession; showGroup?: boolean }) {
  const rsvp = useRsvp();
  const checkIn = useCheckIn();
  const update = useUpdateSession();
  const open = s.status === "upcoming" || s.status === "live";
  const onErr = (e: unknown) => toast.error((e as Error).message);
  return (
    <li className="px-5 py-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <p className={cn("text-sm font-medium", s.cancelled && "line-through text-fg-subtle")}>{s.title}</p>
            <Badge tone={STATUS_TONE[s.status]}>{STATUS_LABEL[s.status]}</Badge>
          </div>
          <p className="mt-0.5 flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-fg-subtle">
            <span>{sessionWhen(s.starts_at, s.ends_at)}</span>
            <Place s={s} />
            {showGroup && <Link href={`/groups/${s.group_id}`} className="hover:underline">{s.course_code} · {s.group_name}</Link>}
          </p>
        </div>
        <span className="text-xs text-fg-subtle">{s.going_count} going</span>
      </div>
      {s.agenda && <p className="mt-2 whitespace-pre-line text-sm text-fg-muted">{s.agenda}</p>}
      {open && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {s.can_check_in && (
            <Button size="sm" loading={checkIn.isPending}
              onClick={() => checkIn.mutate(s.id, { onSuccess: () => toast.success("Checked in"), onError: onErr })}>
              <CheckCircle2 />Check in
            </Button>
          )}
          {s.my_checked_in && <Badge tone="success"><CheckCircle2 className="size-3" />Checked in</Badge>}
          {!s.my_checked_in && (
            <div className="inline-flex overflow-hidden rounded-[var(--radius-control)] border border-border" role="group" aria-label="RSVP">
              {(["going", "maybe", "not_going"] as const).map((v) => (
                <button key={v} type="button" aria-pressed={s.my_rsvp === v} disabled={rsvp.isPending}
                  onClick={() => rsvp.mutate({ id: s.id, status: v }, { onError: onErr })}
                  className={cn("cursor-pointer border-r border-border px-2.5 py-1 text-xs last:border-r-0",
                    s.my_rsvp === v ? "bg-accent-soft font-medium text-accent-fg" : "hover:bg-subtle")}>
                  {v === "going" ? "Going" : v === "maybe" ? "Maybe" : "Can't go"}
                </button>
              ))}
            </div>
          )}
          {s.is_creator && s.status === "upcoming" && (
            <ConfirmButton
              trigger={<Button size="sm" variant="ghost">Cancel session</Button>}
              title="Cancel this session?" description="Everyone in the group will be notified." confirmLabel="Cancel session" danger
              onConfirm={() => update.mutate({ id: s.id, body: { cancel: true } }, { onSuccess: () => toast("Session cancelled"), onError: onErr })}
            />
          )}
        </div>
      )}
      {s.status === "ended" && s.to_rate.length > 0 && <FeedbackPrompt s={s} />}
      {!showGroup && s.attendees.length > 0 && (
        <p className="mt-2 text-xs text-fg-subtle">
          {s.attendees.filter((a) => a.rsvp === "going" || a.checked_in).map((a) => a.profile.display_name).join(", ") || "No RSVPs yet"}
        </p>
      )}
    </li>
  );
}

export function GroupSessions({ groupId, sharedSlots }: { groupId: string; sharedSlots: Slot[] }) {
  const { data, isLoading, isError } = useGroupSessions(groupId);
  const sorted = React.useMemo(() => {
    if (!data) return [];
    const active = data.filter((s) => s.status === "upcoming" || s.status === "live")
      .sort((a, b) => a.starts_at.localeCompare(b.starts_at));
    const past = data.filter((s) => s.status === "ended" || s.status === "cancelled").slice(0, 5);
    return [...active, ...past];
  }, [data]);
  return (
    <Card>
      <CardHeader title="Sessions" description="Schedule, RSVP, and check in when you arrive."
        action={<ScheduleSessionDialog groupId={groupId} sharedSlots={sharedSlots} />} />
      {isLoading ? <div className="p-5"><Skeleton className="h-16" /></div>
        : isError ? <p className="p-5 text-sm text-fg-subtle">Couldn&apos;t load sessions.</p>
        : sorted.length === 0 ? <EmptyState icon={CalendarPlus} title="No sessions yet" description="Pick a time everyone is free and get the first one on the calendar." className="py-8" />
        : <ul className="divide-y divide-border">{sorted.map((s) => <SessionItem key={s.id} s={s} />)}</ul>}
    </Card>
  );
}

export function UpcomingSessions() {
  const { data, isLoading } = useUpcomingSessions();
  return (
    <Card>
      <CardHeader title="Upcoming sessions" description="Next two weeks, across your groups." />
      {isLoading ? <div className="p-5"><Skeleton className="h-14" /></div>
        : !data?.length ? <EmptyState icon={CalendarPlus} title="Nothing scheduled" description="Open one of your groups to schedule a session." className="py-8" />
        : <ul className="divide-y divide-border">{data.slice(0, 5).map((s) => <SessionItem key={s.id} s={s} showGroup />)}</ul>}
    </Card>
  );
}
