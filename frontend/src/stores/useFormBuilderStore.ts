import { create } from "zustand";

export type QuestionType =
  "integer" | "decimal" | "single_choice" | "multiple_choice" | "short_text" | "long_text";

export interface Choice {
  id: string;
  order_index: number;
  label: string;
  value: string;
}

export interface Question {
  id: string;
  form_version_id: string;
  order_index: number;
  question_type: QuestionType;
  title: string;
  label: string;
  is_required: boolean;
  extra_config: Record<string, unknown>;
  choices?: Choice[];
}

export interface FormVersion {
  id: string;
  form_id: string;
  version_number: number;
  schema_snapshot: Record<string, unknown> | null;
  status: "draft" | "validated" | "published";
  created_at: string;
  validated_at: string | null;
}

export interface Form {
  id: string;
  owner_id: string;
  title: string;
  description: string;
  created_at: string;
  updated_at: string;
  is_archived: boolean;
}

interface FormBuilderState {
  form: Form | null;
  currentVersion: FormVersion | null;
  questions: Question[];
  selectedQuestionId: string | null;
  isDirty: boolean;

  // Actions
  setForm: (form: Form) => void;
  setVersion: (version: FormVersion) => void;
  setQuestions: (questions: Question[]) => void;
  addQuestion: (type: QuestionType, id?: string) => void;
  updateQuestion: (id: string, data: Partial<Question>) => void;
  removeQuestion: (id: string) => void;
  reorderQuestions: (fromIndex: number, toIndex: number) => void;
  selectQuestion: (id: string | null) => void;
  setIsDirty: (dirty: boolean) => void;
}

export const useFormBuilderStore = create<FormBuilderState>((set) => ({
  form: null,
  currentVersion: null,
  questions: [],
  selectedQuestionId: null,
  isDirty: false,

  setForm: (form) => set({ form }),
  setVersion: (version) => set({ currentVersion: version }),
  setQuestions: (questions) => set({ questions }),

  addQuestion: (type, id) =>
    set((state) => {
      const newQuestion: Question = {
        id: id || crypto.randomUUID(),
        form_version_id: state.currentVersion?.id || "",
        order_index: state.questions.length,
        question_type: type,
        title: "",
        label: "",
        is_required: false,
        extra_config: {},
        choices: type === "single_choice" || type === "multiple_choice" ? [] : undefined,
      };
      return { questions: [...state.questions, newQuestion], isDirty: true };
    }),

  updateQuestion: (id, data) =>
    set((state) => ({
      questions: state.questions.map((q) => (q.id === id ? { ...q, ...data } : q)),
      isDirty: true,
    })),

  removeQuestion: (id) =>
    set((state) => {
      const questions = state.questions
        .filter((q) => q.id !== id)
        .map((q, idx) => ({ ...q, order_index: idx }));
      return { questions, isDirty: true };
    }),

  reorderQuestions: (fromIndex, toIndex) =>
    set((state) => {
      const questions = [...state.questions];
      const [moved] = questions.splice(fromIndex, 1);
      questions.splice(toIndex, 0, moved);
      return {
        questions: questions.map((q, idx) => ({ ...q, order_index: idx })),
        isDirty: true,
      };
    }),

  selectQuestion: (id) => set({ selectedQuestionId: id }),
  setIsDirty: (dirty) => set({ isDirty: dirty }),
}));
