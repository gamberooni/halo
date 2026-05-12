import { describe, it, expect } from "vitest";
import { cn, extractApiError } from "./utils";

describe("cn", () => {
  it("merges class names", () => {
    expect(cn("foo", "bar")).toBe("foo bar");
  });

  it("handles conditional args", () => {
    const condition = false;
    expect(cn("base", condition && "hidden", "visible")).toBe("base visible");
  });

  it("resolves tailwind conflicts (last wins)", () => {
    expect(cn("px-4", "px-2")).toBe("px-2");
  });

  it("handles array inputs", () => {
    expect(cn(["a", "b"], "c")).toBe("a b c");
  });

  it("returns empty string for no args", () => {
    expect(cn()).toBe("");
  });

  it("filters falsy values", () => {
    expect(cn("a", undefined, null, false, "b")).toBe("a b");
  });
});

describe("extractApiError", () => {
  it("returns fallback for null input", () => {
    expect(extractApiError(null)).toBe("An error occurred");
  });

  it("returns fallback for undefined input", () => {
    expect(extractApiError(undefined)).toBe("An error occurred");
  });

  it("uses provided fallback string", () => {
    expect(extractApiError(null, "Custom fallback")).toBe("Custom fallback");
  });

  it("extracts string detail from response.data.detail", () => {
    const err = { response: { data: { detail: "Not found" } } };
    expect(extractApiError(err)).toBe("Not found");
  });

  it("extracts message from response.data.detail.message", () => {
    const err = { response: { data: { detail: { message: "Conflict detected" } } } };
    expect(extractApiError(err)).toBe("Conflict detected");
  });

  it("returns fallback for detail.message as non-string", () => {
    const err = { response: { data: { detail: { message: 42 } } } };
    expect(extractApiError(err)).toBe("An error occurred");
  });

  it("returns fallback for Error instance (no response shape)", () => {
    const err = new Error("Something broke");
    expect(extractApiError(err)).toBe("An error occurred");
  });

  it("returns fallback for plain object without known shape", () => {
    const err = { foo: "bar" };
    expect(extractApiError(err)).toBe("An error occurred");
  });

  it("returns fallback for string input", () => {
    expect(extractApiError("raw string")).toBe("An error occurred");
  });

  it("returns fallback when response has no data", () => {
    const err = { response: {} };
    expect(extractApiError(err)).toBe("An error occurred");
  });
});
