"use client";

import * as React from "react";
import { Check, Send } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Field, NativeSelect, Textarea } from "@/components/ui/primitives";
import { useRespondRequest, useSendRequest, type Match } from "@/lib/api/hooks";
import { ApiError } from "@/lib/api/client";

export function RequestButton({ match }: { match: Match }) {
  const [open, setOpen] = React.useState(false);
  const [courseId, setCourseId] = React.useState(match.shared_courses[0]?.id ?? "");
  const [message, setMessage] = React.useState("");
  const send = useSendRequest();
  const respond = useRespondRequest();
  const first = match.student.display_name.split(" ")[0];

  if (match.connection_status === "accepted") {
    return <Button variant="secondary" disabled><Check />Study partners</Button>;
  }
  if (match.connection_status === "pending") {
    return (
      <Button
        variant="secondary"
        loading={respond.isPending}
        onClick={() => match.connection_id && respond.mutate(
          { id: match.connection_id, action: "cancel" },
          { onSuccess: () => toast("Request withdrawn"), onError: (e) => toast.error((e as Error).message) },
        )}
      >
        Request pending · Withdraw
      </Button>
    );
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await send.mutateAsync({ addressee_id: match.student.id, course_id: courseId || null, message: message.trim() || null });
      toast.success(`Study request sent to ${first}`);
      setOpen(false);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Couldn't send the request");
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button><Send />Send study request</Button>
      </DialogTrigger>
      <DialogContent title={`Study with ${first}?`} description="They'll see your name, major and the message below.">
        <form onSubmit={submit} className="space-y-4">
          {match.shared_courses.length > 0 && (
            <Field label="Course" htmlFor="req-course">
              <NativeSelect id="req-course" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
                {match.shared_courses.map((c) => <option key={c.id} value={c.id}>{c.code} · {c.title}</option>)}
                <option value="">Not about a specific course</option>
              </NativeSelect>
            </Field>
          )}
          <Field label="Message" htmlFor="req-msg" hint="Optional. Suggest a time that works for both of you.">
            <Textarea
              id="req-msg"
              maxLength={500}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder={`Hi ${first}, want to go over problem sets together this week?`}
            />
          </Field>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" loading={send.isPending}>Send request</Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
