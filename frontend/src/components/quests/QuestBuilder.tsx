import { useCallback, useEffect, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import {
  createChallenge,
  createVersion,
  deleteChallenge,
  getQuest,
  getVersion,
  listChallenges,
  listVersions,
  publishVersion,
  updateChallenge,
} from "../../api/quests";
import type {
  Challenge,
  ChallengeInputType,
  ChallengePayload,
  QuestVersion,
} from "../../types/quests";
import { INPUT_TYPE_LABELS, INPUT_TYPE_ORDER } from "../../types/quests";
import { useQuestBuilderStore } from "../../stores/useQuestBuilderStore";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { ChallengeEditor } from "./ChallengeEditor";
import { MagicBuilder } from "./MagicBuilder";
import { ShareModal } from "./ShareModal";

const VERSION_STATUS_LABELS: Record<string, string> = {
  draft: "Brouillon",
  published: "Publié",
  archived: "Archivé",
};

export function QuestBuilder() {
  const { id: questId } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { success, error: showError } = useToast();

  const {
    quest,
    currentVersion,
    challenges,
    selectedChallengeId,
    setQuest,
    setVersion,
    setChallenges,
    addChallenge: storeAddChallenge,
    removeChallenge: storeRemoveChallenge,
    selectChallenge,
  } = useQuestBuilderStore();

  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [showShareModal, setShowShareModal] = useState(false);
  const [versions, setVersions] = useState<QuestVersion[]>([]);
  const [sharePin, setSharePin] = useState<string | null>(null);

  const selectedChallenge = challenges.find((c) => c.id === selectedChallengeId);
  const isEditable = currentVersion?.status === "draft";
  const liveVersion = versions.find((v) => v.status === "published") ?? null;

  const loadData = useCallback(async () => {
    if (!questId) return;
    setIsLoading(true);
    try {
      const questData = await getQuest(questId);
      setQuest(questData);

      const versionsData = await listVersions(questId);
      setVersions(versionsData);

      const active =
        versionsData.find((v) => v.status === "draft") ??
        versionsData.find((v) => v.status === "published") ??
        versionsData[0];

      if (!active) {
        showError("Aucune version disponible pour cette quête.");
        return;
      }

      const fullVersion = await getVersion(questId, active.id);
      setVersion(fullVersion);
      setChallenges(await listChallenges(questId, active.id));
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  }, [questId, setQuest, setVersion, setChallenges, showError]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleAddChallenge = async (type: ChallengeInputType) => {
    if (!questId || !currentVersion) return;
    setIsSaving(true);
    const optimisticId = crypto.randomUUID();
    storeAddChallenge(type, optimisticId);
    selectChallenge(optimisticId);
    try {
      const challenge = await createChallenge(questId, currentVersion.id, {
        subject: "math",
        topic: "",
        input_type: type,
        display_text: "",
        spoken_text: "",
        hint_text: "",
        expected_answer: "",
        accepted_aliases: [],
        recognition_mode: type === "multiple_choice" ? "option" : "numeric_digit",
        points: 15,
        options: [],
      });
      setChallenges(
        useQuestBuilderStore
          .getState()
          .challenges.map((c) => (c.id === optimisticId ? challenge : c))
          .map((c, idx) => ({ ...c, order_index: idx })),
      );
      selectChallenge(challenge.id);
    } catch (err) {
      storeRemoveChallenge(optimisticId);
      showError(extractApiError(err).message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleUpdateChallenge = async (data: Partial<Challenge>) => {
    if (!questId || !currentVersion || !selectedChallengeId) return;
    useQuestBuilderStore.getState().updateChallenge(selectedChallengeId, data);
    try {
      await updateChallenge(questId, currentVersion.id, selectedChallengeId, data);
    } catch (err) {
      showError(extractApiError(err).message);
    }
  };

  const handleDeleteChallenge = async (id: string) => {
    if (!questId || !currentVersion) return;
    try {
      await deleteChallenge(questId, currentVersion.id, id);
      storeRemoveChallenge(id);
      if (selectedChallengeId === id) selectChallenge(null);
      success("Défi supprimé");
    } catch (err) {
      showError(extractApiError(err).message);
    }
  };

  const handlePublish = async () => {
    if (!questId || !currentVersion) return;
    setIsSaving(true);
    try {
      const published = await publishVersion(questId, currentVersion.id);
      setVersion(published);
      setSharePin(published.share_pin);
      setQuest(await getQuest(questId));
      setVersions(await listVersions(questId));
      setShowShareModal(true);
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleCreateVersion = async () => {
    if (!questId) return;
    setIsSaving(true);
    try {
      const newVersion = await createVersion(questId);
      setVersion(newVersion);
      setChallenges(newVersion.challenges);
      setVersions(await listVersions(questId));
      selectChallenge(null);
      success("Nouvelle version créée");
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleGenerated = async (challenges: ChallengePayload[]) => {
    if (!questId || !currentVersion) return;
    setIsSaving(true);
    try {
      for (const payload of challenges) {
        await createChallenge(questId, currentVersion.id, payload);
      }
      setChallenges(await listChallenges(questId, currentVersion.id));
      success(`${challenges.length} défis ajoutés !`);
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-[#FF8C7A] border-t-transparent" />
      </div>
    );
  }

  if (!quest || !currentVersion) {
    return (
      <div className="flex min-h-screen items-center justify-center text-gray-500">
        Quête introuvable.
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-amber-50">
      <header className="border-b border-amber-200 bg-white px-4 py-3 sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate("/quests")}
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
              <h1 className="text-base font-semibold text-gray-900 sm:text-lg">{quest.title}</h1>
              <p className="text-xs text-gray-500">
                Version {currentVersion.version_number} ·{" "}
                {VERSION_STATUS_LABELS[currentVersion.status] ?? currentVersion.status}
                {isSaving && <span className="ml-2 text-[#FF8C7A]">Enregistrement…</span>}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {isEditable && challenges.length > 0 && (
              <button
                onClick={handlePublish}
                disabled={isSaving}
                className="rounded-full bg-[#FF8C7A] px-3 py-1.5 text-sm font-semibold text-white shadow hover:bg-[#f57b68] disabled:opacity-50"
              >
                Publier
              </button>
            )}
            {currentVersion.status === "published" && (
              <button
                onClick={handleCreateVersion}
                disabled={isSaving}
                className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1.5 text-sm font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-50"
              >
                + Nouvelle version
              </button>
            )}
            <Link
              to={`/quests/${quest.id}/report`}
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              📊 Rapport
            </Link>
            {liveVersion?.share_pin && (
              <Link
                to={`/play/${liveVersion.share_pin}`}
                className="rounded-full bg-[#8ECAE6] px-3 py-1.5 text-sm font-semibold text-gray-900 hover:bg-[#7bb8d4]"
              >
                🎮 Jouer
              </Link>
            )}
            <Link
              to="/quests"
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Retour
            </Link>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-6 sm:px-6 lg:flex-row lg:px-8">
        <div className="flex-1 space-y-4">
          {isEditable && (
            <MagicBuilder
              defaultGrade={quest.target_grade}
              isEnabled={isEditable}
              onGenerated={handleGenerated}
              onError={(msg) => showError(msg)}
            />
          )}
          {isEditable && (
            <div className="rounded-2xl border border-amber-200 bg-white p-4 shadow-sm">
              <p className="mb-2 text-sm font-medium text-gray-700">Ajouter un défi :</p>
              <div className="flex flex-wrap gap-2">
                {INPUT_TYPE_ORDER.map((type) => (
                  <button
                    key={type}
                    onClick={() => handleAddChallenge(type)}
                    className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1.5 text-sm font-medium text-amber-800 hover:bg-amber-100"
                  >
                    + {INPUT_TYPE_LABELS[type]}
                  </button>
                ))}
              </div>
            </div>
          )}

          {challenges.length === 0 ? (
            <div className="rounded-2xl border-2 border-dashed border-amber-200 p-12 text-center text-gray-500">
              <p>Aucun défi pour le moment.</p>
              <p className="mt-1 text-sm">Ajoutez un défi ci-dessus pour commencer.</p>
            </div>
          ) : (
            <ul className="space-y-3">
              {challenges.map((challenge) => (
                <li
                  key={challenge.id}
                  className={`flex items-center justify-between rounded-2xl border bg-white p-4 shadow-sm ${
                    challenge.id === selectedChallengeId
                      ? "border-[#FF8C7A] ring-2 ring-[#FF8C7A]/30"
                      : "border-amber-200"
                  }`}
                >
                  <button
                    onClick={() => selectChallenge(challenge.id)}
                    className="flex-1 text-left"
                  >
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-gray-400">
                        #{challenge.order_index + 1}
                      </span>
                      <span className="rounded-full bg-[#8ECAE6] px-2 py-0.5 text-xs font-bold text-gray-800">
                        {INPUT_TYPE_LABELS[challenge.input_type]}
                      </span>
                    </div>
                    <p className="mt-1 text-sm font-medium text-gray-900">
                      {challenge.display_text || "(Défi sans énoncé)"}
                    </p>
                  </button>
                  {isEditable && (
                    <button
                      onClick={() => handleDeleteChallenge(challenge.id)}
                      className="ml-3 rounded-md border border-gray-300 px-2 py-1 text-xs text-gray-600 hover:bg-gray-50"
                    >
                      Supprimer
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>

        {selectedChallenge && isEditable && (
          <div className="w-full lg:w-96 lg:shrink-0">
            <ChallengeEditor
              challenge={selectedChallenge}
              onUpdate={handleUpdateChallenge}
              onClose={() => selectChallenge(null)}
            />
          </div>
        )}
      </div>

      <ShareModal
        isOpen={showShareModal}
        pin={sharePin}
        shareUrl={`${window.location.origin}/play/${sharePin}`}
        onClose={() => setShowShareModal(false)}
      />
    </div>
  );
}
