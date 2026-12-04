"use client";

import * as React from "react";
import Link from "next/link";
import { CalendarClock, ListChecks, NotebookPen, Pin, PinOff, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, Field, Input, NativeSelect, Skeleton, Textarea } from "@/components/ui/primitives";
import { EmptyState } from "@/components/ui/states";
import {
  useCreateNote, useCreateTask, useDeadlines, useDeleteNote, useDeleteTask, useNotes, useTasks, useUpdateNote,
  useUpdateTask, type GroupDetail, type Note, type Task,
} from "@/lib/api/hooks";
import { relativeTime } from "@/lib/format";
import { cn } from "@/lib/utils";

const onErr = (e: unknown) => toast.error((e as Error).message);

export function dueLabel(iso: string, now = new Date()): string {
  const d = new Date(iso);
  const days = Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date(now).setHours(0, 0, 0, 0)) / 86_400_000);
  const time = d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" }).replace(":00", "");
  if (days === 0) return `Today ${time}`;
  if (days === 1) return `Tomorrow ${time}`;
  if (days === -1) return `Yesterday ${time}`;
  if (days > 1 && days < 7) return `${d.toLocaleDateString(undefined, { weekday: "short" })} ${time}`;
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function TaskRow({ t, showGroup = false }: { t: Task; showGroup?: boolean }) {
  const update = useUpdateTask();
  const del = useDeleteTask();
  // Optimistic: show the new state while the save is in flight.
  const done = update.isPending && update.variables?.body.done != null ? update.variables.body.done : t.done;
  return (
    <li className="flex items-start gap-3 px-5 py-3">
      <input type="checkbox" className="mt-0.5 size-4 cursor-pointer accent-[var(--color-accent)]" checked={done}
        aria-label={`${done ? "Reopen" : "Complete"}: ${t.title}`}
        onChange={() => update.mutate({ id: t.id, body: { done: !done } }, { onError: onErr })} />
      <div className="min-w-0 flex-1">
        <p className={cn("text-sm", done && "text-fg-subtle line-through")}>{t.title}</p>
        <p className="mt-0.5 flex flex-wrap gap-x-3 text-xs text-fg-subtle">
          {t.due_at && (
            <span className={cn("inline-flex items-center gap-1", t.overdue && "font-medium text-danger")}>
              <CalendarClock className="size-3.5" />{t.overdue ? "Overdue · " : ""}{dueLabel(t.due_at)}
            </span>
          )}
          <span>{t.assignee ? t.assignee.display_name : "Anyone"}</span>
          {showGroup && <Link href={`/groups/${t.group_id}`} className="hover:underline">{t.course_code} · {t.group_name}</Link>}
        </p>
      </div>
      {!showGroup && t.can_delete && (
        <button className="cursor-pointer rounded p-1 text-fg-subtle hover:bg-subtle hover:text-danger" aria-label={`Delete ${t.title}`}
          onClick={() => del.mutate(t.id, { onError: onErr })}>
          <Trash2 className="size-4" />
        </button>
      )}
    </li>
  );
}

function AddTask({ group }: { group: GroupDetail }) {
  const create = useCreateTask();
  const [title, setTitle] = React.useState("");
  const [due, setDue] = React.useState("");
  const [assignee, setAssignee] = React.useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    try {
      await create.mutateAsync({
        groupId: group.id,
        body: { title: title.trim(), due_at: due ? new Date(due).toISOString() : null, assignee_id: assignee || null },
      });
      setTitle(""); setDue(""); setAssignee("");
    } catch (err) {
      onErr(err);
    }
  }

  return (
    <form onSubmit={submit} className="grid gap-2 border-b border-border p-4 sm:grid-cols-[1fr_1fr_auto]">
      <Input aria-label="New task" placeholder="Add a task, e.g. Finish HW 4 Q1–3" value={title} maxLength={200}
        className="sm:col-span-3" onChange={(e) => setTitle(e.target.value)} />
      <Input aria-label="Due" type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} />
      <NativeSelect aria-label="Assign to" value={assignee} onChange={(e) => setAssignee(e.target.value)}>
        <option value="">Anyone</option>
        {group.members.map((m) => (
          <option key={m.profile.id} value={m.profile.id}>
            {m.compatibility_percent === null ? "Me" : m.profile.display_name}
          </option>
        ))}
      </NativeSelect>
      <Button type="submit" loading={create.isPending} disabled={!title.trim()}><Plus />Add</Button>
    </form>
  );
}

export function GroupTasks({ group }: { group: GroupDetail }) {
  const { data, isLoading } = useTasks(group.id);
  const open = data?.filter((t) => !t.done).length ?? 0;
  return (
    <Card>
      <CardHeader title="Tasks and deadlines" description={data ? `${open} open` : undefined} />
      <AddTask group={group} />
      {isLoading ? <div className="p-5"><Skeleton className="h-12" /></div>
        : !data?.length ? <EmptyState icon={ListChecks} title="No tasks yet" description="Split up a problem set or add an exam date so nobody misses it." className="py-8" />
        : <ul className="divide-y divide-border">{data.map((t) => <TaskRow key={t.id} t={t} />)}</ul>}
    </Card>
  );
}

