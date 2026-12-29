export const NUMBER_PAD_MAX_LENGTH = 6;

export function appendNumberCharacter(current: string, character: string): string | null {
  if (current.length >= NUMBER_PAD_MAX_LENGTH) return null;
  if (character === ",") {
    if (current === "" || current.includes(",")) return null;
  }
  return current + character;
}
