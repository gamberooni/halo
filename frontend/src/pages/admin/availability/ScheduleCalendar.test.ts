import { describe, it, expect } from "vitest";
import { mergeCalendarBlocks } from "./ScheduleCalendar";

type CalendarBlock = {
  employee_id: string;
  employee_name: string | null;
  date: string;
  start_time: string;
  end_time: string;
  type: "schedule" | "rule" | "override" | "leave" | "closure";
  is_day_off: boolean;
  notes: string | null;
  schedule_id: string | null;
  override_id: string | null;
  leave_id: string | null;
  closure_id: string | null;
};

function makeBlock(overrides: Partial<CalendarBlock> = {}): CalendarBlock {
  return {
    employee_id: "emp1",
    employee_name: "Alice",
    date: "2026-01-06",
    start_time: "09:00:00",
    end_time: "17:00:00",
    type: "schedule",
    is_day_off: false,
    notes: null,
    schedule_id: "sch1",
    override_id: null,
    leave_id: null,
    closure_id: null,
    ...overrides,
  };
}

describe("mergeCalendarBlocks", () => {
  it("separates working blocks from day-off blocks", () => {
    const working = makeBlock({ type: "schedule", is_day_off: false });
    const dayOff = makeBlock({ type: "leave", is_day_off: true, leave_id: "lv1" });
    const { workingBlocks, mergedDayOffs } = mergeCalendarBlocks([working, dayOff]);
    expect(workingBlocks).toHaveLength(1);
    expect(workingBlocks[0]).toBe(working);
    expect(mergedDayOffs).toHaveLength(1);
  });

  it("returns empty arrays for empty input", () => {
    const { workingBlocks, mergedDayOffs } = mergeCalendarBlocks([]);
    expect(workingBlocks).toHaveLength(0);
    expect(mergedDayOffs).toHaveLength(0);
  });

  it("merges consecutive day-off blocks with the same leave_id into one", () => {
    const blocks = [
      makeBlock({ date: "2026-01-06", type: "leave", is_day_off: true, leave_id: "lv1" }),
      makeBlock({ date: "2026-01-07", type: "leave", is_day_off: true, leave_id: "lv1" }),
      makeBlock({ date: "2026-01-08", type: "leave", is_day_off: true, leave_id: "lv1" }),
    ];
    const { mergedDayOffs } = mergeCalendarBlocks(blocks);
    expect(mergedDayOffs).toHaveLength(1);
    expect(mergedDayOffs[0].start_date).toBe("2026-01-06");
    expect(mergedDayOffs[0].end_date).toBe("2026-01-09"); // exclusive end
  });

  it("does not merge non-consecutive day-off blocks with the same leave_id", () => {
    // Gap on 2026-01-08
    const blocks = [
      makeBlock({ date: "2026-01-06", type: "leave", is_day_off: true, leave_id: "lv1" }),
      makeBlock({ date: "2026-01-07", type: "leave", is_day_off: true, leave_id: "lv1" }),
      makeBlock({ date: "2026-01-09", type: "leave", is_day_off: true, leave_id: "lv1" }),
    ];
    const { mergedDayOffs } = mergeCalendarBlocks(blocks);
    expect(mergedDayOffs).toHaveLength(2);
    expect(mergedDayOffs[0].start_date).toBe("2026-01-06");
    expect(mergedDayOffs[0].end_date).toBe("2026-01-08");
    expect(mergedDayOffs[1].start_date).toBe("2026-01-09");
  });

  it("keeps day-off blocks with different leave_ids separate", () => {
    const blocks = [
      makeBlock({ date: "2026-01-06", type: "leave", is_day_off: true, leave_id: "lv1" }),
      makeBlock({ date: "2026-01-07", type: "leave", is_day_off: true, leave_id: "lv2" }),
    ];
    const { mergedDayOffs } = mergeCalendarBlocks(blocks);
    expect(mergedDayOffs).toHaveLength(2);
  });

  it("includes rule-type working (non-day-off) blocks in workingBlocks", () => {
    const ruleBlock = makeBlock({ type: "rule", is_day_off: false, schedule_id: null });
    const { workingBlocks } = mergeCalendarBlocks([ruleBlock]);
    expect(workingBlocks).toHaveLength(1);
  });

  it("treats rule blocks that are day-off as merged day-offs", () => {
    const block = makeBlock({ type: "rule", is_day_off: true });
    const { workingBlocks, mergedDayOffs } = mergeCalendarBlocks([block]);
    expect(workingBlocks).toHaveLength(0);
    expect(mergedDayOffs).toHaveLength(1);
  });

  it("merges closure blocks correctly", () => {
    const blocks = [
      makeBlock({ date: "2026-01-06", type: "closure", is_day_off: true, closure_id: "cl1" }),
      makeBlock({ date: "2026-01-07", type: "closure", is_day_off: true, closure_id: "cl1" }),
    ];
    const { mergedDayOffs } = mergeCalendarBlocks(blocks);
    expect(mergedDayOffs).toHaveLength(1);
    expect(mergedDayOffs[0].type).toBe("closure");
  });

  it("preserves employee_id in merged block", () => {
    const block = makeBlock({ employee_id: "emp42", type: "leave", is_day_off: true, leave_id: "lv1" });
    const { mergedDayOffs } = mergeCalendarBlocks([block]);
    expect(mergedDayOffs[0].employee_id).toBe("emp42");
  });
});