function NoteItem({ n }: { n: Note }) {
  const update = useUpdateNote();
  const del = useDeleteNote();
  const [editing, setEditing] = React.useState(false);
  const [body, setBody] = React.useState(n.body);
  return (
    <li className="px-5 py-4">
      <div className="flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <p className="flex items-center gap-2 text-sm font-medium">
            {n.pinned && <Pin className="size-3.5 text-accent" aria-label="Pinned" />}{n.title}
          </p>
          <p className="text-xs text-fg-subtle">
            {n.author?.display_name ?? "Former member"} · {relativeTime(n.updated_at)}
          </p>
        </div>
        <button className="cursor-pointer rounded p-1 text-fg-subtle hover:bg-subtle hover:text-fg"
          aria-label={n.pinned ? `Unpin ${n.title}` : `Pin ${n.title}`}
          onClick={() => update.mutate({ id: n.id, body: { pinned: !n.pinned } }, { onError: onErr })}>
          {n.pinned ? <PinOff className="size-4" /> : <Pin className="size-4" />}
        </button>
        {n.is_author && (
          <button className="cursor-pointer rounded p-1 text-fg-subtle hover:bg-subtle hover:text-danger" aria-label={`Delete ${n.title}`}
            onClick={() => del.mutate(n.id, { onError: onErr })}>
            <Trash2 className="size-4" />
          </button>
        )}
      </div>
      {editing ? (
        <div className="mt-2 space-y-2">
          <Textarea aria-label="Edit note" rows={5} value={body} maxLength={5000} onChange={(e) => setBody(e.target.value)} />
          <div className="flex gap-2">
            <Button size="sm" loading={update.isPending} disabled={!body.trim()}
              onClick={() => update.mutate({ id: n.id, body: { body } }, { onSuccess: () => setEditing(false), onError: onErr })}>Save</Button>
            <Button size="sm" variant="ghost" onClick={() => { setBody(n.body); setEditing(false); }}>Cancel</Button>
          </div>
        </div>
      ) : (
        <>
          <p className="mt-2 whitespace-pre-line break-words text-sm text-fg-muted">{n.body}</p>
          {n.is_author && <Button size="sm" variant="link" className="mt-1" onClick={() => setEditing(true)}>Edit</Button>}
        </>
      )}
    </li>
  );
}

export function GroupNotes({ groupId }: { groupId: string }) {
  const { data, isLoading } = useNotes(groupId);
  const create = useCreateNote();
  const [title, setTitle] = React.useState("");
  const [body, setBody] = React.useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await create.mutateAsync({ groupId, body: { title: title.trim(), body: body.trim() } });
      setTitle(""); setBody("");
    } catch (err) {
      onErr(err);
    }
  }

  return (
    <Card>
      <CardHeader title="Notes" description="Shared with the group. Pin what everyone needs." />
      <form onSubmit={submit} className="space-y-2 border-b border-border p-4">
        <Field label="Title" htmlFor="note-title">
          <Input id="note-title" value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} placeholder="Exam 2 topics" />
        </Field>
        <Field label="Note" htmlFor="note-body">
          <Textarea id="note-body" rows={3} value={body} maxLength={5000} onChange={(e) => setBody(e.target.value)}
            placeholder="Links, summaries, what to bring next time…" />
        </Field>
        <div className="flex justify-end">
          <Button type="submit" size="sm" loading={create.isPending} disabled={!title.trim() || !body.trim()}>Post note</Button>
        </div>
      </form>
      {isLoading ? <div className="p-5"><Skeleton className="h-16" /></div>
        : !data?.length ? <EmptyState icon={NotebookPen} title="No notes yet" description="Drop a study guide, meeting link or summary here." className="py-8" />
        : <ul className="divide-y divide-border">{data.map((n) => <NoteItem key={n.id} n={n} />)}</ul>}
    </Card>
  );
}

export function DeadlinesCard() {
  const { data, isLoading } = useDeadlines();
  const overdue = data?.filter((t) => t.overdue).length ?? 0;
  return (
    <Card>
      <CardHeader title="Deadlines" description="Yours and unassigned, next 30 days."
        action={overdue > 0 ? <Badge tone="danger">{overdue} overdue</Badge> : undefined} />
      {isLoading ? <div className="p-5"><Skeleton className="h-12" /></div>
        : !data?.length ? <EmptyState icon={CalendarClock} title="Nothing due" description="Tasks with due dates from your groups show up here." className="py-8" />
        : <ul className="divide-y divide-border">{data.slice(0, 6).map((t) => <TaskRow key={t.id} t={t} showGroup />)}</ul>}
    </Card>
  );
}
