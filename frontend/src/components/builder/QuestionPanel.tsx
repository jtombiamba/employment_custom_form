import type { Question } from "../../types";
import { useMediaQuery } from "../../hooks/useMediaQuery";
import { QuestionForm } from "./QuestionForm";

interface QuestionPanelProps {
  question: Question;
  isEditable: boolean;
  onUpdate: (data: Partial<Question>) => void;
  onClose: () => void;
}

export function QuestionPanel({ question, isEditable, onUpdate, onClose }: QuestionPanelProps) {
  const isDesktop = useMediaQuery("(min-width: 768px)");

  return (
    <>
      {/* Mobile overlay */}
      {!isDesktop && <div className="fixed inset-0 z-40 bg-black/30" onClick={onClose} />}

      <div
        className={`fixed right-0 top-0 z-50 flex h-full flex-col bg-white shadow-xl transition-transform md:relative md:z-auto md:w-80 md:shadow-none ${
          isDesktop ? "" : "w-full"
        }`}
        style={isDesktop ? undefined : { width: "100%" }}
      >
        <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3 sm:px-6">
          <h3 className="text-base font-semibold text-gray-900 sm:text-lg">Edit Question</h3>
          <button
            onClick={onClose}
            className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-4 sm:px-6">
          <QuestionForm question={question} isEditable={isEditable} onUpdate={onUpdate} />
        </div>
      </div>
    </>
  );
}
