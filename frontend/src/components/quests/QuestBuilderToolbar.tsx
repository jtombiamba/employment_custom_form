import { Link } from "react-router-dom";
import { useAuthStore } from "../../stores/useAuthStore";
import { CreditsBadge } from "./CreditsBadge";
import { KebabMenu } from "../shared/KebabMenu";

interface QuestBuilderToolbarProps {
  title: string;
  versionNumber: number;
  statusLabel: string;
  isSaving: boolean;
  isEditable: boolean;
  hasChallenges: boolean;
  isPublished: boolean;
  hasPublishedVersion: boolean;
  questId: string;
  onBack: () => void;
  onPublish: () => void;
  onCreateVersion: () => void;
  onShowLinks: () => void;
}

export function QuestBuilderToolbar({
  title,
  versionNumber,
  statusLabel,
  isSaving,
  isEditable,
  hasChallenges,
  isPublished,
  hasPublishedVersion,
  questId,
  onBack,
  onPublish,
  onCreateVersion,
  onShowLinks,
}: QuestBuilderToolbarProps) {
  const logout = useAuthStore((s) => s.logout);

  return (
    <header className="border-b border-amber-200 bg-white px-4 py-3 sm:px-6 lg:px-8">
      <div className="mx-auto flex max-w-7xl items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="rounded p-1 text-gray-400 hover:bg-amber-50 hover:text-gray-600"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M10 19l-7-7m0 0l7-7m0 0l-7 7"
              />
            </svg>
          </button>
          <div>
            <h1 className="text-base font-semibold text-gray-900 sm:text-lg">{title}</h1>
            <p className="text-xs text-gray-500">
              Version {versionNumber} · {statusLabel}
              {isSaving && <span className="ml-2 text-[#FF8C7A]">Enregistrement…</span>}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {isEditable && hasChallenges && (
            <button
              onClick={onPublish}
              disabled={isSaving}
              className="rounded-full bg-[#FF8C7A] px-3 py-1.5 text-sm font-semibold text-white shadow hover:bg-[#f57b68] disabled:opacity-50"
            >
              Publier
            </button>
          )}
          {isPublished && (
            <button
              onClick={onCreateVersion}
              disabled={isSaving}
              className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1.5 text-sm font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-50"
            >
              + Nouvelle version
            </button>
          )}
          <Link
            to={`/quests/${questId}/report`}
            className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
          >
            📊 Rapport
          </Link>
          <CreditsBadge />
          <KebabMenu
            items={[
              {
                key: "links",
                label: "Liens",
                icon: "🔗",
                onSelect: onShowLinks,
                hidden: !hasPublishedVersion,
              },
              { key: "logout", label: "Déconnexion", onSelect: () => logout() },
            ]}
          />
        </div>
      </div>
    </header>
  );
}
