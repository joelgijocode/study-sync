"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Field, Input, NativeSelect, Switch, Textarea } from "@/components/ui/primitives";
import { useCreateGroup, useMe } from "@/lib/api/hooks";

export function CreateGroupDialog({ defaultCourseId }: { defaultCourseId?: string | null }) {
  const router = useRouter();
  const { data: me } = useMe();
  const create = useCreateGroup();
  const [open, setOpen] = React.useState(false);
  const [courseId, setCourseId] = React.useState(defaultCourseId ?? me?.courses[0]?.course.id ?? "");
  const [name, setName] = React.useState("");
  const [description, setDescription] = React.useState("");
  const [maxSize, setMaxSize] = React.useState(4);
  const [isOpen, setIsOpen] = React.useState(true);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      const g = await create.mutateAsync({ course_id: courseId, name: name.trim(), description: description.trim() || null, max_size: maxSize, is_open: isOpen });
      toast.success("Group created");
      setOpen(false);
      router.push(`/groups/${g.id}`);
    } catch (err) {
      toast.error((err as Error).message);
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild><Button><Plus />New group</Button></DialogTrigger>
      <DialogContent title="Create a study group" description="You'll get member suggestions ranked by how well they fit the group.">
        <form onSubmit={submit} className="space-y-4">
          <Field label="Course" htmlFor="g-course">
            <NativeSelect id="g-course" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
              {me?.courses.map((c) => <option key={c.course.id} value={c.course.id}>{c.course.code} · {c.course.title}</option>)}
            </NativeSelect>
          </Field>
          <Field label="Name" htmlFor="g-name">
            <Input id="g-name" required minLength={2} maxLength={80} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Midterm 2 prep" />
          </Field>
          <Field label="Description" htmlFor="g-desc" hint="Optional. What will you focus on?">
            <Textarea id="g-desc" className="min-h-16" maxLength={500} value={description} onChange={(e) => setDescription(e.target.value)} />
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Max members" htmlFor="g-size">
              <NativeSelect id="g-size" value={maxSize} onChange={(e) => setMaxSize(Number(e.target.value))}>
                {[3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
              </NativeSelect>
            </Field>
            <div className="space-y-1.5">
              <span className="text-sm font-medium">Open to classmates</span>
              <div className="flex h-9 items-center"><Switch checked={isOpen} onCheckedChange={setIsOpen} aria-label="Open to classmates" /></div>
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-1">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" loading={create.isPending} disabled={name.trim().length < 2 || !courseId}>Create group</Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
