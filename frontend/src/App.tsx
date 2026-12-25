import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useAuthStore } from "./stores/useAuthStore";
import { ToastProvider } from "./components/shared/Toast";
import { AuthPage } from "./components/auth/AuthPage";
import { ProtectedRoute } from "./components/auth/ProtectedRoute";
import { PublicRoute } from "./components/auth/PublicRoute";
import { ManagerDashboard } from "./components/dashboard/ManagerDashboard";
import { FormBuilderPage } from "./components/builder/FormBuilderPage";
import { ResponsesPage } from "./components/responses/ResponsesPage";
import { ResponseDetail } from "./components/responses/ResponseDetail";
import { IntervieweePage } from "./components/interviewee/IntervieweePage";
import { QuestDashboard } from "./components/quests/QuestDashboard";
import { QuestBuilder } from "./components/quests/QuestBuilder";
import { QuestPlayer } from "./components/quests/QuestPlayer";
import { Report } from "./components/quests/Report";
import { TopupModal } from "./components/quests/TopupModal";
import { UsageDashboard } from "./components/quests/UsageDashboard";
import { getAppName, getFeatures, getHomePath } from "./utils/runtimeConfig";

export default function App() {
  const checkAuth = useAuthStore((s) => s.checkAuth);
  const features = getFeatures();
  const homePath = getHomePath();

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  useEffect(() => {
    document.title = getAppName();
  }, []);

  return (
    <ToastProvider>
      <TopupModal />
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
          {features.forms && (
            <>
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
              {/* Public (token-based) route */}
              <Route path="/forms/t/:token" element={<IntervieweePage />} />
            </>
          )}
          {features.quests && (
            <>
              <Route
                path="/quests"
                element={
                  <ProtectedRoute>
                    <QuestDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/quests/usage"
                element={
                  <ProtectedRoute>
                    <UsageDashboard />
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
              {/* Public (PIN-based) learning game route */}
              <Route path="/play/:pin" element={<QuestPlayer />} />
            </>
          )}
          <Route path="/" element={<Navigate to={homePath} replace />} />
          <Route path="*" element={<Navigate to={homePath} replace />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  );
}
