import { useCallback, useMemo } from "react";
import { useToastContext, ToastType } from "./Toast";

export function useToast() {
  const { showToast } = useToastContext();

  const success = useCallback(
    (message: string) => showToast(message, "success" as ToastType),
    [showToast],
  );
  const error = useCallback(
    (message: string) => showToast(message, "error" as ToastType),
    [showToast],
  );
  const info = useCallback(
    (message: string) => showToast(message, "info" as ToastType),
    [showToast],
  );
  const warning = useCallback(
    (message: string) => showToast(message, "warning" as ToastType),
    [showToast],
  );

  return useMemo(
    () => ({ success, error, info, warning }),
    [success, error, info, warning],
  );
}
