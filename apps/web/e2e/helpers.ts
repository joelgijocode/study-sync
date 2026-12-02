import { expect, type Page } from "@playwright/test";

export const API = process.env.E2E_API_URL ?? "http://localhost:8000";

export const uniqueEmail = (tag: string) => `${tag}-${Date.now()}-${Math.floor(Math.random() * 1e6)}@uw.edu`;

/** Create and fully onboard a student through the API (fast setup for the "other side"). */
export async function apiStudent(name: string, opts: { courses?: Record<string, string>; topics?: Record<string, number> } = {}) {
  const email = uniqueEmail(name.toLowerCase().replace(/\s+/g, "-"));
  const { access_token, user_id } = await (await fetch(`${API}/api/v1/dev/token`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ email }),
  })).json();
  const call = async (method: string, path: string, body?: unknown) => {
    const r = await fetch(`${API}/api/v1${path}`, {
      method, headers: { authorization: `Bearer ${access_token}`, "content-type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`${method} ${path} -> ${r.status} ${await r.text()}`);
    return r.status === 204 ? null : r.json();
  };
  const courses = opts.courses ?? { "uw-cse-123": "mastery", "uw-stat-311": "solid" };
  await call("PATCH", "/me/profile", { university_id: "uw", display_name: name, year: "junior", major: "Informatics", environments: ["quiet_library"] });
  await call("PUT", "/me/courses", Object.entries(courses).map(([course_id, goal]) => ({ course_id, goal })));
  await call("PUT", "/me/availability", [{ weekday: 1, start_min: 900, end_min: 1080 }, { weekday: 3, start_min: 1080, end_min: 1260 }]);
  const topics = opts.topics ?? { "uw-cse-123:recursion": 3 };
  await call("PUT", "/me/topics", Object.entries(topics).map(([topic_id, level]) => ({ topic_id, level })));
  await call("POST", "/me/onboarding/complete");
  return { id: user_id as string, email, token: access_token as string, call };
}

export async function signInAs(page: Page, email: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Sign in" }).click();
}

async function drag(page: Page, day: string, from: string, to: string) {
  const a = await page.getByRole("checkbox", { name: `${day} ${from}`, exact: true }).boundingBox();
  const z = await page.getByRole("checkbox", { name: `${day} ${to}`, exact: true }).boundingBox();
  if (!a || !z) throw new Error("grid cell not visible");
  await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2);
  await page.mouse.down();
  await page.mouse.move(z.x + z.width / 2, z.y + z.height / 2, { steps: 10 });
  await page.mouse.up();
}

/** Complete onboarding through the UI as a brand-new user. */
export async function onboardViaUi(page: Page, email: string, name = "Jordan Lee") {
  await page.goto("/sign-up");
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.waitForURL("**/onboarding");

  await page.getByLabel("Name").fill(name);
  await page.getByLabel("Year").selectOption("sophomore");
  await page.getByLabel("Major or intended major").fill("Informatics");
  await page.getByRole("button", { name: "Continue" }).click();

  for (const q of ["CSE 123", "STAT 311"]) {
    await page.getByLabel("Search courses").fill(q);
    await page.getByRole("button", { name: new RegExp(q) }).click();
  }
  await page.getByRole("radio", { name: "Mastery" }).first().click();
  await page.getByRole("button", { name: "Continue" }).click();

  await drag(page, "Tue", "3pm", "5:30pm");
  await drag(page, "Thu", "6pm", "8:30pm");
  await expect(page.getByText("6 hrs per week")).toBeVisible();
  await page.getByRole("button", { name: "Continue" }).click();

  await page.getByRole("button", { name: "Quiet library" }).click();
  await page.getByRole("button", { name: "Continue" }).click();

  await page.getByLabel(/In your own words/).fill(
    "I'm really good at recursion. But I struggle with inheritance and polymorphism, and hypothesis testing is confusing.");
  await page.getByRole("button", { name: "Draft my profile" }).click();
  await expect(page.getByText("Check each rating")).toBeVisible();
  await page.getByRole("button", { name: /Confirm \d+ ratings?/ }).click();
  await page.getByRole("button", { name: "See my matches" }).click();
  await page.waitForURL("**/dashboard");
}
