"use client";

import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { useRespondRequest, type Connection } from "@/lib/api/hooks";

export function RequestActions({ connection }: { connection: Connection }) {
  const respond = useRespondRequest();
  const act = (action: "accept" | "decline" | "cancel", done: string) =>
    respond.mutate({ id: connection.id, action }, {
      onSuccess: () => toast(done),
      onError: (e) => toast.error((e as Error).message),
    });
  const busy = respond.isPending ? respond.variables?.action : undefined;
  const first = connection.other.display_name.split(" ")[0];

  if (connection.status === "pending" && connection.direction === "incoming") {
    return (
      <div className="flex gap-2">
        <Button size="sm" loading={busy === "accept"} disabled={!!busy} onClick={() => act("accept", `You and ${first} are now study partners`)}>Accept</Button>
        <Button size="sm" variant="secondary" loading={busy === "decline"} disabled={!!busy} onClick={() => act("decline", "Request declined")}>Decline</Button>
      </div>
    );
  }
  if (connection.status === "pending") {
    return <Button size="sm" variant="secondary" loading={busy === "cancel"} onClick={() => act("cancel", "Request withdrawn")}>Withdraw</Button>;
  }
  if (connection.status === "accepted") {
    return <Button size="sm" variant="ghost" loading={busy === "cancel"} onClick={() => act("cancel", `Disconnected from ${first}`)}>Disconnect</Button>;
  }
  return null;
}
