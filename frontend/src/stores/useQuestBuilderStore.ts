import { create } from "zustand";
import type {
  Challenge,
  ChallengeInputType,
  ChallengePayload,
  Quest,
  QuestVersion,
} from "../types/quests";

export function defaultRecognitionMode(type: ChallengeInputType) {
  if (type === "multiple_choice") return "option";
  if (type === "dictee") return "word_text";
  return "numeric_digit";
}

export function defaultChallengePayload(type: ChallengeInputType): ChallengePayload {
  return {
    subject: type === "dictee" ? "reading" : "math",
    topic: "",
    input_type: type,
    display_text: "",
    spoken_text: "",
    hint_text: "",
    show_letter_boxes: false,
    expected_answer: "",
    accepted_aliases: [],
    recognition_mode: defaultRecognitionMode(type),
    points: 15,
    options: [],
  };
}

interface QuestBuilderState {
  quest: Quest | null;
  currentVersion: QuestVersion | null;
  challenges: Challenge[];
  selectedChallengeId: string | null;
  isDirty: boolean;

  setQuest: (quest: Quest) => void;
  setVersion: (version: QuestVersion | null) => void;
  setChallenges: (challenges: Challenge[]) => void;
  addChallenge: (type: ChallengeInputType, id?: string) => void;
  updateChallenge: (id: string, data: Partial<Challenge>) => void;
  removeChallenge: (id: string) => void;
  reorderChallenges: (fromIndex: number, toIndex: number) => void;
  selectChallenge: (id: string | null) => void;
  setIsDirty: (dirty: boolean) => void;
}

export const useQuestBuilderStore = create<QuestBuilderState>((set) => ({
  quest: null,
  currentVersion: null,
  challenges: [],
  selectedChallengeId: null,
  isDirty: false,

  setQuest: (quest) => set({ quest }),
  setVersion: (version) => set({ currentVersion: version }),
  setChallenges: (challenges) => set({ challenges }),

  addChallenge: (type, id) =>
    set((state) => {
      const newChallenge: Challenge = {
        id: id || crypto.randomUUID(),
        quest_version_id: state.currentVersion?.id || "",
        order_index: state.challenges.length,
        subject: type === "dictee" ? "reading" : "math",
        topic: "",
        input_type: type,
        display_text: "",
        spoken_text: "",
        audio_url: "",
        hint_text: "",
        hint_audio_url: "",
        show_letter_boxes: false,
        expected_answer: "",
        accepted_aliases: [],
        recognition_mode: defaultRecognitionMode(type),
        points: 15,
        options: [],
      };
      return { challenges: [...state.challenges, newChallenge], isDirty: true };
    }),

  updateChallenge: (id, data) =>
    set((state) => ({
      challenges: state.challenges.map((c) => (c.id === id ? { ...c, ...data } : c)),
      isDirty: true,
    })),

  removeChallenge: (id) =>
    set((state) => {
      const challenges = state.challenges
        .filter((c) => c.id !== id)
        .map((c, idx) => ({ ...c, order_index: idx }));
      return { challenges, isDirty: true };
    }),

  reorderChallenges: (fromIndex, toIndex) =>
    set((state) => {
      const challenges = [...state.challenges];
      const [moved] = challenges.splice(fromIndex, 1);
      challenges.splice(toIndex, 0, moved);
      return {
        challenges: challenges.map((c, idx) => ({ ...c, order_index: idx })),
        isDirty: true,
      };
    }),

  selectChallenge: (id) => set({ selectedChallengeId: id }),
  setIsDirty: (dirty) => set({ isDirty: dirty }),
}));
