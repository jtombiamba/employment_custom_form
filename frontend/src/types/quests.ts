export type QuestGrade = "CP" | "CE1" | "CE2" | "CM1" | "CM2";
export type QuestSubject = "math" | "reading" | "mixed";
export type QuestTheme = "sunburst_jump_rope" | "sunburst_thinking" | "sunburst_cheering";
export type QuestStatus = "draft" | "published";
export type QuestVersionStatus = "draft" | "published" | "archived";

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
  published_at: string | null;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  versions_count: number;
  latest_version: QuestVersion | null;
}

export interface QuestVersion {
  id: string;
  quest_id: string;
  version_number: number;
  status: QuestVersionStatus;
  published_at: string | null;
  created_at: string;
  updated_at: string;
  challenges: Challenge[];
}

export interface Child {
  id: string;
  name: string;
  created_at: string;
}

export interface ShareLink {
  child_id: string;
  child_name: string;
  pin: string;
}

export interface PaginatedQuests {
  count: number;
  next: string | null;
  previous: string | null;
  results: Quest[];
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
  CM2: "CM2 (10 ans)",
};

export const SUBJECT_LABELS: Record<QuestSubject, string> = {
  math: "Mathématiques",
  reading: "Lecture & Écriture",
  mixed: "Mixte",
};

export const GRADE_ORDER: QuestGrade[] = ["CP", "CE1", "CE2", "CM1", "CM2"];
export const SUBJECT_ORDER: QuestSubject[] = ["math", "reading", "mixed"];

export type ChallengeInputType = "handwriting_pad" | "number_pad" | "multiple_choice" | "dictee";
export type ChallengeSubject = "math" | "reading";
export type RecognitionMode = "numeric_digit" | "word_text" | "option";

export interface ChallengeOption {
  id?: string;
  order_index: number;
  label: string;
  value: string;
  icon: string;
}

export interface Challenge {
  id: string;
  quest_version_id: string;
  order_index: number;
  subject: ChallengeSubject;
  topic: string;
  input_type: ChallengeInputType;
  display_text: string;
  spoken_text: string;
  audio_url: string;
  hint_text: string;
  hint_audio_url: string;
  show_letter_boxes: boolean;
  expected_answer: string;
  accepted_aliases: string[];
  recognition_mode: RecognitionMode;
  points: number;
  options: ChallengeOption[];
}

export interface ChallengePayload {
  subject?: ChallengeSubject;
  topic?: string;
  input_type?: ChallengeInputType;
  display_text?: string;
  spoken_text?: string;
  hint_text?: string;
  show_letter_boxes?: boolean;
  expected_answer?: string;
  accepted_aliases?: string[];
  recognition_mode?: RecognitionMode;
  points?: number;
  options?: ChallengeOption[];
}

export const INPUT_TYPE_LABELS: Record<ChallengeInputType, string> = {
  handwriting_pad: "Ardoise d'écriture",
  number_pad: "Clavier numérique",
  multiple_choice: "Choix multiple",
  dictee: "Dictée",
};

export const INPUT_TYPE_ORDER: ChallengeInputType[] = [
  "multiple_choice",
  "number_pad",
  "handwriting_pad",
  "dictee",
];

export const CHALLENGE_SUBJECT_LABELS: Record<ChallengeSubject, string> = {
  math: "Mathématiques",
  reading: "Lecture & Écriture",
};

export interface PublicChallengeOption {
  id: string;
  order_index: number;
  label: string;
  value: string;
  icon: string;
}

export interface PublicChallenge {
  id: string;
  order_index: number;
  subject: string;
  topic: string;
  input_type: ChallengeInputType;
  display_text: string;
  spoken_text: string;
  audio_url: string;
  hint_text: string;
  hint_audio_url: string;
  show_letter_boxes: boolean;
  points: number;
  options: PublicChallengeOption[];
}

export interface PublicQuest {
  quest_id: string;
  title: string;
  theme: QuestTheme;
  target_grade: QuestGrade;
  child_id: string;
  child_name: string;
  settings: QuestSettings;
  challenges: PublicChallenge[];
}

export interface AttemptResult {
  is_correct: boolean;
  skipped?: boolean;
  auto_failed?: boolean;
  points_awarded: number;
  score: number;
  transcribed_text: string | null;
  correct_answer: string | null;
  feedback: string;
}

export interface CompletionResult {
  score: number;
  total_points: number;
  message: string;
}

export interface TopicStat {
  topic: string;
  attempts: number;
  correct: number;
  retries: number;
  skipped: number;
  accuracy: number;
}

export interface ChallengeStat {
  id: string;
  display_text: string;
  topic: string;
  input_type: ChallengeInputType;
  attempts: number;
  correct: number;
  retries: number;
  skipped: number;
}

export interface QuestReport {
  quest: { id: string; title: string; target_grade: QuestGrade };
  playthrough_count: number;
  completed_count: number;
  average_score: number;
  total_points: number;
  topics: TopicStat[];
  challenges: ChallengeStat[];
  playthroughs: PlaythroughSummary[];
}

export interface PlaythroughSummary {
  id: string;
  child_name: string;
  child_id: string | null;
  status: "in_progress" | "completed";
  score: number;
  completed_at: string | null;
}

export interface PlaythroughChallengeStat {
  id: string;
  display_text: string;
  topic: string;
  input_type: ChallengeInputType;
  points: number;
  attempts: number;
  answers: string[];
  correct: boolean;
  retries: number;
  skipped: boolean;
  points_awarded: number;
}

export interface PlaythroughReport {
  playthrough: {
    id: string;
    child_name: string;
    status: "in_progress" | "completed";
    score: number;
    created_at: string;
    completed_at: string | null;
  };
  attempts_count: number;
  total_points: number;
  points_earned: number;
  topics: TopicStat[];
  challenges: PlaythroughChallengeStat[];
}

export type UsageCapability = "text" | "tts" | "vision";

export interface UsageTotal {
  calls: number;
  total_tokens: number;
  credits: number;
}

export interface UsageEntry {
  id: string;
  capability: UsageCapability;
  provider: string;
  total_tokens: number;
  estimated_chars: number;
  created_at: string;
}

export interface UsageSummary {
  totals: Partial<Record<UsageCapability, UsageTotal>>;
  credits_spent: number;
  recent: UsageEntry[];
}

export const CAPABILITY_LABELS: Record<UsageCapability, string> = {
  text: "Génération",
  tts: "Narration audio",
  vision: "Reconnaissance d'écriture",
};

export const CAPABILITY_ORDER: UsageCapability[] = ["text", "tts", "vision"];
