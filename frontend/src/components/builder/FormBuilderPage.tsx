import { useCallback, useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { DndContext, closestCenter, DragEndEvent } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy, arrayMove } from "@dnd-kit/sortable";
import { getForm } from "../../api/forms";
import {
  listVersions,
  createVersion,
  getVersion,
  listQuestions,
  createQuestion,
  updateQuestion,
  deleteQuestion,
  reorderQuestions,
  validateVersion,
  unvalidateVersion,
} from "../../api/forms";
//import type { FormVersion } from "../../types";
import { useFormBuilderStore } from "../../stores/useFormBuilderStore";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { QuestionTypePalette } from "./QuestionTypePalette";
import { QuestionCard } from "./QuestionCard";
import { QuestionPanel } from "./QuestionPanel";
import { SendFormModal } from "./SendFormModal";
import { useMediaQuery } from "../../hooks/useMediaQuery";
import { QuestionType } from "../../types";

export function FormBuilderPage() {
  const { id: formId } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const isDesktop = useMediaQuery("(min-width: 768px)");
  const { success, error: showError } = useToast();

  const {
    form,
    currentVersion,
    questions,
    selectedQuestionId,
    setForm,
    setVersion,
    setQuestions,
    addQuestion: storeAddQuestion,
    updateQuestion: storeUpdateQuestion,
    removeQuestion: storeRemoveQuestion,
    reorderQuestions: storeReorderQuestions,
    selectQuestion,
  } = useFormBuilderStore();

  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [showSendModal, setShowSendModal] = useState(false);

  const selectedQuestion = questions.find((q) => q.id === selectedQuestionId);
  const isEditable = currentVersion?.status === "draft";

  // Load form, version, and questions
  const loadData = useCallback(async () => {
    if (!formId) return;
    setIsLoading(true);
    try {
      const formData = await getForm(formId);
      setForm(formData);

      const versions = await listVersions(formId);
      if (versions.length > 0) {
        const activeVersion = versions.find((v) => v.status === "draft") || versions[0];
        setVersion(activeVersion);

        const questionsData = await listQuestions(formId, activeVersion.id);
        setQuestions(questionsData);
      } else {
        // Create first version
        const newVersion = await createVersion(formId);
        const fullVersion = await getVersion(formId, newVersion.id);
        setVersion(fullVersion);
        setQuestions([]);
      }
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsLoading(false);
    }
  }, [formId, setForm, setVersion, setQuestions, showError]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleAddQuestion = async (question_type: QuestionType) => {
    if (!formId || !currentVersion) return;
    setIsSaving(true);
    // Optimistically add the question so it appears immediately
    const optimisticId = crypto.randomUUID();
    storeAddQuestion(question_type, optimisticId);
    selectQuestion(optimisticId);
    try {
      const q = await createQuestion(formId, currentVersion.id, {
        question_type: question_type,
        title: "",
        label: "",
        is_required: false,
        extra_config: {},
      });
      // Replace the optimistic question with the server-created one,
      // reading from the current store state to avoid stale closures
      setQuestions(
        useFormBuilderStore
          .getState()
          .questions.map((qq) => (qq.id === optimisticId ? q : qq))
          .map((qq, idx) => ({ ...qq, order_index: idx })),
      );
      selectQuestion(q.id);
    } catch (err) {
      // Remove the optimistic question on failure
      storeRemoveQuestion(optimisticId);
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsSaving(false);
    }
  };

  const handleUpdateQuestion = async (data: Partial<(typeof questions)[0]>) => {
    if (!formId || !currentVersion || !selectedQuestionId) return;
    storeUpdateQuestion(selectedQuestionId, data);
    try {
      await updateQuestion(formId, currentVersion.id, selectedQuestionId, data);
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    }
  };

  // const handleReorderQuestions = async (fromIndex: number, toIndex: number) => {
  //   if (!formId || !currentVersion || !selectedQuestionId) return;
  //   storeReorderQuestions(fromIndex, toIndex);
  //   // TODO: here, why not for a global perspective, change the behaviour of the reordering by defining the new index of the question and
  //   // then recompute the indexes of all questions
  //   try {
  //     await reorderQuestions(formId, currentVersion.id, [selectedQuestionId]);
  //   } catch (err) {
  //     const apiErr = extractApiError(err);
  //     showError(apiErr.message);
  //   }
  // };

  const handleDeleteQuestion = async (id: string) => {
    if (!formId || !currentVersion) return;
    try {
      await deleteQuestion(formId, currentVersion.id, id);
      storeRemoveQuestion(id);
      if (selectedQuestionId === id) selectQuestion(null);
      success("Question deleted");
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    }
  };

  const handleDuplicateQuestion = async (id: string) => {
    if (!formId || !currentVersion) return;
    const source = questions.find((q) => q.id === id);
    if (!source) return;
    try {
      const q = await createQuestion(formId, currentVersion.id, {
        question_type: source.question_type,
        title: `${source.title} (copy)`,
        label: source.label,
        is_required: source.is_required,
        extra_config: source.extra_config,
        choices: source.choices,
      });
      // Add it after the source
      const sourceIdx = questions.findIndex((q) => q.id === id);
      const newQuestions = [...questions];
      newQuestions.splice(sourceIdx + 1, 0, q);
      setQuestions(newQuestions.map((qq, idx) => ({ ...qq, order_index: idx })));
      success("Question duplicated");
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    }
  };

  const handleDragEnd = async (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over || active.id === over.id || !formId || !currentVersion) return;

    const oldIndex = questions.findIndex((q) => q.id === active.id);
    const newIndex = questions.findIndex((q) => q.id === over.id);
    const newQuestions = arrayMove(questions, oldIndex, newIndex).map((q, idx) => ({
      ...q,
      order_index: idx,
    }));

    // Optimistic update
    setQuestions(newQuestions);

    try {
      storeReorderQuestions(oldIndex, newIndex);
      await reorderQuestions(
        formId,
        currentVersion.id,
        newQuestions.map((q) => q.id),
      );
    } catch (err) {
      // Revert on error
      setQuestions(questions);
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    }
  };

  const handleValidate = async () => {
    if (!formId || !currentVersion) return;
    if (questions.length === 0) {
      showError("Add at least one question before validating.");
      return;
    }
    try {
      const version = await validateVersion(formId, currentVersion.id);
      setVersion(version);
      success("Form validated and frozen");
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    }
  };

  const handleUnvalidate = async () => {
    if (!formId || !currentVersion) return;
    try {
      const version = await unvalidateVersion(formId, currentVersion.id);
      setVersion(version);
      success("Form reopened for editing");
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    }
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    );
  }

  if (!form || !currentVersion) {
    return (
      <div className="flex min-h-screen items-center justify-center text-gray-500">
        Form not found.
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Toolbar */}
      <header className="border-b border-gray-200 bg-white px-4 py-3 sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate("/dashboard")}
              className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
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
              <h1 className="text-base font-semibold text-gray-900 sm:text-lg">{form.title}</h1>
              <p className="text-xs text-gray-500">
                Version {currentVersion.version_number} &middot;{" "}
                <span
                  className={
                    currentVersion.status === "draft"
                      ? "text-yellow-600"
                      : currentVersion.status === "validated"
                        ? "text-green-600"
                        : "text-blue-600"
                  }
                >
                  {currentVersion.status}
                </span>
                {isSaving && <span className="ml-2 text-xs text-indigo-500">Saving…</span>}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {currentVersion.status === "draft" && (
              <button
                onClick={handleValidate}
                disabled={questions.length === 0}
                className="rounded-md bg-green-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50 sm:px-4 sm:text-base"
              >
                Validate
              </button>
            )}
            {currentVersion.status === "validated" && (
              <button
                onClick={handleUnvalidate}
                className="rounded-md border border-amber-300 px-3 py-1.5 text-sm font-medium text-amber-700 hover:bg-amber-50 sm:px-4 sm:text-base"
              >
                Reopen for editing
              </button>
            )}
            {(currentVersion.status === "validated" || currentVersion.status === "published") && (
              <button
                onClick={() => navigate(`/forms/${formId}/versions/${currentVersion.id}/responses`)}
                className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 sm:px-4 sm:text-base"
              >
                Responses
              </button>
            )}
            {currentVersion.status === "validated" && (
              <button
                onClick={() => setShowSendModal(true)}
                className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 sm:px-4 sm:text-base"
              >
                Send
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Main content */}
      <div
        className={`mx-auto flex max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:px-8 ${isDesktop ? "flex-row" : "flex-col"}`}
      >
        {/* Left: Question palette + canvas */}
        <div className={`${isDesktop ? "flex-1" : "w-full"} space-y-4`}>
          <QuestionTypePalette onAddQuestion={handleAddQuestion} isEditable={isEditable} />

          <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
            <SortableContext
              items={questions.map((q) => q.id)}
              strategy={verticalListSortingStrategy}
              disabled={!isEditable}
            >
              <div className="space-y-3">
                {questions.length === 0 ? (
                  <div className="rounded-lg border-2 border-dashed border-gray-300 p-12 text-center text-gray-500">
                    <p>No questions yet.</p>
                    <p className="mt-1 text-sm">Click a question type above to add one.</p>
                  </div>
                ) : (
                  questions.map((question) => (
                    <QuestionCard
                      key={question.id}
                      question={question}
                      isSelected={question.id === selectedQuestionId}
                      isEditable={isEditable}
                      onSelect={selectQuestion}
                      onDelete={handleDeleteQuestion}
                      onDuplicate={handleDuplicateQuestion}
                      // onReorder={handleReorderQuestion}
                    />
                  ))
                )}
              </div>
            </SortableContext>
          </DndContext>
        </div>

        {/* Right: Question panel */}
        {selectedQuestion && (
          <div className={isDesktop ? "w-80 shrink-0" : "w-full"}>
            <QuestionPanel
              question={selectedQuestion}
              isEditable={isEditable}
              onUpdate={handleUpdateQuestion}
              onClose={() => selectQuestion(null)}
            />
          </div>
        )}
      </div>

      <SendFormModal
        formId={formId!}
        versionId={currentVersion.id}
        isOpen={showSendModal}
        onClose={() => setShowSendModal(false)}
        onSuccess={() => {
          // Reload version to get updated status
          loadData();
        }}
      />
    </div>
  );
}
