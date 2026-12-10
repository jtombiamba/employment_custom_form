import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { listResponses } from "../../api/responses";
import type { ResponseData } from "../../api/responses";
import { getApiBaseUrl } from "../../utils/runtimeConfig";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { PDFDownloadButton } from "../shared/PDFDownloadButton";

export function ResponsesPage() {
  const { formId, versionId } = useParams<{ formId: string; versionId: string }>();
  const navigate = useNavigate();
  const { error: showError } = useToast();

  const [responses, setResponses] = useState<ResponseData[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const loadResponses = useCallback(async () => {
    if (!formId || !versionId) return;
    setIsLoading(true);
    try {
      const data = await listResponses(formId, versionId);
      setResponses(data);
    } catch (err: unknown) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsLoading(false);
    }
  }, [formId, versionId, showError]);

  useEffect(() => {
    loadResponses();
  }, [loadResponses]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    );
  }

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
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m0 0l-7 7" />
              </svg>
            </button>
            <h1 className="text-lg font-semibold text-gray-900 sm:text-xl">
              Responses
            </h1>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        {responses.length === 0 ? (
          <div className="rounded-lg border-2 border-dashed border-gray-300 p-12 text-center">
            <p className="text-gray-500">No responses yet.</p>
            <p className="mt-1 text-sm text-gray-400">
              Responses will appear here once interviewees submit the form.
            </p>
          </div>
        ) : (
          <div className="overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500 sm:px-6">
                    Interviewee
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500 sm:px-6">
                    Submitted
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500 sm:px-6">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {responses.map((r) => {
                  const pdfUrl = `${getApiBaseUrl()}/forms/${formId}/versions/${versionId}/responses/${r.id}/pdf/`;
                  const pdfFilename = `response_${r.interviewee_email}.pdf`;
                  return (
                    <tr key={r.id} className="hover:bg-gray-50">
                      <td className="px-4 py-3 text-sm text-gray-900 sm:px-6">
                        {r.interviewee_email}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-500 sm:px-6">
                        {new Date(r.submitted_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-sm sm:px-6">
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() =>
                              navigate(`/forms/${formId}/versions/${versionId}/responses/${r.id}`)
                            }
                            className="font-medium text-indigo-600 hover:text-indigo-500"
                          >
                            View
                          </button>
                          <PDFDownloadButton
                            url={pdfUrl}
                            filename={pdfFilename}
                            label="PDF"
                          />
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
