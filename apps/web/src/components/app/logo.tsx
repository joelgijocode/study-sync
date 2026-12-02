import Link from "next/link";
import { cn } from "@/lib/utils";

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={cn("size-6", className)} aria-hidden>
      <rect width="24" height="24" rx="6" fill="var(--color-accent)" />
      <circle cx="9" cy="12" r="4.25" fill="none" stroke="white" strokeWidth="2" />
      <circle cx="15" cy="12" r="4.25" fill="none" stroke="white" strokeWidth="2" opacity="0.7" />
    </svg>
  );
}

export function Logo({ href = "/", className }: { href?: string; className?: string }) {
  return (
    <Link href={href} className={cn("inline-flex items-center gap-2 font-semibold tracking-tight text-fg", className)}>
      <LogoMark />
      <span>StudySync</span>
    </Link>
  );
}
