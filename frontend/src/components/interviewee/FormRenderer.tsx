import type { Question } from "../../types";

interface FormRendererProps {
  questions: Question[];
  answers: Record<string, string>;
  onChange: (questionId: string, value: string) => void;
  errors: Record<string, string>;
}

export function FormRenderer({ questions, answers, onChange, errors }: FormRendererProps) {
  return (
    <div className="space-y-6">
      {questions.map((question) => (
        <div key={question.id} className="rounded-lg bg-white p-4 shadow-sm sm:p-6">
          <label className="block text-sm font-semibold text-gray-900 sm:text-base">
            {question.title || `Question ${question.order_index + 1}`}
            {question.is_required && <span className="ml-1 text-red-600">*</span>}
          </label>
          {question.label && (
            <p className="mt-1 text-sm text-gray-500">{question.label}</p>
          )}

          <div className="mt-3">
            {renderInput(question, answers[question.id] || "", (val) =>
              onChange(question.id, val),
            )}
          </div>

          {errors[question.id] && (
            <p className="mt-2 text-sm text-red-600">{errors[question.id]}</p>
          )}
        </div>
      ))}
    </div>
  );
}

function renderInput(
  question: Question,
  value: string,
  onChange: (val: string) => void,
) {
  const inputClass =
    "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
  const extra = question.extra_config || {};

  switch (question.question_type) {
    case "integer":
      return (
        <input
          type="number"
          step="1"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={(extra.placeholder as string) || "Enter a number"}
          min={extra.min as number | undefined}
          max={extra.max as number | undefined}
          className={inputClass}
        />
      );

    case "decimal":
      return (
        <input
          type="number"
          step="any"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={(extra.placeholder as string) || "Enter a decimal number"}
          min={extra.min as number | undefined}
          max={extra.max as number | undefined}
          className={inputClass}
        />
      );

    case "short_text":
      return (
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={(extra.placeholder as string) || "Your answer"}
          maxLength={(extra.max_length as number) || 255}
          className={inputClass}
        />
      );

    case "long_text": {
      const rows = (extra.rows as number) || 4;
      return (
        <textarea
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={(extra.placeholder as string) || "Your answer"}
          maxLength={(extra.max_length as number) || 2000}
          rows={rows}
          className={inputClass}
        />
      );
    }

    case "single_choice":
      return (
        <div className="space-y-2">
          {question.choices?.map((choice) => (
            <label
              key={choice.id}
              className="flex cursor-pointer items-center gap-2 rounded-md px-3 py-2 hover:bg-gray-50"
            >
              <input
                type="radio"
                name={`question_${question.id}`}
                value={choice.value}
                checked={value === choice.value}
                onChange={(e) => onChange(e.target.value)}
                className="h-4 w-4 border-gray-300 text-indigo-600 focus:ring-indigo-500"
              />
              <span className="text-sm text-gray-700">{choice.label}</span>
            </label>
          ))}
        </div>
      );

    case "multiple_choice": {
      const selectedValues = value ? value.split(",").filter(Boolean) : [];
      const toggleChoice = (choiceValue: string) => {
        const updated = selectedValues.includes(choiceValue)
          ? selectedValues.filter((v) => v !== choiceValue)
          : [...selectedValues, choiceValue];
        onChange(updated.join(","));
      };
      const maxSelections = extra.max_selections as number | undefined;

      return (
        <div className="space-y-2">
          {question.choices?.map((choice) => {
            const isChecked = selectedValues.includes(choice.value);
            const isDisabled =
              !isChecked && maxSelections !== undefined && selectedValues.length >= maxSelections;
            return (
              <label
                key={choice.id}
                className={`flex items-center gap-2 rounded-md px-3 py-2 ${
                  isDisabled ? "opacity-50" : "cursor-pointer hover:bg-gray-50"
                }`}
              >
                <input
                  type="checkbox"
                  checked={isChecked}
                  disabled={isDisabled}
                  onChange={() => toggleChoice(choice.value)}
                  className="h-4 w-4 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                />
                <span className="text-sm text-gray-700">{choice.label}</span>
              </label>
            );
          })}
          {maxSelections && (
            <p className="text-xs text-gray-500">
              Select up to {maxSelections} option{maxSelections !== 1 ? "s" : ""}.
            </p>
          )}
        </div>
      );
    }

    default:
      return (
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Your answer"
          className={inputClass}
        />
      );
  }
}
