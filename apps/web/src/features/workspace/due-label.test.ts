import { describe, expect, it } from "vitest";
import { dueLabel } from "./workspace";

const NOW = new Date(2026, 11, 2, 10, 0); // Wed Dec 2, 10:00

describe("dueLabel", () => {
  it("uses relative words near today", () => {
    expect(dueLabel(new Date(2026, 11, 2, 17, 0).toISOString(), NOW)).toMatch(/^Today 5\s?PM$/i);
    expect(dueLabel(new Date(2026, 11, 3, 9, 30).toISOString(), NOW)).toMatch(/^Tomorrow 9:30\s?AM$/i);
    expect(dueLabel(new Date(2026, 11, 1, 23, 0).toISOString(), NOW)).toMatch(/^Yesterday/);
  });
  it("uses the weekday within a week and the date after that", () => {
    expect(dueLabel(new Date(2026, 11, 5, 12, 0).toISOString(), NOW)).toMatch(/^Sat /);
    expect(dueLabel(new Date(2026, 11, 20, 12, 0).toISOString(), NOW)).toBe("Dec 20");
  });
});
