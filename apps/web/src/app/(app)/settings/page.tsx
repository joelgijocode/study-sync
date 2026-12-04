"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { PageHeader } from "@/components/app/page-header";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Avatar, Card, CardHeader, Field, Input, Tabs, TabsContent, TabsList, TabsTrigger, Textarea } from "@/components/ui/primitives";
import { AvailabilityGrid } from "@/features/profile/availability-grid";
import { BasicsForm, CoursesEditor, PreferencesForm, type Basics, type CourseChoice, type Preferences } from "@/features/profile/editors";
import { LearningProfileEditor } from "@/features/profile/learning-profile";
import { useAuth } from "@/lib/auth";
import {
  useBlocked, useDeleteAccount, useMe, useSetAvailability, useSetCourses, useUnblock, useUpdateProfile, type Me,
} from "@/lib/api/hooks";
import type { Slot } from "@/lib/format";

export default function SettingsPage() {
  const { data: me } = useMe();
  if (!me) return null;
  return (
    <>
      <PageHeader title="Settings" description="Edit your profile, schedule and privacy." />
      <Tabs defaultValue="profile">
        <TabsList className="overflow-x-auto">
          <TabsTrigger value="profile">Profile</TabsTrigger>
          <TabsTrigger value="courses">Courses</TabsTrigger>
          <TabsTrigger value="availability">Availability</TabsTrigger>
          <TabsTrigger value="learning">Learning profile</TabsTrigger>
          <TabsTrigger value="privacy">Privacy</TabsTrigger>
          <TabsTrigger value="account">Account</TabsTrigger>
        </TabsList>
        <div className="max-w-3xl pt-6">
          <TabsContent value="profile"><ProfileTab me={me} /></TabsContent>
          <TabsContent value="courses"><CoursesTab me={me} /></TabsContent>
          <TabsContent value="availability"><AvailabilityTab me={me} /></TabsContent>
          <TabsContent value="learning">
            <Card className="p-5"><LearningProfileEditor me={me} /></Card>
          </TabsContent>
          <TabsContent value="privacy"><PrivacyTab me={me} /></TabsContent>
          <TabsContent value="account"><AccountTab me={me} /></TabsContent>
        </div>
      </Tabs>
    </>
  );
}

function SaveBar({ dirty, pending, onSave }: { dirty: boolean; pending: boolean; onSave: () => void }) {
  return (
    <div className="flex items-center justify-end gap-3 border-t border-border px-5 py-3">
      {dirty && <span className="text-xs text-fg-subtle">Unsaved changes</span>}
      <Button onClick={onSave} loading={pending} disabled={!dirty}>Save changes</Button>
    </div>
  );
}

function ProfileTab({ me }: { me: Me }) {
  const update = useUpdateProfile();
  const [basics, setBasics] = React.useState<Basics>({ display_name: me.display_name, year: me.year, major: me.major ?? "" });
  const [bio, setBio] = React.useState(me.bio ?? "");
  const [prefs, setPrefs] = React.useState<Preferences>({
    environments: me.environments, group_preference: me.group_preference,
    preferred_group_size: me.preferred_group_size, discoverable: me.discoverable,
  });
  const dirty = JSON.stringify([basics, bio, prefs]) !== JSON.stringify([
    { display_name: me.display_name, year: me.year, major: me.major ?? "" }, me.bio ?? "",
    { environments: me.environments, group_preference: me.group_preference, preferred_group_size: me.preferred_group_size, discoverable: me.discoverable },
  ]);
  return (
    <Card>
      <div className="space-y-6 p-5">
        <BasicsForm value={basics} onChange={setBasics} />
        <Field label="Short bio" htmlFor="bio" hint="Optional. How you like to study, what you're working toward.">
          <Textarea id="bio" maxLength={500} className="min-h-20" value={bio} onChange={(e) => setBio(e.target.value)} />
        </Field>
        <PreferencesForm value={prefs} onChange={setPrefs} />
      </div>
      <SaveBar dirty={dirty} pending={update.isPending} onSave={() => update.mutate(
        { ...basics, display_name: basics.display_name.trim(), bio: bio.trim() || null, ...prefs },
        { onSuccess: () => toast.success("Profile saved"), onError: (e) => toast.error((e as Error).message) },
      )} />
    </Card>
  );
}

function CoursesTab({ me }: { me: Me }) {
  const save = useSetCourses();
  const initial = me.courses.map((c) => ({ course_id: c.course.id, goal: c.goal }));
  const [courses, setCourses] = React.useState<CourseChoice[]>(initial);
  const dirty = JSON.stringify(courses) !== JSON.stringify(initial);
  return (
    <Card>
      <div className="p-5">
        <CoursesEditor value={courses} onChange={setCourses} />
        <p className="mt-4 text-xs text-fg-subtle">Removing a course also removes your topic ratings for it.</p>
      </div>
      <SaveBar dirty={dirty && courses.length > 0} pending={save.isPending} onSave={() => save.mutate(courses, {
        onSuccess: () => toast.success("Courses saved"), onError: (e) => toast.error((e as Error).message),
      })} />
    </Card>
  );
}

