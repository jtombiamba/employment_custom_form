import type { ChallengeInputType, ChallengePayload } from "../../types/quests";
import { INPUT_TYPE_LABELS, INPUT_TYPE_ORDER } from "../../types/quests";
import { MagicBuilder } from "./MagicBuilder";

interface ChallengeCreationPanelProps {
  defaultGrade: string;
  isFull: boolean;
  onAddChallenge: (type: ChallengeInputType) => void;
  onGenerated: (challenges: ChallengePayload[]) => void;
  onError: (message: string) => void;
}

export function ChallengeCreationPanel({
  defaultGrade,
  isFull,
  onAddChallenge,
  onGenerated,
  onError,
}: ChallengeCreationPanelProps) {
  return (
    <>
      <MagicBuilder
        defaultGrade={defaultGrade}
        isEnabled={!isFull}
        onGenerated={onGenerated}
        onError={onError}
      />
      <div className="rounded-2xl border border-amber-200 bg-white p-4 shadow-sm">
        <p className="mb-2 text-sm font-medium text-gray-700">Ajouter un défi :</p>
        <div className="flex flex-wrap gap-2">
          {INPUT_TYPE_ORDER.map((type) => (
            <button
              key={type}
              onClick={() => onAddChallenge(type)}
              disabled={isFull}
              className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1.5 text-sm font-medium text-amber-800 hover:bg-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
            >
              + {INPUT_TYPE_LABELS[type]}
            </button>
          ))}
        </div>
      </div>
    </>
  );
}
