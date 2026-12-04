import { expect, test } from "@playwright/test";
import { API, apiStudent, onboardViaUi, signInAs, uniqueEmail } from "./helpers";

test.describe.configure({ mode: "serial" });

test("signs up, onboards, and the profile persists after refresh", async ({ page }) => {
  await onboardViaUi(page, uniqueEmail("onboard"));
  await expect(page.getByRole("heading", { name: /Welcome back, Jordan/ })).toBeVisible();

  await page.goto("/settings");
  await page.reload();
  await page.getByRole("tab", { name: "Courses" }).click();
  await expect(page.getByText("CSE 123").first()).toBeVisible();
  await expect(page.getByText("STAT 311").first()).toBeVisible();
  await page.getByRole("tab", { name: "Availability" }).click();
  await expect(page.getByText("6 hrs per week")).toBeVisible();
  await page.getByRole("tab", { name: "Learning profile" }).click();
  await expect(page.getByRole("radio", { name: "5: Strong" }).first()).toHaveAttribute("aria-checked", "true");
});

test("discover ranks a complementary classmate first and explains why", async ({ page }) => {
  const partner = await apiStudent("Taylor Complement", { // strong where the UI user struggles, same times
    topics: { "uw-cse-123:inheritance": 5, "uw-cse-123:polymorphism": 5, "uw-cse-123:recursion": 1 },
  });
  await onboardViaUi(page, uniqueEmail("discover"));
  await page.goto("/discover");
  await expect(page.getByText(/best first/)).toBeVisible();
  const first = page.locator("a[href^='/students/']").first();
  await expect(first).toContainText("Taylor Complement");

  await first.click();
  await expect(page.getByRole("heading", { name: "Why you matched" })).toBeVisible();
  await expect(page.getByText(/You can help them with recursion, while they can help you with inheritance/i)).toBeVisible();
  await expect(page.getByText("You share 2 courses: CSE 123 and STAT 311.").first()).toBeVisible();
  await expect(page.getByText("Tue 3pm–6pm")).toBeVisible();
  await expect(page.getByText(/reliab/i)).toHaveCount(0); // ranks privately, never shown
  await expect(page.getByText(/Attendance history also affects ranking/)).toBeVisible();
  expect(partner.id).toBeTruthy();
});

test("sends a study request that the other student accepts", async ({ page }) => {
  const other = await apiStudent("Riley Accepts");
  await onboardViaUi(page, uniqueEmail("request"));
  await page.goto(`/students/${other.id}`);
  await page.getByRole("button", { name: "Send study request" }).click();
  await page.getByLabel("Message").fill("Want to review recursion on Tuesday?");
  await page.getByRole("button", { name: "Send request" }).click();
  await expect(page.getByRole("button", { name: /Request pending/ })).toBeVisible();

  const incoming = (await other.call("GET", "/connections?status=pending")) as { id: string; message: string }[];
  expect(incoming[0].message).toBe("Want to review recursion on Tuesday?");
  await other.call("PATCH", `/connections/${incoming[0].id}`, { action: "accept" });

  await page.goto("/requests");
  await page.getByRole("tab", { name: "Partners" }).click();
  await expect(page.getByText("Riley Accepts")).toBeVisible();
});

test("creates a group, and a classmate can join it", async ({ page, browser }) => {
  const email = uniqueEmail("group-owner");
  await onboardViaUi(page, email, "Owner Person");
  await page.goto("/groups");
  await page.getByRole("button", { name: "New group" }).click();
  await page.getByLabel("Name").fill("E2E recursion circle");
  await page.getByRole("button", { name: "Create group" }).click();
  await expect(page.getByRole("heading", { name: "E2E recursion circle" })).toBeVisible();
  await expect(page.getByText("Suggested members")).toBeVisible();
  const groupUrl = page.url();

  const joiner = await apiStudent("Jamie Joiner");
  const ctx = await browser.newContext();
  const p2 = await ctx.newPage();
  await signInAs(p2, joiner.email);
  await p2.waitForURL("**/dashboard");
  await p2.goto(groupUrl);
  await p2.getByRole("button", { name: "Join group" }).click();
  await expect(p2.getByText("Jamie Joiner (you)")).toBeVisible();
  await expect(p2.getByText("Group health")).toBeVisible();
  await ctx.close();

  await page.reload();
  await expect(page.getByText("2 of 4 members")).toBeVisible();
});

