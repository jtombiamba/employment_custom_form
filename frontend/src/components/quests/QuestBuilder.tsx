import { useCallback, useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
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
import { ChallengeList } from "./ChallengeList";
import { MagicBuilder } from "./MagicBuilder";
import { QuestBuilderToolbar } from "./QuestBuilderToolbar";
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
      <QuestBuilderToolbar
        title={quest.title}
        versionNumber={currentVersion.version_number}
        statusLabel={VERSION_STATUS_LABELS[currentVersion.status] ?? currentVersion.status}
        isSaving={isSaving}
        isEditable={isEditable}
        hasChallenges={challenges.length > 0}
        isPublished={currentVersion.status === "published"}
        livePin={liveVersion?.share_pin ?? null}
        questId={quest.id}
        onBack={() => navigate("/quests")}
        onPublish={handlePublish}
        onCreateVersion={handleCreateVersion}
      />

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

          <ChallengeList
            challenges={challenges}
            selectedChallengeId={selectedChallengeId}
            isEditable={isEditable}
            onSelect={selectChallenge}
            onDelete={handleDeleteChallenge}
          />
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
