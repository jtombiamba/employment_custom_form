import { useEffect, useState } from "react";
import { getPlaythroughReport } from "../../api/quests";
import type { PlaythroughReport, PlaythroughSummary } from "../../types/quests";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";

function statusLabel(status: PlaythroughSummary["status"]): string {
  return status === "completed" ? "Terminé" : "En cours";
}

function childLabel(name: string): string {
  return name.trim() || "Anonyme";
}

function challengeBadge(challenge: PlaythroughReport["challenges"][number]): {
  label: string;
  className: string;
} {
  if (challenge.skipped) {
    return { label: "Passée", className: "bg-gray-100 text-gray-500" };
  }
  if (challenge.correct) {
    return { label: "Réussie", className: "bg-green-100 text-green-700" };
  }
  return { label: "À retravailler", className: "bg-[#FF8C7A]/10 text-[#FF8C7A]" };
}

export function ParticipantCard({
  questId,
  playthrough,
}: {
  questId: string;
  playthrough: PlaythroughSummary;
}) {
  const { error: showError } = useToast();
  const [expanded, setExpanded] = useState(false);
  const [detail, setDetail] = useState<PlaythroughReport | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (!expanded || detail) return;
    let cancelled = false;
    setIsLoading(true);
    getPlaythroughReport(questId, playthrough.id)
      .then((data) => {
        if (!cancelled) setDetail(data);
      })
      .catch((err) => {
        if (!cancelled) showError(extractApiError(err).message);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [expanded, detail, questId, playthrough.id, showError]);

  const label = childLabel(playthrough.child_name);

  return (
    <div className="rounded-2xl bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <div>
          <p className="font-semibold text-gray-900">{label}</p>
          <p className="text-xs text-gray-500">
            {statusLabel(playthrough.status)}
            {playthrough.status === "completed" && <span> · {playthrough.score} pts</span>}
          </p>
        </div>
        <button
          onClick={() => setExpanded((v) => !v)}
          className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
        >
          {expanded ? "Masquer" : "Notes détaillées"}
        </button>
      </div>

      {expanded && (
        <div data-testid="participant-detail" className="mt-3 border-t border-amber-100 pt-4">
          {isLoading || !detail ? (
            <div className="flex items-center gap-2 text-sm text-gray-500">
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-[#FF8C7A] border-t-transparent" />
              Chargement des notes…
            </div>
          ) : (
            <div className="space-y-4">
              <div className="grid gap-2 sm:grid-cols-3">
                <div className="rounded-xl bg-amber-50 px-3 py-2 text-center">
                  <p className="text-xs text-gray-500">Tentatives</p>
                  <p className="text-lg font-bold text-gray-800">{detail.attempts_count}</p>
                </div>
                <div className="rounded-xl bg-amber-50 px-3 py-2 text-center">
                  <p className="text-xs text-gray-500">Score</p>
                  <p className="text-lg font-bold text-gray-800">
                    {detail.points_earned}/{detail.total_points}
                  </p>
                </div>
                <div className="rounded-xl bg-amber-50 px-3 py-2 text-center">
                  <p className="text-xs text-gray-500">Thèmes</p>
                  <p className="text-lg font-bold text-gray-800">{detail.topics.length}</p>
                </div>
              </div>

              <div>
                <p className="text-sm font-semibold text-gray-700">Détail par question</p>
                <ul className="mt-2 space-y-2">
                  {detail.challenges.map((challenge) => {
                    const badge = challengeBadge(challenge);
                    return (
                      <li key={challenge.id} className="rounded-xl bg-amber-50/60 px-3 py-2">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="text-sm font-medium text-gray-900">
                              {challenge.display_text}
                            </p>
                            <p className="text-xs text-gray-500">
                              {challenge.topic || "sans thème"}
                            </p>
                          </div>
                          <span
                            className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold ${badge.className}`}
                          >
                            {badge.label}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-gray-500">
                          {challenge.attempts} essai{challenge.attempts > 1 ? "s" : ""}
                          {challenge.answers.length > 0 && (
                            <span> · réponses : {challenge.answers.join(", ")}</span>
                          )}
                          {challenge.retries > 0 && (
                            <span className="text-[#FF8C7A]"> · {challenge.retries} à refaire</span>
                          )}
                        </p>
                      </li>
                    );
                  })}
                </ul>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
