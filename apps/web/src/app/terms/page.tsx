import type { Metadata } from "next";
import { LegalPage } from "@/components/app/legal-page";

export const metadata: Metadata = { title: "Terms" };

export default function TermsPage() {
  return (
    <LegalPage title="Terms of Use" updated="December 3, 2026">
      <section>
        <p>
          StudySync is a free student portfolio project, provided as is. By using it you agree to these terms.
        </p>
      </section>
      <section>
        <h2>Be a good study partner</h2>
        <ul>
          <li>Use your real university and courses, and keep profiles and messages respectful.</li>
          <li>No harassment, spam, or sharing someone else&apos;s information.</li>
          <li>Follow your course&apos;s academic-integrity rules. StudySync is for studying together, not sharing graded work.</li>
          <li>Meet in public campus spaces or online. Use the block tool if anyone makes you uncomfortable.</li>
        </ul>
      </section>
      <section>
        <h2>The service</h2>
        <ul>
          <li>It runs on free hosting and may be slow to wake up, unavailable at times, or change without notice.</li>
          <li>Matches are suggestions from an algorithm. We don&apos;t verify who students are.</li>
          <li>We may remove accounts that break these terms.</li>
        </ul>
      </section>
      <section>
        <h2>Your account</h2>
        <p>You can delete your account at any time from Settings. See the Privacy Policy for what that removes.</p>
      </section>
    </LegalPage>
  );
}
