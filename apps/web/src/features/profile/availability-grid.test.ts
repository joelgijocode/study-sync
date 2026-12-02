import { describe, expect, it } from "vitest";
import { cellsToSlots, slotsToCells } from "./availability-grid";
import { clock, hours, scoreTone, slotLabel } from "@/lib/format";

describe("availability grid conversion", () => {
  it("round-trips half-hour aligned slots", () => {
    const slots = [
      { weekday: 1, start_min: 15 * 60, end_min: 17 * 60 + 30 },
      { weekday: 3, start_min: 18 * 60, end_min: 21 * 60 },
    ];
    expect(cellsToSlots(slotsToCells(slots))).toEqual(slots);
  });

  it("merges adjacent cells into one block and splits gaps", () => {
    const cells = new Set(["0:2", "0:3", "0:4", "0:6"]); // Mon 8:00-9:30 and 10:00-10:30
    expect(cellsToSlots(cells)).toEqual([
      { weekday: 0, start_min: 480, end_min: 570 },
      { weekday: 0, start_min: 600, end_min: 630 },
    ]);
  });

  it("ignores time outside the grid and partial cells", () => {
    const cells = slotsToCells([{ weekday: 2, start_min: 6 * 60, end_min: 7 * 60 + 45 }]);
    expect(cellsToSlots(cells)).toEqual([{ weekday: 2, start_min: 420, end_min: 450 }]);
  });
});

describe("formatting", () => {
  it("formats clock times and slots", () => {
    expect(clock(0)).toBe("12am");
    expect(clock(15 * 60 + 30)).toBe("3:30pm");
    expect(slotLabel({ weekday: 6, start_min: 600, end_min: 720 })).toBe("Sun 10am–12pm");
    expect(hours(90)).toBe("1.5 hrs");
    expect(hours(60)).toBe("1 hr");
  });

  it("buckets scores", () => {
    expect([scoreTone(85), scoreTone(55), scoreTone(20)]).toEqual(["high", "mid", "low"]);
  });
});
