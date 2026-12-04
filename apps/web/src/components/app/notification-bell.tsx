"use client";

import * as React from "react";
import Link from "next/link";
import * as Popover from "@radix-ui/react-popover";
import { Bell, CalendarCheck, CalendarX, Inbox, UserPlus, UsersRound } from "lucide-react";
import { useMarkNotificationsRead, useNotifications, type Notification } from "@/lib/api/hooks";
import { relativeTime } from "@/lib/format";
import { cn } from "@/lib/utils";

const ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  request_received: Inbox,
  request_accepted: UserPlus,
  group_joined: UsersRound,
  session_scheduled: CalendarCheck,
  session_cancelled: CalendarX,
};

export function NotificationBell({ className, align = "end" }: { className?: string; align?: "start" | "end" }) {
  const { data } = useNotifications();
  const markRead = useMarkNotificationsRead();
  const [open, setOpen] = React.useState(false);
  const unread = data?.unread ?? 0;

  function select(n: Notification) {
    if (!n.read) markRead.mutate([n.id]);
    setOpen(false);
  }

  return (
    <Popover.Root open={open} onOpenChange={setOpen}>
      <Popover.Trigger
        className={cn("relative cursor-pointer rounded p-1.5 text-fg-subtle hover:bg-subtle hover:text-fg", className)}
        aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"}>
        <Bell className="size-4" />
        {unread > 0 && (
          <span className="absolute -right-0.5 -top-0.5 min-w-4 rounded-full bg-accent px-1 text-center text-[10px] font-semibold leading-4 text-white">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align={align} sideOffset={8} collisionPadding={12}
          className="z-50 w-[min(22rem,calc(100vw-2rem))] overflow-hidden rounded-[var(--radius-card)] border border-border bg-surface shadow-lg">
          <div className="flex items-center justify-between border-b border-border px-4 py-2.5">
            <p className="text-sm font-semibold">Notifications</p>
            {unread > 0 && (
              <button className="cursor-pointer text-xs text-accent hover:underline" onClick={() => markRead.mutate(undefined)}>
                Mark all read
              </button>
            )}
          </div>
          {!data?.items.length ? (
            <p className="px-4 py-8 text-center text-sm text-fg-subtle">You&apos;re all caught up.</p>
          ) : (
            <ul className="max-h-96 divide-y divide-border overflow-y-auto">
              {data.items.map((n) => {
                const Icon = ICONS[n.kind] ?? Bell;
                const body = (
                  <div className={cn("flex gap-3 px-4 py-3 hover:bg-subtle", !n.read && "bg-accent-soft/40")}>
                    <Icon className={cn("mt-0.5 size-4 shrink-0", n.read ? "text-fg-subtle" : "text-accent")} />
                    <div className="min-w-0 flex-1">
                      <p className={cn("text-sm", !n.read && "font-medium")}>{n.title}</p>
                      {n.body && <p className="truncate text-xs text-fg-subtle">{n.body}</p>}
                      <p className="mt-0.5 text-[11px] text-fg-subtle">{relativeTime(n.created_at)}</p>
                    </div>
                    {!n.read && <span className="mt-1.5 size-2 shrink-0 rounded-full bg-accent" aria-label="Unread" />}
                  </div>
                );
                return (
                  <li key={n.id}>
                    {n.link ? <Link href={n.link} onClick={() => select(n)}>{body}</Link>
                      : <button className="w-full cursor-pointer text-left" onClick={() => select(n)}>{body}</button>}
                  </li>
                );
              })}
            </ul>
          )}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
