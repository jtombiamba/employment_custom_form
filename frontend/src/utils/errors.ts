import axios from "axios";

interface ApiError {
  message: string;
  code?: string;
  source?: string;
  requestId?: string;
}

export function extractApiError(err: unknown): ApiError {
  if (axios.isAxiosError(err) && err.response?.data) {
    const data = err.response.data;
    return {
      message: data.message || data.error || data.detail || "An unexpected error occurred",
      code: data.code,
      source: data.source,
      requestId: data.request_id,
    };
  } else if (axios.isAxiosError(err)) {
    const data = err.code;
    return {
      message: data || "",
    };
  }
  return { message: "An unexpected error occurred" };
  // return {
  //   message: err instanceof Error ? err.message : "An unexpected error occurred",
  // };
}
