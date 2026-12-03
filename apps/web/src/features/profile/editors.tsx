"use client";

import * as React from "react";
import { Check, Plus, Search, X } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { Badge, Field, Input, NativeSelect, Switch } from "@/components/ui/primitives";
import { Skeleton } from "@/components/ui/primitives";
import { useAddTopic, useCourses, useCreateCourse, type Course, type Goal, type Me } from "@/lib/api/hooks";
import { ENV_LABELS, GOAL_LABELS, GROUP_PREF_LABELS, YEAR_LABELS } from "@/lib/format";
import { cn } from "@/lib/utils";

export type Basics = { display_name: string; year: Me["year"]; major: string };

export function BasicsForm({ value, onChange }: { value: Basics; onChange: (v: Basics) => void }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Field label="Name" htmlFor="name" hint="Shown to classmates." className="sm:col-span-2">
        <Input id="name" maxLength={80} value={value.display_name} autoComplete="name"
          onChange={(e) => onChange({ ...value, display_name: e.target.value })} placeholder="First and last name" />
      </Field>
      <Field label="University" htmlFor="university">
        <NativeSelect id="university" value="uw" disabled>
          <option value="uw">University of Washington</option>
        </NativeSelect>
      </Field>
      <Field label="Year" htmlFor="year">
        <NativeSelect id="year" value={value.year ?? ""} onChange={(e) => onChange({ ...value, year: (e.target.value || null) as Me["year"] })}>
          <option value="" disabled>Select your year</option>
          {Object.entries(YEAR_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </NativeSelect>
      </Field>
      <Field label="Major or intended major" htmlFor="major" className="sm:col-span-2">
        <Input id="major" maxLength={120} value={value.major}
          onChange={(e) => onChange({ ...value, major: e.target.value })} placeholder="e.g. Informatics" />
      </Field>
    </div>
  );
}

export type CourseChoice = { course_id: string; goal: Goal };

function SegmentedGoal({ value, onChange, label }: { value: Goal; onChange: (g: Goal) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex rounded-[var(--radius-control)] border border-border bg-subtle p-0.5">
      {(Object.keys(GOAL_LABELS) as Goal[]).map((g) => (
        <button
          key={g}
          type="button"
          role="radio"
          aria-checked={value === g}
          onClick={() => onChange(g)}
          className={cn(
            "cursor-pointer rounded-[4px] px-2.5 py-1 text-xs font-medium transition-colors",
            value === g ? "bg-surface text-fg shadow-sm" : "text-fg-subtle hover:text-fg",
          )}
        >
          {g === "solid" ? "Solid" : GOAL_LABELS[g]}
        </button>
      ))}
    </div>
  );
}

export function CoursesEditor({ value, onChange, max = 8 }: {
  value: CourseChoice[]; onChange: (v: CourseChoice[]) => void; max?: number;
}) {
  const { data: courses, isLoading, isError, refetch } = useCourses();
  const [q, setQ] = React.useState("");
  const byId = React.useMemo(() => new Map((courses ?? []).map((c) => [c.id, c])), [courses]);
  const chosen = new Set(value.map((v) => v.course_id));
  const query = q.trim().toLowerCase().replace(/\s+/g, " ");
  const results = (courses ?? []).filter((c) =>
    !chosen.has(c.id) && (!query || `${c.code} ${c.title}`.toLowerCase().includes(query) ||
      c.code.toLowerCase().replace(" ", "").includes(query.replace(" ", ""))));

  if (isError) return <p className="text-sm text-danger">Couldn&apos;t load the course catalog. <button className="underline" onClick={() => refetch()}>Retry</button></p>;

  return (
    <div className="space-y-5">
      <div>
        <p className="mb-2 text-sm font-medium">Your courses <span className="font-normal text-fg-subtle">({value.length}/{max})</span></p>
        {value.length === 0 ? (
          <p className="rounded-[var(--radius-card)] border border-dashed border-border px-4 py-6 text-center text-sm text-fg-subtle">
            Add the courses you&apos;re taking this quarter.
          </p>
        ) : (
          <ul className="divide-y divide-border rounded-[var(--radius-card)] border border-border">
            {value.map((v) => {
              const c = byId.get(v.course_id);
              return (
                <li key={v.course_id} className="flex flex-col gap-2 px-3 py-2.5 sm:flex-row sm:items-center">
                  <div className="min-w-0 flex-1">
                    <p className="flex items-center gap-1.5 text-sm font-medium">
                      {c?.code ?? v.course_id}
                      {c && !c.is_verified && <Badge>Added by students</Badge>}
                    </p>
                    <p className="truncate text-xs text-fg-subtle">{c?.title}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <SegmentedGoal label={`Goal for ${c?.code}`} value={v.goal}
                      onChange={(goal) => onChange(value.map((x) => x.course_id === v.course_id ? { ...x, goal } : x))} />
                    <button type="button" aria-label={`Remove ${c?.code}`}
                      className="cursor-pointer rounded p-1 text-fg-subtle hover:bg-subtle hover:text-fg"
                      onClick={() => onChange(value.filter((x) => x.course_id !== v.course_id))}>
                      <X className="size-4" />
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>
      <div>
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-fg-faint" />
          <Input aria-label="Search courses" className="pl-9" placeholder="Search by code or title, e.g. CSE 123"
            value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <div className="mt-2 max-h-64 overflow-y-auto rounded-[var(--radius-card)] border border-border">
          {isLoading ? (
            <div className="space-y-2 p-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-9" />)}</div>
          ) : results.length === 0 ? (
            <p className="px-3 py-4 text-sm text-fg-subtle">No matching courses in the catalog yet.</p>
          ) : (
            <ul className="divide-y divide-border">
              {results.map((c) => (
                <li key={c.id}>
                  <button type="button" disabled={value.length >= max}
                    onClick={() => { onChange([...value, { course_id: c.id, goal: "solid" }]); setQ(""); }}
                    className="flex w-full cursor-pointer items-center gap-3 px-3 py-2 text-left hover:bg-subtle disabled:cursor-not-allowed disabled:opacity-50">
                    <span className="w-20 shrink-0 text-sm font-medium">{c.code}</span>
                    <span className="flex-1 truncate text-sm text-fg-muted">{c.title}</span>
                    {!c.is_verified && <Badge>Added by students</Badge>}
                    <Plus className="size-4 text-fg-subtle" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        {value.length < max && (
          <AddCourse
            initialCode={q}
            onAdded={(id) => {
              if (!value.some((v) => v.course_id === id)) onChange([...value, { course_id: id, goal: "solid" }]);
              setQ("");
            }}
          />
        )}
      </div>
    </div>
  );
}

/** "Can't find your course?" — adds a course to the shared catalog (unverified) and selects it. */
function AddCourse({ initialCode, onAdded }: { initialCode: string; onAdded: (courseId: string) => void }) {
  const [open, setOpen] = React.useState(false);
  const [code, setCode] = React.useState("");
  const [title, setTitle] = React.useState("");
  const [topics, setTopics] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const create = useCreateCourse();

  if (!open) {
    return (
      <button type="button" onClick={() => { setCode(initialCode.trim().toUpperCase()); setOpen(true); }}
        className="mt-2 cursor-pointer text-sm text-fg-subtle hover:text-fg">
        Can&apos;t find your course? <span className="font-medium text-accent">Add it</span>
      </button>
    );
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const c = await create.mutateAsync({
        code, title: title.trim(),
        topics: topics.split(/[,\n]/).map((t) => t.trim()).filter(Boolean),
      });
      toast.success(`${c.code} added to the catalog`);
      onAdded(c.id);
      setOpen(false);
      setCode(""); setTitle(""); setTopics("");
    } catch (err) {
      if (err instanceof ApiError && err.code === "course_exists") {
        const id = (err.details as { course_id?: string } | undefined)?.course_id;
        if (id) {
          toast(`${code.toUpperCase()} is already in the catalog, so we added it for you`);
          onAdded(id);
          setOpen(false);
          return;
        }
      }
      setError(err instanceof ApiError ? err.message : "Couldn't add the course");
    }
  }

  return (
    <form onSubmit={submit} className="mt-3 space-y-3 rounded-[var(--radius-card)] border border-border bg-subtle/50 p-3.5">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium">Add a course</p>
        <button type="button" aria-label="Close" onClick={() => setOpen(false)} className="cursor-pointer rounded p-1 text-fg-subtle hover:text-fg">
          <X className="size-4" />
        </button>
      </div>
      <div className="grid gap-3 sm:grid-cols-[140px_1fr]">
        <Field label="Code" htmlFor="new-code">
          <Input id="new-code" required maxLength={16} value={code} placeholder="MATH 394"
            onChange={(e) => setCode(e.target.value)} />
        </Field>
        <Field label="Title" htmlFor="new-title">
          <Input id="new-title" required minLength={3} maxLength={120} value={title} placeholder="Probability I"
            onChange={(e) => setTitle(e.target.value)} />
        </Field>
      </div>
      <Field label="Topics" htmlFor="new-topics" hint="Optional, comma-separated. Topics let StudySync find classmates with complementary strengths.">
        <Input id="new-topics" value={topics} placeholder="Combinatorics, Conditional probability, Random variables"
          onChange={(e) => setTopics(e.target.value)} />
      </Field>
      {error && <p className="text-sm text-danger" role="alert">{error}</p>}
      <p className="text-xs text-fg-subtle">Added courses are shared with everyone at your university.</p>
      <div className="flex justify-end">
        <Button type="submit" size="sm" loading={create.isPending} disabled={code.trim().length < 4 || title.trim().length < 3}>
          Add course
        </Button>
      </div>
    </form>
  );
}

export type Preferences = {
  environments: NonNullable<Me["environments"]>;
  group_preference: Me["group_preference"];
  preferred_group_size: number;
  discoverable: boolean;
};

export function PreferencesForm({ value, onChange }: { value: Preferences; onChange: (v: Preferences) => void }) {
  const envs = Object.keys(ENV_LABELS) as Preferences["environments"];
  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-medium">Where do you like to study?</p>
        <p className="mt-0.5 text-xs text-fg-subtle">Pick any that apply.</p>
        <div className="mt-2.5 flex flex-wrap gap-2">
          {envs.map((e) => {
            const on = value.environments.includes(e);
            return (
              <button key={e} type="button" aria-pressed={on}
                onClick={() => onChange({ ...value, environments: on ? value.environments.filter((x) => x !== e) : [...value.environments, e] })}
                className={cn(
                  "inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-full border px-3 text-sm transition-colors",
                  on ? "border-accent bg-accent-soft text-accent-fg" : "border-border bg-surface text-fg-muted hover:border-border-strong",
                )}>
                {on && <Check className="size-3.5" />}{ENV_LABELS[e]}
              </button>
            );
          })}
        </div>
      </div>
      <div>
        <p className="text-sm font-medium">Who are you looking for?</p>
        <div className="mt-2.5 grid gap-2 sm:grid-cols-3" role="radiogroup" aria-label="Partner or group">
          {(Object.keys(GROUP_PREF_LABELS) as Preferences["group_preference"][]).map((g) => (
            <button key={g} type="button" role="radio" aria-checked={value.group_preference === g}
              onClick={() => onChange({ ...value, group_preference: g })}
              className={cn(
                "cursor-pointer rounded-[var(--radius-card)] border px-3 py-2.5 text-left text-sm transition-colors",
                value.group_preference === g ? "border-accent bg-accent-soft/60 text-fg" : "border-border hover:border-border-strong",
              )}>
              {GROUP_PREF_LABELS[g]}
            </button>
          ))}
        </div>
      </div>
      <div>
        <p className="text-sm font-medium">Ideal group size</p>
        <div className="mt-2.5 flex gap-2" role="radiogroup" aria-label="Ideal group size">
          {[2, 3, 4, 5].map((n) => (
            <button key={n} type="button" role="radio" aria-checked={value.preferred_group_size === n}
              onClick={() => onChange({ ...value, preferred_group_size: n })}
              className={cn(
                "size-10 cursor-pointer rounded-[var(--radius-control)] border text-sm font-medium tabular-nums",
                value.preferred_group_size === n ? "border-accent bg-accent-soft text-accent-fg" : "border-border hover:border-border-strong",
              )}>
              {n}
            </button>
          ))}
        </div>
        <p className="mt-1.5 text-xs text-fg-subtle">Including you. 2 means one partner.</p>
      </div>
      <label className="flex items-start justify-between gap-4 rounded-[var(--radius-card)] border border-border p-3.5">
        <span>
          <span className="block text-sm font-medium">Show me in Discover</span>
          <span className="mt-0.5 block text-xs text-fg-subtle">Classmates can find you and send study requests. You can change this any time.</span>
        </span>
        <Switch checked={value.discoverable} onCheckedChange={(v) => onChange({ ...value, discoverable: v })} aria-label="Show me in Discover" />
      </label>
    </div>
  );
}

const LEVELS = [
  { n: 1, label: "Really struggling" }, { n: 2, label: "Struggling" }, { n: 3, label: "Okay" },
  { n: 4, label: "Comfortable" }, { n: 5, label: "Strong" },
];

export function LevelPicker({ value, onChange, label }: { value: number | null; onChange: (n: number | null) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex gap-1">
      {LEVELS.map((l) => (
        <button key={l.n} type="button" role="radio" aria-checked={value === l.n} title={l.label}
          aria-label={`${l.n}: ${l.label}`}
          onClick={() => onChange(value === l.n ? null : l.n)}
          className={cn(
            "size-7 cursor-pointer rounded-[4px] border text-xs font-medium tabular-nums transition-colors",
            value === l.n
              ? l.n <= 2 ? "border-amber-300 bg-warning-soft text-amber-800"
                : l.n >= 4 ? "border-accent bg-accent-soft text-accent-fg" : "border-border-strong bg-subtle text-fg"
              : "border-border text-fg-subtle hover:border-border-strong hover:text-fg",
          )}>
          {l.n}
        </button>
      ))}
    </div>
  );
}

export function levelWord(n: number): string {
  return LEVELS.find((l) => l.n === n)?.label ?? String(n);
}

/** Manual topic ratings for every topic in the student's courses. */
export function TopicEditor({ courses, value, onChange }: {
  courses: Course[]; value: Record<string, number>; onChange: (v: Record<string, number>) => void;
}) {
  return (
    <div className="space-y-4">
      <p className="text-xs text-fg-subtle">1 = really struggling, 5 = strong. Rate only topics you have a sense of; leave the rest blank.</p>
      {courses.map((c) => (
        <div key={c.id} className="rounded-[var(--radius-card)] border border-border">
          <div className="flex items-center justify-between border-b border-border px-3.5 py-2.5">
            <p className="text-sm font-medium">{c.code} <span className="font-normal text-fg-subtle">· {c.title}</span></p>
            <Badge>{c.topics.filter((t) => value[t.id]).length}/{c.topics.length} rated</Badge>
          </div>
          {c.topics.length === 0 && (
            <p className="px-3.5 py-3 text-sm text-fg-subtle">No topics listed for this course yet.</p>
          )}
          <ul className="divide-y divide-border">
            {c.topics.map((t) => (
              <li key={t.id} className="flex flex-col gap-2 px-3.5 py-2 sm:flex-row sm:items-center sm:justify-between">
                <span className="text-sm">{t.name}</span>
                <LevelPicker label={t.name} value={value[t.id] ?? null}
                  onChange={(n) => {
                    const next = { ...value };
                    if (n === null) delete next[t.id]; else next[t.id] = n;
                    onChange(next);
                  }} />
              </li>
            ))}
          </ul>
          {!c.is_verified && <AddTopic courseId={c.id} />}
        </div>
      ))}
    </div>
  );
}

function AddTopic({ courseId }: { courseId: string }) {
  const [name, setName] = React.useState("");
  const add = useAddTopic();
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await add.mutateAsync({ courseId, name: name.trim() });
      setName("");
    } catch (err) {
      toast.error((err as Error).message);
    }
  }
  return (
    <form onSubmit={submit} className="flex gap-2 border-t border-border px-3.5 py-2.5">
      <Input aria-label="New topic" className="h-8" maxLength={60} value={name} placeholder="Add a topic, e.g. Bayes' rule"
        onChange={(e) => setName(e.target.value)} />
      <Button type="submit" size="sm" variant="secondary" loading={add.isPending} disabled={name.trim().length < 2}>Add</Button>
    </form>
  );
}
