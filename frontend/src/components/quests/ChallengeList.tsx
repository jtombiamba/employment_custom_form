import type { Challenge } from "../../types/quests";
import { INPUT_TYPE_LABELS } from "../../types/quests";

interface ChallengeListProps {
  challenges: Challenge[];
  selectedChallengeId: string | null;
  isEditable: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
}

export function ChallengeList({
  challenges,
  selectedChallengeId,
  isEditable,
  onSelect,
  onDelete,
}: ChallengeListProps) {
  if (challenges.length === 0) {
    return (
      <div className="rounded-2xl border-2 border-dashed border-amber-200 p-12 text-center text-gray-500">
        <p>Aucun défi pour le moment.</p>
        <p className="mt-1 text-sm">Ajoutez un défi ci-dessus pour commencer.</p>
      </div>
    );
  }

  return (
    <ul className="space-y-3">
      {challenges.map((challenge) => (
        <li
          key={challenge.id}
          className={`flex items-center justify-between rounded-2xl border bg-white p-4 shadow-sm ${
            challenge.id === selectedChallengeId
              ? "border-[#FF8C7A] ring-2 ring-[#FF8C7A]/30"
              : "border-amber-200"
          }`}
        >
          <button onClick={() => onSelect(challenge.id)} className="flex-1 text-left">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-gray-400">#{challenge.order_index + 1}</span>
              <span className="rounded-full bg-[#8ECAE6] px-2 py-0.5 text-xs font-bold text-gray-800">
                {INPUT_TYPE_LABELS[challenge.input_type]}
              </span>
            </div>
            <p className="mt-1 text-sm font-medium text-gray-900">
              {challenge.display_text || "(Défi sans énoncé)"}
            </p>
          </button>
          {isEditable && (
            <button
              onClick={() => onDelete(challenge.id)}
              className="ml-3 rounded-md border border-gray-300 px-2 py-1 text-xs text-gray-600 hover:bg-gray-50"
            >
              Supprimer
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}
