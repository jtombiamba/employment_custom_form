import { describe, expect, it } from "vitest";
import { MAX_ATTEMPTS, remainingAttempts } from "./attemptLimit";

describe("remainingAttempts", () => {
  it("counts down from the max", () => {
    expect(remainingAttempts(0)).toBe(MAX_ATTEMPTS);
    expect(remainingAttempts(2)).toBe(MAX_ATTEMPTS - 2);
    expect(remainingAttempts(MAX_ATTEMPTS)).toBe(0);
  });

  it("never goes negative", () => {
    expect(remainingAttempts(MAX_ATTEMPTS + 3)).toBe(0);
  });
});
