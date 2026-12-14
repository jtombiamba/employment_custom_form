import type { ChallengeInputType } from "../../types/quests";

interface ChallengeTextFieldsProps {
  inputType: ChallengeInputType;
  displayText: string;
  spokenText: string;
  showLetterBoxes: boolean;
  inputClass: string;
  onDisplayTextChange: (value: string) => void;
  onSpokenTextChange: (value: string) => void;
  onShowLetterBoxesChange: (value: boolean) => void;
}

export function ChallengeTextFields({
  inputType,
  displayText,
  spokenText,
  showLetterBoxes,
  inputClass,
  onDisplayTextChange,
  onSpokenTextChange,
  onShowLetterBoxesChange,
}: ChallengeTextFieldsProps) {
  if (inputType === "dictee") {
    return (
      <>
        <div>
          <label htmlFor="ch-dictee-text" className="block text-sm font-medium text-gray-700">
            Texte dicté
          </label>
          <textarea
            id="ch-dictee-text"
            value={spokenText}
            onChange={(e) => onSpokenTextChange(e.target.value)}
            placeholder="Ex. la pomme"
            rows={2}
            className={inputClass}
          />
          <p className="mt-1 text-xs text-gray-500">
            L'élève entendra ce texte (jamais affiché) et devra l'écrire sur l'ardoise.
          </p>
        </div>

        <label className="flex items-center gap-2 rounded-lg bg-amber-50 px-3 py-2">
          <input
            type="checkbox"
            checked={showLetterBoxes}
            onChange={(e) => onShowLetterBoxesChange(e.target.checked)}
            className="h-4 w-4 accent-amber-500"
          />
          <span className="text-sm text-gray-700">
            Afficher des cases pour aider l'élève à écrire
          </span>
        </label>
      </>
    );
  }

  return (
    <>
      <div>
        <label htmlFor="ch-display" className="block text-sm font-medium text-gray-700">
          Énoncé (affiché)
        </label>
        <textarea
          id="ch-display"
          value={displayText}
          onChange={(e) => onDisplayTextChange(e.target.value)}
          placeholder="Ex. 14 - 6 = ?"
          rows={2}
          className={inputClass}
        />
      </div>

      <div>
        <label htmlFor="ch-spoken" className="block text-sm font-medium text-gray-700">
          Énoncé (lu à voix haute)
        </label>
        <textarea
          id="ch-spoken"
          value={spokenText}
          onChange={(e) => onSpokenTextChange(e.target.value)}
          placeholder="Ex. Quatorze moins six égale quoi ?"
          rows={2}
          className={inputClass}
        />
      </div>
    </>
  );
}
