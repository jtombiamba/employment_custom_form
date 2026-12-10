import { QuestionType } from "../../types";

const QUESTION_TYPE_LABELS: Record<QuestionType, string> = {
  integer: "Number (Integer)",
  decimal: "Number (Decimal)",
  single_choice: "Single Choice",
  multiple_choice: "Multiple Choice",
  short_text: "Short Text",
  long_text: "Long Text",
};

const QUESTION_TYPE_ICONS: Record<string, string> = {
  integer: "#",
  decimal: ".",
  single_choice: "◉",
  multiple_choice: "☑",
  short_text: "Aa",
  long_text: "¶",
};

interface QuestionTypePaletteProps {
  onAddQuestion: (question_type: QuestionType) => void;
  isEditable: boolean;
}


export function QuestionTypePalette({ onAddQuestion, isEditable }: QuestionTypePaletteProps) {
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-gray-700">Add Question</h3>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        {Object.entries(QUESTION_TYPE_LABELS).map(([question_type, label]) => (
          <button
            key={question_type}
            onClick={() => onAddQuestion(question_type as QuestionType)}
            disabled={!isEditable}
            className="flex items-center gap-2 rounded-md border border-gray-200 bg-white px-3 py-2 text-left text-sm hover:border-indigo-300 hover:bg-indigo-50 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-gray-200 disabled:hover:bg-white"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded bg-indigo-100 text-xs font-bold text-indigo-700">
              {QUESTION_TYPE_ICONS[question_type]}
            </span>
            <span className="text-gray-700">{label}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
