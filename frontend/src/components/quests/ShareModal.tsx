import { useState } from "react";
import type { ShareLink } from "../../types/quests";

interface ShareModalProps {
  isOpen: boolean;
  shareLinks: ShareLink[];
  title?: string;
  ttsNotice?: boolean;
  onClose: () => void;
}

export function ShareModal({
  isOpen,
  shareLinks,
  title = "Quête publiée ! 🎉",
  ttsNotice = false,
  onClose,
}: ShareModalProps) {
  const [copiedPin, setCopiedPin] = useState<string | null>(null);

  if (!isOpen) return null;

  const copy = async (pin: string, url: string) => {
    try {
      await navigator.clipboard.writeText(url);
      setCopiedPin(pin);
      setTimeout(() => setCopiedPin(null), 2000);
    } catch {
      setCopiedPin(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-xl">
        <h2 className="text-xl font-bold text-gray-900">{title}</h2>
        <p className="mt-1 text-sm text-gray-500">
          Chaque enfant a son propre lien. Partagez-le avec le bon enfant.
        </p>

        {ttsNotice && (
          <p className="mt-3 rounded-xl bg-blue-50 px-3 py-2 text-xs text-blue-700">
            Les voix sont en cours de génération en arrière-plan. Vous recevrez un e-mail dès que la
            narration de la quête sera prête.
          </p>
        )}

        {shareLinks.length === 0 ? (
          <p className="mt-4 text-sm text-gray-500">Aucun lien disponible pour le moment.</p>
        ) : (
          <ul className="mt-4 space-y-3">
            {shareLinks.map((link) => {
              const url = `${window.location.origin}/play/${link.pin}`;
              return (
                <li
                  key={link.child_id}
                  className="rounded-2xl border border-amber-100 bg-[#FFF8E7] p-4"
                >
                  <p className="text-sm font-semibold text-gray-800">{link.child_name}</p>
                  <div className="mt-2 flex items-center gap-2">
                    <p className="text-3xl font-extrabold tracking-widest text-[#FF8C7A]">
                      {link.pin}
                    </p>
                    <button
                      onClick={() => copy(link.pin, url)}
                      aria-label={`Copier le lien de ${link.child_name}`}
                      className="rounded-lg bg-[#8ECAE6] px-3 py-2 text-sm font-semibold text-gray-900 hover:bg-[#7bb8d4]"
                    >
                      {copiedPin === link.pin ? "Copié !" : "Copier"}
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}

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
