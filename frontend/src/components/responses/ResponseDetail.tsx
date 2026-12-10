import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { getResponse } from "../../api/responses";
import type { ResponseData } from "../../api/responses";
import { getApiBaseUrl } from "../../utils/runtimeConfig";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { PDFDownloadButton } from "../shared/PDFDownloadButton";

export function ResponseDetail() {
  const { formId, versionId, responseId } = useParams<{
    formId: string;
    versionId: string;
    responseId: string;
  }>();
  const navigate = useNavigate();
  const { error: showError } = useToast();

  const [response, setResponse] = useState<ResponseData | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadResponse = useCallback(async () => {
    if (!formId || !versionId || !responseId) return;
    setIsLoading(true);
    try {
      const data = await getResponse(formId, versionId, responseId);
      setResponse(data);
    } catch (err: unknown) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsLoading(false);
    }
  }, [formId, versionId, responseId, showError]);

  useEffect(() => {
    loadResponse();
  }, [loadResponse]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    );
  }

  if (!response) {
    return (
      <div className="flex min-h-screen items-center justify-center text-gray-500">
        Response not found.
      </div>
    );
  }

  const pdfUrl = `${getApiBaseUrl()}/forms/${formId}/versions/${versionId}/responses/${responseId}/pdf/`;
  // const pdfFilename = `response_${responseId.slice(0, 8)}.pdf`;
  const pdfFilename = `response_${Date.now()}.pdf`;

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate(-1)}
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
              <h1 className="text-lg font-semibold text-gray-900 sm:text-xl">Response Detail</h1>
              <p className="text-xs text-gray-500">
                From {response.interviewee_email} &middot;{" "}
                {new Date(response.submitted_at).toLocaleString()}
              </p>
            </div>
          </div>
          <PDFDownloadButton url={pdfUrl} filename={pdfFilename} />
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-6 sm:px-6 lg:px-8">
        <div className="space-y-4">
          {response.answers.map((answer) => (
            <div
              key={answer.id}
              className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm sm:p-6"
            >
              <p className="text-sm font-semibold text-gray-900">
                {answer.question_title || `Question ${answer.question_id}`}
              </p>
              <p className="mt-2 whitespace-pre-wrap text-sm text-gray-900 sm:text-base">
                {answer.value || <span className="italic text-gray-400">(No answer)</span>}
              </p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
