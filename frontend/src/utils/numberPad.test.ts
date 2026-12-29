import { describe, expect, it } from "vitest";
import { NUMBER_PAD_MAX_LENGTH, appendNumberCharacter } from "./numberPad";

describe("appendNumberCharacter", () => {
  it("appends digits", () => {
    expect(appendNumberCharacter("", "8")).toBe("8");
    expect(appendNumberCharacter("8", "0")).toBe("80");
  });

  it("allows a single decimal comma after a digit", () => {
    expect(appendNumberCharacter("3", ",")).toBe("3,");
    expect(appendNumberCharacter("3,", "5")).toBe("3,5");
  });

  it("rejects a leading comma", () => {
    expect(appendNumberCharacter("", ",")).toBeNull();
  });

  it("rejects a second comma", () => {
    expect(appendNumberCharacter("3,5", ",")).toBeNull();
  });

  it("rejects input beyond the max length", () => {
    expect(appendNumberCharacter("123456", "7")).toBeNull();
    expect(appendNumberCharacter("123,45", "6")).toBeNull();
  });

  it("exports a sensible max length", () => {
    expect(NUMBER_PAD_MAX_LENGTH).toBe(6);
  });
});
