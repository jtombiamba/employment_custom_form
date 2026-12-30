import { describe, expect, it } from "vitest";
import { DECIMAL_GRADES, gradeAllowsDecimals } from "./grades";

describe("gradeAllowsDecimals", () => {
  it("allows decimals for higher grades (CM1/CM2)", () => {
    expect(gradeAllowsDecimals("CM1")).toBe(true);
    expect(gradeAllowsDecimals("CM2")).toBe(true);
  });

  it("disallows decimals for lower grades (CP/CE1/CE2)", () => {
    expect(gradeAllowsDecimals("CP")).toBe(false);
    expect(gradeAllowsDecimals("CE1")).toBe(false);
    expect(gradeAllowsDecimals("CE2")).toBe(false);
  });

  it("lists only the cycle 3 grades in ascending order", () => {
    expect(DECIMAL_GRADES).toEqual(["CM1", "CM2"]);
  });
});
