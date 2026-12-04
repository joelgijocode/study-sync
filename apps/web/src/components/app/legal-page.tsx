import Link from "next/link";
import { Logo } from "./logo";

export function LegalPage({ title, updated, children }: { title: string; updated: string; children: React.ReactNode }) {
  return (
    <div className="min-h-dvh bg-bg">
      <header className="mx-auto flex h-14 max-w-3xl items-center px-4 sm:px-6"><Logo /></header>
      <main className="mx-auto max-w-3xl px-4 pb-16 pt-6 sm:px-6">
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-1 text-sm text-fg-subtle">Last updated {updated}</p>
        <div className="legal mt-8 space-y-6 text-sm leading-6 text-fg-muted [&_h2]:mb-2 [&_h2]:text-base [&_h2]:font-semibold [&_h2]:text-fg [&_li]:ml-5 [&_li]:list-disc">
          {children}
        </div>
        <p className="mt-12 text-sm"><Link href="/" className="text-accent hover:underline">← Back to StudySync</Link></p>
      </main>
    </div>
  );
}
