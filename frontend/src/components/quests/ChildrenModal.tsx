import { useCallback, useEffect, useState } from "react";
import { createChild, deleteChild, listChildren, renameChild } from "../../api/children";
import type { Child } from "../../types/quests";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";

export function ChildrenModal({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) {
  const { success, error: showError } = useToast();
  const [children, setChildren] = useState<Child[]>([]);
  const [name, setName] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingName, setEditingName] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const load = useCallback(async () => {
    setIsLoading(true);
    try {
      setChildren(await listChildren());
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    if (isOpen) {
      setEditingId(null);
      load();
    }
  }, [isOpen, load]);

  if (!isOpen) return null;

  const handleAdd = async () => {
    const trimmed = name.trim();
    if (!trimmed) return;
    try {
      const child = await createChild(trimmed);
      setChildren((prev) => [...prev, child]);
      setName("");
      success("Enfant ajouté");
    } catch (err) {
      showError(extractApiError(err).message);
    }
  };

  const handleRename = async (id: string) => {
    const trimmed = editingName.trim();
    if (!trimmed) return;
    try {
      const child = await renameChild(id, trimmed);
      setChildren((prev) => prev.map((c) => (c.id === id ? child : c)));
      setEditingId(null);
      success("Enfant renommé");
    } catch (err) {
      showError(extractApiError(err).message);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await deleteChild(id);
      setChildren((prev) => prev.filter((c) => c.id !== id));
      success("Enfant supprimé");
    } catch (err) {
      showError(extractApiError(err).message);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-xl">
        <h2 className="text-xl font-bold text-gray-900">Mes enfants</h2>
        <p className="mt-1 text-sm text-gray-500">Ajoutez les enfants qui joueront à vos quêtes.</p>

        <div className="mt-4 flex gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Prénom"
            aria-label="Prénom de l'enfant"
            className="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm"
          />
          <button
            onClick={handleAdd}
            disabled={!name.trim()}
            className="rounded-lg bg-[#8ECAE6] px-3 py-2 text-sm font-semibold text-gray-900 hover:bg-[#7bb8d4] disabled:opacity-50"
          >
            Ajouter
          </button>
        </div>

        <ul className="mt-4 space-y-2">
          {isLoading ? (
            <li className="text-sm text-gray-500">Chargement…</li>
          ) : children.length === 0 ? (
            <li className="text-sm text-gray-500">Aucun enfant pour le moment.</li>
          ) : (
            children.map((child) => (
              <li
                key={child.id}
                className="flex items-center justify-between rounded-xl border border-amber-100 bg-amber-50 px-3 py-2"
              >
                {editingId === child.id ? (
                  <div className="flex flex-1 gap-2">
                    <input
                      value={editingName}
                      onChange={(e) => setEditingName(e.target.value)}
                      aria-label="Renommer l'enfant"
                      className="flex-1 rounded-lg border border-gray-300 px-2 py-1 text-sm"
                    />
                    <button
                      onClick={() => handleRename(child.id)}
                      className="rounded-lg bg-[#8ECAE6] px-2 py-1 text-xs font-semibold"
                    >
                      OK
                    </button>
                  </div>
                ) : (
                  <>
                    <span className="text-sm font-semibold text-gray-800">{child.name}</span>
                    <div className="flex gap-2">
                      <button
                        onClick={() => {
                          setEditingId(child.id);
                          setEditingName(child.name);
                        }}
                        className="text-xs font-medium text-gray-500 hover:text-gray-700"
                      >
                        Renommer
                      </button>
                      <button
                        onClick={() => handleDelete(child.id)}
                        className="text-xs font-medium text-[#FF8C7A] hover:text-[#f57b68]"
                      >
                        Supprimer
                      </button>
                    </div>
                  </>
                )}
              </li>
            ))
          )}
        </ul>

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
