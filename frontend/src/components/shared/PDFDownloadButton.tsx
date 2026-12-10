import { useState } from "react";
import { downloadPDFFromServer } from "../../utils/pdf";
import { useToast } from "./useToast";

interface PDFDownloadButtonProps {
  url: string;
  filename: string;
  label?: string;
}

export function PDFDownloadButton({
  url,
  filename,
  label = "Download PDF",
}: PDFDownloadButtonProps) {
  const [isDownloading, setIsDownloading] = useState(false);
  const { error: showError } = useToast();

  const handleDownload = async () => {
    setIsDownloading(true);
    try {
      await downloadPDFFromServer(url, filename);
    } catch {
      showError("Failed to download PDF. Please try again.");
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <button
      onClick={handleDownload}
      disabled={isDownloading}
      className="inline-flex items-center gap-2 rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
    >
      <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
        />
      </svg>
      {isDownloading ? "Downloading..." : label}
    </button>
  );
}
