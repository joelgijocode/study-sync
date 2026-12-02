import Link from "next/link";
import { ArrowRight, Check, Clock } from "lucide-react";
import type { Match } from "@/lib/api/hooks";
import { Avatar, Badge, Card } from "@/components/ui/primitives";
import { YEAR_LABELS, hours } from "@/lib/format";
import { ContributionBar, ScorePill } from "./score";

export function MatchCard({ match }: { match: Match }) {
  const s = match.student;
  const helpLine = [
    match.they_can_help.length > 0 && `Can help you with ${match.they_can_help.slice(0, 2).map((t) => t.topic_name).join(", ")}`,
    match.you_can_help.length > 0 && `You can help with ${match.you_can_help.slice(0, 2).map((t) => t.topic_name).join(", ")}`,
  ].filter(Boolean) as string[];

  return (
    <Card className="group flex flex-col p-4 transition-colors hover:border-border-strong">
      <Link href={`/students/${s.id}`} className="flex flex-1 flex-col outline-none" aria-label={`${s.display_name}, ${match.percent}% compatible`}>
        <div className="flex items-start gap-3">
          <Avatar name={s.display_name} size={36} />
          <div className="min-w-0 flex-1">
            <div className="flex items-center justify-between gap-2">
              <p className="truncate text-sm font-semibold">{s.display_name}</p>
              <ScorePill percent={match.percent} />
            </div>
            <p className="truncate text-xs text-fg-subtle">
              {[s.major, s.year && YEAR_LABELS[s.year]].filter(Boolean).join(" · ")}
            </p>
          </div>
        </div>
        <ContributionBar components={match.components} className="mt-3" />
        <div className="mt-3 flex flex-wrap gap-1.5">
          {match.shared_courses.map((c) => (
            <Badge key={c.id}>{c.code}</Badge>
          ))}
          {match.overlap_minutes > 0 && (
            <Badge tone="neutral"><Clock className="size-3" />{hours(match.overlap_minutes)}/wk overlap</Badge>
          )}
          {match.connection_status === "accepted" && <Badge tone="success"><Check className="size-3" />Partner</Badge>}
          {match.connection_status === "pending" && <Badge tone="warning">Request pending</Badge>}
        </div>
        <div className="mt-3 flex-1 space-y-1">
          {helpLine.length > 0 ? (
            helpLine.map((l) => <p key={l} className="line-clamp-1 text-sm text-fg-muted">{l}</p>)
          ) : (
            <p className="line-clamp-2 text-sm text-fg-muted">{match.reasons[0]}</p>
          )}
        </div>
        <span className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-fg-subtle group-hover:text-accent">
          View breakdown <ArrowRight className="size-3" />
        </span>
      </Link>
    </Card>
  );
}
