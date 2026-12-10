import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { listForms, createForm, archiveForm } from "../../api/forms";
import type { FormListResponse } from "../../api/forms";
import { useToast } from "../shared/useToast";
import { extractApiError } from "../../utils/errors";

export function FormList({ onCreateNew }: { onCreateNew?: () => void }) {
  const [forms, setForms] = useState<FormListResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [showCreateForm, setShowCreateForm] = useState(false);
  const navigate = useNavigate();
  const { success, error: showError } = useToast();

  const loadForms = useCallback(async () => {
    setIsLoading(true);
    try {
      const data = await listForms();
      setForms(data);
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsLoading(false);
    }
  }, [showError]);

  useEffect(() => {
    loadForms();
  }, [loadForms]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    setIsCreating(true);
    try {
      const form = await createForm({ title: title.trim(), description: description.trim() });
      success(`Form "${form.title}" created`);
      setTitle("");
      setDescription("");
      setShowCreateForm(false);
      loadForms();
      onCreateNew?.();
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    } finally {
      setIsCreating(false);
    }
  };

  const handleArchive = async (id: string, formTitle: string) => {
    if (!confirm(`Archive "${formTitle}"?`)) return;
    try {
      await archiveForm(id);
      success(`"${formTitle}" archived`);
      loadForms();
    } catch (err) {
      const apiErr = extractApiError(err);
      showError(apiErr.message);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Create form section */}
      <div className="rounded-lg bg-white p-4 shadow-sm sm:p-6">
        <button
          type="button"
          onClick={() => setShowCreateForm(!showCreateForm)}
          className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 sm:text-base"
        >
          {showCreateForm ? "Cancel" : "+ Create New Form"}
        </button>

        {showCreateForm && (
          <form onSubmit={handleCreate} className="mt-4 space-y-3">
            <div>
              <label htmlFor="form-title" className="block text-sm font-medium text-gray-700">
                Form Title
              </label>
              <input
                id="form-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                placeholder="e.g., Employee Performance Review"
              />
            </div>
            <div>
              <label htmlFor="form-desc" className="block text-sm font-medium text-gray-700">
                Description (optional)
              </label>
              <textarea
                id="form-desc"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={2}
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
              />
            </div>
            <button
              type="submit"
              disabled={isCreating || !title.trim()}
              className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50 sm:text-base"
            >
              {isCreating ? "Creating..." : "Create Form"}
            </button>
          </form>
        )}
      </div>

      {/* Form list */}
      {forms.length === 0 ? (
        <div className="rounded-lg border-2 border-dashed border-gray-300 p-12 text-center">
          <p className="text-gray-500">No forms yet. Create your first form above.</p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {forms.map((form) => (
            <div
              key={form.id}
              className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm transition-shadow hover:shadow-md sm:p-6"
            >
              <h3 className="text-base font-semibold text-gray-900 sm:text-lg">
                {form.title}
              </h3>
              {form.description && (
                <p className="mt-1 text-sm text-gray-600">{form.description}</p>
              )}
              <div className="mt-3 text-xs text-gray-500">
                <span>{form.versions_count} version{form.versions_count !== 1 ? "s" : ""}</span>
                <span className="mx-1">&middot;</span>
                <span>{new Date(form.updated_at).toLocaleDateString()}</span>
              </div>
              <div className="mt-4 flex gap-2">
                <button
                  onClick={() => navigate(`/forms/${form.id}`)}
                  className="flex-1 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-700"
                >
                  Edit
                </button>
                <button
                  onClick={() => handleArchive(form.id, form.title)}
                  className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
                >
                  Archive
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
