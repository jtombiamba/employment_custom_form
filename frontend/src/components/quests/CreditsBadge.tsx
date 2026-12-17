import { useAuthStore } from "../../stores/useAuthStore";
import { useTopupStore } from "../../stores/useTopupStore";

export function CreditsBadge() {
  const credits = useAuthStore((s) => s.user?.credits ?? 0);
  const openTopup = useTopupStore((s) => s.open);

  return (
    <div className="flex items-center gap-2">
      <span
        className="rounded-full bg-amber-100 px-3 py-1.5 text-sm font-semibold text-amber-800"
        data-testid="credits-badge"
      >
        🎫 {credits} crédits
      </span>
      <button
        onClick={openTopup}
        className="rounded-md border border-amber-300 px-3 py-1.5 text-sm font-medium text-amber-700 hover:bg-amber-50"
      >
        Recharger
      </button>
    </div>
  );
}
