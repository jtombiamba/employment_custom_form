import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { Question } from "../../types";
import { useMediaQuery } from "../../hooks/useMediaQuery";

const QUESTION_TYPE_LABELS: Record<string, string> = {
  integer: "Number (Integer)",
  decimal: "Number (Decimal)",
  single_choice: "Single Choice",
  multiple_choice: "Multiple Choice",
  short_text: "Short Text",
  long_text: "Long Text",
};

interface QuestionCardProps {
  question: Question;
  isSelected: boolean;
  isEditable: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onDuplicate: (id: string) => void;
}

export function QuestionCard({
  question,
  isSelected,
  isEditable,
  onSelect,
  onDelete,
  onDuplicate,
}: QuestionCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({
    id: question.id,
    disabled: !isEditable,
  });
  const isDesktop = useMediaQuery("(min-width: 768px)");

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={`group rounded-lg border-2 bg-white p-4 shadow-sm transition-colors sm:p-6 ${
        isSelected ? "border-indigo-500" : "border-gray-200 hover:border-gray-300"
      }`}
    >
      <div className="flex items-start gap-3">
        {/* Drag handle */}
        {isEditable && (
          <div
            {...attributes}
            {...listeners}
            className="mt-1 cursor-grab touch-none text-gray-400 hover:text-gray-600 active:cursor-grabbing"
            role="button"
            aria-label="Drag to reorder"
            tabIndex={0}
          >
            <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
              <path d="M7 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm6-8a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4z" />
            </svg>
          </div>
        )}

        {/* Content */}
        <div className="flex-1" onClick={() => onSelect(question.id)}>
          <div className="flex items-center gap-2">
            <span className="rounded bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-600">
              {QUESTION_TYPE_LABELS[question.question_type]}
            </span>
            {question.is_required && (
              <span className="rounded bg-red-100 px-2 py-0.5 text-xs font-medium text-red-700">
                Required
              </span>
            )}
          </div>
          {question.title && (
            <h4 className="mt-1 text-sm font-semibold text-gray-900 sm:text-base">
              {question.title}
            </h4>
          )}
          {question.label && <p className="mt-1 text-sm text-gray-500">{question.label}</p>}

          {/* Preview choices if applicable */}
          {question.choices && question.choices.length > 0 && (
            <ul className="mt-2 space-y-1">
              {question.choices.map((c) => (
                <li key={c.id} className="flex items-center gap-2 text-sm text-gray-600">
                  <span className="h-3 w-3 rounded-full border border-gray-300" />
                  {c.label}
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Actions */}
        {isDesktop && isEditable && (
          <div className="flex gap-1 opacity-0 transition-opacity group-hover:opacity-100">
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDuplicate(question.id);
              }}
              className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
              title="Duplicate"
            >
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                />
              </svg>
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDelete(question.id);
              }}
              className="rounded p-1 text-gray-400 hover:bg-red-50 hover:text-red-600"
              title="Delete"
            >
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                />
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
