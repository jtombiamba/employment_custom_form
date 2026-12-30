import { useCallback, useEffect, useState } from "react";
import { createChild, listChildren } from "../../api/children";
import type { Child } from "../../types/quests";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";

export function PublishModal({
  isOpen,
  onClose,
  onConfirm,
}: {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (childIds: string[]) => void;
}) {
  const { error: showError } = useToast();
  const [children, setChildren] = useState<Child[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [name, setName] = useState("");
  const [isAdding, setIsAdding] = useState(false);

  const load = useCallback(async () => {
    try {
      setChildren(await listChildren());
    } catch (err) {
      showError(extractApiError(err).message);
    }
  }, [showError]);

  useEffect(() => {
    if (isOpen) {
      setSelected(new Set());
      setName("");
      load();
    }
  }, [isOpen, load]);

  if (!isOpen) return null;

  const toggle = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const handleAdd = async () => {
    const trimmed = name.trim();
    if (!trimmed) return;
    setIsAdding(true);
    try {
      const child = await createChild(trimmed);
      setChildren((prev) => [...prev, child]);
      setSelected((prev) => new Set(prev).add(child.id));
      setName("");
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsAdding(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-xl">
        <h2 className="text-xl font-bold text-gray-900">Qui joue cette quête ?</h2>
        <p className="mt-1 text-sm text-gray-500">
          Sélectionnez les enfants qui recevront chacun un lien.
        </p>

        <ul className="mt-4 space-y-2">
          {children.length === 0 ? (
            <li className="text-sm text-gray-500">
              Aucun enfant. Ajoutez-en un ci-dessous pour publier.
            </li>
          ) : (
            children.map((child) => (
              <li key={child.id}>
                <label className="flex items-center gap-3 rounded-xl border border-amber-100 bg-amber-50 px-3 py-2">
                  <input
                    type="checkbox"
                    checked={selected.has(child.id)}
                    onChange={() => toggle(child.id)}
                    aria-label={child.name}
                  />
                  <span className="text-sm font-semibold text-gray-800">{child.name}</span>
                </label>
              </li>
            ))
          )}
        </ul>

        <div className="mt-4 flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Nouvel enfant"
            aria-label="Ajouter un enfant"
            className="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm"
          />
          <button
            onClick={handleAdd}
            disabled={!name.trim() || isAdding}
            className="rounded-lg bg-[#8ECAE6] px-3 py-2 text-sm font-semibold text-gray-900 hover:bg-[#7bb8d4] disabled:opacity-50"
          >
            Ajouter
          </button>
        </div>

        <div className="mt-6 flex gap-2">
          <button
            onClick={onClose}
            className="flex-1 rounded-full border border-gray-300 py-2 text-sm font-semibold text-gray-600 hover:bg-gray-50"
          >
            Annuler
          </button>
          <button
            onClick={() => onConfirm(Array.from(selected))}
            disabled={selected.size === 0}
            className="flex-1 rounded-full bg-[#FF8C7A] py-2 text-sm font-semibold text-white hover:bg-[#f57b68] disabled:opacity-50"
          >
            Publier la quête
          </button>
        </div>
      </div>
    </div>
  );
}
