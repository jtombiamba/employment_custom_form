import { useState } from "react";
import { LoginForm } from "./LoginForm";
import { RegisterForm } from "./RegisterForm";
import { getAppName } from "../../utils/runtimeConfig";

export function AuthPage() {
  const [view, setView] = useState<"login" | "register">("login");

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 px-4 py-12 sm:px-6 lg:px-8">
      <div className="w-full max-w-md space-y-8">
        <div className="text-center">
          <h1 className="text-2xl font-bold tracking-tight text-gray-900 sm:text-3xl">
            {getAppName()}
          </h1>
          <p className="mt-2 text-sm text-gray-600">
            {view === "login" ? "Sign in to your account" : "Create a new account"}
          </p>
        </div>

        <div className="rounded-lg bg-white p-6 shadow-sm sm:p-8">
          {view === "login" ? <LoginForm /> : <RegisterForm />}

          <div className="mt-4 text-center">
            <button
              type="button"
              onClick={() => setView(view === "login" ? "register" : "login")}
              className="text-sm font-medium text-indigo-600 hover:text-indigo-500"
            >
              {view === "login"
                ? "Don't have an account? Sign up"
                : "Already have an account? Sign in"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
