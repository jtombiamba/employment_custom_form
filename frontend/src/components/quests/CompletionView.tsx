import type { CompletionResult } from "../../types/quests";
import { Mascot } from "./Mascot";

interface CompletionViewProps {
  completion: CompletionResult;
}

export function CompletionView({ completion }: CompletionViewProps) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-[#FFD166] to-[#FF8C7A] p-6">
      <div className="w-full max-w-md rounded-3xl bg-white p-8 text-center shadow-xl">
        <div className="mx-auto h-32 w-32">
          <Mascot mood="cheer" />
        </div>
        <div className="mt-2 text-6xl">🏆</div>
        <h1 className="mt-2 text-3xl font-bold text-gray-900">Bravo !</h1>
        <p className="mt-2 text-lg text-gray-600">Tu as terminé la quête !</p>
        <p className="mt-4 text-4xl font-bold text-[#FF8C7A]">
          {completion.score} / {completion.total_points}
        </p>
        <p className="mt-2 text-sm text-gray-500">points gagnés</p>
      </div>
    </div>
  );
}
