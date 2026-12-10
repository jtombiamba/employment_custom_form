import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getPublicForm, submitForm, getMyResponse } from "../../api/responses";
import type { PublicForm, ResponseData } from "../../api/responses";
// import type { Question } from "../../types";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { FormRenderer } from "./FormRenderer";
import { FormSubmittedView } from "./FormSubmittedView";

export function IntervieweePage() {
  const { token } = useParams<{ token: string }>();
  const { success, error: showError } = useToast();

  const [form, setForm] = useState<PublicForm | null>(null);
  const [response, setResponse] = useState<ResponseData | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const loadForm = useCallback(async () => {
    if (!token) return;
    setIsLoading(true);
    try {
      const data = await getPublicForm(token);
      setForm(data);
      // Initialize answers
      const initialAnswers: Record<string, string> = {};
      data.questions.forEach((q) => {
        initialAnswers[q.id] = "";
      });
      setAnswers(initialAnswers);
    } catch (err: unknown) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsLoading(false);
    }
  }, [token, showError]);

  const loadResponse = useCallback(async () => {
    if (!token) return;
    try {
      const data = await getMyResponse(token);
      setResponse(data);
    } catch {
      // No response yet — that's fine
    }
  }, [token]);

  useEffect(() => {
    if (!token) return;
    loadForm().then(() => {
      loadResponse();
    });
  }, [token, loadForm, loadResponse]);

  const handleAnswerChange = (questionId: string, value: string) => {
    setAnswers((prev) => ({ ...prev, [questionId]: value }));
    // Clear error for this question
    if (errors[questionId]) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next[questionId];
        return next;
      });
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form || !token) return;

    // Validate required questions
    const newErrors: Record<string, string> = {};
    for (const q of form.questions) {
      if (q.is_required && !answers[q.id]?.trim()) {
        newErrors[q.id] = "This question is required.";
      }
    }
    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      showError("Please fill in all required fields.");
      return;
    }

    setIsSubmitting(true);
    try {
      await submitForm(token, { answers });
      success("Response submitted successfully!");
      // Reload to show submitted view
      const data = await getMyResponse(token);
      setResponse(data);
    } catch (err: unknown) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    );
  }

  // Already submitted — show submitted view
  if (response && form) {
    return (
      <div className="min-h-screen bg-gray-50 px-4 py-8 sm:px-6 lg:px-8">
        <FormSubmittedView
          formTitle={form.form_title}
          response={response}
          token={token!}
        />
      </div>
    );
  }

  // Error state (token invalid, expired, etc.)
  if (!form) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4">
        <div className="rounded-lg bg-white p-6 text-center shadow-sm">
          <h2 className="text-lg font-semibold text-gray-900">
            Unable to Load Form
          </h2>
          <p className="mt-2 text-sm text-gray-600">
            This invitation link may be invalid, expired, or already used.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="mx-auto max-w-3xl px-4 py-4 sm:px-6 lg:px-8">
          <h1 className="text-lg font-semibold text-gray-900 sm:text-xl">
            {form.form_title}
          </h1>
          {form.form_description && (
            <p className="mt-1 text-sm text-gray-600">{form.form_description}</p>
          )}
          <p className="mt-1 text-xs text-gray-500">
            Version {form.version_number}
          </p>
        </div>
      </header>

      {/* Form */}
      <main className="mx-auto max-w-3xl px-4 py-6 sm:px-6 lg:px-8">
        <form onSubmit={handleSubmit}>
          <FormRenderer
            questions={form.questions}
            answers={answers}
            onChange={handleAnswerChange}
            errors={errors}
          />

          <div className="mt-6 flex justify-end">
            <button
              type="submit"
              disabled={isSubmitting}
              className="rounded-md bg-indigo-600 px-6 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50 sm:text-base"
            >
              {isSubmitting ? "Submitting..." : "Submit Response"}
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}
