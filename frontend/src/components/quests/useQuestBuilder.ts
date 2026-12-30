import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import type { DragEndEvent } from "@dnd-kit/core";
import { arrayMove } from "@dnd-kit/sortable";
import {
  createChallenge,
  createVersion,
  deleteChallenge,
  getQuest,
  getVersion,
  listChallenges,
  listShareLinks,
  listVersions,
  publishVersion,
  reorderChallenges,
  updateChallenge,
} from "../../api/quests";
import type {
  Challenge,
  ChallengeInputType,
  ChallengePayload,
  ShareLink,
} from "../../types/quests";
import { defaultChallengePayload, useQuestBuilderStore } from "../../stores/useQuestBuilderStore";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { getMaxChallengesPerQuest } from "../../utils/runtimeConfig";

export function useQuestBuilder(questId: string | undefined) {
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
  const [showPublishModal, setShowPublishModal] = useState(false);
  const [shareLinks, setShareLinks] = useState<ShareLink[]>([]);
  const [shareTitle, setShareTitle] = useState("Quête publiée ! 🎉");
  const [showTtsNotice, setShowTtsNotice] = useState(false);
  const [hasPublishedVersion, setHasPublishedVersion] = useState(false);

  const selectedChallenge = challenges.find((c) => c.id === selectedChallengeId);
  const isEditable = currentVersion?.status === "draft";
  const isFull = challenges.length >= getMaxChallengesPerQuest();

  const loadData = useCallback(async () => {
    if (!questId) return;
    setIsLoading(true);
    try {
      const questData = await getQuest(questId);
      setQuest(questData);

      const versionsData = await listVersions(questId);
      setHasPublishedVersion(versionsData.some((v) => v.status === "published"));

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
      const challenge = await createChallenge(
        questId,
        currentVersion.id,
        defaultChallengePayload(type),
      );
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

  const handleDragEnd = async ({ active, over }: DragEndEvent) => {
    if (!over || active.id === over.id || !questId || !currentVersion) return;

    const oldIndex = challenges.findIndex((c) => c.id === active.id);
    const newIndex = challenges.findIndex((c) => c.id === over.id);
    const reordered = arrayMove(challenges, oldIndex, newIndex).map((c, idx) => ({
      ...c,
      order_index: idx,
    }));

    setChallenges(reordered);

    try {
      await reorderChallenges(
        questId,
        currentVersion.id,
        reordered.map((c) => c.id),
      );
    } catch (err) {
      setChallenges(challenges);
      showError(extractApiError(err).message);
    }
  };

  const handlePublishConfirm = async (childIds: string[]) => {
    if (!questId || !currentVersion) return;
    setShowPublishModal(false);
    setIsSaving(true);
    try {
      const published = await publishVersion(questId, currentVersion.id, childIds);
      setVersion(published);
      setShareLinks(published.share_links);
      setQuest(await getQuest(questId));
      setHasPublishedVersion(true);
      setShareTitle("Quête publiée ! 🎉");
      setShowTtsNotice(true);
      setShowShareModal(true);
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleShowLinks = async () => {
    if (!questId) return;
    try {
      setShareLinks(await listShareLinks(questId));
      setShareTitle("Liens de la quête");
      setShowTtsNotice(false);
      setShowShareModal(true);
    } catch (err) {
      showError(extractApiError(err).message);
    }
  };

  const handleCreateVersion = async () => {
    if (!questId) return;
    setIsSaving(true);
    try {
      const newVersion = await createVersion(questId);
      setVersion(newVersion);
      setChallenges(newVersion.challenges);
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

  return {
    navigate,
    quest,
    currentVersion,
    challenges,
    selectedChallenge,
    selectedChallengeId,
    isLoading,
    isSaving,
    showShareModal,
    showPublishModal,
    shareLinks,
    shareTitle,
    showTtsNotice,
    hasPublishedVersion,
    isEditable,
    isFull,
    showError,
    setShowShareModal,
    setShowPublishModal,
    selectChallenge,
    handleAddChallenge,
    handleUpdateChallenge,
    handleDeleteChallenge,
    handleDragEnd,
    handlePublishConfirm,
    handleShowLinks,
    handleCreateVersion,
    handleGenerated,
  };
}
