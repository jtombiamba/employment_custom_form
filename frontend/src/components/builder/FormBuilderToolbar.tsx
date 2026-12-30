import type { FormVersion } from "../../types";

interface FormBuilderToolbarProps {
  title: string;
  versionNumber: number;
  status: FormVersion["status"];
  isSaving: boolean;
  questionCount: number;
  onBack: () => void;
  onValidate: () => void;
  onUnvalidate: () => void;
  onOpenResponses: () => void;
  onSend: () => void;
}

const STATUS_CLASS: Record<FormVersion["status"], string> = {
  draft: "text-yellow-600",
  validated: "text-green-600",
  published: "text-blue-600",
};

export function FormBuilderToolbar({
  title,
  versionNumber,
  status,
  isSaving,
  questionCount,
  onBack,
  onValidate,
  onUnvalidate,
  onOpenResponses,
  onSend,
}: FormBuilderToolbarProps) {
  return (
    <header className="border-b border-gray-200 bg-white px-4 py-3 sm:px-6 lg:px-8">
      <div className="mx-auto flex max-w-7xl items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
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
            <h1 className="text-base font-semibold text-gray-900 sm:text-lg">{title}</h1>
            <p className="text-xs text-gray-500">
              Version {versionNumber} &middot;{" "}
              <span className={STATUS_CLASS[status]}>{status}</span>
              {isSaving && <span className="ml-2 text-xs text-indigo-500">Saving…</span>}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {status === "draft" && (
            <button
              onClick={onValidate}
              disabled={questionCount === 0}
              className="rounded-md bg-green-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50 sm:px-4 sm:text-base"
            >
              Validate
            </button>
          )}
          {status === "validated" && (
            <button
              onClick={onUnvalidate}
              className="rounded-md border border-amber-300 px-3 py-1.5 text-sm font-medium text-amber-700 hover:bg-amber-50 sm:px-4 sm:text-base"
            >
              Reopen for editing
            </button>
          )}
          {(status === "validated" || status === "published") && (
            <button
              onClick={onOpenResponses}
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 sm:px-4 sm:text-base"
            >
              Responses
            </button>
          )}
          {status === "validated" && (
            <button
              onClick={onSend}
              className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700 sm:px-4 sm:text-base"
            >
              Send
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
