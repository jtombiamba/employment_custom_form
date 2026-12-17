import { useState } from "react";
import { topup } from "../../api/auth";
import { useAuthStore } from "../../stores/useAuthStore";
import { useTopupStore } from "../../stores/useTopupStore";
import { extractApiError } from "../../utils/errors";
import { useToast } from "../shared/useToast";

export function TopupModal() {
  const open = useTopupStore((s) => s.isOpen);
  const close = useTopupStore((s) => s.close);
  const setUser = useAuthStore((s) => s.setUser);
  const { success, error: showError } = useToast();
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  const handleTopup = async () => {
    setLoading(true);
    try {
      const updated = await topup();
      setUser(updated);
      success("Crédits rechargés !");
      close();
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="topup-title"
    >
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <h2 id="topup-title" className="text-lg font-semibold text-gray-900">
          Plus de crédits
        </h2>
        <p className="mt-3 text-sm text-gray-600">
          Merci pour votre confiance ! Nous sommes encore en phase de bêta testing et nous avons
          besoin de plus de personnes pour avoir de meilleurs retours afin d'améliorer le service.
        </p>
        <div className="mt-6 flex justify-end gap-3">
          <button
            onClick={close}
            disabled={loading}
            className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            Annuler
          </button>
          <button
            onClick={handleTopup}
            disabled={loading}
            className="rounded-full bg-[#FF8C7A] px-4 py-1.5 text-sm font-semibold text-white shadow hover:bg-[#f57b68] disabled:opacity-50"
          >
            {loading ? "Rechargement…" : "Recharger 100 crédits"}
          </button>
        </div>
      </div>
    </div>
  );
}
