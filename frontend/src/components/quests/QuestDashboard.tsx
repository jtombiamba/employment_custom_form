import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { archiveQuest, createQuest, listQuests } from "../../api/quests";
import type { Quest, QuestCreatePayload } from "../../types/quests";
import { GRADE_LABELS, GRADE_ORDER, SUBJECT_LABELS, SUBJECT_ORDER } from "../../types/quests";
import { useAuthStore } from "../../stores/useAuthStore";
import { useTopupStore } from "../../stores/useTopupStore";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";
import { getFeatures } from "../../utils/runtimeConfig";
import { ChildrenModal } from "./ChildrenModal";
import { CreditsBadge } from "./CreditsBadge";
import { Footer } from "../shared/Footer";

export function QuestDashboard() {
  const { success, error: showError } = useToast();
  const { forms } = getFeatures();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const refreshUser = useAuthStore((s) => s.refreshUser);
  const openTopup = useTopupStore((s) => s.open);
  const [quests, setQuests] = useState<Quest[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showChildrenModal, setShowChildrenModal] = useState(false);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [targetGrade, setTargetGrade] = useState("CP");
  const [subject, setSubject] = useState("math");
  const [isCreating, setIsCreating] = useState(false);

  const loadQuests = useCallback(async () => {
    setIsLoading(true);
    try {
      setQuests(await listQuests());
    } catch (err) {
      showError(extractApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadQuests();
  }, [loadQuests]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    setIsCreating(true);
    try {
      const payload: QuestCreatePayload = {
        title: title.trim(),
        description: description.trim(),
        target_grade: targetGrade as QuestCreatePayload["target_grade"],
        subject: subject as QuestCreatePayload["subject"],
      };
      await createQuest(payload);
      setTitle("");
      setDescription("");
      success("Quête créée !");
      await refreshUser();
      await loadQuests();
    } catch (err) {
      if (extractApiError(err).code === "NO_CREDITS") openTopup();
      showError(extractApiError(err).message);
    } finally {
      setIsCreating(false);
    }
  };

  const handleLogout = async () => {
    await logout();
  };

  const handleArchive = async (id: string) => {
    try {
      await archiveQuest(id);
      success("Quête archivée");
      await loadQuests();
    } catch (err) {
      showError(extractApiError(err).message);
    }
  };

  return (
    <div className="min-h-screen bg-amber-50">
      <header className="bg-white shadow-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <div>
            <h1 className="text-lg font-bold text-gray-900 sm:text-xl">
              🎒 Mes Quêtes d'Apprentissage
            </h1>
            <p className="text-sm text-gray-500">Créez des aventures éducatives pour vos enfants</p>
          </div>
          <div className="flex items-center gap-3">
            <CreditsBadge />
            <button
              onClick={() => setShowChildrenModal(true)}
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Mes enfants
            </button>
            {forms && (
              <Link
                to="/dashboard"
                className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
              >
                Formulaires
              </Link>
            )}
            <span className="hidden text-sm text-gray-600 sm:inline">{user?.email}</span>
            <button
              onClick={handleLogout}
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Déconnexion
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Create form */}
          <form
            onSubmit={handleCreate}
            className="rounded-2xl border border-amber-200 bg-white p-6 shadow-sm"
          >
            <h2 className="mb-4 text-lg font-semibold text-gray-900">Nouvelle quête</h2>
            <div className="space-y-4">
              <div>
                <label htmlFor="quest-title" className="block text-sm font-medium text-gray-700">
                  Titre
                </label>
                <input
                  id="quest-title"
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Ex. Aventure de maths CE1"
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                />
              </div>
              <div>
                <label htmlFor="quest-desc" className="block text-sm font-medium text-gray-700">
                  Description
                </label>
                <textarea
                  id="quest-desc"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Additions, soustractions…"
                  rows={2}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="quest-grade" className="block text-sm font-medium text-gray-700">
                    Niveau
                  </label>
                  <select
                    id="quest-grade"
                    value={targetGrade}
                    onChange={(e) => setTargetGrade(e.target.value)}
                    className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none"
                  >
                    {GRADE_ORDER.map((g) => (
                      <option key={g} value={g}>
                        {GRADE_LABELS[g]}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label
                    htmlFor="quest-subject"
                    className="block text-sm font-medium text-gray-700"
                  >
                    Matière
                  </label>
                  <select
                    id="quest-subject"
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                    className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-amber-500 focus:outline-none"
                  >
                    {SUBJECT_ORDER.map((s) => (
                      <option key={s} value={s}>
                        {SUBJECT_LABELS[s]}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <button
                type="submit"
                disabled={isCreating || !title.trim()}
                className="w-full rounded-full bg-[#FF8C7A] px-4 py-2 text-sm font-semibold text-white shadow hover:bg-[#f57b68] disabled:opacity-50"
              >
                {isCreating ? "Création…" : "Créer la quête"}
              </button>
            </div>
          </form>

          {/* Quest list */}
          <div className="lg:col-span-2">
            {isLoading ? (
              <div className="flex justify-center py-16">
                <div className="h-8 w-8 animate-spin rounded-full border-4 border-amber-400 border-t-transparent" />
              </div>
            ) : quests.length === 0 ? (
              <div className="rounded-2xl border-2 border-dashed border-amber-200 bg-white p-12 text-center text-gray-500">
                <p className="text-lg">Aucune quête pour le moment.</p>
                <p className="mt-1 text-sm">Créez votre première aventure éducative !</p>
              </div>
            ) : (
              <ul className="space-y-3">
                {quests.map((quest) => (
                  <li
                    key={quest.id}
                    className="flex items-center justify-between rounded-2xl border border-amber-200 bg-white p-4 shadow-sm"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="text-base font-semibold text-gray-900">{quest.title}</h3>
                        <span className="rounded-full bg-[#FFD166] px-2 py-0.5 text-xs font-bold text-gray-800">
                          {GRADE_LABELS[quest.target_grade]}
                        </span>
                        <span className="rounded-full bg-[#8ECAE6] px-2 py-0.5 text-xs font-bold text-gray-800">
                          {SUBJECT_LABELS[quest.subject]}
                        </span>
                      </div>
                      {quest.description && (
                        <p className="mt-1 text-sm text-gray-500">{quest.description}</p>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                          quest.status === "published"
                            ? "bg-green-100 text-green-700"
                            : "bg-gray-100 text-gray-600"
                        }`}
                      >
                        {quest.status === "published" ? "Publié" : "Brouillon"}
                      </span>
                      <Link
                        to={`/quests/${quest.id}`}
                        className="rounded-md bg-[#8ECAE6] px-2 py-1 text-xs font-semibold text-gray-800 hover:bg-[#7bb8d4]"
                      >
                        Modifier
                      </Link>
                      <button
                        onClick={() => handleArchive(quest.id)}
                        className="rounded-md border border-gray-300 px-2 py-1 text-xs text-gray-600 hover:bg-gray-50"
                      >
                        Archiver
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </main>

      <ChildrenModal isOpen={showChildrenModal} onClose={() => setShowChildrenModal(false)} />
      <Footer />
    </div>
  );
}
