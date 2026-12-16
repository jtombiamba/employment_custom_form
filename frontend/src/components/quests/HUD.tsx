export type ChallengeStatus = "pending" | "correct" | "retry" | "skipped";

interface HUDProps {
  statuses: ChallengeStatus[];
  score: number;
  totalPoints: number;
  muted: boolean;
  onToggleMute: () => void;
}

export function HUD({ statuses, score, totalPoints, muted, onToggleMute }: HUDProps) {
  return (
    <div className="flex items-center justify-between gap-4 rounded-2xl bg-white/80 px-4 py-3 shadow-sm">
      <div className="flex items-center gap-2">
        {statuses.map((status, index) => (
          <span
            key={index}
            aria-label={`Question ${index + 1}`}
            className={`h-4 w-4 rounded-full border-2 ${
              status === "correct"
                ? "border-green-500 bg-green-500"
                : status === "retry"
                  ? "border-[#FF8C7A] bg-[#FF8C7A]"
                  : status === "skipped"
                    ? "border-gray-400 bg-gray-400"
                    : "border-gray-300 bg-white"
            }`}
          />
        ))}
      </div>
      <div className="flex items-center gap-3">
        <span className="rounded-full bg-[#FFD166] px-3 py-1 text-sm font-bold text-gray-800">
          {score} / {totalPoints} pts
        </span>
        <button
          onClick={onToggleMute}
          aria-label={muted ? "Activer le son" : "Couper le son"}
          className="rounded-full border border-gray-300 bg-white px-2 py-1 text-sm hover:bg-gray-50"
        >
          {muted ? "🔇" : "🔊"}
        </button>
      </div>
    </div>
  );
}