test("signed-out visitors are sent to sign in, and private data needs a token", async ({ page, request }) => {
  await page.goto("/dashboard");
  await page.waitForURL("**/sign-in");
  const r = await request.get(`${API}/api/v1/me`);
  expect(r.status()).toBe(401);
  expect((await r.json()).error.code).toBe("unauthorized");
});

test("landing page and discover work on mobile @mobile", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Find study partners/ })).toBeVisible();
  const { email } = await apiStudent("Mobile User");
  await signInAs(page, email);
  await page.waitForURL("**/dashboard");
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Discover" }).click();
  await expect(page.getByText(/best first/)).toBeVisible();
});

test("adds a missing course during onboarding and rates its topics", async ({ page }) => {
  const code = `ZZ ${100 + Math.floor(Math.random() * 899)}`;
  await page.goto("/sign-up");
  await page.getByLabel("Email").fill(uniqueEmail("addcourse"));
  await page.getByRole("button", { name: "Create account" }).click();
  await page.waitForURL("**/onboarding");
  await page.getByLabel("Name").fill("Course Adder");
  await page.getByLabel("Year").selectOption("junior");
  await page.getByRole("button", { name: "Continue" }).click();

  await page.getByLabel("Search courses").fill(code);
  await expect(page.getByText("No matching courses in the catalog yet.")).toBeVisible();
  await page.getByRole("button", { name: /Can't find your course/ }).click();
  await expect(page.getByLabel("Code")).toHaveValue(code);
  await page.getByLabel("Title").fill("Test Topics in Probability");
  await page.getByLabel("Topics").fill("Bayes rule, Markov chains");
  await page.getByRole("button", { name: "Add course" }).click();
  await expect(page.getByText(`${code} added to the catalog`)).toBeVisible();
  await expect(page.getByText("Added by students").first()).toBeVisible();
  await page.getByRole("button", { name: "Continue" }).click();

  await page.getByRole("checkbox", { name: "Mon 9am", exact: true }).click();
  await page.getByRole("checkbox", { name: "Mon 9:30am", exact: true }).click();
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: "Online" }).click();
  await page.getByRole("button", { name: "Continue" }).click();

  await page.getByRole("button", { name: "Rate topics manually" }).click();
  await expect(page.getByText("Bayes rule")).toBeVisible();
  await page.getByLabel("New topic").fill("Random walks");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByText("Random walks")).toBeVisible();
  await page.getByRole("radio", { name: "5: Strong" }).first().click();
  await page.getByRole("button", { name: /Save 1 rating/ }).click();
  await page.getByRole("button", { name: "See my matches" }).click();
  await page.waitForURL("**/dashboard");
});

test("schedules a session; groupmates are notified and can RSVP", async ({ page }) => {
  const owner = await apiStudent("Sam Scheduler");
  const mate = await apiStudent("Morgan Mate");
  const group = (await owner.call("POST", "/groups", { course_id: "uw-cse-123", name: "E2E sessions crew", max_size: 4 })) as { id: string };
  await mate.call("POST", `/groups/${group.id}/join`);

  await signInAs(page, owner.email);
  await page.waitForURL("**/dashboard");
  await page.goto(`/groups/${group.id}`);
  await page.getByRole("button", { name: "Schedule" }).click();
  await page.getByLabel("Title").fill("Recursion practice");
  await page.getByLabel("Location").fill("Odegaard 220");
  await page.getByRole("button", { name: "Schedule", exact: true }).last().click();
  await expect(page.getByText("Recursion practice")).toBeVisible();
  await expect(page.getByText("1 going")).toBeVisible();

  const inbox = (await mate.call("GET", "/notifications")) as { unread: number; items: { kind: string; title: string }[] };
  expect(inbox.items[0]).toMatchObject({ kind: "session_scheduled", title: "Sam Scheduler scheduled “Recursion practice”" });
  const [s] = (await mate.call("GET", "/sessions/upcoming")) as { id: string }[];
  await mate.call("PUT", `/sessions/${s.id}/rsvp`, { status: "going" });
  await page.reload();
  await expect(page.getByText("2 going")).toBeVisible();

  // The owner's bell shows Morgan joining; marking all read clears the badge.
  const bell = page.getByRole("button", { name: /Notifications, \d+ unread/ }).first();
  await bell.click();
  await expect(page.getByText("Morgan Mate joined E2E sessions crew")).toBeVisible();
  await page.getByRole("button", { name: "Mark all read" }).click();
  await expect(page.getByRole("button", { name: "Notifications", exact: true }).first()).toBeVisible();
});

