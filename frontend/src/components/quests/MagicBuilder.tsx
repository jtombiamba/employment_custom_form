import { useState } from "react";
import { generateQuestChallenges } from "../../api/quests";
import type { ChallengePayload } from "../../types/quests";
import { useAuthStore } from "../../stores/useAuthStore";
import { useTopupStore } from "../../stores/useTopupStore";
import { extractApiError } from "../../utils/errors";

interface MagicBuilderProps {
  defaultGrade: string;
  isEnabled: boolean;
  onGenerated: (challenges: ChallengePayload[]) => void;
  onError: (message: string) => void;
}

const SUBJECTS = [
  { value: "math", label: "Mathématiques" },
  { value: "reading", label: "Lecture & Écriture" },
  { value: "mixed", label: "Mixte" },
];

export function MagicBuilder({ defaultGrade, isEnabled, onGenerated, onError }: MagicBuilderProps) {
  const [subject, setSubject] = useState("math");
  const [topic, setTopic] = useState("");
  const [count, setCount] = useState(5);
  const [isGenerating, setIsGenerating] = useState(false);
  const refreshUser = useAuthStore((s) => s.refreshUser);
  const openTopup = useTopupStore((s) => s.open);

  const handleGenerate = async () => {
    setIsGenerating(true);
    try {
      const challenges = await generateQuestChallenges({
        grade: defaultGrade,
        subject,
        topic: topic.trim(),
        count,
      });
      await refreshUser();
      onGenerated(challenges);
    } catch (err) {
      if (extractApiError(err).code === "NO_CREDITS") openTopup();
      onError(extractApiError(err).message);
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="rounded-2xl border border-purple-200 bg-gradient-to-r from-purple-50 to-pink-50 p-4 shadow-sm">
      <div className="flex flex-wrap items-end gap-3">
        <div className="flex items-center gap-2">
          <span className="text-2xl">✨</span>
          <p className="text-sm font-semibold text-purple-900">Génération magique</p>
        </div>
        <div>
          <label htmlFor="magic-subject" className="block text-xs font-medium text-gray-600">
            Matière
          </label>
          <select
            id="magic-subject"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            className="mt-1 block w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
          >
            {SUBJECTS.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
        <div className="flex-1">
          <label htmlFor="magic-topic" className="block text-xs font-medium text-gray-600">
            Thème (optionnel)
          </label>
          <input
            id="magic-topic"
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Ex. la table de 2, un robot gentil…"
            className="mt-1 block w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
          />
        </div>
        <div>
          <label htmlFor="magic-count" className="block text-xs font-medium text-gray-600">
            Nombre
          </label>
          <select
            id="magic-count"
            value={count}
            onChange={(e) => setCount(Number(e.target.value))}
            className="mt-1 block w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
          >
            {[5, 8, 10, 15].map((n) => (
              <option key={n} value={n}>
                {n}
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={handleGenerate}
          disabled={!isEnabled || isGenerating}
          className="rounded-full bg-purple-600 px-4 py-2 text-sm font-semibold text-white shadow hover:bg-purple-700 disabled:opacity-50"
        >
          {isGenerating ? "Génération…" : "Générer"}
        </button>
      </div>
    </div>
  );
}
