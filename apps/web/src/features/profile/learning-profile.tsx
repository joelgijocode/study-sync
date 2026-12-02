"use client";

import * as React from "react";
import { PenLine, Quote, Sparkles, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge, Textarea } from "@/components/ui/primitives";
import { ApiError } from "@/lib/api/client";
import {
  useConfirmDraft, useCourses, useCreateDraft, useSetTopics, type Course, type Draft, type Me,
} from "@/lib/api/hooks";
import { cn } from "@/lib/utils";
import { LevelPicker, TopicEditor } from "./editors";

type Item = Draft["items"][number];

const PLACEHOLDER =
  "e.g. I'm comfortable with recursion and linked lists, but runtime analysis still confuses me. " +
  "In STAT 311 I'm fine with probability and struggle with hypothesis testing. I want to get an A in CSE 123.";

/**
 * Students describe strengths in their own words; the API proposes topic ratings with quotes as
 * evidence; nothing is saved until the student confirms. Manual entry is always available.
 */
export function LearningProfileEditor({ me, onSaved }: { me: Me; onSaved?: () => void }) {
  const { data: catalog } = useCourses();
  const myCourses: Course[] = React.useMemo(() => {
    const ids = new Set(me.courses.map((c) => c.course.id));
    return (catalog ?? []).filter((c) => ids.has(c.id));
  }, [catalog, me.courses]);

  const [mode, setMode] = React.useState<"describe" | "review" | "manual">(me.topics.length ? "manual" : "describe");
  const [text, setText] = React.useState("");
  const [draft, setDraft] = React.useState<Draft | null>(null);
  const [items, setItems] = React.useState<Item[]>([]);
  const [aiError, setAiError] = React.useState<string | null>(null);
  const [manual, setManual] = React.useState<Record<string, number>>(
    () => Object.fromEntries(me.topics.map((t) => [t.topic_id, t.level])),
  );

  const createDraft = useCreateDraft();
  const confirm = useConfirmDraft();
  const setTopics = useSetTopics();

  async function generate() {
    setAiError(null);
    try {
      const d = await createDraft.mutateAsync({ text, course_ids: me.courses.map((c) => c.course.id) });
      setDraft(d);
      setItems(d.items);
      setMode("review");
    } catch (err) {
      setAiError(err instanceof ApiError ? err.message : "Couldn't analyze your description.");
    }
  }

  async function confirmDraft() {
    if (!draft) return;
    try {
      await confirm.mutateAsync({ id: draft.id, ratings: items.map((i) => ({ topic_id: i.topic_id, level: i.level })) });
      toast.success("Learning profile saved");
      onSaved?.();
    } catch (err) {
      toast.error((err as Error).message);
    }
  }

  async function saveManual() {
    try {
      await setTopics.mutateAsync(Object.entries(manual).map(([topic_id, level]) => ({ topic_id, level })));
      toast.success("Topic ratings saved");
      onSaved?.();
    } catch (err) {
      toast.error((err as Error).message);
    }
  }

  if (mode === "manual") {
    return (
      <div className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-fg-muted">Rate the topics in your courses.</p>
          <Button variant="ghost" size="sm" onClick={() => setMode("describe")}><Sparkles />Describe in your own words instead</Button>
        </div>
        <TopicEditor courses={myCourses} value={manual} onChange={setManual} />
        <div className="flex justify-end">
          <Button onClick={saveManual} loading={setTopics.isPending} disabled={Object.keys(manual).length === 0}>
            Save {Object.keys(manual).length} rating{Object.keys(manual).length === 1 ? "" : "s"}
          </Button>
        </div>
      </div>
    );
  }

  if (mode === "review" && draft) {
    return (
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="accent"><Sparkles className="size-3" />{draft.provider === "openai" ? "AI draft" : "Draft from your text"}</Badge>
          <p className="text-sm text-fg-muted">Check each rating. Only what you confirm is saved.</p>
        </div>
        {items.length === 0 ? (
          <div className="rounded-[var(--radius-card)] border border-dashed border-border px-4 py-6 text-center text-sm text-fg-muted">
            We couldn&apos;t match anything you wrote to your courses&apos; topics. Try naming specific topics, or rate them manually.
          </div>
        ) : (
          <ul className="divide-y divide-border rounded-[var(--radius-card)] border border-border">
            {items.map((it) => (
              <li key={it.topic_id} className="flex flex-col gap-2 p-3.5 sm:flex-row sm:items-start">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{it.topic_name} <span className="font-normal text-fg-subtle">· {it.course_code}</span></p>
                  <p className="mt-1 flex gap-1.5 text-xs text-fg-subtle">
                    <Quote className="mt-0.5 size-3 shrink-0" /><span className="italic">{it.evidence}</span>
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <LevelPicker label={it.topic_name} value={it.level}
                    onChange={(n) => n && setItems(items.map((x) => x.topic_id === it.topic_id ? { ...x, level: n } : x))} />
                  <button type="button" aria-label={`Remove ${it.topic_name}`}
                    className="cursor-pointer rounded p-1.5 text-fg-subtle hover:bg-subtle hover:text-fg"
                    onClick={() => setItems(items.filter((x) => x.topic_id !== it.topic_id))}>
                    <Trash2 className="size-4" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
        {draft.rejected.length > 0 && (
          <p className="text-xs text-fg-subtle">
            {draft.rejected.length} suggestion{draft.rejected.length === 1 ? " was" : "s were"} discarded because they
            couldn&apos;t be traced to your text or your courses.
          </p>
        )}
        <div className="flex flex-wrap justify-between gap-2">
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => setMode("describe")}>Edit description</Button>
            <Button variant="ghost" onClick={() => {
              setManual(Object.fromEntries(items.map((i) => [i.topic_id, i.level])));
              setMode("manual");
            }}><PenLine />Adjust manually</Button>
          </div>
          <Button onClick={confirmDraft} loading={confirm.isPending} disabled={items.length === 0}>
            Confirm {items.length} rating{items.length === 1 ? "" : "s"}
          </Button>
        </div>
      </div>
    );
  }

  const tooShort = text.trim().length < 20;
  return (
    <div className="space-y-4">
      <div>
        <label htmlFor="lp-text" className="text-sm font-medium">In your own words: what do you understand well, and where do you need help?</label>
        <p className="mt-0.5 text-xs text-fg-subtle">
          Mention specific topics from {me.courses.map((c) => c.course.code).join(", ")}. Your text is only used to draft ratings you&apos;ll review.
        </p>
        <Textarea id="lp-text" className="mt-2.5 min-h-36" maxLength={4000} value={text}
          onChange={(e) => setText(e.target.value)} placeholder={PLACEHOLDER} />
        <p className={cn("mt-1 text-right text-xs tabular-nums", text.length > 3800 ? "text-warning" : "text-fg-faint")}>{text.length}/4000</p>
      </div>
      {aiError && (
        <div role="alert" className="rounded-[var(--radius-control)] border border-amber-200 bg-warning-soft px-3 py-2 text-sm text-amber-800">
          {aiError}
        </div>
      )}
      <div className="flex flex-wrap justify-between gap-2">
        <Button variant="ghost" onClick={() => setMode("manual")}><PenLine />Rate topics manually</Button>
        <Button onClick={generate} loading={createDraft.isPending} disabled={tooShort}><Sparkles />Draft my profile</Button>
      </div>
    </div>
  );
}