function AvailabilityTab({ me }: { me: Me }) {
  const save = useSetAvailability();
  const [slots, setSlots] = React.useState<Slot[]>(me.availability);
  const dirty = JSON.stringify(slots) !== JSON.stringify(me.availability);
  return (
    <Card>
      <div className="p-5"><AvailabilityGrid value={slots} onChange={setSlots} /></div>
      <SaveBar dirty={dirty} pending={save.isPending} onSave={() => save.mutate(slots, {
        onSuccess: () => toast.success("Availability saved"), onError: (e) => toast.error((e as Error).message),
      })} />
    </Card>
  );
}

function PrivacyTab({ me }: { me: Me }) {
  const blocked = useBlocked();
  const unblock = useUnblock();
  return (
    <div className="space-y-6">
      <Card>
        <CardHeader title="What classmates can see" />
        <ul className="space-y-2 p-5 text-sm text-fg-muted">
          <li>Visible: name, major, year, bio, courses, study preferences and topics you rated 4–5.</li>
          <li>Never visible: your email, topics you&apos;re struggling with, and your attendance history.</li>
          <li>Discover visibility is currently <span className="font-medium text-fg">{me.discoverable ? "on" : "off"}</span>. Change it under Profile.</li>
        </ul>
      </Card>
      <Card>
        <CardHeader title="Blocked students" description="Blocked students can't see you or send you requests." />
        {blocked.data && blocked.data.length > 0 ? (
          <ul className="divide-y divide-border">
            {blocked.data.map((p) => (
              <li key={p.id} className="flex items-center gap-3 px-5 py-3">
                <Avatar name={p.display_name} size={28} />
                <span className="flex-1 text-sm">{p.display_name}</span>
                <Button size="sm" variant="secondary" loading={unblock.isPending && unblock.variables === p.id}
                  onClick={() => unblock.mutate(p.id, { onSuccess: () => toast(`${p.display_name} unblocked`) })}>Unblock</Button>
              </li>
            ))}
          </ul>
        ) : <p className="px-5 py-4 text-sm text-fg-subtle">{blocked.isLoading ? "Loading…" : "You haven't blocked anyone."}</p>}
      </Card>
    </div>
  );
}

function AccountTab({ me }: { me: Me }) {
  const { email, mode, signOut } = useAuth();
  const router = useRouter();
  const qc = useQueryClient();
  return (
    <div className="space-y-6">
    <Card>
      <CardHeader title="Account" />
      <dl className="space-y-3 p-5 text-sm">
        <div className="flex justify-between gap-4"><dt className="text-fg-subtle">Email</dt><dd>{email ?? me.email ?? "—"}</dd></div>
        <div className="flex justify-between gap-4"><dt className="text-fg-subtle">University</dt><dd>University of Washington</dd></div>
        <div className="flex justify-between gap-4"><dt className="text-fg-subtle">Sign-in</dt><dd>{mode === "supabase" ? "Email and password" : "Local development"}</dd></div>
      </dl>
      <div className="flex justify-end border-t border-border px-5 py-3">
        <Button variant="secondary" onClick={() => signOut().then(() => { qc.clear(); router.replace("/"); })}>Sign out</Button>
      </div>
    </Card>
    <DeleteAccountCard />
    </div>
  );
}

function DeleteAccountCard() {
  const { signOut } = useAuth();
  const router = useRouter();
  const qc = useQueryClient();
  const del = useDeleteAccount();
  const [open, setOpen] = React.useState(false);
  const [typed, setTyped] = React.useState("");

  function confirm() {
    del.mutate(undefined, {
      onSuccess: async () => {
        setOpen(false);
        await signOut();
        qc.clear();
        toast.success("Your account and data were deleted.");
        router.replace("/sign-in");
      },
      onError: (e) => toast.error((e as Error).message),
    });
  }

  return (
    <Card className="border-red-200">
      <CardHeader title="Delete account" description="Permanently removes your profile, courses, availability, requests, notifications and session history. Groups you're in continue without you." />
      <div className="flex justify-end border-t border-border px-5 py-3">
        <Dialog open={open} onOpenChange={(o) => { setOpen(o); setTyped(""); }}>
          <DialogTrigger asChild><Button variant="danger">Delete account</Button></DialogTrigger>
          <DialogContent title="Delete your account?" description="This can't be undone. Type DELETE to confirm.">
            <div className="space-y-4">
              <Input aria-label="Type DELETE to confirm" value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="DELETE" autoComplete="off" />
              <div className="flex justify-end gap-2">
                <Button variant="secondary" onClick={() => setOpen(false)}>Cancel</Button>
                <Button variant="danger" disabled={typed !== "DELETE"} loading={del.isPending} onClick={confirm}>Delete forever</Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      </div>
    </Card>
  );
}
