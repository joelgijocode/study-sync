import Link from "next/link";
import { ArrowRight, CalendarClock, EyeOff, Repeat2, ShieldCheck, Sparkles, UsersRound } from "lucide-react";
import { Logo } from "@/components/app/logo";
import { Button } from "@/components/ui/button";
import { Avatar, Badge } from "@/components/ui/primitives";
import { ContributionBar, ScoreBreakdown, ScorePill, SlotChips } from "@/features/matching/score";

// An illustrative match, computed with the real scoring formulas for two fictional students.
const EXAMPLE = [
  { name: "schedule", label: "Schedule overlap", score: 1, weight: 0.25,
    explanation: "You have 4.5 hours of overlapping availability each week, including Tue 3:00 pm–5:00 pm and Thu 6:00 pm–8:30 pm." },
  { name: "complementarity", label: "Complementary strengths", score: 0.67, weight: 0.2,
    explanation: "You can help them with recursion, while they can help you with inheritance." },
  { name: "shared_courses", label: "Shared courses", score: 1, weight: 0.15,
    explanation: "You share 2 courses: CSE 123 and STAT 311." },
  { name: "goals", label: "Learning goals", score: 0.75, weight: 0.15,
    explanation: "Your goals match in 1 of 2 shared courses; in STAT 311 you're aiming for mastery and they're aiming for solid understanding." },
  { name: "preferences", label: "Study preferences", score: 0.83, weight: 0.1,
    explanation: "You both enjoy quiet library study sessions; you prefer groups of 3, they prefer 4." },
];

const FACTORS = [
  { icon: CalendarClock, title: "Real overlapping free time", body: "Weekly availability is intersected block by block. Only windows of an hour or more count." },
  { icon: Repeat2, title: "Complementary strengths", body: "Pairs score higher when each can teach the other something, not just when they're equally strong." },
  { icon: UsersRound, title: "Groups scored as a whole", body: "Group suggestions weigh the weakest pair and a shared time slot, so nobody joins a group that can't meet." },
];

const STEPS = [
  { n: "1", title: "Tell us how you study", body: "Courses, goals, weekly availability and where you like to work. Takes about three minutes." },
  { n: "2", title: "Describe your strengths in your own words", body: "AI turns your description into topic ratings. You review every one before anything is saved." },
  { n: "3", title: "See ranked matches and why", body: "Every score comes with a breakdown built from real profile data. Send a request or start a group." },
];

