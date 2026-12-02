"use client";

import * as React from "react";
import { ArrowLeft, Check } from "lucide-react";
import { toast } from "sonner";
import { Logo } from "@/components/app/logo";
import { FullPageLoader, useRequireAuth } from "@/components/app/app-shell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/primitives";
import { ErrorState } from "@/components/ui/states";
import { AvailabilityGrid } from "@/features/profile/availability-grid";
import { BasicsForm, CoursesEditor, PreferencesForm, type Basics, type CourseChoice, type Preferences } from "@/features/profile/editors";
import { LearningProfileEditor } from "@/features/profile/learning-profile";
import {
  useCompleteOnboarding, useSetAvailability, useSetCourses, useUpdateProfile, type Me,
} from "@/lib/api/hooks";
import type { Slot } from "@/lib/format";
import { cn } from "@/lib/utils";

const STEPS = [
  { id: "basics", title: "About you", description: "The basics classmates will see." },
  { id: "courses", title: "Courses and goals", description: "What you're taking and what you're aiming for in each." },
  { id: "availability", title: "Weekly availability", description: "When you're usually free to study. Matching uses overlaps of an hour or more." },
  { id: "preferences", title: "Study preferences", description: "How and where you like to work." },
  { id: "learning", title: "Learning profile", description: "Your strengths and where you'd like help. Used to find complementary partners." },
] as const;

function firstIncomplete(me: Me): number {
  const o = me.onboarding;
  const done = [o.has_basics, o.has_courses, o.has_availability, o.has_preferences, o.has_learning_profile];
  const i = done.indexOf(false);
  return i === -1 ? STEPS.length : i;
}

export default function OnboardingPage() {
  const { ready, me } = useRequireAuth({ requireOnboarded: false });
  if (me.isError) return <ErrorState message={(me.error as Error).message} onRetry={() => me.refetch()} className="min-h-dvh justify-center" />;
  if (!ready || !me.data) return <FullPageLoader />;
  return <Onboarding me={me.data} />;
}

function Onboarding({ me }: { me: Me }) {
  const [step, setStep] = React.useState(() => firstIncomplete(me));
  const [basics, setBasics] = React.useState<Basics>({ display_name: me.display_name, year: me.year, major: me.major ?? "" });
  const [courses, setCourses] = React.useState<CourseChoice[]>(me.courses.map((c) => ({ course_id: c.course.id, goal: c.goal })));
  const [slots, setSlots] = React.useState<Slot[]>(me.availability);
  const [prefs, setPrefs] = React.useState<Preferences>({
    environments: me.environments.length ? me.environments : [],
    group_preference: me.group_preference,
    preferred_group_size: me.preferred_group_size,
    discoverable: me.discoverable,
  });

  const updateProfile = useUpdateProfile();
  const setCoursesM = useSetCourses();
  const setAvailability = useSetAvailability();
  const complete = useCompleteOnboarding();
  const saving = updateProfile.isPending || setCoursesM.isPending || setAvailability.isPending;

  async function next() {
    try {
      if (step === 0) await updateProfile.mutateAsync({ ...basics, display_name: basics.display_name.trim(), university_id: "uw" });
      if (step === 1) await setCoursesM.mutateAsync(courses);
      if (step === 2) await setAvailability.mutateAsync(slots);
      if (step === 3) await updateProfile.mutateAsync(prefs);
      setStep((s) => s + 1);
      window.scrollTo({ top: 0 });
    } catch (err) {
      toast.error((err as Error).message);
    }
  }

  async function finish() {
    try {
      await complete.mutateAsync(); // the auth guard then routes to the dashboard
    } catch (err) {
      toast.error((err as Error).message);
    }
  }

  const canContinue = [
    basics.display_name.trim().length > 0 && !!basics.year,
    courses.length > 0,
    slots.length > 0,
    prefs.environments.length > 0,
    true,
  ][step];

  const current = STEPS[step];

  return (
    <div className="min-h-dvh bg-bg">
      <header className="border-b border-border bg-surface">
        <div className="mx-auto flex h-14 max-w-3xl items-center justify-between px-4">
          <Logo href="/" />
          <span className="text-xs text-fg-subtle tabular-nums">{Math.min(step + 1, STEPS.length)} of {STEPS.length}</span>
        </div>
      </header>
      <div className="mx-auto max-w-3xl px-4 py-8">
        <ol className="mb-8 grid grid-cols-5 gap-1.5" aria-label="Onboarding progress">
          {STEPS.map((s, i) => (
            <li key={s.id}>
              <div className={cn("h-1 rounded-full", i < step ? "bg-accent" : i === step ? "bg-accent/50" : "bg-muted")} />
              <p className={cn("mt-2 hidden text-xs sm:block", i <= step ? "text-fg" : "text-fg-faint")}>{s.title}</p>
            </li>
          ))}
        </ol>

        {step < STEPS.length ? (
          <Card className="p-5 sm:p-7">
            <h1 className="text-lg font-semibold tracking-tight">{current.title}</h1>
            <p className="mt-1 text-sm text-fg-subtle">{current.description}</p>
            <div className="mt-6">
              {step === 0 && <BasicsForm value={basics} onChange={setBasics} />}
              {step === 1 && <CoursesEditor value={courses} onChange={setCourses} />}
              {step === 2 && <AvailabilityGrid value={slots} onChange={setSlots} />}
              {step === 3 && <PreferencesForm value={prefs} onChange={setPrefs} />}
              {step === 4 && <LearningProfileEditor me={me} onSaved={() => setStep(STEPS.length)} />}
            </div>
            <div className="mt-8 flex items-center justify-between border-t border-border pt-5">
              <Button variant="ghost" onClick={() => setStep((s) => Math.max(0, s - 1))} disabled={step === 0}>
                <ArrowLeft />Back
              </Button>
              {step < 4 && <Button onClick={next} loading={saving} disabled={!canContinue}>Continue</Button>}
            </div>
          </Card>
        ) : (
          <Card className="p-8 text-center">
            <div className="mx-auto flex size-10 items-center justify-center rounded-full bg-success-soft text-success">
              <Check className="size-5" />
            </div>
            <h1 className="mt-4 text-lg font-semibold">Your profile is ready</h1>
            <p className="mx-auto mt-2 max-w-sm text-sm text-fg-muted">
              We&apos;ll rank classmates in {me.courses.map((c) => c.course.code).join(", ")} by schedule overlap,
              complementary strengths and goals. You can edit anything later in Settings.
            </p>
            <div className="mt-6 flex justify-center gap-2">
              <Button variant="secondary" onClick={() => setStep(4)}>Review learning profile</Button>
              <Button onClick={finish} loading={complete.isPending}>See my matches</Button>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
