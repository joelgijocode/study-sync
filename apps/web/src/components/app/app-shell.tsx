"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { BarChart3, Compass, Inbox, LayoutDashboard, LogOut, Settings, Users } from "lucide-react";
import { Logo } from "./logo";
import { NotificationBell } from "./notification-bell";
import { Avatar, Skeleton } from "@/components/ui/primitives";
import { useAuth } from "@/lib/auth";
import { useConnections, useMe } from "@/lib/api/hooks";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/discover", label: "Discover", icon: Compass },
  { href: "/groups", label: "Groups", icon: Users },
  { href: "/requests", label: "Requests", icon: Inbox },
  { href: "/progress", label: "Progress", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: Settings },
];

function useIncomingCount(): number {
  const { data } = useConnections();
  return data?.filter((c) => c.direction === "incoming" && c.status === "pending").length ?? 0;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const qc = useQueryClient();
  const { signOut, email } = useAuth();
  const { data: me } = useMe();
  const incoming = useIncomingCount();

  async function handleSignOut() {
    await signOut();
    qc.clear();
    router.replace("/");
  }

  const name = me?.display_name || email || "Student";

  return (
    <div className="min-h-dvh md:pl-60">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 hidden w-60 flex-col border-r border-border bg-surface md:flex">
        <div className="flex h-14 items-center justify-between pl-5 pr-3">
          <Logo href="/dashboard" />
          <NotificationBell align="start" />
        </div>
        <nav className="flex-1 space-y-0.5 px-3 py-2" aria-label="Main">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active = pathname === href || pathname.startsWith(`${href}/`) ||
              (href === "/discover" && pathname.startsWith("/students"));
            return (
              <Link
                key={href}
                href={href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "flex h-8 items-center gap-2.5 rounded-[var(--radius-control)] px-2.5 text-sm transition-colors",
                  active ? "bg-subtle font-medium text-fg" : "text-fg-muted hover:bg-subtle hover:text-fg",
                )}
              >
                <Icon className="size-4" />
                <span className="flex-1">{label}</span>
                {href === "/requests" && incoming > 0 && (
                  <span className="rounded-full bg-accent px-1.5 text-[11px] font-semibold leading-[18px] text-white">{incoming}</span>
                )}
              </Link>
            );
          })}
        </nav>
        <div className="border-t border-border p-3">
          <div className="flex items-center gap-2.5 rounded-[var(--radius-control)] px-2 py-1.5">
            <Avatar name={name} size={28} />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">{name}</p>
              {email && <p className="truncate text-xs text-fg-subtle">{email}</p>}
            </div>
            <button
              onClick={handleSignOut}
              className="cursor-pointer rounded p-1.5 text-fg-subtle hover:bg-subtle hover:text-fg"
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut className="size-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile top bar */}
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border bg-surface/95 px-4 backdrop-blur md:hidden">
        <Logo href="/dashboard" />
        <div className="flex items-center gap-2">
          <NotificationBell />
          <button onClick={handleSignOut} className="cursor-pointer p-1.5 text-sm text-fg-muted" aria-label="Sign out">
            <LogOut className="size-4" />
          </button>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl px-4 pb-24 pt-6 sm:px-6 md:px-10 md:pb-12 md:pt-8">{children}</main>

      {/* Mobile tab bar */}
      <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-6 border-t border-border bg-surface pb-[env(safe-area-inset-bottom)] md:hidden" aria-label="Main">
        {NAV.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`);
          return (
            <Link key={href} href={href} className={cn("relative flex flex-col items-center gap-0.5 py-2 text-[11px]", active ? "text-fg" : "text-fg-subtle")}>
              <Icon className="size-5" />
              {label}
              {href === "/requests" && incoming > 0 && (
                <span className="absolute right-[calc(50%-18px)] top-1.5 size-2 rounded-full bg-accent" />
              )}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

export function FullPageLoader() {
  return (
    <div className="mx-auto max-w-6xl space-y-4 p-10" aria-busy="true" aria-label="Loading">
      <Skeleton className="h-7 w-48" />
      <Skeleton className="h-4 w-80" />
      <div className="grid gap-4 pt-6 md:grid-cols-3">
        <Skeleton className="h-32" />
        <Skeleton className="h-32" />
        <Skeleton className="h-32" />
      </div>
    </div>
  );
}

/** Redirects to sign-in when signed out and to onboarding until it's finished. */
export function useRequireAuth({ requireOnboarded }: { requireOnboarded: boolean }) {
  const { status } = useAuth();
  const router = useRouter();
  const me = useMe(status === "signed-in");
  React.useEffect(() => {
    if (status === "signed-out") router.replace("/sign-in");
  }, [status, router]);
  React.useEffect(() => {
    if (!me.data) return;
    if (requireOnboarded && !me.data.onboarding.completed) router.replace("/onboarding");
    if (!requireOnboarded && me.data.onboarding.completed) router.replace("/dashboard");
  }, [me.data, requireOnboarded, router]);
  const ready = status === "signed-in" && !!me.data &&
    (requireOnboarded ? me.data.onboarding.completed : !me.data.onboarding.completed);
  return { ready, me, status };
}
