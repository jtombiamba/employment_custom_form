import { Link } from "react-router-dom";
import { useAuthStore } from "../../stores/useAuthStore";
import { getAppName, getFeatures } from "../../utils/runtimeConfig";
import { useToast } from "../shared/useToast";
import { FormList } from "./FormList";

export function ManagerDashboard() {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const { success } = useToast();
  const { quests } = getFeatures();

  const handleLogout = async () => {
    await logout();
    success("Logged out successfully");
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <h1 className="text-lg font-semibold text-gray-900 sm:text-xl">{getAppName()}</h1>
          <div className="flex items-center gap-4">
            {quests && (
              <Link
                to="/quests"
                className="rounded-md border border-amber-300 px-3 py-1.5 text-sm font-medium text-amber-700 hover:bg-amber-50"
              >
                🎒 Quêtes
              </Link>
            )}
            <span className="hidden text-sm text-gray-600 sm:inline">{user?.email}</span>
            <button
              onClick={handleLogout}
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="mb-6">
          <h2 className="text-xl font-semibold text-gray-900 sm:text-2xl">My Forms</h2>
          <p className="mt-1 text-sm text-gray-600">Create and manage your custom forms</p>
        </div>

        <FormList />
      </main>
    </div>
  );
}
