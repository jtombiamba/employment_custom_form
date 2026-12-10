import { useState } from "react";

interface ShareModalProps {
  isOpen: boolean;
  pin: string | null;
  shareUrl: string;
  onClose: () => void;
}

export function ShareModal({ isOpen, pin, shareUrl, onClose }: ShareModalProps) {
  const [copied, setCopied] = useState(false);

  if (!isOpen) return null;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-sm rounded-3xl bg-white p-6 shadow-xl">
        <h2 className="text-xl font-bold text-gray-900">Quête publiée ! 🎉</h2>
        <p className="mt-1 text-sm text-gray-500">
          Partagez le lien ou le code PIN avec votre enfant.
        </p>

        {pin && (
          <div className="mt-4 rounded-2xl bg-[#FFF8E7] p-4 text-center">
            <p className="text-xs font-semibold uppercase text-gray-500">Code PIN</p>
            <p className="text-4xl font-extrabold tracking-widest text-[#FF8C7A]">{pin}</p>
          </div>
        )}

        <div className="mt-4 flex gap-2">
          <input
            readOnly
            value={shareUrl}
            aria-label="Lien de partage"
            className="flex-1 rounded-lg border border-gray-300 px-2 py-2 text-sm text-gray-600"
          />
          <button
            onClick={copy}
            className="rounded-lg bg-[#8ECAE6] px-3 py-2 text-sm font-semibold text-gray-900 hover:bg-[#7bb8d4]"
          >
            {copied ? "Copié !" : "Copier"}
          </button>
        </div>

        <button
          onClick={onClose}
          className="mt-4 w-full rounded-full bg-[#FF8C7A] py-2 text-sm font-semibold text-white hover:bg-[#f57b68]"
        >
          Fermer
        </button>
      </div>
    </div>
  );
}
