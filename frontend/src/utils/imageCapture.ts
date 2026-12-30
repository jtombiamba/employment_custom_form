export const MAX_IMAGE_DIMENSION = 1280;
export const IMAGE_QUALITY = 0.8;

export interface Dimensions {
  width: number;
  height: number;
}

export function fitWithin(width: number, height: number, maxDimension: number): Dimensions {
  if (width <= 0 || height <= 0) {
    return { width: 0, height: 0 };
  }
  const scale = Math.min(1, maxDimension / Math.max(width, height));
  return {
    width: Math.max(1, Math.round(width * scale)),
    height: Math.max(1, Math.round(height * scale)),
  };
}
