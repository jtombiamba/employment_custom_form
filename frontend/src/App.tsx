import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useAuthStore } from "./stores/useAuthStore";
import { ToastProvider } from "./components/shared/Toast";
import { AuthPage } from "./components/auth/AuthPage";
import { ManagerDashboard } from "./components/dashboard/ManagerDashboard";
import { FormBuilderPage } from "./components/builder/FormBuilderPage";
import { ResponsesPage } from "./components/responses/ResponsesPage";
import { ResponseDetail } from "./components/responses/ResponseDetail";
import { IntervieweePage } from "./components/interviewee/IntervieweePage";
import { QuestDashboard } from "./components/quests/QuestDashboard";
import { QuestBuilder } from "./components/quests/QuestBuilder";
import { QuestPlayer } from "./components/quests/QuestPlayer";
import { Report } from "./components/quests/Report";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/auth" replace />;
  return <>{children}</>;
}

function PublicRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (isAuthenticated) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
}

export default function App() {
  const checkAuth = useAuthStore((s) => s.checkAuth);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route
            path="/auth"
            element={
              <PublicRoute>
                <AuthPage />
              </PublicRoute>
            }
          />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <ManagerDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/forms/:id"
            element={
              <ProtectedRoute>
                <FormBuilderPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/forms/:formId/versions/:versionId/responses"
            element={
              <ProtectedRoute>
                <ResponsesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/forms/:formId/versions/:versionId/responses/:responseId"
            element={
              <ProtectedRoute>
                <ResponseDetail />
              </ProtectedRoute>
            }
          />
          <Route
            path="/quests"
            element={
              <ProtectedRoute>
                <QuestDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/quests/:id"
            element={
              <ProtectedRoute>
                <QuestBuilder />
              </ProtectedRoute>
            }
          />
          <Route
            path="/quests/:id/report"
            element={
              <ProtectedRoute>
                <Report />
              </ProtectedRoute>
            }
          />
          {/* Public (token-based) routes */}
          <Route path="/forms/t/:token" element={<IntervieweePage />} />
          {/* Public (PIN-based) learning game route */}
          <Route path="/play/:pin" element={<QuestPlayer />} />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  );
}
