import type { QuestGrade } from "../types/quests";

export const DECIMAL_GRADES: QuestGrade[] = ["CM1", "CM2"];

export function gradeAllowsDecimals(grade: QuestGrade): boolean {
  return DECIMAL_GRADES.includes(grade);
}
