"use client";

import Link from "next/link";
import { Inbox } from "lucide-react";
import { PageHeader } from "@/components/app/page-header";
import { Avatar, Badge, Card, Skeleton, Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/primitives";
import { EmptyState, ErrorState } from "@/components/ui/states";
import { RequestActions } from "@/features/requests/request-actions";
import { useConnections, type Connection } from "@/lib/api/hooks";
import { relativeTime } from "@/lib/format";

export default function RequestsPage() {
  const { data, isLoading, isError, error, refetch } = useConnections();
  const incoming = data?.filter((c) => c.direction === "incoming" && c.status === "pending") ?? [];
  const outgoing = data?.filter((c) => c.direction === "outgoing" && c.status === "pending") ?? [];
  const partners = data?.filter((c) => c.status === "accepted") ?? [];

  return (
    <>
      <PageHeader title="Requests" description="Study requests you've sent and received, and your current partners." />
      {isError ? <ErrorState message={(error as Error).message} onRetry={() => refetch()} /> : (
        <Tabs defaultValue={incoming.length ? "incoming" : "partners"}>
          <TabsList>
            <TabsTrigger value="incoming">Received {incoming.length > 0 && <Badge tone="accent" className="ml-1">{incoming.length}</Badge>}</TabsTrigger>
            <TabsTrigger value="outgoing">Sent</TabsTrigger>
            <TabsTrigger value="partners">Partners</TabsTrigger>
          </TabsList>
          {[
            { v: "incoming", items: incoming, empty: "No requests waiting on you." },
            { v: "outgoing", items: outgoing, empty: "You haven't sent any requests that are still pending." },
            { v: "partners", items: partners, empty: "Accepted requests show up here. Find someone in Discover." },
          ].map(({ v, items, empty }) => (
            <TabsContent key={v} value={v} className="pt-5">
              {isLoading ? <Skeleton className="h-40" /> : items.length === 0 ? (
                <Card><EmptyState icon={Inbox} title="Nothing here" description={empty} /></Card>
              ) : (
                <Card><ul className="divide-y divide-border">{items.map((c) => <RequestRow key={c.id} c={c} />)}</ul></Card>
              )}
            </TabsContent>
          ))}
        </Tabs>
      )}
    </>
  );
}

function RequestRow({ c }: { c: Connection }) {
  return (
    <li className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center">
      <Avatar name={c.other.display_name} size={36} />
      <div className="min-w-0 flex-1">
        <p className="text-sm">
          <Link href={`/students/${c.other.id}`} className="font-medium hover:underline">{c.other.display_name}</Link>
          <span className="text-fg-subtle">{c.other.major ? ` · ${c.other.major}` : ""}</span>
        </p>
        <p className="text-xs text-fg-subtle">
          {c.course ? `${c.course.code} · ` : ""}{c.status === "accepted" && c.responded_at ? `Partners since ${relativeTime(c.responded_at)}` : relativeTime(c.created_at)}
        </p>
        {c.message && <p className="mt-1.5 text-sm text-fg-muted">&ldquo;{c.message}&rdquo;</p>}
      </div>
      <RequestActions connection={c} />
    </li>
  );
}
