import type { PublicChallengeOption } from "../../types/quests";

interface ChoiceGridProps {
  options: PublicChallengeOption[];
  selectedValue: string | null;
  onSelect: (value: string) => void;
  onSubmit: () => void;
  disabled?: boolean;
}

export function ChoiceGrid({
  options,
  selectedValue,
  onSelect,
  onSubmit,
  disabled,
}: ChoiceGridProps) {
  return (
    <div className="space-y-3">
      <div className="grid gap-3">
        {options.map((option) => {
          const selected = option.value === selectedValue;
          return (
            <button
              key={option.value}
              onClick={() => onSelect(option.value)}
              disabled={disabled}
              className={`flex items-center gap-3 rounded-2xl px-4 py-3 text-left text-lg font-semibold shadow-sm ring-2 transition ${
                selected
                  ? "bg-[#8ECAE6] ring-[#5da9cc] text-gray-900"
                  : "bg-white ring-gray-200 text-gray-800 hover:bg-gray-50"
              } disabled:opacity-50`}
            >
              {option.icon && <span className="text-2xl">{option.icon}</span>}
              <span>{option.label}</span>
            </button>
          );
        })}
      </div>
      <button
        onClick={onSubmit}
        disabled={disabled || selectedValue === null}
        className="w-full rounded-full bg-[#FF8C7A] py-3 text-lg font-bold text-white shadow-md ring-2 ring-rose-300 hover:bg-[#f57b68] active:scale-95 disabled:opacity-50"
      >
        Valider
      </button>
    </div>
  );
}
