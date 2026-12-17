import { describe, expect, it } from "vitest";
import { fitWithin, MAX_IMAGE_DIMENSION } from "./imageCapture";

describe("fitWithin", () => {
  it("keeps small images unchanged", () => {
    expect(fitWithin(100, 100, MAX_IMAGE_DIMENSION)).toEqual({
      width: 100,
      height: 100,
    });
  });

  it("downscales large landscape images to the max dimension", () => {
    const { width, height } = fitWithin(2560, 1280, MAX_IMAGE_DIMENSION);
    expect(width).toBe(MAX_IMAGE_DIMENSION);
    expect(height).toBe(640);
  });

  it("downscales large portrait images to the max dimension", () => {
    const { width, height } = fitWithin(1280, 2560, MAX_IMAGE_DIMENSION);
    expect(width).toBe(640);
    expect(height).toBe(MAX_IMAGE_DIMENSION);
  });

  it("returns zeros for invalid input", () => {
    expect(fitWithin(0, 100, MAX_IMAGE_DIMENSION)).toEqual({ width: 0, height: 0 });
    expect(fitWithin(100, -1, MAX_IMAGE_DIMENSION)).toEqual({ width: 0, height: 0 });
  });
});
