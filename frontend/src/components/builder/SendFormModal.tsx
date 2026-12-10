import { useState } from "react";
import { sendForm } from "../../api/responses";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";

interface SendFormModalProps {
  formId: string;
  versionId: string;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export function SendFormModal({
  formId,
  versionId,
  isOpen,
  onClose,
  onSuccess,
}: SendFormModalProps) {
  const [emails, setEmails] = useState("");
  const [isSending, setIsSending] = useState(false);
  const { success, error: showError } = useToast();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!emails.trim()) return;
    setIsSending(true);
    try {
      const result = await sendForm(formId, versionId, { emails: emails.trim() });
      success(result.message);
      setEmails("");
      onClose();
      onSuccess();
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsSending(false);
    }
  };

  if (!isOpen) return null;

  const emailCount = emails.split(";").filter((e) => e.trim()).length;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 px-4">
      <div className="w-full max-w-lg rounded-lg bg-white p-6 shadow-xl sm:p-8">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900 sm:text-xl">Send Form</h2>
          <button
            onClick={onClose}
            className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="send-emails" className="block text-sm font-medium text-gray-700">
              Interviewee Emails
            </label>
            <textarea
              id="send-emails"
              value={emails}
              onChange={(e) => setEmails(e.target.value)}
              rows={4}
              className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
              placeholder="john@example.com; jane@example.com"
            />
            <p className="mt-1 text-xs text-gray-500">
              Separate emails with semicolons. Maximum 10 recipients.
              {emailCount > 0 && (
                <span className={emailCount > 10 ? "text-red-600" : "text-indigo-600"}>
                  {" "}
                  ({emailCount} email{emailCount !== 1 ? "s" : ""})
                </span>
              )}
            </p>
          </div>

          {emailCount > 10 && (
            <p className="text-sm text-red-600">Maximum 10 interviewees allowed per send.</p>
          )}

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSending || !emails.trim() || emailCount > 10}
              className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {isSending ? "Sending..." : "Send"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
