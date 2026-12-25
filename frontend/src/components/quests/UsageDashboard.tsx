import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getUsageSummary } from "../../api/quests";
import type { UsageSummary } from "../../types/quests";
import { CAPABILITY_LABELS, CAPABILITY_ORDER } from "../../types/quests";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";

const CAPABILITY_COLORS: Record<string, string> = {
  text: "#8ECAE6",
  tts: "#FFD166",
  vision: "#FF8C7A",
};

function formatTokens(tokens: number): string {
  return tokens.toLocaleString("fr-FR");
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("fr-FR", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function UsageDashboard() {
  const { error: showError } = useToast();
  const [summary, setSummary] = useState<UsageSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadSummary = useCallback(async () => {
    setIsLoading(true);
    try {
      setSummary(await getUsageSummary());
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-amber-50">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-[#FF8C7A] border-t-transparent" />
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-amber-50 text-gray-500">
        Usage introuvable.
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-amber-50">
      <header className="border-b border-amber-200 bg-white px-4 py-3 sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-5xl items-center justify-between">
          <div>
            <h1 className="text-lg font-bold text-gray-900 sm:text-xl">📈 Mon utilisation</h1>
            <p className="text-xs text-gray-500">Crédits et jetons consommés par l'IA</p>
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
        <div className="rounded-2xl bg-white p-6 text-center shadow-sm">
          <p className="text-sm text-gray-500">Total des crédits utilisés</p>
          <p className="text-4xl font-bold text-[#FF8C7A]">{summary.credits_spent}</p>
        </div>

        <h2 className="mt-8 text-lg font-semibold text-gray-900">Par type d'IA</h2>
        <div className="mt-3 grid gap-4 sm:grid-cols-3">
          {CAPABILITY_ORDER.map((capability) => {
            const total = summary.totals[capability];
            const color = CAPABILITY_COLORS[capability];
            return (
              <div key={capability} className="rounded-2xl bg-white p-5 shadow-sm">
                <p className="text-sm font-semibold text-gray-900">
                  {CAPABILITY_LABELS[capability]}
                </p>
                <p className="mt-2 text-3xl font-bold" style={{ color }}>
                  {total ? total.calls : 0}
                </p>
                <p className="text-xs text-gray-500">appel{total && total.calls > 1 ? "s" : ""}</p>
                <div className="mt-3 space-y-1 text-sm text-gray-600">
                  <p>{formatTokens(total?.total_tokens ?? 0)} jetons</p>
                  <p>{total?.credits ?? 0} crédits</p>
                </div>
              </div>
            );
          })}
        </div>

        <h2 className="mt-8 text-lg font-semibold text-gray-900">Activité récente</h2>
        {summary.recent.length === 0 ? (
          <p className="mt-2 text-sm text-gray-500">Aucune utilisation d'IA pour le moment.</p>
        ) : (
          <ul className="mt-3 space-y-2">
            {summary.recent.map((entry) => (
              <li
                key={entry.id}
                className="flex items-center justify-between rounded-2xl bg-white px-4 py-3 shadow-sm"
              >
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    {CAPABILITY_LABELS[entry.capability]}
                  </p>
                  <p className="text-xs text-gray-500">
                    {formatDate(entry.created_at)} · {entry.provider}
                  </p>
                </div>
                <p className="text-sm font-semibold text-gray-700">
                  {formatTokens(entry.total_tokens)} jetons
                </p>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
}
