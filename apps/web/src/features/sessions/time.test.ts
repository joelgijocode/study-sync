import { describe, expect, it } from "vitest";
import { nextOccurrence, suggestTimes, toLocalInput } from "./time";

// Wednesday Dec 2 2026, 10:00 local
const NOW = new Date(2026, 11, 2, 10, 0);

describe("nextOccurrence", () => {
  it("finds later today when the slot hasn't started", () => {
    const d = nextOccurrence({ weekday: 2, start_min: 14 * 60, end_min: 16 * 60 }, NOW);
    expect(toLocalInput(d)).toBe("2026-12-02T14:00");
  });
  it("rolls to next week when the slot is too soon", () => {
    const d = nextOccurrence({ weekday: 2, start_min: 10 * 60 + 30, end_min: 12 * 60 }, NOW);
    expect(toLocalInput(d)).toBe("2026-12-09T10:30");
  });
  it("handles Sunday (weekday 6)", () => {
    expect(toLocalInput(nextOccurrence({ weekday: 6, start_min: 9 * 60, end_min: 10 * 60 }, NOW))).toBe("2026-12-06T09:00");
  });
  it("handles Monday earlier in the week", () => {
    expect(toLocalInput(nextOccurrence({ weekday: 0, start_min: 9 * 60, end_min: 10 * 60 }, NOW))).toBe("2026-12-07T09:00");
  });
});

describe("suggestTimes", () => {
  it("sorts soonest first, caps length at 2h and skips short slots", () => {
    const out = suggestTimes([
      { weekday: 4, start_min: 13 * 60, end_min: 17 * 60 },
      { weekday: 2, start_min: 15 * 60, end_min: 16 * 60 },
      { weekday: 3, start_min: 9 * 60, end_min: 9 * 60 + 15 },
    ], NOW);
    expect(out.map((x) => [toLocalInput(x.start), toLocalInput(x.end)])).toEqual([
      ["2026-12-02T15:00", "2026-12-02T16:00"],
      ["2026-12-04T13:00", "2026-12-04T15:00"],
    ]);
  });
});
