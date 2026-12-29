import { useEffect, useState } from "react";
import type { PublicChallenge } from "../../types/quests";
import { MAX_ATTEMPTS } from "../../utils/attemptLimit";
import { CameraCapture } from "./CameraCapture";
import { ChoiceGrid } from "./ChoiceGrid";
import { HandwritingPad } from "./HandwritingPad";
import { NumberPad } from "./NumberPad";

interface ChallengeInputProps {
  challenge: PublicChallenge;
  selectedValue: string | null;
  numberValue: string;
  isSubmitting: boolean;
  remaining: number;
  onSelect: (value: string | null) => void;
  onNumberChange: (value: string) => void;
  onSubmitAnswer: (answer: string) => void;
  onRecognize: (imageBlob: Blob) => void;
  allowDecimal?: boolean;
}

export function ChallengeInput({
  challenge,
  selectedValue,
  numberValue,
  isSubmitting,
  remaining,
  onSelect,
  onNumberChange,
  onSubmitAnswer,
  onRecognize,
  allowDecimal,
}: ChallengeInputProps) {
  const [inputMode, setInputMode] = useState<"camera" | "pad">("pad");

  useEffect(() => {
    setInputMode("pad");
  }, [challenge.id]);

  if (challenge.input_type === "multiple_choice") {
    return (
      <ChoiceGrid
        options={challenge.options}
        selectedValue={selectedValue}
        onSelect={onSelect}
        onSubmit={() => selectedValue && onSubmitAnswer(selectedValue)}
        disabled={isSubmitting}
      />
    );
  }

  if (challenge.input_type === "handwriting_pad" || challenge.input_type === "dictee") {
    return (
      <div className="space-y-3">
        {inputMode === "camera" ? (
          <CameraCapture
            disabled={isSubmitting}
            onCapture={onRecognize}
            onFallback={() => setInputMode("pad")}
          />
        ) : (
          <>
            <button
              onClick={() => setInputMode("camera")}
              disabled={isSubmitting}
              className="w-full rounded-full bg-[#8ECAE6] py-2 text-sm font-semibold text-gray-900 shadow hover:bg-[#7bb8d4] disabled:opacity-50"
            >
              📷 Prendre une photo
            </button>
            <HandwritingPad
              disabled={isSubmitting}
              onRecognize={onRecognize}
              letterBoxText={challenge.show_letter_boxes ? challenge.display_text : undefined}
            />
          </>
        )}
        <p className="text-center text-sm font-semibold text-gray-500">
          Essais restants : {remaining} / {MAX_ATTEMPTS}
        </p>
      </div>
    );
  }

  return (
    <NumberPad
      value={numberValue}
      onChange={onNumberChange}
      onSubmit={() => onSubmitAnswer(numberValue)}
      disabled={isSubmitting}
      allowDecimal={allowDecimal}
    />
  );
}
