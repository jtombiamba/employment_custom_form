export const MAX_ATTEMPTS = 5;

export function remainingAttempts(attemptCount: number): number {
  return Math.max(0, MAX_ATTEMPTS - attemptCount);
}
