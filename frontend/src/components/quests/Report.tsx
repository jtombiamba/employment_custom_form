import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getQuestReport } from "../../api/quests";
import type { QuestReport } from "../../types/quests";
import { GRADE_LABELS } from "../../types/quests";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { ParticipantCard } from "./ParticipantCard";
import { PaginationControls } from "../shared/PaginationControls";

const PAGE_SIZE = 10;

export function Report() {
  const { id: questId } = useParams<{ id: string }>();
  const { error: showError } = useToast();
  const [report, setReport] = useState<QuestReport | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [page, setPage] = useState(1);

  const loadReport = useCallback(async () => {
    if (!questId) return;
    setIsLoading(true);
    try {
      setReport(await getQuestReport(questId));
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  }, [questId, showError]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-amber-50">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-[#FF8C7A] border-t-transparent" />
      </div>
    );
  }

  if (!report) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-amber-50 text-gray-500">
        Rapport introuvable.
      </div>
    );
  }

  const pageCount = Math.max(1, Math.ceil(report.playthroughs.length / PAGE_SIZE));
  const visiblePlaythroughs = report.playthroughs.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <div className="min-h-screen bg-amber-50">
      <header className="border-b border-amber-200 bg-white px-4 py-3 sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div>
            <h1 className="text-lg font-bold text-gray-900 sm:text-xl">
              📊 Rapport : {report.quest.title}
            </h1>
            <p className="text-xs text-gray-500">{GRADE_LABELS[report.quest.target_grade]}</p>
          </div>
          <Link
            to="/quests"
            className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            Retour
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-2xl bg-white p-5 text-center shadow-sm">
            <p className="text-sm text-gray-500">Parties terminées</p>
            <p className="text-3xl font-bold text-[#8ECAE6]">{report.completed_count}</p>
            <p className="text-xs text-gray-400">sur {report.playthrough_count} parties</p>
          </div>
          <div className="rounded-2xl bg-white p-5 text-center shadow-sm">
            <p className="text-sm text-gray-500">Score moyen</p>
            <p className="text-3xl font-bold text-[#FF8C7A]">{report.average_score}</p>
            <p className="text-xs text-gray-400">sur {report.total_points} points</p>
          </div>
          <div className="rounded-2xl bg-white p-5 text-center shadow-sm">
            <p className="text-sm text-gray-500">Thèmes travaillés</p>
            <p className="text-3xl font-bold text-[#FFD166]">{report.topics.length}</p>
          </div>
        </div>

        <h2 className="mt-8 text-lg font-semibold text-gray-900">Notes par enfant</h2>
        {report.playthroughs.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Aucune partie jouée pour le moment.</p>
        ) : (
          <>
            <div className="mt-3 space-y-3">
              {visiblePlaythroughs.map((playthrough) => (
                <ParticipantCard
                  key={playthrough.id}
                  questId={questId!}
                  playthrough={playthrough}
                />
              ))}
            </div>
            <div className="mt-4">
              <PaginationControls page={page} pageCount={pageCount} onPageChange={setPage} />
            </div>
          </>
        )}

        <h2 className="mt-8 text-lg font-semibold text-gray-900">Maîtrise par thème</h2>
        {report.topics.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Aucune réponse enregistrée pour le moment.</p>
        ) : (
          <div className="mt-3 space-y-3">
            {report.topics.map((topic) => (
              <div key={topic.topic} className="rounded-2xl bg-white p-4 shadow-sm">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-gray-900">{topic.topic}</span>
                  <span className="text-sm font-bold text-gray-700">
                    {Math.round(topic.accuracy * 100)}%
                  </span>
                </div>
                <div className="mt-2 h-3 w-full rounded-full bg-gray-100">
                  <div
                    className={`h-3 rounded-full ${
                      topic.accuracy >= 0.8
                        ? "bg-green-400"
                        : topic.accuracy >= 0.5
                          ? "bg-[#FFD166]"
                          : "bg-[#FF8C7A]"
                    }`}
                    style={{ width: `${Math.round(topic.accuracy * 100)}%` }}
                  />
                </div>
                <p className="mt-1 text-xs text-gray-500">
                  {topic.correct} bonnes réponses · {topic.retries} essais à refaire
                  {topic.skipped > 0 && ` · ${topic.skipped} passées`}
                </p>
              </div>
            ))}
          </div>
        )}

        <h2 className="mt-8 text-lg font-semibold text-gray-900">Détail par question</h2>
        <ul className="mt-3 space-y-2">
          {report.challenges.map((challenge) => (
            <li
              key={challenge.id}
              className="flex items-center justify-between rounded-2xl bg-white px-4 py-3 shadow-sm"
            >
              <div>
                <p className="text-sm font-medium text-gray-900">{challenge.display_text}</p>
                <p className="text-xs text-gray-500">{challenge.topic || "sans thème"}</p>
              </div>
              <div className="text-right">
                <p className="text-sm font-semibold text-gray-700">
                  {challenge.correct}/{challenge.attempts} bonnes
                </p>
                {challenge.retries > 0 && (
                  <p className="text-xs text-[#FF8C7A]">{challenge.retries} à refaire</p>
                )}
                {challenge.skipped > 0 && (
                  <p className="text-xs text-gray-400">{challenge.skipped} passée(s)</p>
                )}
              </div>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}