export default function Landing() {
  return (
    <div className="bg-surface">
      <header className="sticky top-0 z-30 border-b border-border/70 bg-surface/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Logo />
          <nav className="flex items-center gap-1">
            <a href="#how" className="hidden px-3 text-sm text-fg-muted hover:text-fg sm:block">How it works</a>
            <a href="#matching" className="hidden px-3 text-sm text-fg-muted hover:text-fg sm:block">Matching</a>
            <Button asChild variant="ghost" size="sm"><Link href="/sign-in">Sign in</Link></Button>
            <Button asChild size="sm"><Link href="/sign-up">Get started</Link></Button>
          </nav>
        </div>
      </header>

      <section className="border-b border-border">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-[1.1fr_1fr]">
          <div>
            <Badge tone="accent" className="mb-5">Launching at the University of Washington</Badge>
            <h1 className="max-w-xl text-4xl font-semibold leading-[1.1] tracking-tight sm:text-5xl">
              Find study partners who actually fit how you study.
            </h1>
            <p className="mt-5 max-w-lg text-base leading-relaxed text-fg-muted">
              StudySync matches classmates on shared courses, overlapping free time and complementary strengths,
              then shows you exactly why each match makes sense.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button asChild size="lg"><Link href="/sign-up">Create your profile <ArrowRight /></Link></Button>
              <Button asChild size="lg" variant="secondary"><a href="#matching">See how matching works</a></Button>
            </div>
            <p className="mt-6 text-xs text-fg-subtle">Free for students. Your weak topics and attendance are never shown to others.</p>
          </div>

          <div className="rounded-xl border border-border bg-bg p-3 shadow-[var(--shadow-pop)]">
            <div className="rounded-[var(--radius-card)] border border-border bg-surface">
              <div className="flex items-center gap-3 border-b border-border p-4">
                <Avatar name="Maya Okafor" size={40} />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-semibold">Maya Okafor</p>
                  <p className="text-xs text-fg-subtle">Informatics · Sophomore</p>
                </div>
                <ScorePill percent={85} />
              </div>
              <div className="space-y-3 border-b border-border p-4">
                <ContributionBar components={EXAMPLE} />
                <SlotChips slots={[{ weekday: 1, start_min: 900, end_min: 1020 }, { weekday: 3, start_min: 1080, end_min: 1230 }]} />
              </div>
              <div className="p-4">
                <ScoreBreakdown components={EXAMPLE.slice(0, 3)} />
              </div>
            </div>
            <p className="px-2 pt-2 text-center text-[11px] text-fg-faint">Example match between two fictional students</p>
          </div>
        </div>
      </section>

      <section id="how" className="border-b border-border bg-bg">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 md:py-20">
          <h2 className="text-2xl font-semibold tracking-tight">How it works</h2>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {STEPS.map((s) => (
              <div key={s.n} className="rounded-[var(--radius-card)] border border-border bg-surface p-5">
                <span className="flex size-6 items-center justify-center rounded-full bg-accent-soft text-xs font-semibold text-accent-fg">{s.n}</span>
                <h3 className="mt-4 text-sm font-semibold">{s.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-fg-muted">{s.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="matching" className="border-b border-border">
        <div className="mx-auto grid max-w-6xl gap-12 px-4 py-16 sm:px-6 md:py-20 lg:grid-cols-2">
          <div>
            <h2 className="text-2xl font-semibold tracking-tight">A score you can read, not a black box</h2>
            <p className="mt-3 max-w-lg text-sm leading-relaxed text-fg-muted">
              Compatibility is a weighted average of six measurable factors. The weights are versioned and tested,
              and every explanation is generated from the two profiles, never invented.
            </p>
            <div className="mt-8 space-y-5">
              {FACTORS.map(({ icon: Icon, title, body }) => (
                <div key={title} className="flex gap-3">
                  <Icon className="mt-0.5 size-5 shrink-0 text-accent" />
                  <div>
                    <h3 className="text-sm font-semibold">{title}</h3>
                    <p className="mt-1 text-sm text-fg-muted">{body}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className="rounded-[var(--radius-card)] border border-border">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-fg-subtle">
                  <th className="px-4 py-2.5 font-medium">Factor</th>
                  <th className="px-4 py-2.5 text-right font-medium">Weight</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {[["Schedule overlap", "25%"], ["Complementary strengths", "20%"], ["Shared courses", "15%"],
                  ["Learning goals", "15%"], ["Reliability (private)", "15%"], ["Study preferences", "10%"]].map(([f, w]) => (
                  <tr key={f}>
                    <td className="px-4 py-3">{f}</td>
                    <td className="px-4 py-3 text-right tabular-nums text-fg-muted">{w}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className="border-b border-border bg-bg">
        <div className="mx-auto grid max-w-6xl gap-4 px-4 py-16 sm:px-6 md:grid-cols-3">
          {[
            { icon: Sparkles, title: "AI that only structures your words", body: "The model maps what you wrote onto your courses' topics. Ratings without a quote from your text are rejected." },
            { icon: EyeOff, title: "Private by default where it matters", body: "Others see your strengths, never your weak topics, email or attendance history." },
            { icon: ShieldCheck, title: "You stay in control", body: "Hide your profile from Discover, block anyone, and edit or remove anything you've entered." },
          ].map(({ icon: Icon, title, body }) => (
            <div key={title} className="p-1">
              <Icon className="size-5 text-fg-subtle" />
              <h3 className="mt-3 text-sm font-semibold">{title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-fg-muted">{body}</p>
            </div>
          ))}
        </div>
      </section>

      <section>
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-4 py-16 sm:px-6 md:flex-row md:items-center">
          <div>
            <h2 className="text-2xl font-semibold tracking-tight">Ready for a better study group?</h2>
            <p className="mt-2 text-sm text-fg-muted">Set up your profile and see your first matches in a few minutes.</p>
          </div>
          <Button asChild size="lg"><Link href="/sign-up">Get started <ArrowRight /></Link></Button>
        </div>
      </section>

      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-8 text-xs text-fg-subtle sm:flex-row sm:justify-between sm:px-6">
          <span>StudySync. A student portfolio project, not affiliated with the University of Washington.</span>
          <span className="flex gap-4">
            <Link href="/privacy" className="hover:text-fg">Privacy</Link>
            <Link href="/terms" className="hover:text-fg">Terms</Link>
            <a href="https://github.com/joelgijocode/study-sync" className="hover:text-fg">GitHub</a>
          </span>
        </div>
      </footer>
    </div>
  );
}
