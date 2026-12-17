import { Navigate } from "react-router-dom";
import { useAuthStore } from "../../stores/useAuthStore";
import { getHomePath } from "../../utils/runtimeConfig";

export function PublicRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (isAuthenticated) return <Navigate to={getHomePath()} replace />;
  return <>{children}</>;
}
