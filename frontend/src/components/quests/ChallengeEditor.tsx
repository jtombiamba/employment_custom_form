import { useEffect, useState } from "react";
import type {
  Challenge,
  ChallengeInputType,
  ChallengeOption,
  ChallengePayload,
  ChallengeSubject,
  RecognitionMode,
} from "../../types/quests";
import { CHALLENGE_SUBJECT_LABELS, INPUT_TYPE_LABELS, INPUT_TYPE_ORDER } from "../../types/quests";

interface ChallengeEditorProps {
  challenge: Challenge;
  onUpdate: (data: Partial<Challenge>) => void;
  onClose: () => void;
}

const SUBJECTS: ChallengeSubject[] = ["math", "reading"];
const RECOGNITION_MODES: { value: RecognitionMode; label: string }[] = [
  { value: "numeric_digit", label: "Chiffre" },
  { value: "word_text", label: "Mot" },
  { value: "option", label: "Option" },
];

function makeOption(index: number): ChallengeOption {
  return {
    order_index: index,
    label: "",
    value: `opt_${String.fromCharCode(97 + index)}`,
    icon: "",
  };
}

export function ChallengeEditor({ challenge, onUpdate, onClose }: ChallengeEditorProps) {
  const [subject, setSubject] = useState(challenge.subject);
  const [topic, setTopic] = useState(challenge.topic);
  const [inputType, setInputType] = useState<ChallengeInputType>(challenge.input_type);
  const [displayText, setDisplayText] = useState(challenge.display_text);
  const [spokenText, setSpokenText] = useState(challenge.spoken_text);
  const [hintText, setHintText] = useState(challenge.hint_text);
  const [expectedAnswer, setExpectedAnswer] = useState(challenge.expected_answer);
  const [aliases, setAliases] = useState(challenge.accepted_aliases.join(", "));
  const [recognitionMode, setRecognitionMode] = useState<RecognitionMode>(
    challenge.recognition_mode,
  );
  const [points, setPoints] = useState(challenge.points);
  const [options, setOptions] = useState<ChallengeOption[]>(challenge.options);

  useEffect(() => {
    setSubject(challenge.subject);
    setTopic(challenge.topic);
    setInputType(challenge.input_type);
    setDisplayText(challenge.display_text);
    setSpokenText(challenge.spoken_text);
    setHintText(challenge.hint_text);
    setExpectedAnswer(challenge.expected_answer);
    setAliases(challenge.accepted_aliases.join(", "));
    setRecognitionMode(challenge.recognition_mode);
    setPoints(challenge.points);
    setOptions(challenge.options);
  }, [challenge]);

  const handleSave = () => {
    const payload: ChallengePayload = {
      subject,
      topic,
      input_type: inputType,
      display_text: displayText,
      spoken_text: spokenText,
      hint_text: hintText,
      expected_answer: expectedAnswer,
      accepted_aliases: aliases
        .split(",")
        .map((a) => a.trim())
        .filter(Boolean),
      recognition_mode: recognitionMode,
      points,
      options: inputType === "multiple_choice" ? options : [],
    };
    onUpdate(payload);
  };

  const addOption = () => {
    setOptions((prev) => [...prev, makeOption(prev.length)]);
  };

  const updateOption = (index: number, data: Partial<ChallengeOption>) => {
    setOptions((prev) => prev.map((o, i) => (i === index ? { ...o, ...data } : o)));
  };

  const removeOption = (index: number) => {
    setOptions((prev) => prev.filter((_, i) => i !== index));
  };

  const inputClass =
    "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500";

  return (
    <div className="rounded-2xl border border-amber-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-base font-semibold text-gray-900">Modifier le défi</h2>
        <button
          onClick={onClose}
          className="rounded-md border border-gray-300 px-2 py-1 text-xs text-gray-600 hover:bg-gray-50"
        >
          Fermer
        </button>
      </div>

      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="ch-subject" className="block text-sm font-medium text-gray-700">
              Matière
            </label>
            <select
              id="ch-subject"
              value={subject}
              onChange={(e) => setSubject(e.target.value as ChallengeSubject)}
              className={inputClass}
            >
              {SUBJECTS.map((s) => (
                <option key={s} value={s}>
                  {CHALLENGE_SUBJECT_LABELS[s]}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="ch-input-type" className="block text-sm font-medium text-gray-700">
              Saisie
            </label>
            <select
              id="ch-input-type"
              value={inputType}
              onChange={(e) => setInputType(e.target.value as ChallengeInputType)}
              className={inputClass}
            >
              {INPUT_TYPE_ORDER.map((t) => (
                <option key={t} value={t}>
                  {INPUT_TYPE_LABELS[t]}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label htmlFor="ch-topic" className="block text-sm font-medium text-gray-700">
            Thème
          </label>
          <input
            id="ch-topic"
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Ex. soustraction, compréhension"
            className={inputClass}
          />
        </div>

        <div>
          <label htmlFor="ch-display" className="block text-sm font-medium text-gray-700">
            Énoncé (affiché)
          </label>
          <textarea
            id="ch-display"
            value={displayText}
            onChange={(e) => setDisplayText(e.target.value)}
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
            onChange={(e) => setSpokenText(e.target.value)}
            placeholder="Ex. Quatorze moins six égale quoi ?"
            rows={2}
            className={inputClass}
          />
        </div>

        <div>
          <label htmlFor="ch-hint" className="block text-sm font-medium text-gray-700">
            Indice
          </label>
          <textarea
            id="ch-hint"
            value={hintText}
            onChange={(e) => setHintText(e.target.value)}
            placeholder="Un petit coup de pouce…"
            rows={2}
            className={inputClass}
          />
        </div>

        {inputType === "multiple_choice" && (
          <div>
            <p className="text-sm font-medium text-gray-700">Réponses proposées</p>
            <div className="mt-2 space-y-2">
              {options.map((option, index) => (
                <div key={index} className="flex items-center gap-2">
                  <input
                    type="text"
                    value={option.label}
                    onChange={(e) => updateOption(index, { label: e.target.value })}
                    placeholder="Libellé"
                    className={inputClass}
                    aria-label={`Option ${index + 1}`}
                  />
                  <input
                    type="text"
                    value={option.icon}
                    onChange={(e) => updateOption(index, { icon: e.target.value })}
                    placeholder="☀️"
                    className="mt-1 w-16 rounded-md border border-gray-300 px-2 py-2 text-sm"
                  />
                  <button
                    onClick={() => removeOption(index)}
                    className="rounded-md border border-gray-300 px-2 py-1 text-xs text-gray-600"
                  >
                    ×
                  </button>
                </div>
              ))}
              <button
                onClick={addOption}
                className="rounded-md border border-amber-300 px-2 py-1 text-xs text-amber-700 hover:bg-amber-50"
              >
                + Ajouter une réponse
              </button>
            </div>
          </div>
        )}

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="ch-answer" className="block text-sm font-medium text-gray-700">
              Bonne réponse
            </label>
            <input
              id="ch-answer"
              type="text"
              value={expectedAnswer}
              onChange={(e) => setExpectedAnswer(e.target.value)}
              placeholder={inputType === "multiple_choice" ? "opt_b" : "8"}
              className={inputClass}
            />
          </div>
          <div>
            <label htmlFor="ch-points" className="block text-sm font-medium text-gray-700">
              Points
            </label>
            <input
              id="ch-points"
              type="number"
              value={points}
              onChange={(e) => setPoints(Number(e.target.value))}
              className={inputClass}
            />
          </div>
        </div>

        <div>
          <label htmlFor="ch-aliases" className="block text-sm font-medium text-gray-700">
            Réponses acceptées (séparées par des virgules)
          </label>
          <input
            id="ch-aliases"
            type="text"
            value={aliases}
            onChange={(e) => setAliases(e.target.value)}
            placeholder="8, huit"
            className={inputClass}
          />
        </div>

        <div>
          <label htmlFor="ch-recognition" className="block text-sm font-medium text-gray-700">
            Mode de reconnaissance
          </label>
          <select
            id="ch-recognition"
            value={recognitionMode}
            onChange={(e) => setRecognitionMode(e.target.value as RecognitionMode)}
            className={inputClass}
          >
            {RECOGNITION_MODES.map((m) => (
              <option key={m.value} value={m.value}>
                {m.label}
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={handleSave}
          className="w-full rounded-full bg-[#FF8C7A] px-4 py-2 text-sm font-semibold text-white shadow hover:bg-[#f57b68]"
        >
          Enregistrer
        </button>
      </div>
    </div>
  );
}
