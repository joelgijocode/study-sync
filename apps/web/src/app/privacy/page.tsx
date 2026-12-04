import type { Metadata } from "next";
import { LegalPage } from "@/components/app/legal-page";

export const metadata: Metadata = { title: "Privacy" };

export default function PrivacyPage() {
  return (
    <LegalPage title="Privacy Policy" updated="December 3, 2026">
      <section>
        <p>
          StudySync is a student-built portfolio project that helps university students find study partners and groups.
          It is not affiliated with the University of Washington. This page explains what we store and why, in plain terms.
        </p>
      </section>
      <section>
        <h2>What we collect</h2>
        <ul>
          <li>Your email and password, handled by our sign-in provider (Supabase). We never see your password.</li>
          <li>What you put in your profile: display name, major, year, courses and goals, weekly availability, topic
            self-ratings, study preferences, and anything you type into the learning-profile box.</li>
          <li>Activity in the app: study requests, blocks, groups, sessions you schedule or RSVP to, check-ins, and the
            private &ldquo;was this helpful?&rdquo; feedback you give after a session.</li>
        </ul>
      </section>
      <section>
        <h2>Who can see what</h2>
        <ul>
          <li>Classmates in a shared course can see your display name, major, year, shared courses, overlapping free time,
            and which topics you can help with or want help on. You can turn off discovery in Settings.</li>
          <li>Your reliability (session attendance) and feedback are never shown to other students. They are used only
            to rank matches.</li>
          <li>Students you block can&apos;t see you, and you won&apos;t see them.</li>
        </ul>
      </section>
      <section>
        <h2>AI processing</h2>
        <p>
          If AI extraction is enabled, the text you type into the learning-profile box is sent to OpenAI to suggest topic
          ratings, which you review before anything is saved. Otherwise, a built-in rule-based extractor runs on our server.
        </p>
      </section>
      <section>
        <h2>Where data lives</h2>
        <p>Data is stored in a Supabase Postgres database and processed by our API on Render. The website is served by Vercel.</p>
      </section>
      <section>
        <h2>Deleting your data</h2>
        <p>
          Settings → Account → Delete account permanently removes your profile, courses, availability, requests, blocks,
          notifications, attendance and feedback. Groups you belong to keep going without you.
        </p>
      </section>
      <section>
        <h2>We don&apos;t</h2>
        <ul>
          <li>sell your data or show ads;</li>
          <li>share your data with anyone except the service providers above, which we need to run the app.</li>
        </ul>
      </section>
    </LegalPage>
  );
}
