"use client";

import { AppShell, FullPageLoader, useRequireAuth } from "@/components/app/app-shell";
import { ErrorState } from "@/components/ui/states";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { ready, me } = useRequireAuth({ requireOnboarded: true });
  if (me.isError) {
    return <ErrorState message={(me.error as Error).message} onRetry={() => me.refetch()} className="min-h-dvh justify-center" />;
  }
  if (!ready) return <FullPageLoader />;
  return <AppShell>{children}</AppShell>;
}
