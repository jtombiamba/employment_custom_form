import type { ChallengeOption } from "../../types/quests";

interface OptionsEditorProps {
  options: ChallengeOption[];
  inputClass: string;
  onAdd: () => void;
  onUpdate: (index: number, data: Partial<ChallengeOption>) => void;
  onRemove: (index: number) => void;
}

export function OptionsEditor({
  options,
  inputClass,
  onAdd,
  onUpdate,
  onRemove,
}: OptionsEditorProps) {
  return (
    <div>
      <p className="text-sm font-medium text-gray-700">Réponses proposées</p>
      <div className="mt-2 space-y-2">
        {options.map((option, index) => (
          <div key={index} className="flex items-center gap-2">
            <input
              type="text"
              value={option.label}
              onChange={(e) => onUpdate(index, { label: e.target.value })}
              placeholder="Libellé"
              className={inputClass}
              aria-label={`Option ${index + 1}`}
            />
            <input
              type="text"
              value={option.icon}
              onChange={(e) => onUpdate(index, { icon: e.target.value })}
              placeholder="☀️"
              className="mt-1 w-16 rounded-md border border-gray-300 px-2 py-2 text-sm"
            />
            <button
              onClick={() => onRemove(index)}
              className="rounded-md border border-gray-300 px-2 py-1 text-xs text-gray-600"
            >
              ×
            </button>
          </div>
        ))}
        <button
          onClick={onAdd}
          className="rounded-md border border-amber-300 px-2 py-1 text-xs text-amber-700 hover:bg-amber-50"
        >
          + Ajouter une réponse
        </button>
      </div>
    </div>
  );
}
