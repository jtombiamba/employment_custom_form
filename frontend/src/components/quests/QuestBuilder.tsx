import { useParams } from "react-router-dom";
import { ChallengeCreationPanel } from "./ChallengeCreationPanel";
import { ChallengeEditor } from "./ChallengeEditor";
import { ChallengeList } from "./ChallengeList";
import { PublishModal } from "./PublishModal";
import { QuestBuilderToolbar } from "./QuestBuilderToolbar";
import { ShareModal } from "./ShareModal";
import { useQuestBuilder } from "./useQuestBuilder";

const VERSION_STATUS_LABELS: Record<string, string> = {
  draft: "Brouillon",
  published: "Publié",
  archived: "Archivé",
};

export function QuestBuilder() {
  const { id: questId } = useParams<{ id: string }>();
  const {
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
  } = useQuestBuilder(questId);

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
        hasPublishedVersion={hasPublishedVersion}
        questId={quest.id}
        onBack={() => navigate("/quests")}
        onPublish={() => setShowPublishModal(true)}
        onCreateVersion={handleCreateVersion}
        onShowLinks={handleShowLinks}
      />

      <div className="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-6 sm:px-6 lg:flex-row lg:px-8">
        <div className="flex-1 space-y-4">
          {isEditable && (
            <ChallengeCreationPanel
              defaultGrade={quest.target_grade}
              isFull={isFull}
              onAddChallenge={handleAddChallenge}
              onGenerated={handleGenerated}
              onError={showError}
            />
          )}

          <ChallengeList
            challenges={challenges}
            selectedChallengeId={selectedChallengeId}
            isEditable={isEditable}
            onSelect={selectChallenge}
            onDelete={handleDeleteChallenge}
            onDragEnd={handleDragEnd}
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

      <PublishModal
        isOpen={showPublishModal}
        onClose={() => setShowPublishModal(false)}
        onConfirm={handlePublishConfirm}
      />

      <ShareModal
        isOpen={showShareModal}
        shareLinks={shareLinks}
        title={shareTitle}
        ttsNotice={showTtsNotice}
        onClose={() => setShowShareModal(false)}
      />
    </div>
  );
}