test("legal pages are linked, and an account can be deleted", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Privacy" }).click();
  await expect(page.getByRole("heading", { name: "Privacy Policy" })).toBeVisible();
  await page.goto("/terms");
  await expect(page.getByRole("heading", { name: "Terms of Use" })).toBeVisible();

  const { email } = await apiStudent("Della Deleter");
  await signInAs(page, email);
  await page.waitForURL("**/dashboard");
  await page.goto("/settings");
  await page.getByRole("tab", { name: "Account" }).click();
  await page.getByRole("button", { name: "Delete account" }).click();
  const confirm = page.getByRole("button", { name: "Delete forever" });
  await expect(confirm).toBeDisabled();
  await page.getByLabel("Type DELETE to confirm").fill("DELETE");
  await confirm.click();
  await expect(page.getByText("Your account and data were deleted.")).toBeVisible();
  await page.waitForURL("**/sign-in");
});

test("group workspace: add and complete a task, post a note, see the deadline on the dashboard", async ({ page }) => {
  const owner = await apiStudent("Tara Tasks");
  const mate = await apiStudent("Nico Notes");
  const group = (await owner.call("POST", "/groups", { course_id: "uw-cse-123", name: "E2E workspace crew", max_size: 4 })) as { id: string };
  await mate.call("POST", `/groups/${group.id}/join`);

  await signInAs(page, owner.email);
  await page.waitForURL("**/dashboard");
  await page.goto(`/groups/${group.id}`);
  await page.getByRole("tab", { name: "Tasks" }).click();
  await page.getByLabel("New task").fill("Finish HW 4 Q1–3");
  const due = new Date(Date.now() + 2 * 86_400_000);
  const p = (n: number) => String(n).padStart(2, "0");
  await page.getByLabel("Due").fill(`${due.getFullYear()}-${p(due.getMonth() + 1)}-${p(due.getDate())}T17:00`);
  await page.getByLabel("Assign to").selectOption({ label: "Nico Notes" });
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByText("Finish HW 4 Q1–3")).toBeVisible();
  await expect(page.getByText("1 open")).toBeVisible();

  const inbox = (await mate.call("GET", "/notifications")) as { items: { kind: string }[] };
  expect(inbox.items[0].kind).toBe("task_assigned");
  const deadlines = (await mate.call("GET", "/me/deadlines")) as { title: string }[];
  expect(deadlines.map((d) => d.title)).toEqual(["Finish HW 4 Q1–3"]);

  await page.getByRole("checkbox", { name: "Complete: Finish HW 4 Q1–3" }).click();
  await expect(page.getByText("0 open")).toBeVisible();

  await page.getByRole("tab", { name: "Notes" }).click();
  await page.getByLabel("Title").fill("Exam 2 topics");
  await page.getByLabel("Note", { exact: true }).fill("Recursion, linked lists, inheritance");
  await page.getByRole("button", { name: "Post note" }).click();
  await expect(page.getByText("Recursion, linked lists, inheritance")).toBeVisible();
  await page.getByRole("button", { name: "Pin Exam 2 topics" }).click();
  await expect(page.getByRole("button", { name: "Unpin Exam 2 topics" })).toBeVisible();

  await page.getByRole("tab", { name: "Tasks" }).click();
  await page.getByLabel("New task").fill("Book a study room");
  await page.getByLabel("Due").fill(`${due.getFullYear()}-${p(due.getMonth() + 1)}-${p(due.getDate())}T12:00`);
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Deadlines" })).toBeVisible();
  await expect(page.getByText("Book a study room")).toBeVisible();
});

test("progress page and find-me-a-group", async ({ page }) => {
  await onboardViaUi(page, uniqueEmail("progress"), "Pat Progress");
  await page.getByRole("navigation", { name: "Main" }).first().getByRole("link", { name: "Progress" }).click();
  await expect(page.getByRole("heading", { name: "Progress" })).toBeVisible();
  await expect(page.getByText("Confidence by course")).toBeVisible();
  await expect(page.getByText("No sessions yet")).toBeVisible();

  await page.goto("/groups");
  await page.getByRole("button", { name: "Find me a group" }).click();
  await expect(page.getByText(/Your best group of \d, from \d+ classmates/)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("Pat Progress (you)")).toBeVisible();
  await page.getByLabel("Group name").fill("E2E optimizer group");
  await page.getByRole("button", { name: "Create and invite" }).click();
  await expect(page.getByRole("heading", { name: "E2E optimizer group" })).toBeVisible();
  await expect(page.getByText(/classmates? (was|were) invited/)).toBeVisible();
});
