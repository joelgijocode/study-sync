import Link from "next/link";
import { Logo } from "@/components/app/logo";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="flex min-h-dvh flex-col items-center justify-center bg-bg px-4 text-center">
      <Logo className="mb-8" />
      <p className="text-sm font-medium text-accent">404</p>
      <h1 className="mt-2 text-xl font-semibold">This page doesn&apos;t exist</h1>
      <p className="mt-2 text-sm text-fg-subtle">Check the address, or head back to your dashboard.</p>
      <Button asChild className="mt-6"><Link href="/dashboard">Go to dashboard</Link></Button>
    </div>
  );
}
