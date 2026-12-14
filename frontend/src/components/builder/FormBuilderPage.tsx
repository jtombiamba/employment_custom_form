import { useCallback, useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import type { DragEndEvent } from "@dnd-kit/core";
import { arrayMove } from "@dnd-kit/sortable";
import {
  getForm,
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
import { useFormBuilderStore } from "../../stores/useFormBuilderStore";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { QuestionTypePalette } from "./QuestionTypePalette";
import { QuestionCanvas } from "./QuestionCanvas";
import { QuestionPanel } from "./QuestionPanel";
import { SendFormModal } from "./SendFormModal";
import { useMediaQuery } from "../../hooks/useMediaQuery";
import { QuestionType } from "../../types";
import { FormBuilderToolbar } from "./FormBuilderToolbar";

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
      setQuestions(
        useFormBuilderStore
          .getState()
          .questions.map((qq) => (qq.id === optimisticId ? q : qq))
          .map((qq, idx) => ({ ...qq, order_index: idx })),
      );
      selectQuestion(q.id);
    } catch (err) {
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

    setQuestions(newQuestions);

    try {
      storeReorderQuestions(oldIndex, newIndex);
      await reorderQuestions(
        formId,
        currentVersion.id,
        newQuestions.map((q) => q.id),
      );
    } catch (err) {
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
      <FormBuilderToolbar
        title={form.title}
        versionNumber={currentVersion.version_number}
        status={currentVersion.status}
        isSaving={isSaving}
        questionCount={questions.length}
        onBack={() => navigate("/dashboard")}
        onValidate={handleValidate}
        onUnvalidate={handleUnvalidate}
        onOpenResponses={() => navigate(`/forms/${formId}/versions/${currentVersion.id}/responses`)}
        onSend={() => setShowSendModal(true)}
      />

      <div
        className={`mx-auto flex max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:px-8 ${isDesktop ? "flex-row" : "flex-col"}`}
      >
        <div className={`${isDesktop ? "flex-1" : "w-full"} space-y-4`}>
          <QuestionTypePalette onAddQuestion={handleAddQuestion} isEditable={isEditable} />
          <QuestionCanvas
            questions={questions}
            selectedQuestionId={selectedQuestionId}
            isEditable={isEditable}
            onSelect={selectQuestion}
            onDelete={handleDeleteQuestion}
            onDuplicate={handleDuplicateQuestion}
            onDragEnd={handleDragEnd}
          />
        </div>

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
          loadData();
        }}
      />
    </div>
  );
}
