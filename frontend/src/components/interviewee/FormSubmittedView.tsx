import type { ResponseData } from "../../api/responses";
import { getApiBaseUrl } from "../../utils/runtimeConfig";
import { PDFDownloadButton } from "../shared/PDFDownloadButton";

interface FormSubmittedViewProps {
  formTitle: string;
  response: ResponseData;
  token: string;
}

export function FormSubmittedView({ formTitle, response, token }: FormSubmittedViewProps) {
  const pdfUrl = `${getApiBaseUrl()}/public/forms/t/${token}/pdf/`;
  const pdfFilename = `${formTitle.replace(/\s+/g, "_")}_response.pdf`;

  return (
    <div className="mx-auto max-w-2xl rounded-lg bg-white p-6 shadow-sm sm:p-8">
      <div className="mb-6 text-center">
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-green-100">
          <svg className="h-8 w-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <h2 className="text-xl font-semibold text-gray-900 sm:text-2xl">
          Thank You!
        </h2>
        <p className="mt-2 text-gray-600">
          Your response to &ldquo;{formTitle}&rdquo; has been submitted successfully.
        </p>
        <p className="mt-1 text-sm text-gray-500">
          Submitted on {new Date(response.submitted_at).toLocaleString()}
        </p>
      </div>

      <div className="flex justify-center">
        <PDFDownloadButton
          url={pdfUrl}
          filename={pdfFilename}
          label="Download Response as PDF"
        />
      </div>

      <div className="mt-6 border-t border-gray-200 pt-6">
        <h3 className="mb-4 text-base font-semibold text-gray-900">
          Your Responses
        </h3>
        <div className="space-y-4">
          {response.answers.map((answer) => (
            <div key={answer.id} className="rounded-md bg-gray-50 p-3 sm:p-4">
              <p className="text-sm font-semibold text-gray-900">
                {answer.question_title || `Question ${answer.question_id}`}
              </p>
              <p className="mt-1 whitespace-pre-wrap text-sm text-gray-900">
                {answer.value || <span className="italic text-gray-400">(No answer)</span>}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
