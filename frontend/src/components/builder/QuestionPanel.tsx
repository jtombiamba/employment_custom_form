import { useCallback, useState, useEffect } from "react";
import type { Question, Choice } from "../../types";
import { useMediaQuery } from "../../hooks/useMediaQuery";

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

function QuestionForm({
  question,
  isEditable,
  onUpdate,
}: {
  question: Question;
  isEditable: boolean;
  onUpdate: (data: Partial<Question>) => void;
}) {
  const [title, setTitle] = useState(question.title);
  const [label, setLabel] = useState(question.label);
  const [isRequired, setIsRequired] = useState(question.is_required);
  const [choices, setChoices] = useState<Choice[]>(question.choices || []);

  useEffect(() => {
    setTitle(question.title);
    setLabel(question.label);
    setIsRequired(question.is_required);
    setChoices(question.choices || []);
  }, [question]);

  const handleSave = useCallback(() => {
    if (!isEditable) return;
    const updates: Partial<Question> = { title, label, is_required: isRequired };
    if (
      question.question_type === "single_choice" ||
      question.question_type === "multiple_choice"
    ) {
      updates.choices = choices;
    }
    onUpdate(updates);
  }, [title, label, isRequired, choices, isEditable, question.question_type, onUpdate]);

  // Debounced auto-save
  useEffect(() => {
    if (!isEditable) return;
    const timer = setTimeout(() => {
      handleSave();
    }, 500);
    return () => clearTimeout(timer);
  }, [handleSave, isEditable]);

  const addChoice = () => {
    setChoices([
      ...choices,
      {
        id: crypto.randomUUID(),
        order_index: choices.length,
        label: `Option ${choices.length + 1}`,
        value: `option_${choices.length + 1}`,
      },
    ]);
  };

  const updateChoice = (id: string, field: keyof Choice, value: string) => {
    setChoices(choices.map((c) => (c.id === id ? { ...c, [field]: value } : c)));
  };

  const removeChoice = (id: string) => {
    setChoices(choices.filter((c) => c.id !== id).map((c, idx) => ({ ...c, order_index: idx })));
  };

  const moveChoice = (fromIndex: number, toIndex: number) => {
    const newChoices = [...choices];
    const [moved] = newChoices.splice(fromIndex, 1);
    newChoices.splice(toIndex, 0, moved);
    setChoices(newChoices.map((c, idx) => ({ ...c, order_index: idx })));
  };

  const hasChoices =
    question.question_type === "single_choice" || question.question_type === "multiple_choice";

  return (
    <div className="space-y-4">
      <div>
        <label htmlFor="q-title" className="block text-sm font-medium text-gray-700">
          Title
        </label>
        <input
          id="q-title"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          disabled={!isEditable}
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:cursor-not-allowed disabled:bg-gray-50 disabled:text-gray-500"
          placeholder="e.g., How satisfied are you?"
        />
      </div>

      <div>
        <label htmlFor="q-label" className="block text-sm font-medium text-gray-700">
          Label / Description
        </label>
        <textarea
          id="q-label"
          value={label}
          onChange={(e) => setLabel(e.target.value)}
          rows={2}
          disabled={!isEditable}
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:cursor-not-allowed disabled:bg-gray-50 disabled:text-gray-500"
          placeholder="Additional context for the question..."
        />
      </div>

      <div className="flex items-center gap-2">
        <input
          id="q-required"
          type="checkbox"
          checked={isRequired}
          onChange={(e) => setIsRequired(e.target.checked)}
          disabled={!isEditable}
          className="h-4 w-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500 disabled:cursor-not-allowed"
        />
        <label htmlFor="q-required" className="text-sm text-gray-700">
          Required
        </label>
      </div>

      {hasChoices && (
        <div>
          <div className="mb-2 flex items-center justify-between">
            <label className="block text-sm font-medium text-gray-700">Choices</label>
            <button
              type="button"
              onClick={addChoice}
              disabled={!isEditable}
              className="text-sm font-medium text-indigo-600 hover:text-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              + Add
            </button>
          </div>
          <div className="space-y-2">
            {choices.map((choice, idx) => (
              <div key={choice.id} className="flex items-center gap-2">
                <div className="flex flex-1 flex-col gap-1">
                  <input
                    type="text"
                    value={choice.label}
                    onChange={(e) => updateChoice(choice.id, "label", e.target.value)}
                    disabled={!isEditable}
                    className="w-full rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:cursor-not-allowed disabled:bg-gray-50 disabled:text-gray-500"
                    placeholder="Label"
                  />
                  <input
                    type="text"
                    value={choice.value}
                    onChange={(e) => updateChoice(choice.id, "value", e.target.value)}
                    disabled={!isEditable}
                    className="w-full rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:cursor-not-allowed disabled:bg-gray-50 disabled:text-gray-500"
                    placeholder="Value"
                  />
                </div>
                <div className="flex flex-col gap-1">
                  {isEditable && idx > 0 && (
                    <button
                      type="button"
                      onClick={() => moveChoice(idx, idx - 1)}
                      className="rounded p-1 text-gray-400 hover:text-gray-600"
                    >
                      <svg
                        className="h-3 w-3"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M5 15l7-7 7 7"
                        />
                      </svg>
                    </button>
                  )}
                  {isEditable && idx < choices.length - 1 && (
                    <button
                      type="button"
                      onClick={() => moveChoice(idx, idx + 1)}
                      className="rounded p-1 text-gray-400 hover:text-gray-600"
                    >
                      <svg
                        className="h-3 w-3"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M19 9l-7 7-7-7"
                        />
                      </svg>
                    </button>
                  )}
                  {isEditable && (
                    <button
                      type="button"
                      onClick={() => removeChoice(choice.id)}
                      className="rounded p-1 text-gray-400 hover:text-red-600"
                    >
                      <svg
                        className="h-3 w-3"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M6 18L18 6M6 6l12 12"
                        />
                      </svg>
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
          {choices.length === 0 && (
            <p className="mt-2 text-sm text-gray-500">No choices yet. Click "Add" to create one.</p>
          )}
        </div>
      )}

      <div className="border-t border-gray-200 pt-4">
        <button
          type="button"
          onClick={handleSave}
          disabled={!isEditable}
          className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Save Changes
        </button>
      </div>
    </div>
  );
}
