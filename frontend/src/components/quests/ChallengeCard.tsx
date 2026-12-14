import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { Challenge } from "../../types/quests";
import { INPUT_TYPE_LABELS } from "../../types/quests";

interface ChallengeCardProps {
  challenge: Challenge;
  isSelected: boolean;
  isEditable: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
}

export function ChallengeCard({
  challenge,
  isSelected,
  isEditable,
  onSelect,
  onDelete,
}: ChallengeCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({
    id: challenge.id,
    disabled: !isEditable,
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <li
      ref={setNodeRef}
      style={style}
      className={`flex items-center justify-between rounded-2xl border bg-white p-4 shadow-sm ${
        isSelected ? "border-[#FF8C7A] ring-2 ring-[#FF8C7A]/30" : "border-amber-200"
      }`}
    >
      {isEditable && (
        <button
          {...attributes}
          {...listeners}
          className="mr-2 cursor-grab touch-none text-gray-300 hover:text-gray-500 active:cursor-grabbing"
          aria-label="Glisser pour réordonner"
          tabIndex={0}
        >
          <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
            <path d="M7 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm6-8a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm0 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4z" />
          </svg>
        </button>
      )}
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
  );
}
