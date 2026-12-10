export type QuestGrade = "CP" | "CE1" | "CE2" | "CM1";
export type QuestSubject = "math" | "reading" | "mixed";
export type QuestTheme = "sunburst_jump_rope" | "sunburst_thinking" | "sunburst_cheering";
export type QuestStatus = "draft" | "published";

export interface QuestSettings {
  auto_read_questions?: boolean;
  voice_persona?: string;
  show_timer?: boolean;
  target_time_seconds?: number;
  allow_hints?: boolean;
}

export interface Quest {
  id: string;
  owner_id: string;
  title: string;
  description: string;
  target_grade: QuestGrade;
  subject: QuestSubject;
  theme: QuestTheme;
  settings: QuestSettings;
  status: QuestStatus;
  share_pin: string | null;
  published_at: string | null;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
}

export interface QuestCreatePayload {
  title: string;
  description?: string;
  target_grade?: QuestGrade;
  subject?: QuestSubject;
  theme?: QuestTheme;
  settings?: QuestSettings;
}

export const GRADE_LABELS: Record<QuestGrade, string> = {
  CP: "CP (6-7 ans)",
  CE1: "CE1 (7-8 ans)",
  CE2: "CE2 (8-9 ans)",
  CM1: "CM1 (9 ans)",
};

export const SUBJECT_LABELS: Record<QuestSubject, string> = {
  math: "Mathématiques",
  reading: "Lecture & Écriture",
  mixed: "Mixte",
};

export const GRADE_ORDER: QuestGrade[] = ["CP", "CE1", "CE2", "CM1"];
export const SUBJECT_ORDER: QuestSubject[] = ["math", "reading", "mixed"];
